"""Run the complete release runner against disposable SQLite and Linux services."""

from dataclasses import replace as dataclass_replace
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from code_only_transaction import ReleaseError, file_state, json_bytes, replace
from migration_operational_contract import OperationalManifest
from migration_rehearsal_runtime import RehearsalRuntime
from migration_release import MigrationReleaseRunner, ReleaseArtifacts
from migration_writer_drain import LinuxWriterControls, LinuxWriterDrain, run
from test_code_only_release import backup_fixture
from test_migration_release import SYNTHETIC_RECORDS, fixture_manifest, records, seed_sources
from test_writer_drain_linux import eventually, refused
from writer_admission import OPEN


ROUTES = ("/", "/admin/", "/api/", "/stripe/webhook/")
SCOPE = "ops.deposits.receipt_availability"
REPO = Path(__file__).resolve().parents[2]


class IntegrationRuntime(RehearsalRuntime):
    def verify_backup(self, tx, side):
        tx.adapter.check_writers()
        self.capture = backup_fixture(self.app, tx.plan[f"{side}_sha"], tx.plan[f"{side}_tag"], private=True)
        return super().verify_backup(tx, side)

    def checkpoint(self, label):
        if self.interrupt == label == "after-migration":
            self.spawn("post-migration-records", code=SYNTHETIC_RECORDS)
        super().checkpoint(label)


class Fixture:
    def __init__(self, root, name, condition, packages):
        self.root = root
        self.app = root / "airbnb_agent"
        self.control = LinuxWriterControls(
            name + "-web.service", name + "-pay.service", tuple(condition.split()),
            tuple((f"{host}:18081", 18081, path)
                  for host in ("primary.fixture.invalid", "alias.fixture.invalid") for path in ROUTES), 10,
            web_command=("/usr/bin/python3", "-B", str(packages / "usr/bin/gunicorn"),
                         "--workers", "2", "--bind", "127.0.0.1:18082", "--graceful-timeout", "10",
                         "fixture:application"),
            payment_command=("/usr/bin/python3", "-B", str(root / "fixture.py")),
            namespace=f"/run/netns/{name}",
        )
        data = fixture_manifest()
        data["writers"].update(web=self.control.web, scheduled_payments=self.control.payment)
        self.manifest = OperationalManifest.parse(json_bytes(data))
        self.artifacts = ReleaseArtifacts(REPO, self.manifest)
        self.other = data["writers"]["manual_and_external"]

    def runner(self, *, interrupt=None, scope=None):
        from migration_operational_contract import WriterObservation

        def inventory():
            if (self.root / "unknown-writer").exists():
                return []
            return [WriterObservation(self.other, "drained", True)]

        writer = LinuxWriterDrain(self.control, self.root / "gate", self.root / "state",
                                  self.app / ".mladis-code-only/pending.json", inventory)
        runtime = IntegrationRuntime(self.root, self.app, "", interrupt=interrupt)
        return MigrationReleaseRunner(self.artifacts, self.manifest, runtime, writer, failure_scope=scope)

    def seed(self):
        seed_sources("base", self.app, self.artifacts)
        runner = self.runner()
        runner.runtime.spawn("seed")
        runner.runtime.spawn("seed-records", code=SYNTHETIC_RECORDS)
        replace(runner.transaction.identity, json_bytes({
            "commit_sha": self.manifest.base, "release": self.manifest.tags[0],
        }), 0o600)
        (self.app / "media").mkdir(exist_ok=True)
        (self.app / "media/preserve").write_text("synthetic media")
        (self.app / ".env").write_text("# synthetic runtime marker\n")

    def private_health(self):
        try:
            return run("curl", "--noproxy", "*", "-fsS", "--max-time", "2",
                       "http://127.0.0.1:18082/") == "fixture response"
        except ReleaseError:
            return False

    def reopen(self, runner, lease, *, authorized=True):
        def verified_health():
            eventually(self.private_health)
            return True

        runner.reopen(lease, authorized=authorized, verify_private_health=verified_health)

    def probe_nested_population(self, name):
        unit = name + "-nested.service"
        group = self.control.cgroup(unit)
        nested = group / "child"
        group.mkdir()
        try:
            nested.mkdir()
            try:
                with subprocess.Popen(["sleep", "15"]) as writer:
                    try:
                        (nested / "cgroup.procs").write_text(str(writer.pid))
                        assert not self.control.members(unit) and self.control.populated(unit)
                    finally:
                        writer.terminate()
                        writer.wait(timeout=3)
                assert not self.control.populated(unit)
            finally:
                nested.rmdir()
        finally:
            group.rmdir()


def child(action, expected):
    process = subprocess.run([sys.executable, "-B", *sys.argv, action], timeout=100)
    assert process.returncode == expected, (action, process.returncode)


def main(fixture, name, boundary):
    if len(sys.argv) == 7:
        phase = sys.argv[-1]
        if phase == "migration":
            fixture.runner(interrupt=f"{boundary}-migration").run("forward")
        elif phase == "publication":
            runner = fixture.runner()
            lease = runner.writer.data()["lease"]

            def interrupt(path, content, mode):
                if path == runner.writer.grant and content == OPEN:
                    if boundary == "after":
                        replace(path, content, mode)
                    os._exit(86)
                replace(path, content, mode)

            with patch("migration_writer_drain.replace", side_effect=interrupt):
                fixture.reopen(runner, lease)
        raise AssertionError("controller did not hit its interruption checkpoint")

    fixture.seed()
    start = fixture.runner()
    preserve = {path: file_state(path) for path in (fixture.app / ".env", fixture.app / "media/preserve")}
    before = records(start.runtime.database)
    eventually(lambda: fixture.control.ingress_is(200))
    refused(dataclass_replace(fixture.control, slice_path="/different.slice").validate,
            expected="does not match review")
    refused(dataclass_replace(fixture.control, namespace="/run/netns/unreviewed").validate,
            expected="does not match review")
    fixture.probe_nested_population(name)
    (fixture.root / "unknown-writer").touch()
    refused(start.run, "forward", expected="manual/external writer inventory")
    assert not start.transaction.journal.exists() and fixture.control.ingress_is(200)
    (fixture.root / "unknown-writer").unlink()
    print("PASS: effective bindings, nested cgroup population and unknown writer gate", flush=True)

    child("migration", 85)
    lease = start.writer.data()["lease"]
    pending = json.loads(start.transaction.journal.read_bytes())
    assert pending["writer_fence"] == lease and pending["backup"]["starting_sha"] == fixture.manifest.base
    assert fixture.control.ingress_is(503)
    refused(start.reopen, lease, authorized=True, verify_private_health=lambda: True)
    refused(start.run, "forward", expected="requires recover")
    interrupted = records(start.runtime.database)
    expected = "base" if boundary == "before" else "fallback"
    schema = "0033" if boundary == "before" else "0034"
    if boundary == "after":
        refused(fixture.runner(scope="unapproved.failure").run, "recover", expected="no approved compatible")
        assert start.transaction.journal.exists() and fixture.control.ingress_is(503)
        assert len(interrupted["bookinginquiry"]) == len(before["bookinginquiry"]) + 1
    else:
        assert interrupted == before
    resumed = fixture.runner(scope=SCOPE if boundary == "after" else None)
    resumed.run("recover")
    assert not resumed.transaction.journal.exists()
    assert resumed.writer.data()["lease"] == lease
    assert resumed.destination()["side"] == expected
    assert fixture.control.ingress_is(503)
    assert resumed.runtime.schema(pending["database_id"]) == schema
    assert records(resumed.runtime.database) == interrupted
    print(f"PASS: interruption {boundary} migration recovered {expected} at {schema} with original lease and records",
          flush=True)

    child("publication", 86)
    assert resumed.writer.data()["phase"] == "opening" and resumed.writer.data()["lease"] == lease
    assert fixture.control.ingress_is(200 if boundary == "after" else 503)
    refused(fixture.reopen, resumed, lease, authorized=False)
    if boundary == "after":
        def failed_readback():
            raise ReleaseError("injected readback failure")

        # A failed authorized reconciliation must close an already-published grant.
        with patch.object(resumed, "destination", side_effect=failed_readback):
            refused(fixture.reopen, resumed, lease, expected="injected readback failure")
        assert fixture.control.ingress_is(503)
        child("publication", 86)
        assert fixture.control.ingress_is(200)
    with patch("migration_writer_drain.replace", wraps=replace) as writes:
        fixture.reopen(resumed, lease)
        publications = [call for call in writes.call_args_list if call.args[0] == resumed.writer.grant]
        assert len(publications) == (0 if boundary == "after" else 1)
    assert resumed.writer.data()["phase"] == "reopened" and fixture.control.ingress_is(200)
    print(f"PASS: reopen interruption {boundary} grant publication reconciled without unauthorized or duplicate publication",
          flush=True)

    forward = fixture.runner()
    forward.run("forward")
    assert forward.destination()["side"] == "target"
    assert forward.runtime.schema(pending["database_id"]) == "0034"
    next_lease = forward.writer.data()["lease"]
    assert next_lease != lease and fixture.control.ingress_is(503)
    fixture.reopen(forward, next_lease)
    if boundary == "before":
        forward.runtime.spawn("post-migration-records", code=SYNTHETIC_RECORDS)
        rows = records(forward.runtime.database)
        assert len(rows["bookinginquiry"]) == len(before["bookinginquiry"]) + 1
        rollback = fixture.runner(scope=SCOPE)
        rollback.run("rollback")
        assert rollback.destination()["side"] == "fallback"
        assert rollback.runtime.schema(pending["database_id"]) == "0034"
        assert records(rollback.runtime.database) == rows
        assert fixture.control.ingress_is(503)
        print("PASS: explicit data-preserving rollback; 0034 schema and new quote retained", flush=True)
    else:
        assert records(forward.runtime.database) == interrupted
    assert {path: file_state(path) for path in preserve} == preserve
    print("PASS: complete forward transaction, pinned artifacts, protected runtime files, no production execution",
          flush=True)


if __name__ == "__main__":
    root, name, condition, packages, boundary = sys.argv[1:6]
    root = Path(root)
    assert root.name.startswith("mladis-drain.") and root.parent == Path("/var/tmp")
    main(Fixture(root, name, condition, Path(packages)), name, boundary)
