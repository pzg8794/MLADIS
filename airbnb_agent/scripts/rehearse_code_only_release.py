"""Disposable release transaction rehearsal; no real service adapter."""

import argparse
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import stat
import subprocess
import sys
import tarfile


FEATURE = "ops.release.code_only"
BASE = "d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942"
CANDIDATE = "085961d4d7241b1ee7fb3eb083a8c7bba9a54484"
STATIC_ASSETS = (
    "bookings/static/frontend/modern-dashboard/assets/app.js",
    "bookings/static/frontend/modern-dashboard/assets/app.css",
)
# This is a review of these three fixes, not a general-purpose deploy allowlist.
APPROVED_PATHS = {"bookings/" + name + ".py" for name in (
    "agent_faq", "agent_inquiry_guidance", "data_lake", "models", "services",
    "interaction_eligibility", "interaction_lake", "provider_test_fixtures",
    "test_agent_inquiry_guidance", "test_agent_interaction_eligibility",
    "test_agent_provider_provenance", "test_interaction_learning", "tests",
)}

DJANGO_PROBE = """
import json
from pathlib import Path
import sys

from django.conf import settings
from django.core.management import call_command

db = settings.DATABASES["default"]
expected_path = Path.cwd() / "db.sqlite3"
if db["ENGINE"] != "django.db.backends.sqlite3" or Path(db["NAME"]) != expected_path:
    raise SystemExit("unexpected database configuration")
if sys.argv[1] != "fixture":
    db.update(NAME=expected_path.as_uri() + "?mode=ro", OPTIONS={"uri": True})

import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.loader import MigrationLoader
from django.test import Client

if sys.argv[1] == "graph":
    print(json.dumps(sorted(MigrationLoader(None).graph.nodes)))
elif sys.argv[1] == "fixture":
    # Build only the synthetic table touched by the candidate; never migrate an app.
    from bookings.models import AgentConversation
    with connection.schema_editor() as editor:
        editor.create_model(AgentConversation)
elif sys.argv[1] == "preflight":
    executor = MigrationExecutor(connection)
    executor.loader.check_consistent_history(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        raise SystemExit("pending migrations")
    if set(executor.loader.applied_migrations) != set(executor.loader.graph.nodes):
        raise SystemExit("unrecognized migration history")
    from bookings.models import AgentConversation
    with connection.cursor() as cursor:
        expected = {field.column for field in AgentConversation._meta.local_concrete_fields}
        actual = {column.name for column in connection.introspection.get_table_description(
            cursor, AgentConversation._meta.db_table,
        )}
        if actual != expected:
            raise SystemExit("agent conversation table differs from the reviewed schema")
    call_command("check", verbosity=0)
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)
elif sys.argv[1] == "health":
    response = Client().get("/healthz", headers={"host": "localhost"})
    if response.status_code != 200 or response.content != b"ok":
        raise SystemExit("health endpoint failed")
"""


class Blocked(RuntimeError):
    """Preflight rejected the candidate before activation."""


class Unhealthy(RuntimeError):
    """Mock service did not serve the expected healthy release."""


@dataclass(frozen=True)
class File:
    content: bytes
    mode: int = 0o644

    @classmethod
    def read(cls, path):
        if path.is_symlink() or not path.is_file():
            raise Blocked(f"missing or nonregular file: {path.name}")
        return cls(path.read_bytes(), stat.S_IMODE(path.stat().st_mode))

    def write(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        pending = path.with_name(path.name + ".rehearsal-pending")
        with pending.open("xb") as handle:
            try:
                handle.write(self.content)
                handle.flush()
                pending.chmod(self.mode)
                pending.replace(path)
            finally:
                pending.unlink(missing_ok=True)


@dataclass(frozen=True)
class Release:
    sha: str
    files: dict

    @classmethod
    def from_git(cls, root, sha):
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise Blocked("release identities must be full commit SHAs")
        revision = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{sha}^{{commit}}"], cwd=root, text=True,
        ).strip()
        if revision != sha:
            raise Blocked("release identity mismatch")
        stream = subprocess.check_output(
            ["git", "-c", "tar.umask=0022", "archive", "--format=tar", sha, "airbnb_agent"], cwd=root,
        )
        files = {}
        with tarfile.open(fileobj=io.BytesIO(stream), mode="r:") as archive:
            for member in archive:
                if member.isdir():
                    continue
                path = Path(member.name).relative_to("airbnb_agent")
                if ".." in path.parts or not member.isfile() or str(path) in files:
                    raise Blocked("unsafe app artifact entry")
                with archive.extractfile(member) as contents:
                    files[str(path)] = File(contents.read(), member.mode)
        return cls(sha, files)

    def changes_from(self, current):
        changed = {path for path in self.files.keys() | current.files.keys()
                   if self.files.get(path) != current.files.get(path)}
        if not changed or not changed <= APPROVED_PATHS:
            raise Blocked("only the reviewed booking-agent code delta is supported")
        return sorted(changed)

    def stage(self, app):
        for rel, contents in self.files.items():
            contents.write(app / rel)

    def verify(self, app):
        for rel, contents in self.files.items():
            if File.read(app / rel) != contents:
                raise Blocked(f"app artifact mismatch: {rel}")


def django_probe(app, step):
    try:
        result = subprocess.run(
            [sys.executable, "-B", "-c", DJANGO_PROBE, step], cwd=app,
            env={"PATH": "/usr/bin:/bin", "DJANGO_SETTINGS_MODULE": "config.settings"},
            text=True, capture_output=True, timeout=45,
        )
    except subprocess.TimeoutExpired as error:
        raise Blocked(f"Django {step} timed out") from error
    if result.returncode:
        raise Blocked(f"Django {step} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def check_dependencies(requirements):
    from importlib.metadata import PackageNotFoundError, version
    from packaging.requirements import Requirement

    for line in requirements.decode("utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        requirement = Requirement(line)
        try:
            if requirement.specifier.contains(version(requirement.name), prereleases=True):
                continue
        except PackageNotFoundError:
            pass
        raise Blocked(f"installed requirement is incompatible: {requirement.name}")
    result = subprocess.run(
        [sys.executable, "-B", "-m", "pip", "--isolated", "check"],
        text=True, capture_output=True, timeout=30,
    )
    if result.returncode:
        raise Blocked("installed dependency closure failed pip check")


class MockRuntime:
    def __init__(self, destination, release, migrations, role):
        self.app = destination / "airbnb_agent"
        self.owner = destination / "owner-note.txt"
        self.identity = self.app / ".mladis-release-identity.json"
        self.events = []
        self.role = role
        self.broken_revision = None
        release.stage(self.app)
        self.set_identity(release.sha)
        self.protected = {
            self.app / ".env": File(b"DEBUG=True\nALLOWED_HOSTS=localhost\n", 0o600),
            self.app / "media" / "owner.png": File(b"synthetic media sentinel"),
            self.app / "runtime_backups" / "prior-backup": File(b"synthetic backup sentinel"),
            self.app / ".venv" / "existing-marker": File(b"synthetic environment sentinel"),
            self.owner: File(b"synthetic owner-only sentinel", 0o600),
        }
        for rel in STATIC_ASSETS:
            self.protected[self.app / "staticfiles" / Path(rel).relative_to("bookings/static")] = release.files[rel]
        for path, contents in self.protected.items():
            contents.write(path)

        db_path = self.app / "db.sqlite3"
        db = sqlite3.connect(db_path)
        try:
            db.execute("CREATE TABLE django_migrations (id INTEGER PRIMARY KEY, app TEXT, name TEXT, applied TEXT)")
            db.executemany(
                "INSERT INTO django_migrations(app, name, applied) VALUES (?, ?, '2026-01-01')",
                migrations,
            )
            db.execute("CREATE TABLE owner_records (id INTEGER PRIMARY KEY, value TEXT)")
            db.execute("INSERT INTO owner_records (value) VALUES ('synthetic owner record')")
            db.commit()
        finally:
            db.close()
        django_probe(self.app, "fixture")
        self.protected[db_path] = File.read(db_path)

    def set_identity(self, sha):
        File((json.dumps({"commit_sha": sha, "scope": "disposable-rehearsal"}) + "\n").encode()).write(self.identity)

    def verify_protected(self):
        for path, original in self.protected.items():
            if File.read(path) != original:
                raise AssertionError(f"protected fixture changed: {path.name}")
        database = self.app / "db.sqlite3"
        connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        try:
            if connection.execute("SELECT value FROM owner_records").fetchall() != [("synthetic owner record",)]:
                raise AssertionError("synthetic owner records changed")
        finally:
            connection.close()

    def restart_and_check(self, release):
        self.events.append((self.role, "mock-restart", release.sha))
        release.verify(self.app)
        if release.sha == self.broken_revision:
            raise Unhealthy("injected smoke failure after mock restart")
        django_probe(self.app, "health")

    def promote(self, current, target, stage):
        identity = json.loads(self.identity.read_text())
        if identity.get("commit_sha") != current.sha or identity.get("scope") != "disposable-rehearsal":
            raise Blocked("starting release identity does not match")
        changes = target.changes_from(current)
        current.verify(self.app)
        check_dependencies(current.files["requirements.txt"].content)

        # Run candidate checks on disposable source/credentials and the read-only fixture DB.
        try:
            target.stage(stage)
            for name in (".env", "db.sqlite3"):
                File.read(self.app / name).write(stage / name)
            target.verify(stage)
            django_probe(stage, "preflight")
        finally:
            shutil.rmtree(stage, ignore_errors=True)

        snapshots = {rel: current.files.get(rel) for rel in changes}
        if any(value is None and ((self.app / rel).exists() or (self.app / rel).is_symlink())
               for rel, value in snapshots.items()):
            raise Blocked("new code would overwrite an owner file")
        written = []
        try:
            for rel in changes:
                destination = self.app / rel
                if rel in target.files:
                    target.files[rel].write(destination)
                else:
                    destination.unlink()
                written.append(rel)
            self.restart_and_check(target)
            self.verify_protected()
            self.set_identity(target.sha)
        except (Blocked, Unhealthy, OSError, AssertionError):
            for rel in reversed(written):
                previous = snapshots[rel]
                destination = self.app / rel
                if previous is None:
                    destination.unlink(missing_ok=True)
                else:
                    previous.write(destination)
            self.restart_and_check(current)
            self.verify_protected()
            if self.identity.read_text() != json.dumps(identity) + "\n":
                raise AssertionError("rollback did not retain the previous release identity")
            raise


def verify_sandbox(scratch, root):
    # Test sandbox behavior before invoking Git or Django.
    with socket.socket() as probe:
        probe.settimeout(1)
        try:
            probe.connect(("192.0.2.1", 443))
        except PermissionError:
            pass
        else:
            raise Blocked("network lockout is not active")
    try:
        (root / (".deny-write-" + scratch.name)).touch(exist_ok=False)
    except PermissionError:
        pass
    else:
        raise Blocked("workspace write lockout is not active")


def assert_blocked(runtime, base, candidate, stage, message):
    try:
        runtime.promote(base, candidate, stage)
    except Blocked as error:
        if message not in str(error) or runtime.events:
            raise AssertionError(f"incorrect preflight result: {error}") from error
    else:
        raise AssertionError("preflight unexpectedly accepted the scenario")


def run(root, scratch, role):
    verify_sandbox(scratch, root)
    base, candidate = (Release.from_git(root, sha) for sha in (BASE, CANDIDATE))
    if set(candidate.changes_from(base)) != APPROVED_PATHS:
        raise Blocked("artifact does not match the audited three-fix payload")
    graph_source = scratch / "baseline-graph"
    base.stage(graph_source)
    migrations = json.loads(django_probe(graph_source, "graph"))
    shutil.rmtree(graph_source)

    runtime = MockRuntime(scratch / "runtime", base, migrations, role)
    runtime.promote(base, candidate, scratch / "forward")
    candidate.verify(runtime.app)
    if json.loads(runtime.identity.read_text())["commit_sha"] != candidate.sha:
        raise AssertionError("candidate identity not committed")
    runtime.promote(candidate, base, scratch / "explicit-rollback")
    base.verify(runtime.app)
    runtime.verify_protected()
    if (json.loads(runtime.identity.read_text())["commit_sha"] != base.sha
            or any((runtime.app / path).exists() for path in candidate.files.keys() - base.files.keys())):
        raise AssertionError("explicit rollback did not restore the baseline")
    shutil.rmtree(runtime.app.parent)

    failing = MockRuntime(scratch / "failure", base, migrations, role)
    failing.broken_revision = candidate.sha
    try:
        failing.promote(base, candidate, scratch / "failed-forward")
    except Unhealthy:
        if [event[2] for event in failing.events] != [candidate.sha, base.sha]:
            raise AssertionError("failed activation did not restart the baseline")
        base.verify(failing.app)
        if any((failing.app / path).exists() for path in candidate.files.keys() - base.files.keys()):
            raise AssertionError("failed activation left new code behind")
    else:
        raise AssertionError("injected health failure did not roll back")
    shutil.rmtree(failing.app.parent)

    blocked = MockRuntime(scratch / "blocked", base, migrations, role)
    for label, rel in (
        ("dependency", "requirements.txt"), ("schema", "bookings/migrations/0001_initial.py"),
        ("configuration", "config/settings.py"), ("static", STATIC_ASSETS[0]),
        ("systemd", "deploy/systemd/mladis-payment-lifecycle.timer"),
    ):
        files = {**candidate.files, rel: File(b"unexpected fixture change")}
        assert_blocked(blocked, base, Release(candidate.sha, files), scratch / label, "reviewed booking-agent")
    blocked.set_identity("wrong")
    assert_blocked(blocked, base, candidate, scratch / "wrong-identity", "starting release identity")
    blocked.set_identity(base.sha)
    File(b"owner-specific override").write(blocked.app / "bookings/services.py")
    assert_blocked(blocked, base, candidate, scratch / "dirty-code", "app artifact mismatch")
    if (blocked.app / "bookings/services.py").read_bytes() != b"owner-specific override":
        raise AssertionError("preflight changed the owner code")
    base.files["bookings/services.py"].write(blocked.app / "bookings/services.py")
    blocked.verify_protected()
    new_file = blocked.app / "bookings/agent_inquiry_guidance.py"
    File(b"synthetic owner collision").write(new_file)
    assert_blocked(blocked, base, candidate, scratch / "owner-collision", "overwrite an owner file")
    if new_file.read_bytes() != b"synthetic owner collision":
        raise AssertionError("preflight overwrote the synthetic owner file")
    shutil.rmtree(blocked.app.parent)

    pending = MockRuntime(scratch / "pending", base, migrations[1:], role)
    assert_blocked(pending, base, candidate, scratch / "pending-schema", "Django preflight failed")
    pending.verify_protected()
    shutil.rmtree(pending.app.parent)
    drift = MockRuntime(scratch / "drift", base, migrations, role)
    with sqlite3.connect(drift.app / "db.sqlite3") as connection:
        connection.execute("ALTER TABLE bookings_agentconversation ADD COLUMN unrelated TEXT")
    assert_blocked(drift, base, candidate, scratch / "physical-schema", "differs from the reviewed schema")
    shutil.rmtree(drift.app.parent)
    misplaced = MockRuntime(scratch / "misplaced", base, migrations, role)
    File(b"DATABASE_URL=sqlite:///other.sqlite3\n").write(misplaced.app / ".env")
    assert_blocked(misplaced, base, candidate, scratch / "wrong-db", "unexpected database configuration")

    print(json.dumps({
        "feature_id": FEATURE, "entrypoint": role, "baseline_sha": base.sha,
        "application_sha": candidate.sha, "changed_app_paths": len(APPROVED_PATHS),
        "sandbox": "network_and_workspace_write_denied", "forward": "PASS",
        "explicit_rollback": "PASS", "failed_health_auto_rollback": "PASS",
        "preflight_rejections": 11, "protected_fixture_files": "UNCHANGED",
        "django_check": "PASS", "migration_drift": "NONE",
        "health": "Django test Client in disposable app; service restart mocked",
        "live_adapter": "NOT_IMPLEMENTED", "deployment": "NOT_PERFORMED",
    }, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("role", choices=("local", "vm"))
    args = parser.parse_args()
    run(args.root, args.scratch, args.role)
