"""Adapters for the existing Gunicorn runtimes; no bootstrap commands."""

import hashlib
import hmac
import json
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import gzip
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from code_only_transaction import (
    CSS_ASSET, CSS_IMAGE, CSS_IMAGE_COLLECTED, CSS_IMAGE_FACT, CSS_PROFILES,
    FRONTEND_ASSET, FRONTEND_CSS, FRONTEND_DIGESTS, FRONTEND_JS, FRONTEND_PROFILES, RATINGS_PROFILES,
    AGENT_PROMPT_PROFILE, AGENT_PROMPT_REVIEWED, FenceLost, ReleaseError, Transaction,
    decoded, digest, encoded, file_state, json_bytes, ratings_inputs, remove, replace, safe_path,
)

STATIC_DIR = "frontend/modern-dashboard/assets"
STAY_IMAGE = re.compile(rb'url\("?(/static/frontend/modern-dashboard/stays/stay-6br)(?:\.[a-f0-9]+)?\.jpg"?\)')
SMOKE_HEADERS = {"DNT": "1", "Sec-GPC": "1", "Cookie": "mladis_analytics_consent=denied"}
SHA256 = re.compile(r"[a-f0-9]{64}")
STATIC_MANIFEST = "staticfiles/staticfiles.json"
RATINGS_KEYS = (FRONTEND_ASSET, CSS_ASSET)
RATINGS_DEPENDENCIES = (
    CSS_IMAGE, "frontend/modern-dashboard/stays/stay-2br.jpg", "frontend/modern-dashboard/stays/stay-3br.jpg",
    "frontend/modern-dashboard/admin-command-hero.png",
    "frontend/modern-dashboard/assets/mladis-connected-intelligence.png",
)


def frontend_key(plan):
    return CSS_ASSET if plan["profile"] in CSS_PROFILES else FRONTEND_ASSET


def collected_bundle(plan, side, key=None):
    ratings = plan["profile"] in RATINGS_PROFILES
    if ratings:
        path = {FRONTEND_ASSET: FRONTEND_JS, CSS_ASSET: FRONTEND_CSS}[key]
    else:
        key = frontend_key(plan)
        path = FRONTEND_PROFILES[plan["profile"]][3]
    content = decoded(plan["delta"][path][0 if side == "base" else 1])
    if plan["profile"] in CSS_PROFILES or (ratings and key == CSS_ASSET):
        # Match the Django URL rewrite for the one local URL in both pinned CSS assets.
        source = f"url(/static/{CSS_IMAGE})".encode()
        if content.count(source) != 1:
            raise ReleaseError("reviewed CSS dependency did not match the expected input")
        content = content.replace(source, f'url("/static/{CSS_IMAGE_COLLECTED}")'.encode())
    return static_fingerprint(key, content), content


def static_fingerprint(key, content):
    path, extension = key.rsplit(".", 1)
    fingerprint = hashlib.md5(content, usedforsecurity=False).hexdigest()[:12]
    return f"{path}.{fingerprint}.{extension}"


def frontend_names(plan, key=None):
    return {
        side: collected_bundle(plan, side, key)[0] for side in ("base", "target")
    }


def frontend_manifest(content, source, destination, key=FRONTEND_ASSET):
    manifest = json.loads(content)
    if (not isinstance(manifest, dict) or set(manifest) != {"paths", "version", "hash"}
            or manifest["version"] != "1.1" or not isinstance(manifest["paths"], dict)
            or manifest["paths"].get(key) != source):
        raise ReleaseError("collected static manifest does not identify the starting bundle")

    def hash_paths():
        return hashlib.md5(json.dumps(sorted(manifest["paths"].items())).encode(), usedforsecurity=False).hexdigest()[:12]

    if manifest["hash"] != hash_paths() or json.dumps(manifest).encode() != content:
        raise ReleaseError("collected static manifest is not the expected Django format")
    if any(value == destination for name, value in manifest["paths"].items() if name != key):
        raise ReleaseError("another static manifest entry uses the reviewed bundle path")
    manifest["paths"][key] = destination
    manifest["hash"] = hash_paths()
    return json.dumps(manifest).encode()


def ratings_manifest(plan, content, side):
    other = "target" if side == "base" else "base"
    for key in RATINGS_KEYS:
        names = frontend_names(plan, key)
        content = frontend_manifest(content, names[side], names[other], key)
    return content


def optional_collected_path(app, name):
    root = app / "staticfiles"
    path = root / name
    for directory in reversed(path.parents):
        if directory != root and not directory.is_relative_to(root):
            continue
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ReleaseError("unsafe guest ratings static directory")
    return path


class LocalCheckout:
    """Update only the reviewed paths in the index, and never move owner refs."""

    def __init__(self, app, ratings_plan=None, checkpoint=None):
        self.root = app.parent
        self.ratings_plan = ratings_plan
        self.checkpoint = checkpoint or (lambda: None)

    def git(self, *args, input=None, optional=False):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        result = subprocess.run(
            ["git", "-C", str(self.root), *args], input=input, capture_output=True, timeout=30,
            env={**environment, "GIT_OPTIONAL_LOCKS": "0"},
        )
        if result.returncode and not (optional and result.returncode == 1):
            raise ReleaseError(f"local Git {args[0]} operation did not succeed")
        return result.stdout

    def head(self):
        ref = self.git("symbolic-ref", "-q", "HEAD", optional=True).decode().strip()
        return [self.git("rev-parse", "HEAD").decode().strip(), ref or None]

    def capture(self, plan, identity):
        content, _, original = identity
        head, ref = self.head()
        if head != plan[f"{original}_sha"] or (original == "target" and ref is not None):
            raise ReleaseError("local HEAD does not identify the starting release")
        base_ref = ref if original == "base" else json.loads(decoded(content)).get("return_ref")
        if base_ref is not None:
            if (not re.fullmatch(r"refs/heads/[A-Za-z0-9._/-]+", base_ref)
                    or self.git("rev-parse", "--verify", base_ref).decode().strip() != plan["base_sha"]):
                raise ReleaseError("original local branch is not at the rollback commit")
        paths = sorted(ratings_inputs(plan["profile"]) if self.ratings_plan
                       else ("airbnb_agent/" + path for path in plan["delta"]))
        shas = {side: plan[f"{side}_sha"] for side in ("base", "target")}
        entries = {side: self.tree(sha, paths) for side, sha in shas.items()}
        if entries[original] != self.index(paths):
            raise ReleaseError("reviewed local paths contain staged owner changes")
        state = {"original": original, "original_ref": ref, "base_ref": base_ref,
                 "shas": shas, "entries": entries, "paths": paths}
        if self.ratings_plan:
            modes = {}
            for name in RATINGS_PROFILES[plan["profile"]][2]:
                observed = file_state(safe_path(self.root, name), owner=os.getuid())
                if name not in entries["base"]:
                    # The restoration adds a local regression file, not a VM runtime file.
                    modes[name] = 0o600
                elif observed is None or observed[1] not in {0o600, 0o644}:
                    raise ReleaseError(f"unexpected local authoring source mode: {name}")
                else:
                    modes[name] = observed[1]
            state["authoring_modes"] = modes
            state["authoring_modes_sha256"] = digest(json_bytes([plan["base_sha"], plan["target_sha"], modes]))
            self.verify_authoring(state, (original,))
        return state

    def verify_authoring(self, state, sides):
        plan = self.ratings_plan
        shas = {side: plan[f"{side}_sha"] for side in ("base", "target")}
        if (state.get("paths") != sorted(ratings_inputs(plan["profile"])) or state.get("shas") != shas
                or any(state["entries"][side] != self.tree(sha, state["paths"]) for side, sha in shas.items())
                or not isinstance(state.get("authoring_modes"), dict)
                or set(state["authoring_modes"]) != RATINGS_PROFILES[plan["profile"]][2]
                or state.get("authoring_modes_sha256") != digest(json_bytes([
                    shas["base"], shas["target"], state["authoring_modes"],
                ]))):
            raise ReleaseError("local guest ratings checkout journal differs from the exact inputs")
        for name, mode in sorted(state["authoring_modes"].items()):
            expected = [self.authoring_state(state, side, name, mode) for side in sides]
            allowed_modes = {0o600, 0o644} if name in state["entries"]["base"] else {0o600}
            if (type(mode) is not int or mode not in allowed_modes
                    or file_state(safe_path(self.root, name), owner=os.getuid()) not in expected):
                raise ReleaseError(f"unexpected local authoring bytes or mode: {name}")

    def authoring_state(self, state, side, name, mode):
        if name in state["entries"][side]:
            return [digest(self.git("show", f"{state['shas'][side]}:{name}")), mode]
        return None

    def tree(self, sha, paths):
        entries = {}
        for row in self.git("ls-tree", "-rz", sha, "--", *paths).decode().split("\0"):
            if row:
                meta, path = row.split("\t")
                mode, kind, object_id = meta.split()
                if kind != "blob" or mode not in {"100644", "100755"}:
                    raise ReleaseError("unexpected release Git path")
                entries[path] = [mode, object_id]
        return entries

    def index(self, paths):
        index_flags = self.git("ls-files", "-v", "-z", "--", *paths).split(b"\0")
        if any(row and not row.startswith(b"H ") for row in index_flags):
            raise ReleaseError("local release path has a special Git index flag")
        entries = {}
        for row in self.git("ls-files", "--stage", "-z", "--", *paths).decode().split("\0"):
            if row:
                meta, path = row.split("\t")
                mode, object_id, stage = meta.split()
                if stage != "0":
                    raise ReleaseError("unmerged release paths in the local index")
                entries[path] = [mode, object_id]
        return entries

    def verify(self, state, side, partial=False):
        original = state["original"]
        refs = {"base": state["base_ref"], "target": None}
        sides = ("base", "target") if partial else (side,)
        if self.ratings_plan:
            self.verify_authoring(state, sides)
        # Detachment and index replacement are separate Git operations. Recovery
        # may see either verified side, including a detached baseline.
        allowed = [[state["shas"][s], refs[s]] for s in sides]
        if partial:
            allowed.append([state["shas"]["base"], None])
            allowed.append([state["shas"][original], state["original_ref"]])
        if self.head() not in allowed:
            raise ReleaseError("local HEAD moved outside the recorded release transition")
        ref = state["base_ref"]
        if ref and self.git("rev-parse", "--verify", ref).decode().strip() != state["shas"]["base"]:
            raise ReleaseError("original local branch moved")
        entries = self.index(state["paths"])
        expected = [state["entries"][s] for s in sides]
        if entries not in expected:
            raise ReleaseError("local release paths do not match either recorded Git index")

    def set(self, state, side, restoring=False):
        self.verify(state, side, partial=True)
        sha = state["shas"][side]
        if self.ratings_plan:
            for name, mode in sorted(state["authoring_modes"].items()):
                self.verify_authoring(state, ("base", "target"))
                path = safe_path(self.root, name)
                expected = self.authoring_state(state, side, name, mode)
                if file_state(path, owner=os.getuid()) != expected:
                    self.checkpoint()
                    if expected is None:
                        remove(path)
                    else:
                        replace(path, self.git("show", f"{sha}:{name}"), mode)
        head, ref = self.head()
        if head != sha:
            self.checkpoint()
            self.git("update-ref", "--no-deref", "HEAD", sha, head)
        entries = state["entries"][side]
        changes = []
        if self.index(state["paths"]) != entries:
            for path in state["paths"]:
                if path in entries:
                    mode, object_id = entries[path]
                else:
                    mode, object_id = "0", "0" * len(sha)
                changes.append(f"{mode} {object_id}\t{path}\0")
            self.checkpoint()
            self.git("update-index", "-z", "--index-info", input="".join(changes).encode())
        desired_ref = state["original_ref"] if restoring else state["base_ref"] if side == "base" else None
        if desired_ref and self.head()[1] != desired_ref:
            self.checkpoint()
            self.git("symbolic-ref", "HEAD", desired_ref)
        elif desired_ref is None and self.head()[1] is not None:
            self.checkpoint()
            self.git("update-ref", "--no-deref", "HEAD", sha, sha)


def private_backup_file(app, path, binding=None):
    directory = binding.backups if binding else app / "runtime_backups"
    if (not path.is_absolute() or path.parent != directory
            or path.resolve(strict=True) != path):
        raise ReleaseError("backup evidence must be in the existing runtime backup directory")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o077 or info.st_uid != os.getuid():
        raise ReleaseError("backup evidence must be an independent private file owned by the operator")
    return info


def inspect_backup_archive(app, archive, sha, tag, scratch, expected=None):
    return _inspect_backup_archive(app, archive, sha, tag, scratch, expected)


def _inspect_backup_archive(app, archive, sha, tag, scratch, expected=None, *, binding=None, sealed=None):
    if not re.fullmatch(r"mladis-runtime-[A-Za-z0-9._-]+\.tar\.gz", archive.name):
        raise ReleaseError("invalid MLADIS runtime backup reference")
    info = private_backup_file(app, archive, binding)
    if binding:
        archive_fact = binding.file_fact(archive, 0o600)
    with archive.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
        if expected is not None and (not SHA256.fullmatch(str(expected.get("sha256", "")))
                or expected["sha256"] != actual or expected.get("bytes") != info.st_size
                or expected.get("starting_sha") != sha or expected.get("starting_tag") != tag):
            raise ReleaseError("backup digest, length or starting release does not match")
        source.seek(0)
        with tempfile.TemporaryDirectory(prefix="backup-check-", dir=scratch) as work:
            database = Path(work) / "db.sqlite3"
            with tarfile.open(fileobj=source, mode="r|gz") as bundle:
                payload = None
                seen = set()
                metadata = {}
                media = False
                media_members = {}
                for member in bundle:
                    path_parts = Path(member.name).parts
                    if (not path_parts or ".." in path_parts or Path(member.name).is_absolute()
                            or not (member.isfile() or member.isdir()) or member.name in seen):
                        raise ReleaseError("unsafe runtime backup member")
                    seen.add(member.name)
                    payload = payload or path_parts[0]
                    if path_parts[0] != payload:
                        raise ReleaseError("runtime backup contains multiple payloads")
                    rel = path_parts[1:]
                    if binding and member.name != "/".join(path_parts):
                        raise ReleaseError("noncanonical split backup member")
                    if rel == ("db.sqlite3",) and member.isfile():
                        with database.open("xb") as output:
                            shutil.copyfileobj(bundle.extractfile(member), output)
                    elif rel == ("manifest.txt",) and member.isfile() and member.size < 8192:
                        metadata = dict(line.split("=", 1) for line in
                                        bundle.extractfile(member).read().decode().splitlines() if "=" in line)
                    elif rel == ("media",):
                        media = member.isdir()
                    elif rel and rel[0] != "media":
                        raise ReleaseError("unexpected runtime backup member")
                    elif binding and len(rel) > 1:
                        media_members["/".join(rel[1:])] = (
                            None if member.isdir() else hashlib.file_digest(
                                bundle.extractfile(member), "sha256",
                            ).hexdigest()
                        )
            if (not database.is_file() or not media
                    or metadata.get("app_dir") != str(app)
                    or metadata.get("db_path") != str(binding.db if binding else app / "db.sqlite3")
                    or metadata.get("media_dir") != str(binding.media if binding else app / "media")
                    or metadata.get("git_commit") not in ({sha} if binding else {sha, "unknown"})):
                raise ReleaseError("backup payload does not match this runtime")
            try:
                captured = datetime.strptime(metadata["created_at_utc"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except (KeyError, ValueError) as error:
                raise ReleaseError("backup capture time is invalid") from error
            if not timedelta(0) <= datetime.now(timezone.utc) - captured <= timedelta(hours=1):
                raise ReleaseError("runtime backup must be from the preceding hour")
            try:
                with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as copied:
                    if copied.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                        raise ReleaseError("backup SQLite integrity check failed")
            except sqlite3.Error as error:
                if binding:
                    raise ReleaseError("backup SQLite integrity check failed") from error
                raise
            if binding:
                if binding.frozen() != sealed:
                    raise FenceLost("authoritative dataset changed before backup verification")
                # Backup API output changes SQLite header counters. Compare like-for-like
                # snapshots without modifying or relaxing the original raw dataset seal.
                canonical = Path(work) / "canonical.sqlite3"
                deadline = time.monotonic() + 5

                def bounded_snapshot(_status, _remaining, _total):
                    if time.monotonic() > deadline:
                        raise ReleaseError("sealed SQLite snapshot deadline exceeded")

                try:
                    with closing(sqlite3.connect(binding.db.as_uri() + "?mode=ro", uri=True, timeout=1)) as original, \
                            closing(sqlite3.connect(canonical, timeout=1)) as snapshot:
                        original.backup(snapshot, pages=256, progress=bounded_snapshot, sleep=0.01)
                except sqlite3.Error as error:
                    raise ReleaseError("sealed SQLite snapshot could not be established") from error
                if binding.frozen() != sealed:
                    raise FenceLost("authoritative dataset changed during backup verification")
                if (digest(database.read_bytes()) != digest(canonical.read_bytes())
                        or media_members != {name: fact[-1] for name, fact in sealed["media"].items()}):
                    raise ReleaseError("split backup differs from the sealed database or media")
    result = {"archive": archive.name, "sha256": actual, "bytes": info.st_size, "starting_sha": sha, "starting_tag": tag,
              "created_at_utc": metadata["created_at_utc"]}
    if binding:
        if binding.file_fact(archive, 0o600) != archive_fact:
            raise FenceLost("split backup archive replaced during verification")
        result["archive_fact"] = archive_fact
    return result


def verify_backup_receipt(app, receipt_path, sha, tag, scratch, *, binding=None, sealed=None):
    """Verify an existing operator-created backup without restoring runtime files."""
    path = Path(receipt_path)
    if binding and (path != binding.receipt or sealed is None):
        raise ReleaseError("split backup receipt or sealed dataset not bound")
    private_backup_file(app, path, binding)
    if binding:
        receipt_fact = binding.file_fact(path, 0o600)
    receipt = json.loads(path.read_bytes())
    if not isinstance(receipt, dict) or not isinstance(receipt.get("archive"), str):
        raise ReleaseError("runtime backup receipt must name its archive")
    if Path(receipt["archive"]).name != receipt["archive"]:
        raise ReleaseError("runtime backup receipt must name a file, not a path")
    if not binding:
        return inspect_backup_archive(app, path.parent / receipt["archive"], sha, tag, scratch, expected=receipt)
    result = _inspect_backup_archive(app, path.parent / receipt["archive"], sha, tag, scratch,
                                     expected=receipt, binding=binding, sealed=sealed)
    if binding.file_fact(path, 0o600) != receipt_fact:
        raise FenceLost("split backup receipt replaced during verification")
    result["receipt_fact"] = receipt_fact
    return result

PROBE = """
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import socket
import sys
from pip._vendor.packaging.requirements import Requirement
from dotenv import load_dotenv

def offline(*args, **kwargs):
    raise RuntimeError("network is disabled during the Django release compatibility probe")

socket.socket.connect = offline
socket.socket.connect_ex = offline
socket.getaddrinfo = offline

for line in Path("requirements.txt").read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    req = Requirement(line)
    try:
        if not req.specifier.contains(version(req.name), prereleases=True):
            raise SystemExit("incompatible installed requirement")
    except PackageNotFoundError:
        raise SystemExit("missing installed requirement")

app = Path.cwd()
source_db = Path(sys.argv[1]).resolve()
split = len(sys.argv) == 6
load_dotenv(sys.argv[2] if split else source_db.parent / ".env")
from django.conf import settings
from django.core.management import call_command

db = settings.DATABASES["default"]
if split:
    import config.settings
    import fixture_split_settings
    if (Path(sys.executable) != Path(sys.argv[4])
            or Path(fixture_split_settings.__file__) != Path(sys.argv[5])
            or Path(config.settings.__file__) != app / "config/settings.py"
            or Path(settings.MEDIA_ROOT) != Path(sys.argv[3])
            or set(settings.DATABASES) != {"default"} or db["ENGINE"] != "django.db.backends.sqlite3"
            or db["NAME"] != source_db.as_uri() + "?mode=ro" or db.get("OPTIONS") != {"uri": True}):
        raise SystemExit("split probe effective paths or settings differ")
else:
    if (set(settings.DATABASES) != {"default"} or db["ENGINE"] != "django.db.backends.sqlite3"
            or Path(db["NAME"]).resolve() not in {source_db, app / "db.sqlite3"}
            or set(db.get("OPTIONS", {}))):
        raise SystemExit("unsupported database configuration")
    db.update(NAME=source_db.as_uri() + "?mode=ro", OPTIONS={"uri": True})
if Path(settings.STATIC_ROOT) != app / "staticfiles":
    raise SystemExit("unexpected static configuration")

import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
executor = MigrationExecutor(connection)
executor.loader.check_consistent_history(connection)
if (executor.migration_plan(executor.loader.graph.leaf_nodes())
        or set(executor.loader.applied_migrations) != set(executor.loader.graph.nodes)):
    raise SystemExit("database migration history differs from candidate")

from bookings.models import AgentConversation
with connection.cursor() as cursor:
    if split:
        import bookings.models
        if (Path(bookings.models.__file__) != app / "bookings/models.py"
                or Path(cursor.execute("PRAGMA database_list").fetchone()[2]) != source_db):
            raise SystemExit("split probe used unexpected model source or SQLite inode")
        import os
        for path in (source_db, *(Path(str(source_db) + s) for s in ("-wal", "-shm", "-journal"))):
            if os.access(path if path.exists() else path.parent, os.W_OK):
                raise SystemExit("split probe has SQLite write access")
    actual = {item.name for item in connection.introspection.get_table_description(
        cursor, AgentConversation._meta.db_table,
    )}
    if actual != {field.column for field in AgentConversation._meta.local_concrete_fields}:
        raise SystemExit("AgentConversation SQLite columns differ from candidate")
call_command("check", verbosity=0)
call_command("makemigrations", check=True, dry_run=True, verbosity=0)
"""


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


class Runtime:
    def __init__(self, app, health, backup_receipt=""):
        self.app = Path(app)
        self.python = self.app / ".venv/bin/python"
        self.url = health
        self.bundle = None
        self.frontend_bundle = None
        self.ratings_plan = None
        self.ratings_side = None
        self.backup_receipt = backup_receipt
        parsed = urlsplit(health)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"}
                or not parsed.port or parsed.path != "/healthz" or parsed.username or parsed.password
                or parsed.query or parsed.fragment):
            raise ReleaseError("specify the documented runtime's loopback /healthz URL and port")

    def baseline_identity(self):
        return None

    def after_file(self):
        pass

    def capture_checkout(self, plan, identity):
        return None

    def verify_checkout(self, state, side, partial=False):
        if state is not None:
            raise ReleaseError("unexpected Git checkout record for this runtime")

    def set_checkout(self, state, side, restoring=False):
        self.verify_checkout(state, side)

    def expect_bundle(self, tx, side):
        self.bundle = {kind: tx.plan[side][f"bookings/static/{STATIC_DIR}/app.{kind}"][0]
                       for kind in ("js", "css")}
        self.frontend_bundle = None
        self.ratings_plan = self.ratings_side = None
        if tx.plan.get("profile") in RATINGS_PROFILES:
            self.ratings_plan, self.ratings_side = tx.plan, side
            return
        if getattr(tx, "frontend", False):
            name, content = collected_bundle(tx.plan, side)
            if tx.plan["profile"] in CSS_PROFILES:
                self.frontend_bundle = {"css": name, "js": FRONTEND_ASSET.removesuffix(".js") + ".54e70f04e2f3.js"}
                self.bundle["css"] = digest(content)
            else:
                self.frontend_bundle = {"js": name}

    def verify_css_dependencies(self, manifest):
        paths = json.loads(manifest)["paths"]
        for key, name, expected in (
            (CSS_IMAGE, CSS_IMAGE_COLLECTED, CSS_IMAGE_FACT),
            (FRONTEND_ASSET, FRONTEND_ASSET.removesuffix(".js") + ".54e70f04e2f3.js",
             [FRONTEND_DIGESTS["target"], 0o644]),
        ):
            if (paths.get(key) != name
                    or file_state(safe_path(self.app, "staticfiles/" + name)) != expected):
                raise ReleaseError("collected CSS dependency or unchanged logout bundle differs from the reviewed runtime")

    def prepare_static(self, tx, side):
        if tx.plan.get("profile") in RATINGS_PROFILES:
            manifest = optional_collected_path(self.app, "staticfiles.json")
            state = file_state(manifest)
            if state is None:
                record = {"layout": "source"}
            else:
                if manifest.stat().st_size > 2_000_000:
                    raise ReleaseError("invalid guest ratings static manifest size")
                other = "target" if side == "base" else "base"
                content = manifest.read_bytes()
                record = {"layout": "collected", "mode": state[1], side: encoded(content),
                          other: encoded(ratings_manifest(tx.plan, content, side))}
            self.verify_static(tx, record, side)
            return record
        names = frontend_names(tx.plan)
        other = "target" if side == "base" else "base"
        manifest = safe_path(self.app, STATIC_MANIFEST)
        state = file_state(manifest)
        if state is None or manifest.stat().st_size > 2_000_000:
            raise ReleaseError("existing collected static manifest is required")
        content = manifest.read_bytes()
        alternate = frontend_manifest(content, names[side], names[other], frontend_key(tx.plan))
        record = {"mode": state[1], side: encoded(content), other: encoded(alternate)}
        self.verify_static(tx, record, side)
        return record

    def verify_static(self, tx, record, side, partial=False):
        if tx.plan.get("profile") in RATINGS_PROFILES:
            return self.verify_ratings_static(tx, record, side, partial)
        names = frontend_names(tx.plan)
        base = decoded(record["base"])
        target = decoded(record["target"])
        if frontend_manifest(base, names["base"], names["target"], frontend_key(tx.plan)) != target:
            raise ReleaseError("journal contains an unexpected static manifest delta")
        manifest = file_state(safe_path(self.app, STATIC_MANIFEST))
        allowed = {name: [digest(data), record["mode"]] for name, data in (("base", base), ("target", target))}
        if manifest not in (list(allowed.values()) if partial else [allowed[side]]):
            raise ReleaseError("static manifest changed outside the reviewed transaction")
        if tx.plan["profile"] in CSS_PROFILES:
            self.verify_css_dependencies(base)
        for key, name in names.items():
            path = safe_path(self.app, "staticfiles/" + name)
            expected = [digest(collected_bundle(tx.plan, key)[1]), 0o644]
            allowed = [None, expected] if key == "target" and partial else [
                None if side == "base" and key == "target" else expected
            ]
            if file_state(path) not in allowed:
                raise ReleaseError("collected bundle does not match the reviewed bytes or expected absence")
            if key == "target" and any(os.path.lexists(str(path) + suffix) for suffix in (".gz", ".br")):
                raise ReleaseError("unexpected encoded copy of the target bundle")

    def set_static(self, tx, record, side):
        if tx.plan.get("profile") in RATINGS_PROFILES:
            if record["layout"] == "collected":
                for key in RATINGS_KEYS:
                    name, content = collected_bundle(tx.plan, "target", key)
                    path = safe_path(self.app, "staticfiles/" + name)
                    if side == "target" and file_state(path) is None:
                        tx.fence_checkpoint()
                        replace(path, content, 0o644, scratch=tx.state)
                        self.after_file()
                manifest = safe_path(self.app, STATIC_MANIFEST)
                content = decoded(record[side])
                if file_state(manifest) != [digest(content), record["mode"]]:
                    tx.fence_checkpoint()
                    replace(manifest, content, record["mode"], scratch=tx.state)
                    self.after_file()
            return
        names = frontend_names(tx.plan)
        path = safe_path(self.app, "staticfiles/" + names["target"])
        manifest = safe_path(self.app, STATIC_MANIFEST)
        if side == "target" and file_state(path) is None:
            tx.fence_checkpoint()
            replace(path, collected_bundle(tx.plan, "target")[1], 0o644, scratch=tx.state)
            self.after_file()
        content = decoded(record[side])
        if file_state(manifest) != [digest(content), record["mode"]]:
            tx.fence_checkpoint()
            replace(manifest, content, record["mode"], scratch=tx.state)
            self.after_file()

    def finish_static(self, tx, side):
        if tx.plan.get("profile") in RATINGS_PROFILES:
            if side == "base" and file_state(optional_collected_path(self.app, "staticfiles.json")) is not None:
                for key in RATINGS_KEYS:
                    name, content = collected_bundle(tx.plan, "target", key)
                    path = safe_path(self.app, "staticfiles/" + name)
                    if (observed := file_state(path)) is not None:
                        if observed != [digest(content), 0o644]:
                            raise ReleaseError("refusing to remove an unexpected collected ratings asset")
                        tx.fence_checkpoint()
                        remove(path)
                        self.after_file()
            return
        # Old workers may still serve the target URL until baseline activation finishes.
        if side == "base":
            path = safe_path(self.app, "staticfiles/" + frontend_names(tx.plan)["target"])
            if file_state(path) is not None:
                if file_state(path) != [digest(collected_bundle(tx.plan, "target")[1]), 0o644]:
                    raise ReleaseError("refusing to remove an unexpected collected asset")
                tx.fence_checkpoint()
                remove(path)
                self.after_file()

    def verify_ratings_static(self, tx, record, side, partial):
        plan = tx.plan
        manifest = optional_collected_path(self.app, "staticfiles.json")
        observed = file_state(manifest)
        if record == {"layout": "source"}:
            if not tx.preserve_modes or observed is not None:
                raise ReleaseError("source-served guest ratings static requires the canonical local adapter")
            names = {*RATINGS_KEYS, *RATINGS_DEPENDENCIES,
                     *(name for key in RATINGS_KEYS for name in frontend_names(plan, key).values())}
            if any(os.path.lexists(optional_collected_path(self.app, name + suffix))
                   for name in names for suffix in ("", ".gz", ".br")):
                raise ReleaseError("collected shadow conflicts with source-served guest ratings static")
            return
        if (set(record) != {"layout", "base", "target", "mode"} or record["layout"] != "collected"
                or type(record["mode"]) is not int or record["mode"] not in ({0o600, 0o644} if tx.preserve_modes else {0o644})):
            raise ReleaseError("invalid guest ratings static journal or manifest mode")
        base, target = (decoded(record[s]) for s in ("base", "target"))
        if ratings_manifest(plan, base, "base") != target:
            raise ReleaseError("journal contains an unexpected guest ratings manifest delta")
        allowed = (base, target) if partial else ((base if side == "base" else target),)
        if observed not in ([digest(content), record["mode"]] for content in allowed):
            raise ReleaseError("collected guest ratings manifest changed outside the transaction")
        paths = json.loads(base)["paths"]
        for key in RATINGS_DEPENDENCIES:
            raw = safe_path(self.app, "bookings/static/" + key).read_bytes()
            name = static_fingerprint(key, raw)
            path = safe_path(self.app, "staticfiles/" + name)
            if paths.get(key) != name or file_state(path) != [digest(raw), 0o644]:
                raise ReleaseError("unexpected collected guest ratings asset dependency")
            self.verify_ratings_encodings(path, raw)
            # The reviewed JS also refers to these by unversioned URL.
            original = safe_path(self.app, "staticfiles/" + key)
            if file_state(original) != [digest(raw), 0o644]:
                raise ReleaseError("unexpected unversioned guest ratings asset dependency")
            self.verify_ratings_encodings(original, raw)
        for key in RATINGS_KEYS:
            for version in ("base", "target"):
                name, content = collected_bundle(plan, version, key)
                path = safe_path(self.app, "staticfiles/" + name)
                expected = [digest(content), 0o644]
                current = file_state(path)
                allowed = [expected] if version == "base" or side == "target" else [None]
                if version == "target" and partial:
                    allowed = [None, expected]
                if current not in allowed:
                    raise ReleaseError("collected guest ratings bundle has unexpected bytes, mode or presence")
                self.verify_ratings_encodings(path, content, forbid=version == "target")

    @staticmethod
    def verify_ratings_encodings(path, expected, *, forbid=False):
        compressed = path.with_name(path.name + ".gz")
        if os.path.lexists(path.with_name(path.name + ".br")):
            raise ReleaseError("unqualified Brotli variant for guest ratings static")
        if os.path.lexists(compressed):
            if forbid or file_state(compressed)[1] != 0o644:
                raise ReleaseError("unexpected encoded copy of guest ratings static")
            with gzip.open(compressed, "rb") as stream:
                if stream.read(len(expected) + 1) != expected:
                    raise ReleaseError("guest ratings gzip variant differs from its fingerprint")

    def verify_backup(self, tx, side):
        return verify_backup_receipt(
            self.app, self.backup_receipt, tx.plan[f"{side}_sha"], tx.plan[f"{side}_tag"], tx.state,
        )

    def health(self):
        opener = build_opener(ProxyHandler({}), NoRedirects())
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                with opener.open(Request(self.url, headers=SMOKE_HEADERS), timeout=2) as response:
                    if response.status == 200 and response.read(16) == b"ok":
                        if self.bundle is not None:
                            self.verify_bundle()
                        return
            except (URLError, TimeoutError, ConnectionError):
                pass
            time.sleep(0.25)
        raise ReleaseError("activated service did not return the expected health response")

    def preflight(self, tx, side):
        dotenv, db, probe_env, extra_args = self.compatibility_inputs()
        if any(path.is_symlink() or not path.is_file() for path in (dotenv, db)) or not self.python.is_file():
            raise ReleaseError("existing dotenv, SQLite database and virtualenv are required")
        config_state = file_state(dotenv)
        self.expect_bundle(tx, ("base" if side == "target" else "target") if tx.frontend else side)
        env = {"PATH": "/usr/bin:/bin", "DJANGO_SETTINGS_MODULE": "config.settings",
               "LC_ALL": "C", "PIP_DISABLE_PIP_VERSION_CHECK": "1", **probe_env}
        if self.compatibility_command([str(self.python), "-IBm", "pip", "--isolated", "check"],
                                      env=env, timeout=30).returncode:
            raise ReleaseError("existing dependencies failed pip check")
        with self.compatibility_stage(tx) as stage:
            for rel, (_, mode) in tx.plan[side].items():
                target = stage / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                delta = tx.plan["delta"].get(rel)
                if delta:
                    replace(target, decoded(delta[0 if side == "base" else 1]), mode)
                else:
                    shutil.copyfile(safe_path(self.app, rel), target)
            preflight_env = {**env, "HOME": str(stage), "TMPDIR": str(stage)}
            probe = self.compatibility_command(
                [str(self.python), "-Bs", "-c", PROBE, str(db), *extra_args], cwd=stage,
                env=preflight_env, timeout=60,
            )
            if probe.returncode:
                self.preflight_failure(probe)
        if file_state(dotenv) != config_state:
            raise ReleaseError("runtime dotenv changed during preflight")
        self.health()

    def compatibility_inputs(self):
        return self.app / ".env", self.app / "db.sqlite3", {}, ()

    @contextmanager
    def compatibility_stage(self, tx):
        with tempfile.TemporaryDirectory(prefix="preflight-", dir=tx.state) as path:
            yield Path(path)

    def compatibility_command(self, args, **kwargs):
        return subprocess.run(args, capture_output=True, **kwargs)

    def preflight_failure(self, _probe):
        # Child diagnostics may contain private configuration values.
        raise ReleaseError("Django compatibility preflight failed; no release files were changed")

    def verify_bundle(self):
        opener = build_opener(ProxyHandler({}), NoRedirects())
        origin = self.url.rsplit("/", 1)[0]
        with opener.open(Request(origin + "/", headers=SMOKE_HEADERS), timeout=5) as response:
            shell = response.read(2_000_000).decode()
        if self.ratings_plan:
            return self.verify_ratings_bundle(opener, origin, shell)
        for kind, expected in self.bundle.items():
            match = re.search(r'(?:src|href)="(/static/' + STATIC_DIR +
                              r'/app(?:\.[0-9a-f]+)?\.' + kind + r')((?:\?[^"]*)?)"', shell)
            if not match:
                raise ReleaseError(f"served {kind} bundle is missing")
            fingerprint = (self.frontend_bundle or {}).get(kind)
            if fingerprint and match[1] != "/static/" + fingerprint:
                raise ReleaseError(f"served HTML does not reference the expected fingerprinted app.{kind}")
            url = match[1] + (match[2] if self.frontend_bundle else "")
            with opener.open(Request(origin + url, headers=SMOKE_HEADERS), timeout=5) as response:
                content = response.read(10_000_000)
            if kind == "css" and not fingerprint:
                content = STAY_IMAGE.sub(rb"url(\1.jpg)", content)
            if digest(content) != expected:
                raise ReleaseError(f"served {kind} bundle differs from the reviewed app")

    def verify_ratings_bundle(self, opener, origin, shell):
        plan, side = self.ratings_plan, self.ratings_side
        collected = file_state(optional_collected_path(self.app, "staticfiles.json")) is not None
        for key in RATINGS_KEYS:
            if collected:
                name, expected = collected_bundle(plan, side, key)
            else:
                name = key
                source = FRONTEND_JS if key == FRONTEND_ASSET else FRONTEND_CSS
                expected = decoded(plan["delta"][source][0 if side == "base" else 1])
            basename = re.escape(key.rsplit(".", 1)[0])
            extension = re.escape(key.rsplit(".", 1)[1])
            refs = re.findall(r'(?:src|href)="(/static/' + basename + r'(?:\.[a-f0-9]+)?\.' +
                              extension + r')((?:\?[^"]*)?)"', shell)
            if len(refs) != 1 or refs[0][0] != "/static/" + name:
                raise ReleaseError(f"served HTML does not reference the exact guest ratings {extension} bundle")
            with opener.open(Request(origin + "".join(refs[0]), headers=SMOKE_HEADERS), timeout=5) as response:
                if digest(response.read(len(expected) + 1)) != digest(expected):
                    raise ReleaseError(f"served guest ratings {extension} differs from the reviewed app")


class Systemd(Runtime):
    def __init__(self, app, service, health, backup_receipt=""):
        super().__init__(app, health, backup_receipt)
        self.service = service

    def inspect(self):
        keys = ("WorkingDirectory", "ExecStart", "ExecStartPre", "ExecStartPost", "ExecStop", "ExecStopPost",
                "EnvironmentFiles", "Environment", "ActiveState", "MainPID")
        result = subprocess.check_output(
            ["systemctl", "show", self.service, *[f"--property={key}" for key in keys]], text=True,
        )
        return dict(line.split("=", 1) for line in result.splitlines() if "=" in line)

    def validate(self, recovery):
        unit = self.inspect()
        env_files = unit.get("EnvironmentFiles", "")
        inline = shlex.split(unit.get("Environment", ""))
        allowed_env = {"", f"{self.app}/.env (ignore_errors=no)", f"{self.app}/.env (ignore_errors=yes)"}
        if (unit.get("WorkingDirectory") != str(self.app)
                or not unit.get("ExecStart", "").startswith("{ path=" + str(self.app / ".venv/bin/gunicorn") + " ;")
                or "config.wsgi:application" not in unit.get("ExecStart", "")
                or env_files not in allowed_env or inline not in ([], ["PYTHONUNBUFFERED=1"])
                or any(unit.get(name) for name in ("ExecStartPre", "ExecStartPost", "ExecStop", "ExecStopPost"))
                or (not recovery and unit.get("ActiveState") != "active")):
            raise ReleaseError("existing systemd unit is not a verified direct Gunicorn service")
        subprocess.run(["sudo", "-n", "-l", "systemctl", "restart", self.service],
                       check=True, capture_output=True, timeout=15)

    def activate(self):
        previous_pid = self.inspect().get("MainPID")
        subprocess.run(["sudo", "-n", "systemctl", "restart", self.service], check=True, timeout=45)
        unit = self.inspect()
        if unit.get("ActiveState") != "active" or unit.get("MainPID") in (None, "0", previous_pid):
            raise ReleaseError("systemd did not report a new active service master")


def protected_directory(path, mode):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise FenceLost("noncanonical supervisor path")
    for item in (path, *path.parents):
        info = item.lstat()
        # A root-owned sticky temporary mount can hold root-owned fixture trees.
        sticky_tmp = item != path and stat.S_IMODE(info.st_mode) == 0o1777
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                or (info.st_mode & 0o022 and not sticky_tmp)):
            raise FenceLost("unprotected supervisor ancestry")
    if stat.S_IMODE(path.stat().st_mode) != mode:
        raise FenceLost("unexpected supervisor directory mode")


class WriterSupervisor:
    """Trusted local supervisor, not request data or an environment-selected plugin.

    hold() excludes grant changes across checkpoints. verify_closed() must only
    observe the retained grant, writer invocations/completion, cgroups, mounts,
    aliases, privileges, writable descriptors/maps and OS write denial. It must
    raise on missing evidence, not repair it. private_identity() verifies the
    effective unit/config, sandbox, UID, process, and exclusive loopback socket.
    """

    def hold(self):
        raise NotImplementedError

    def verify_closed(self):
        raise NotImplementedError

    def private_identity(self, *, active=True, wait=False):
        raise NotImplementedError

    def uses_fixed_split_paths(self):
        return False


@dataclass(frozen=True, init=False)
class _SplitGuestPaths:
    """One fixed isolated topology; no values are supplied by a request."""

    root: Path = Path("/rehearsal/split-binding")
    app: Path = root / "opt/airbnb_agent"
    db: Path = root / "var/sqlite/db.sqlite3"
    media: Path = root / "var/media"
    config: Path = root / "config"
    dotenv: Path = config / "fixture.env"
    settings: Path = config / "fixture_split_settings.py"
    python: Path = Path("/usr/local/bin/python3.13")
    dependencies: Path = Path("/usr/local/lib/python3.13")
    backups: Path = root / "backups"
    receipt: Path = backups / "fixture-receipt.json"
    stage: Path = root / "probe"
    unit: str = "mladis-fixture-split-binding-private.service"
    uid: int = 61004

    def path_fact(self, path, mode=None, *, group=None, directory=False):
        if path.resolve(strict=True) != path or not path.is_absolute():
            raise FenceLost("split path alias")
        for part in (path, *path.parents):
            st = part.lstat()
            if st.st_uid != 0 or st.st_mode & 0o022 or any(
                    "posix_acl" in attr for attr in os.listxattr(part, follow_symlinks=False)):
                raise FenceLost("split path has writable ancestry or an ACL")
        info = path.lstat()
        valid_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        if not valid_type:
            raise FenceLost("split path type or hard link differs")
        if (mode is not None and stat.S_IMODE(info.st_mode) != mode
                or group is not None and info.st_gid != group):
            raise FenceLost("split path owner, group or mode differs")
        return [str(path), info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), info.st_gid]

    def directory(self, path, mode, group=None):
        return self.path_fact(path, mode, group=group, directory=True)

    def file_fact(self, path, mode, group=None):
        facts = self.path_fact(path, mode, group=group)
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            before = os.fstat(stream.fileno())
            if (before.st_dev, before.st_ino, before.st_nlink) != (facts[1], facts[2], 1):
                raise FenceLost("split file replaced while opening")
            content = hashlib.file_digest(stream, "sha256").hexdigest()
        if (path.stat().st_ctime_ns != before.st_ctime_ns
                or self.path_fact(path, mode, group=group) != facts):
            raise FenceLost("split file changed while reading")
        return [*facts, before.st_ctime_ns, content]

    def settings_source(self):
        return (
            "from config.settings import *\n"
            f"DATABASES = {{'default': {{'ENGINE': 'django.db.backends.sqlite3', "
            f"'NAME': {self.db.as_uri() + '?mode=ro'!r}, 'OPTIONS': {{'uri': True}}}}}}\n"
            f"MEDIA_ROOT = {str(self.media)!r}\n"
            "EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'\n"
        ).encode()

    def mount_fact(self):
        device = self.root.stat().st_dev
        table = Path("/proc/self/mountinfo").read_text().splitlines()
        rows = [row for row in table if row.split()[2] == f"{os.major(device)}:{os.minor(device)}"]
        if (len(rows) != 1 or rows[0].split()[3:5] != ["/", "/rehearsal"]
                or " - ext4 /dev/vda " not in rows[0]
                or any(Path(row.split()[4]).is_relative_to(self.root) for row in table)):
            raise FenceLost("split fixture mount or aliases differ")
        return rows[0]

    def context(self):
        settings = self.file_fact(self.settings, 0o644)
        if self.settings.read_bytes() != self.settings_source():
            raise FenceLost("protected split settings composition differs")
        if any(os.path.lexists(self.app / name) for name in (
            "db.sqlite3", "db.sqlite3-wal", "db.sqlite3-shm", "db.sqlite3-journal", "media", ".env", ".venv",
        )):
            raise FenceLost("alternate app-relative split runtime path")
        legacy = Path("/rehearsal/legacy/airbnb_agent")
        if any(os.path.lexists(legacy / name) for name in (
            "db.sqlite3", "db.sqlite3-wal", "db.sqlite3-shm", "db.sqlite3-journal", "media",
        )):
            raise FenceLost("alternate legacy dataset present")
        app = self.directory(self.app, 0o755)
        data_dirs = [self.db.parent, self.media]
        directories = []
        for path in data_dirs:
            if path.resolve(strict=True) != path or not path.is_dir() or path.stat().st_uid != 0:
                raise FenceLost("split data directory identity differs")
            self.path_fact(path.parent, directory=True)
            directories.append([str(path), path.stat().st_dev, path.stat().st_ino])
        journal_dir = self.app / ".mladis-code-only"
        if os.path.lexists(journal_dir) and self.directory(journal_dir, 0o700)[1] != app[1]:
            raise FenceLost("split journal must share the application filesystem")
        return {
            "app": app, "mount": self.mount_fact(), "config": self.directory(self.config, 0o755),
            "dotenv": self.file_fact(self.dotenv, 0o644), "settings": settings,
            "python": self.file_fact(self.python, 0o755),
            "dependencies": self.path_fact(self.dependencies, directory=True),
            "backup_directory": self.directory(self.backups, 0o700), "receipt": str(self.receipt),
            "probe_staging": self.directory(self.stage, 0o755), "unit": self.unit, "uid": self.uid,
            "db": str(self.db), "media": str(self.media), "data_directories": directories,
        }

    def frozen(self):
        context = self.context()
        if any(os.path.lexists(str(self.db) + s) for s in ("-wal", "-shm", "-journal")):
            raise FenceLost("split SQLite sidecar remains")
        db = self.file_fact(self.db, 0o440, self.uid)
        dbdir = [*self.directory(self.db.parent, 0o750, self.uid), self.db.parent.stat().st_ctime_ns]
        media = [*self.directory(self.media, 0o750, self.uid), self.media.stat().st_ctime_ns]
        entries = {}
        for path in sorted(self.media.rglob("*")):
            entries[path.relative_to(self.media).as_posix()] = (
                [*self.directory(path, 0o750, self.uid), path.stat().st_ctime_ns, None] if path.is_dir()
                else self.file_fact(path, 0o440, self.uid)
            )
        if any(fact[1] != context["app"][1] for fact in (db, dbdir, media, *entries.values())):
            raise FenceLost("split data escaped the protected filesystem")
        return {"binding": context, "db": db, "dbdir": dbdir, "media_root": media, "media": entries}


SPLIT_GUEST_PATHS = _SplitGuestPaths()


class FencedRuntime(Runtime):
    """Retained lease and authenticated journal mechanics shared by concrete runtimes."""

    @contextmanager
    def hold_fence(self, tx, action):
        self.check_plan(tx)
        with self.supervisor.hold():
            try:
                self._lease, self._document = self.read_lease()
                document = self._document
                fields = {"boot", "host", "app", "database", "sealed", "key", "action", "plan_sha256"}
                if self.split:
                    fields.add("split_binding")
                if (not isinstance(document, dict) or set(document) != fields or document["plan_sha256"] != tx.plan_sha
                        or document["action"] not in {"forward", "rollback"}
                        or action not in {document["action"], "recover"}
                        or not SHA256.fullmatch(document["key"])
                        or (self.split and document["split_binding"] != digest(json_bytes(self.split.context())))):
                    raise FenceLost("writer lease is not for this plan and action")
                self._recovering = action == "recover"
                self._record_hash = None
                self._identities = None
                self._private = None
                self._backup_facts = None
                self._transaction = tx
                self._sealed = datetime.strptime(document["sealed"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
                if self._sealed > datetime.now(timezone.utc):
                    raise FenceLost("invalid writer lease seal time")
                self.checkpoint(tx)
                yield self
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise FenceLost("invalid or unavailable retained writer lease") from error
            finally:
                self._lease = None
                self._transaction = None

    def record_mac(self, record):
        return hmac.digest(bytes.fromhex(self._document["key"]), json_bytes(record), "sha256").hex()

    def seal_record(self, tx, record):
        self.checkpoint(tx)
        record["fence"] = {"lease": list(self._lease), "action": self._document["action"],
                           "mac": self.record_mac(record)}

    def checkpoint(self, tx, record=None):
        try:
            if (self._lease is None or self.read_lease()[0] != self._lease
                    or self._document["app"] != str(tx.app)
                    or self._document["host"] != os.uname().nodename
                    or self._document["boot"] != self.boot_identity()
                    or self._document["database"] != self.runtime_fact()
                    or self._document["plan_sha256"] != tx.plan_sha):
                raise FenceLost("retained writer lease or protected runtime changed")
            self.supervisor.verify_closed()
            if self.split and self._backup_facts is not None:
                receipt, archive = self._backup_facts
                if (self.split.file_fact(Path(receipt[0]), 0o600) != receipt
                        or self.split.file_fact(Path(archive[0]), 0o600) != archive):
                    raise FenceLost("verified split backup identity changed")
            if self._private is not None and self.supervisor.private_identity() != self._private:
                raise FenceLost("private readiness identity changed outside activation")
            if self._record_hash is not None or record is not None:
                observed = tx.journal.lstat()
                actual = tx.journal.read_bytes()
                expected = self._record_hash if record is None else digest(json_bytes(record))
                if (not self.journal_owner(observed) or file_state(tx.journal) != [expected, 0o600]
                        or digest(actual) != expected):
                    raise FenceLost("fenced transaction journal changed")
                if record is not None:
                    self.verify_record(tx, record)
                    self._record_hash = expected
                if tx.identity_state() not in self._identities:
                    raise FenceLost("current release identity is not a known journal state")
        except FenceLost:
            raise
        except Exception as error:
            raise FenceLost("writer exclusion or fenced journal could not be verified") from error

    def verify_backup(self, tx, side):
        if self.split:
            result = verify_backup_receipt(
                self.app, self.backup_receipt, tx.plan[f"{side}_sha"], tx.plan[f"{side}_tag"],
                tx.state, binding=self.split, sealed=self._document["database"],
            )
            self._backup_facts = (result["receipt_fact"], result["archive_fact"])
        else:
            result = super().verify_backup(tx, side)
        captured = datetime.strptime(result["created_at_utc"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        # The manifest has second precision; the protected archive must also have
        # been written after lease issuance, not merely rediscovered in that second.
        if (captured < self._sealed or (Path(self.backup_receipt).parent / result["archive"]).stat().st_mtime_ns
                < self.supervisor.lease_file.stat().st_ctime_ns):
            raise ReleaseError("backup is not from the original sealed writer window")
        return result

class FencedSystemd(FencedRuntime):
    """Exact Linux guest profile; trusted systemd supervisor and private readiness only."""

    def __init__(self, app, health, backup_receipt, supervisor):
        super().__init__(app, health, backup_receipt)
        if sys.platform != "linux" or os.geteuid() != 0 or not isinstance(supervisor, WriterSupervisor):
            raise ReleaseError("fenced release requires an explicit trusted Linux supervisor")
        if (not re.fullmatch(r"[A-Za-z0-9_-]+-private\.service", supervisor.private_unit)
                or supervisor.private_unit in supervisor.writer_units
                or type(supervisor.probe_uid) is not int or supervisor.probe_uid <= 0
                or health != supervisor.health):
            raise ReleaseError("invalid private readiness binding")
        self.supervisor = supervisor
        self.unit = supervisor.private_unit
        self.split = getattr(supervisor, "split_paths", None)
        if self.split is not None:
            if (self.split is not SPLIT_GUEST_PATHS or self.app != self.split.app
                    or not supervisor.uses_fixed_split_paths()
                    or Path(backup_receipt) != self.split.receipt or self.unit != self.split.unit
                    or supervisor.probe_uid != self.split.uid or supervisor.probe_parent != self.split.stage):
                raise FenceLost("unexpected fixed split guest binding")
            self.python = self.split.python
        self._lease = None
        self._transaction = None

    def read_lease(self):
        path = self.supervisor.lease_file
        protected_directory(path.parent, 0o700)
        if path.name != "fenced-release.json":
            raise FenceLost("unexpected supervisor lease path")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) != 0o600 or not 0 < info.st_size <= 8192):
                raise FenceLost("unprotected writer lease")
            content = stream.read(8193)
            after = path.lstat()
            if ((after.st_dev, after.st_ino, after.st_ctime_ns) != (info.st_dev, info.st_ino, info.st_ctime_ns)
                    or len(content) != info.st_size):
                raise FenceLost("writer lease changed while reading")
        return (info.st_dev, info.st_ino, info.st_ctime_ns, digest(content)), json.loads(content)

    def check_plan(self, tx):
        if (tx.plan.get("profile") != AGENT_PROMPT_PROFILE or tx.plan["target_sha"] != AGENT_PROMPT_REVIEWED
                or tx.app != self.app or self._lease is not None):
            raise FenceLost("fenced adapter requires the exact isolated application pair")

    def boot_identity(self):
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()

    def runtime_fact(self):
        if self.split:
            return self.split.frozen()
        db = self.app / "db.sqlite3"
        protected_directory(self.app, 0o750)
        parent = db.parent.lstat()
        info = db.lstat()
        if (self.app.resolve(strict=True) != self.app or not stat.S_ISDIR(parent.st_mode)
                or parent.st_uid != 0 or stat.S_IMODE(parent.st_mode) != 0o750
                or not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != 0o440
                or info.st_gid != self.supervisor.probe_uid or parent.st_gid != info.st_gid
                or any(os.path.lexists(str(db) + ext) for ext in ("-wal", "-shm", "-journal"))):
            raise FenceLost("SQLite identity, modes, aliases or sidecars differ")
        with db.open("rb") as stream:
            content = hashlib.file_digest(stream, "sha256").hexdigest()
        return [parent.st_dev, parent.st_ino, info.st_dev, info.st_ino, info.st_ctime_ns, content]

    def journal_owner(self, observed):
        return observed.st_uid == 0

    def verify_record(self, tx, record):
        fields = {"fence", "plan_sha256", "identity", "destination", "checkout", "backup"}
        action = self._document["action"]
        original, destination = ("base", "target") if action == "forward" else ("target", "base")
        if set(record) != fields or record["checkout"] is not None or record["plan_sha256"] != tx.plan_sha:
            raise FenceLost("unexpected fenced journal record")
        expected_mac = self.record_mac({k: v for k, v in record.items() if k != "fence"})
        binding = record["fence"]
        if (set(binding) != {"action", "lease", "mac"} or binding["lease"] != list(self._lease)
                or binding["action"] != action or not hmac.compare_digest(binding["mac"], expected_mac)
                or record["destination"] != destination or tuple(record["identity"][1:]) != (0o644, original)):
            raise FenceLost("journal is not authenticated by the exact original lease")
        before = json.loads(decoded(record["identity"][0]))
        if (before.get("commit_sha"), before.get("release")) != (
                tx.plan[f"{original}_sha"], tx.plan[f"{original}_tag"]):
            raise FenceLost("journal starting identity differs")
        advanced = json_bytes({
            "release": tx.plan[f"{destination}_tag"], "commit_sha": tx.plan[f"{destination}_sha"],
            "rollback_target": tx.plan[f"{original}_tag"], "artifact_sha256": tx.plan_sha,
        })
        self._identities = ([digest(decoded(record["identity"][0])), 0o644], [digest(advanced), 0o644])
        if self._recovering and self.verify_backup(tx, original) != record["backup"]:
            raise FenceLost("original sealed-window backup no longer verifies")
        self._recovering = False

    def compatibility_inputs(self):
        if not self.split:
            return super().compatibility_inputs()
        split = self.split
        if self.python != split.python:
            raise FenceLost("split compatibility interpreter differs")
        split.context()
        return split.dotenv, split.db, {
            "PYTHONPATH": str(split.config), "DJANGO_SETTINGS_MODULE": "fixture_split_settings",
        }, (str(split.dotenv), str(split.media), str(split.python), str(split.settings))

    def validate(self, recovery):
        del recovery
        self._private = self.private_identity(active=False)

    def private_identity(self, **kwargs):
        try:
            return self.supervisor.private_identity(**kwargs)
        except FenceLost:
            raise
        except Exception as error:
            raise FenceLost("unable to prove private readiness identity") from error

    @contextmanager
    def compatibility_stage(self, tx):
        protected_directory(self.supervisor.probe_parent, 0o755)
        with tempfile.TemporaryDirectory(prefix="preflight-", dir=self.supervisor.probe_parent) as path:
            stage = Path(path)
            stage.chmod(0o755)
            yield stage

    def compatibility_command(self, args, **kwargs):
        uid = self.supervisor.probe_uid
        return subprocess.run(args, user=uid, group=uid, extra_groups=[], umask=0o077,
                              capture_output=True, **kwargs)

    def activate(self):
        if self._transaction is None or self._record_hash is None:
            raise FenceLost("private activation requires an authenticated fenced journal")
        self.checkpoint(self._transaction)
        previous = self.private_identity(active=False)
        self._private = None
        subprocess.run(["/usr/bin/systemctl", "restart", self.unit], check=True, timeout=45)
        observed = self.private_identity(wait=True)
        if observed == previous:
            raise ReleaseError("no new verified private readiness process")
        self._private = observed

    def health(self):
        before = self.private_identity()
        super().health()
        if self.private_identity() != before:
            raise FenceLost("private readiness process changed during verification")
        self._private = before


class LocalGunicorn(Runtime):
    def __init__(self, app, health, master_pid, backup_receipt="", *, ratings_plan=None):
        super().__init__(app, health, backup_receipt)
        self.master_pid = master_pid
        self.initial_process = None
        self.checkout = LocalCheckout(self.app, ratings_plan)

    def preserve_recovery_modes(self, app):
        # Only the local launcher adapter can preserve narrower on-disk modes.
        return self.app == app

    def capture_checkout(self, plan, identity):
        return self.checkout.capture(plan, identity)

    def verify_checkout(self, state, side, partial=False):
        self.checkout.verify(state, side, partial)

    def set_checkout(self, state, side, restoring=False):
        self.checkout.set(state, side, restoring)

    def process_identity(self):
        result = subprocess.check_output(
            ["ps", "-p", str(self.master_pid), "-o", "uid=,ppid=,lstart=,command="],
            text=True,
        ).strip().split(maxsplit=7)
        if len(result) != 8 or int(result[0]) != os.getuid():
            raise ReleaseError("Gunicorn master owner could not be verified")
        command = result[7]
        bind = urlsplit(self.url).netloc
        expected = [str(self.app / ".venv/bin/gunicorn"), "config.wsgi:application", "--bind", bind]
        if shlex.split(command)[1:] != expected or (self.app / "gunicorn.conf.py").exists():
            raise ReleaseError("local Gunicorn command does not match the canonical launcher")
        environment = subprocess.check_output(["ps", "eww", "-p", str(self.master_pid), "-o", "command="], text=True)
        if (command not in environment or not re.search(r"\bPATH=", environment)
                or re.search(r"(?:^|\s)(?:GUNICORN_CMD_ARGS|PYTHONPATH|PYTHONHOME|DJANGO_SETTINGS_MODULE|DATABASE_URL)=",
                             environment)):
            raise ReleaseError("local Gunicorn has unverified code or configuration overrides")
        parent = subprocess.check_output(["ps", "-p", result[1], "-o", "command="], text=True)
        if not re.fullmatch(r"(?:/bin/)?bash (?:\./|[^\n]*/)?run_mladis_live\.command", parent.strip()):
            raise ReleaseError("local Gunicorn master is not owned by the canonical launcher")
        cwd = subprocess.check_output(
            ["/usr/sbin/lsof", "-a", "-p", str(self.master_pid), "-d", "cwd", "-Fn"], text=True,
        ).splitlines()
        if "n" + str(self.app) not in cwd:
            raise ReleaseError("local Gunicorn working directory does not match the release checkout")
        return result

    def workers(self):
        result = subprocess.run(["pgrep", "-P", str(self.master_pid)], capture_output=True, text=True)
        if result.returncode not in (0, 1):
            raise ReleaseError("could not enumerate local Gunicorn workers")
        return set(result.stdout.split())

    def validate(self, recovery):
        self.initial_process = self.process_identity()
        if not self.workers() and not recovery:
            raise ReleaseError("no existing Gunicorn workers to reload")

    def baseline_identity(self):
        clean = subprocess.check_output(
            ["git", "-C", str(self.app.parent), "status", "--porcelain", "--untracked-files=no", "--", "airbnb_agent"],
        )
        if clean:
            raise ReleaseError("canonical local app checkout has owner changes")
        return subprocess.check_output(
            ["git", "-C", str(self.app.parent), "rev-parse", "HEAD"], text=True,
        ).strip()

    def activate(self):
        identity = self.process_identity()
        if self.initial_process is not None and identity != self.initial_process:
            raise ReleaseError("local Gunicorn master changed since preflight")
        previous = self.workers()
        os.kill(self.master_pid, signal.SIGHUP)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            workers = self.workers()
            if workers and not workers & previous:
                return
            time.sleep(0.25)
        raise ReleaseError("Gunicorn did not replace the previous worker generation")


def vm_request(request):
    app, service, health = (request[key] for key in ("app", "service", "health"))
    adapter = Systemd(app, service, health, request.get("backup_receipt", ""))
    Transaction(app, request["plan"], adapter).run(request["action"])


def local_request(action, plan):
    if plan.get("profile") in FRONTEND_PROFILES:
        raise ReleaseError("this frontend profile requires the static-manifest VM lane")
    app = os.environ.get("MLADIS_CODE_ONLY_LOCAL_APP", "")
    health = os.environ.get("MLADIS_CODE_ONLY_LOCAL_HEALTH", "")
    pid = int(os.environ.get("MLADIS_CODE_ONLY_LOCAL_MASTER_PID", "0"))
    if pid <= 1 or not app:
        raise ReleaseError("canonical app directory and existing Gunicorn master PID are required")
    receipt = os.environ.get("MLADIS_CODE_ONLY_BACKUP_RECEIPT", "")
    ratings_plan = plan if plan.get("profile") in RATINGS_PROFILES else None
    Transaction(app, plan, LocalGunicorn(app, health, pid, receipt, ratings_plan=ratings_plan)).run(action)
