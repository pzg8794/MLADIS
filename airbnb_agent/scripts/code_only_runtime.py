"""Adapters for the existing Gunicorn runtimes; no bootstrap commands."""

import errno
import gzip
import hashlib
import json
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import sqlite3
import stat
import subprocess
import tarfile
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from code_only_transaction import ReleaseError, Transaction, decoded, digest, file_state, replace, safe_path

STATIC_DIR = "frontend/modern-dashboard/assets"
STAY_IMAGE = re.compile(rb'url\("?(/static/frontend/modern-dashboard/stays/stay-6br)(?:\.[a-f0-9]+)?\.jpg"?\)')
SMOKE_HEADERS = {"DNT": "1", "Sec-GPC": "1", "Cookie": "mladis_analytics_consent=denied"}
SHA256 = re.compile(r"[a-f0-9]{64}")
PRIVATE_BACKUP_DIRECTORY = ".mladis-release-backups"


class LocalCheckout:
    """Update only the reviewed paths in the index, and never move owner refs."""

    def __init__(self, app):
        self.root = app.parent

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
        paths = sorted("airbnb_agent/" + path for path in plan["delta"])
        shas = {side: plan[f"{side}_sha"] for side in ("base", "target")}
        entries = {side: self.tree(sha, paths) for side, sha in shas.items()}
        if entries[original] != self.index(paths):
            raise ReleaseError("reviewed local paths contain staged owner changes")
        return {"original": original, "original_ref": ref, "base_ref": base_ref,
                "shas": shas, "entries": entries, "paths": paths}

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
        head, ref = self.head()
        if head != sha:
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
            self.git("update-index", "-z", "--index-info", input="".join(changes).encode())
        desired_ref = state["original_ref"] if restoring else state["base_ref"] if side == "base" else None
        if desired_ref and self.head()[1] != desired_ref:
            self.git("symbolic-ref", "HEAD", desired_ref)
        elif desired_ref is None and self.head()[1] is not None:
            self.git("update-ref", "--no-deref", "HEAD", sha, sha)


@contextmanager
def backup_directory(app, path):
    legacy = app / "runtime_backups"
    private = app.parent / PRIVATE_BACKUP_DIRECTORY
    directory = path.parent
    capture = directory.parent == private and re.fullmatch(r'capture-[a-f0-9]{32}', directory.name)
    if not path.is_absolute() or (directory not in {legacy, private} and not capture) or ".." in path.parts:
        raise ReleaseError("backup evidence must be in an approved backup directory")
    if directory.resolve(strict=True) != directory:
        raise ReleaseError("backup directory must be nonsymlink")
    strict = directory == private or bool(capture)
    with ExitStack() as stack:
        if capture:
            parent_fd, _ = stack.enter_context(backup_directory(app, private / 'capture-parent-check.json'))
            fd = os.open(directory.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
        else:
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if strict and (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700):
                raise ReleaseError("private backup directory must be operator-owned and mode 0700")
            yield fd, strict
        finally:
            os.close(fd)


@contextmanager
def private_backup_file(directory_fd, name, strict):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ReleaseError("backup evidence must be nonsymlink") from error
        raise
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        mode = stat.S_IMODE(info.st_mode)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or mode & 0o077
                or info.st_uid != os.getuid() or (strict and mode != 0o600)):
            raise ReleaseError("backup evidence must be an independent private file owned by the operator")
        yield source, info


def inspect_backup_archive(app, archive, sha, tag, scratch, expected=None):
    with backup_directory(app, archive) as (directory_fd, strict):
        return _inspect_backup_archive(app, directory_fd, archive.name, strict, sha, tag, scratch, expected)


def _inspect_backup_archive(app, directory_fd, filename, strict, sha, tag, scratch, expected, *, retained=False):
    if not re.fullmatch(r"mladis-runtime-[A-Za-z0-9._-]+\.tar\.gz", filename):
        raise ReleaseError("invalid MLADIS runtime backup reference")
    with private_backup_file(directory_fd, filename, strict) as (source, info):
        actual = hashlib.file_digest(source, "sha256").hexdigest()
        if expected is not None and (not SHA256.fullmatch(str(expected.get("sha256", "")))
                or expected["sha256"] != actual or expected.get("bytes") != info.st_size
                or expected.get("starting_sha") != sha or expected.get("starting_tag") != tag):
            raise ReleaseError("backup digest, length or starting release does not match")
        source.seek(0)
        if strict:
            try:
                with gzip.GzipFile(fileobj=source) as compressed:
                    while compressed.read(1024 * 1024):
                        pass
            except (OSError, EOFError) as error:
                raise ReleaseError("private backup gzip integrity check failed") from error
            source.seek(0)
        with tempfile.TemporaryDirectory(prefix="backup-check-", dir=scratch) as work:
            database = Path(work) / "db.sqlite3"
            with tarfile.open(fileobj=source, mode="r|gz") as bundle:
                payload = None
                seen = set()
                metadata = {}
                media = False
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
            if (not database.is_file() or not media
                    or metadata.get("app_dir") != str(app)
                    or metadata.get("db_path") != str(app / "db.sqlite3")
                    or metadata.get("media_dir") != str(app / "media")
                    or metadata.get("git_commit") not in {sha, "unknown"}):
                raise ReleaseError("backup payload does not match this runtime")
            try:
                captured = datetime.strptime(metadata["created_at_utc"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except (KeyError, ValueError) as error:
                raise ReleaseError("backup capture time is invalid") from error
            if strict and (filename != f"mladis-runtime-{metadata['created_at_utc']}.tar.gz"
                           or (expected is not None and expected.get("created_at_utc") != metadata["created_at_utc"])):
                raise ReleaseError("private archive and receipt capture time must match the manifest")
            age = datetime.now(timezone.utc) - captured
            if age < timedelta(0) or (not retained and age > timedelta(hours=1)):
                raise ReleaseError("runtime backup must be from the preceding hour")
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as copied:
                if copied.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ReleaseError("backup SQLite integrity check failed")
        after = os.fstat(source.fileno())
        if (after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (info.st_size, info.st_mtime_ns, info.st_ctime_ns):
            raise ReleaseError("backup archive changed during verification")
    return {"archive": filename, "sha256": actual, "bytes": info.st_size, "starting_sha": sha, "starting_tag": tag,
            "created_at_utc": metadata["created_at_utc"]}


def verify_backup_receipt(app, receipt_path, sha, tag, scratch, *, retained_receipt=None):
    """Verify an existing operator-created backup without restoring runtime files."""
    path = Path(receipt_path)
    with backup_directory(app, path) as (directory_fd, strict):
        with private_backup_file(directory_fd, path.name, strict) as (source, info):
            if info.st_size > 16384:
                raise ReleaseError("runtime backup receipt is too large")
            receipt = json.loads(source.read(16385))
        if not isinstance(receipt, dict) or not isinstance(receipt.get("archive"), str):
            raise ReleaseError("runtime backup receipt must name its archive")
        if Path(receipt["archive"]).name != receipt["archive"]:
            raise ReleaseError("runtime backup receipt must name a file, not a path")
        if retained_receipt is not None and receipt != retained_receipt:
            raise ReleaseError("retained backup receipt differs from the original journal")
        return _inspect_backup_archive(app, directory_fd, receipt["archive"], strict, sha, tag, scratch, receipt,
                                      retained=retained_receipt is not None)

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
load_dotenv(source_db.parent / ".env")
from django.conf import settings
from django.core.management import call_command

db = settings.DATABASES["default"]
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
        dotenv, db = (self.app / name for name in (".env", "db.sqlite3"))
        if any(path.is_symlink() or not path.is_file() for path in (dotenv, db)) or not self.python.is_file():
            raise ReleaseError("existing dotenv, SQLite database and virtualenv are required")
        config_state = file_state(dotenv)
        self.expect_bundle(tx, side)
        env = {"PATH": "/usr/bin:/bin", "DJANGO_SETTINGS_MODULE": "config.settings",
               "LC_ALL": "C", "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
        if subprocess.run([str(self.python), "-IBm", "pip", "--isolated", "check"],
                          env=env, capture_output=True, timeout=30).returncode:
            raise ReleaseError("existing dependencies failed pip check")
        with tempfile.TemporaryDirectory(prefix="preflight-", dir=tx.state) as path:
            stage = Path(path)
            for rel, (_, mode) in tx.plan[side].items():
                target = stage / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                delta = tx.plan["delta"].get(rel)
                if delta:
                    replace(target, decoded(delta[0 if side == "base" else 1]), mode)
                else:
                    shutil.copyfile(safe_path(self.app, rel), target)
            preflight_env = {**env, "HOME": str(stage), "TMPDIR": str(stage)}
            probe = subprocess.run(
                [str(self.python), "-Bs", "-c", PROBE, str(db)], cwd=stage,
                env=preflight_env, capture_output=True, timeout=60,
            )
            if probe.returncode:
                self.preflight_failure(probe)
        if file_state(dotenv) != config_state:
            raise ReleaseError("runtime dotenv changed during preflight")
        self.health()

    def preflight_failure(self, _probe):
        # Child diagnostics may contain private configuration values.
        raise ReleaseError("Django compatibility preflight failed; no release files were changed")

    def verify_bundle(self):
        opener = build_opener(ProxyHandler({}), NoRedirects())
        origin = self.url.rsplit("/", 1)[0]
        with opener.open(Request(origin + "/", headers=SMOKE_HEADERS), timeout=5) as response:
            shell = response.read(2_000_000).decode()
        for kind, expected in self.bundle.items():
            match = re.search(r'(?:src|href)="(/static/' + STATIC_DIR +
                              r'/app(?:\.[0-9a-f]+)?\.' + kind + r')(?:\?[^"]*)?"', shell)
            if not match:
                raise ReleaseError(f"served {kind} bundle is missing")
            with opener.open(Request(origin + match[1], headers=SMOKE_HEADERS), timeout=5) as response:
                content = response.read(10_000_000)
            if kind == "css":
                content = STAY_IMAGE.sub(rb"url(\1.jpg)", content)
            if digest(content) != expected:
                raise ReleaseError(f"served {kind} bundle differs from the reviewed app")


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


class LocalGunicorn(Runtime):
    def __init__(self, app, health, master_pid, backup_receipt=""):
        super().__init__(app, health, backup_receipt)
        self.master_pid = master_pid
        self.initial_process = None
        self.checkout = LocalCheckout(self.app)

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
    app = os.environ.get("MLADIS_CODE_ONLY_LOCAL_APP", "")
    health = os.environ.get("MLADIS_CODE_ONLY_LOCAL_HEALTH", "")
    pid = int(os.environ.get("MLADIS_CODE_ONLY_LOCAL_MASTER_PID", "0"))
    if pid <= 1 or not app:
        raise ReleaseError("canonical app directory and existing Gunicorn master PID are required")
    receipt = os.environ.get("MLADIS_CODE_ONLY_BACKUP_RECEIPT", "")
    Transaction(app, plan, LocalGunicorn(app, health, pid, receipt)).run(action)
