"""Opt-in macOS incident rehearsal. No live controller, serving path or reopen command."""

import json
import multiprocessing
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_local_booking_migration as fixtures
from code_only_release import read_app
from code_only_runtime import PRIVATE_BACKUP_DIRECTORY, STATIC_DIR
from code_only_transaction import ReleaseError, digest, file_state, json_bytes, replace
from local_booking_migration import (
    CALENDAR_TARGET, LocalBookingArtifacts, LocalBookingBinding, LocalBookingRuntime, READINESS,
)
from migration_rehearsal_runtime import DJANGO_STAGE, RehearsalRuntime
from native_local_maintenance import EvidenceJournal, MaintenanceError, NativeCredentialController
from native_local_runtime import RelocatablePythonRuntime
from rehearse_code_only_release import verify_sandbox
from test_migration_release import SYNTHETIC_RECORDS, records
from test_native_local_maintenance import CREDS
from test_native_local_runtime import (
    _PINS, _STAGE_EVIDENCE, _check_images, _check_newer, _check_stage,
)

BASE = "bfe82514e6333b17ffd0a7a99f2f8fa42cd0d708"
TARGET = "ffb00efde7221329350a3297f1c090eb53bc9113"
MIGRATION = "8035129ad707e7f7247b8189f815e9fa5a685d553c79d635f9491fbac9943495"
BOOT = "synthetic-boot"


def verify_inputs():
    scripts = Path(__file__).resolve().parent
    for name in ("native_local_runtime.py", "native_local_maintenance.py", "test_native_local_runtime.py",
                 "local_booking_migration.py", "code_only_transaction.py", "migration_release.py",
                 "migration_operational_contract.py", "migration_rehearsal_runtime.py", "code_only_runtime.py",
                 "test_local_booking_migration.py", "test_migration_release.py", "test_native_local_maintenance.py",
                 "rehearse_code_only_release.py", "code_only_release.py"):
        original = fixtures.git(fixtures.ROOT, "show", BASE + ":airbnb_agent/scripts/" + name)
        if name == "local_booking_migration.py":
            anchor = b'                                         "TMPDIR": str(tx.state), "COPYFILE_DISABLE": "1"},'
            if original.count(anchor) != 1:
                raise ValueError("ambiguous backup invocation")
            original = original.replace(anchor, b'                                         "PYTHONDONTWRITEBYTECODE": "1",\n' + anchor)
        if (scripts / name).read_bytes() != original:
            raise ValueError("tooling pin differs: " + name)
    migration = read_app(fixtures.ROOT, TARGET)["airbnb_agent/bookings/migrations/0034_reviewed_quote.py"][0]
    if CALENDAR_TARGET != TARGET or digest(migration) != MIGRATION:
        raise ValueError("calendar application or migration pin differs")


def authority_plan(artifacts, receipt):
    return dict(source_sha=TARGET, tooling=BASE, manifest_sha256=artifacts.manifest.checksum,
                transaction_plan_sha256=digest(json_bytes(artifacts.plan)),
                transaction_journal=str(artifacts.app / ".mladis-code-only/pending.json"),
                migration_sha256=MIGRATION, runtime_sha256=digest(json_bytes(receipt)))


class RetainedFixture(fixtures.FixtureFence):
    """Exercise the original evidence, distinct from administrator authority."""

    def __init__(self, artifacts, receipt):
        super().__init__(artifacts.app.parent, artifacts.app)
        self.plan = authority_plan(artifacts, receipt)
        self.store = EvidenceJournal(self.journal.parent / "proof", os.getuid())
        self.manifest = artifacts.manifest.checksum

    def document(self):
        doc = self.store.load(self.plan, boot_id=BOOT)
        pinned = doc["proofs"].get("transaction_sha256")
        if pinned and file_state(self.journal) != [pinned, 0o600]:
            raise MaintenanceError("retained journal mismatch")
        return doc

    def validate_local_binding(self, app, checksum):
        super().validate_local_binding(app, checksum)
        if checksum != self.manifest or self.journal != Path(self.plan["transaction_journal"]):
            raise ReleaseError("fixture transaction differs")
        self.document()

    def acquire_fence(self, manifest_sha, inventory):
        doc = self.document()
        if self.journal.exists() and (not doc["proofs"].get("transaction_sha256") or not self.state.exists()):
            raise MaintenanceError("lost original fence or unbound transaction")
        super().acquire_fence(manifest_sha, inventory)
        return doc["lease"]

    def observe(self, lease):
        if lease != self.document()["lease"] or file_state(self.state) != [
            digest(json_bytes(dict(manifest=self.manifest, verified=False,
                                   writers=sorted(fixtures.WRITERS.values())))), 0o600
        ]:
            raise MaintenanceError("lease or writer state mismatch")
        return super().observe(self.manifest)


class NativeRequired(RetainedFixture):
    def validate_local_binding(self, app, checksum):
        super().validate_local_binding(app, checksum)
        # Real authentication rejection. Never make a successful test grant host authority.
        NativeCredentialController(self.store.root, self.plan, BOOT, self).verify()
        raise MaintenanceError("live execution is forbidden in this test")


class FrozenFixture(LocalBookingRuntime):
    def __init__(self, artifacts, runtime, receipt, fence, interrupt=None):
        super().__init__(artifacts, runtime.description()["argv"][0])
        self.frozen, self.receipt, self.fence, self.interrupt = runtime, receipt, fence, interrupt
        self.staged = {"airbnb_agent/" + name: state[0] for name, state in artifacts.plan["target"].items()}

    def spawn(self, operation, *, code=DJANGO_STAGE):
        self.check()
        if not ((operation in ("plan", "migrate", "prepare") and code == DJANGO_STAGE)
                or (operation == "readiness" and code == READINESS)):
            raise ReleaseError("not a reviewed fixture operation")
        launch = self.frozen.description()
        args = [str(self.database)]
        if code == DJANGO_STAGE:
            args = [operation, *args, STATIC_DIR]
        env = dict(launch["env"], HOME=str(self.app.parent), TMPDIR=str(self.app.parent),
                   DJANGO_SETTINGS_MODULE="config.settings", DEBUG="False", ALLOWED_HOSTS="localhost",
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   MLADIS_DATASTORE_LIVE_SYNC_DRIVE="False", SECRET_KEY="only-a-synthetic-fixture",
                   DYLD_PRINT_LIBRARIES="1")
        script = launch["bootstrap"] + "sys.path.insert(0, %r)\n" % str(self.app) + code + "\n" + _STAGE_EVIDENCE
        result = subprocess.run([*launch["argv"], "-c", script, *args], env=env, cwd=self.app,
                                capture_output=True, text=True, timeout=90, check=True)
        output, mark, data = result.stdout.rpartition("FROZEN_EVIDENCE=")
        if not mark:
            raise ReleaseError("missing process evidence")
        images = _check_images(result.stderr, self.frozen, self.receipt)
        _check_stage(json.loads(data), self.frozen, images, self.receipt, self.app, self.staged)
        self.check()
        print(operation, "verified loader records:", len(images), flush=True)
        return output

    def verify_backup(self, tx, side):
        self.frozen.verify(self.receipt)
        print("pre-backup: exact inventory", flush=True)
        return super().verify_backup(tx, side)

    def migrate(self, database_id):
        # Both forward and recovery pass here after their own plan checks.
        self.frozen.verify(self.receipt)
        print("pre-migration: exact inventory", flush=True)
        super().migrate(database_id)

    def checkpoint(self, label):
        super().checkpoint(label)
        if label == "before-migration":
            self.fence.store.bind_transaction(self.fence.document(), self.fence.journal.read_bytes())
        if self.interrupt == label:
            self.frozen.verify(self.receipt)
            print("interrupt", label, "exact inventory", flush=True)
            os._exit(85)


def exercise(root, expected, runtime, receipt, action, interrupt=None):
    """Reconstruct independently from the original plan, never from the current schema."""
    verify_sandbox(root, fixtures.ROOT)
    if 0 in (os.geteuid(), os.getuid()) or not (root / ".isolated-local-booking-fixture").is_file():
        raise RuntimeError("non-root fixture only")
    app = root / "airbnb_agent"
    artifacts = LocalBookingArtifacts.load(fixtures.ROOT, app, app / ".mladis-code-only/binding.json", expected)
    runtime.verify(receipt)
    fence = RetainedFixture(artifacts, receipt)
    adapter = FrozenFixture(artifacts, runtime, receipt, fence, interrupt)
    LocalBookingBinding(artifacts, adapter, fence).run(action)
    runtime.verify(receipt)
    print(action, "terminal: exact inventory", flush=True)

@unittest.skipUnless(__name__ == "__main__", "explicit sandbox-only rehearsal")
class IncidentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify_inputs()
        cls.frozen = RelocatablePythonRuntime(SOURCE, PACKAGES, SCRATCH / "snapshot", **_PINS)
        cls.receipt = cls.frozen.prepare()
        fixtures.HOST_SCRATCH = SCRATCH
        fixtures.LocalBookingMigrationTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        fixtures.LocalBookingMigrationTests.tearDownClass()

    def setUp(self):
        case = fixtures.LocalBookingMigrationTests()
        self.addCleanup(case.doCleanups)
        case.setUp()
        case.calendar_artifacts()
        self.root, self.app, self.before = case.root, case.app, case.before
        self.artifacts = LocalBookingArtifacts(fixtures.ROOT, self.app, fixtures.DESTINATION, fixtures.WRITERS,
                                               python=self.frozen.description()["argv"][0], source_sha=TARGET)
        self.artifacts.save(case.plan_path)
        self.plan_digest = digest(json_bytes(self.artifacts.plan))
        self.state = case.plan_path.parent
        (self.state / "proof").mkdir(mode=0o700)
        self.fence = RetainedFixture(self.artifacts, self.receipt)
        self.document = self.fence.store.create(self.fence.plan, BOOT, CREDS)
        self.runtime = FrozenFixture(self.artifacts, self.frozen, self.receipt, self.fence)
        self.artifacts.verify()
        self.assertEqual(self.runtime.schema(self.runtime.database_id()), "0033")

    def worker(self, action, interrupt=None):
        child = multiprocessing.get_context("spawn").Process(
            target=exercise, args=(self.root, self.plan_digest, self.frozen, self.receipt, action, interrupt))
        child.start()
        try:
            child.join(150)
            self.assertEqual(child.exitcode, 85 if interrupt else 0)
        finally:
            if child.is_alive():
                child.kill()
                child.join()
            child.close()
        self.assertTrue(self.fence.journal.exists())
        proof = self.fence.document()
        self.assertEqual(proof["lease"], self.document["lease"])
        self.assertEqual(proof["proofs"]["transaction_sha256"], digest(self.fence.journal.read_bytes()))
        for writer in fixtures.WRITERS.values():
            self.fence.attempt(writer, "denied", 75)
        self.closed()

    def closed(self):
        self.artifacts.verify()
        with self.assertRaisesRegex(ReleaseError, "cannot reopen"):
            self.fence.reopen(approved=True, journal=self.fence.journal)
        self.assertTrue(self.fence.state.is_file())

    def check_ready(self):
        self.assertEqual(self.runtime.schema(self.runtime.database_id()), "0034")
        ready = json.loads((self.state / "local-ready.json").read_bytes())
        self.assertEqual(ready["status"], "PRIVATE_READY_SERVING_NOT_VERIFIED")
        self.assertEqual(ready["target_sha"], TARGET)
        self.assertEqual(ready["writer_fence"], self.document["lease"])
        self.assertEqual(ready["plan_sha256"], self.plan_digest)
        self.artifacts.verify()

    def test_real_unprivileged_controller_cannot_start_or_recover(self):
        for action in ("forward", "recover"):
            with self.assertRaisesRegex(MaintenanceError, "administrator authentication"):
                LocalBookingBinding(self.artifacts, self.runtime, NativeRequired(self.artifacts, self.receipt)).run(action)
        self.assertFalse(self.fence.journal.exists())
        self.assertFalse(self.fence.state.exists())
        self.assertFalse((self.root / PRIVATE_BACKUP_DIRECTORY).exists())
        self.assertEqual(records(self.runtime.database), self.before)
        self.artifacts.verify()

    def test_pristine_backup_python_imports(self):
        for protected in (False, True):
            with tempfile.TemporaryDirectory(dir=self.root) as dst:
                tree = Path(dst) / "runtime"
                shutil.copytree(self.frozen.framework, tree, symlinks=True)
                before = self.frozen._inventory(tree)
                env = dict(PATH="/usr/bin:/bin", TMPDIR=dst, COPYFILE_DISABLE="1")
                if protected:
                    env["PYTHONDONTWRITEBYTECODE"] = "1"
                subprocess.run([str(tree / "bin/python3.13"), "-"], cwd=dst,
                               input=b"import pathlib, sqlite3, sys", env=env, check=True)
                after = self.frozen._inventory(tree)
                extra = after.keys() - before.keys()
                bytecode = sum(name.endswith(".pyc") for name in extra)
                print("protected:", protected, "new paths:", len(extra), "bytecode:", bytecode, flush=True)
                if protected:
                    self.assertTrue(before == after)
                else:
                    self.assertGreater(bytecode, 0)

    def test_writer_blocks_before_backup(self):
        marker = self.root / "fixture-operator.active"
        marker.touch(exist_ok=False)
        try:
            with self.assertRaisesRegex(ReleaseError, "writer inventory"):
                LocalBookingBinding(self.artifacts, self.runtime, self.fence).run("forward")
        finally:
            marker.unlink()
        self.assertFalse(self.fence.journal.exists())
        self.assertFalse((self.root / PRIVATE_BACKUP_DIRECTORY).exists())
        self.assertEqual(records(self.runtime.database), self.before)
        self.closed()

    def test_forward_private_only(self):
        self.worker("forward")
        self.check_ready()
        self.check_original_records()

    def check_original_records(self):
        after = records(self.runtime.database)
        for name, rows in self.before.items():
            current = after[name]
            if name == "bookinginquiry":
                self.assertTrue(all(json.loads(row[-1]) == {} for row in current))
                current = [row[:-1] for row in current]
            self.assertEqual(current, rows)

    def test_crash_before_migration_rejects_lost_fence_or_journal_drift(self):
        self.worker("forward", "before-migration")
        self.assertEqual(self.runtime.schema(self.runtime.database_id()), "0033")
        fence = self.fence.state.read_bytes()
        self.fence.state.unlink()
        with self.assertRaisesRegex(MaintenanceError, "lost original fence"):
            LocalBookingBinding(self.artifacts, self.runtime, self.fence).run("recover")
        self.assertFalse(self.fence.state.exists())
        # Restore exact fixture bytes after negative injections, not a renewal.
        replace(self.fence.state, fence, 0o600)
        journal = self.fence.journal.read_bytes()
        replace(self.fence.journal, journal + b" ", 0o600)
        with self.assertRaisesRegex(MaintenanceError, "journal mismatch"):
            LocalBookingBinding(self.artifacts, self.runtime, self.fence).run("recover")
        self.assertEqual(records(self.runtime.database), self.before)
        replace(self.fence.journal, journal, 0o600)
        self.worker("recover")
        self.check_ready()
        self.check_original_records()

    def test_crash_after_migration_keeps_newer_quote(self):
        self.worker("forward", "after-migration")
        self.assertEqual(self.runtime.schema(self.runtime.database_id()), "0034")
        self.check_original_records()
        before = records(self.runtime.database)
        # Out-of-band synthetic preservation challenge, not an admitted real writer.
        RehearsalRuntime(self.root, self.app, "").spawn("post-migration-records", code=SYNTHETIC_RECORDS)
        newer = records(self.runtime.database)
        _check_newer(before, newer)
        self.worker("recover")
        self.check_ready()
        self.assertEqual(records(self.runtime.database), newer)


if __name__ == "__main__":
    if (not __debug__ or sys.platform != "darwin" or 0 in (os.getuid(), os.geteuid())
            or len(sys.argv) != 4 or sys.version_info[:2] != (3, 13)):
        sys.exit("Requires unprivileged confined macOS Python 3.13: SOURCE PACKAGES SCRATCH")
    SOURCE, PACKAGES, parent = map(Path, sys.argv[1:])
    if parent.resolve(strict=True) != parent or parent.stat().st_mode & 0o077:
        sys.exit("private physical scratch required")
    verify_sandbox(parent, fixtures.ROOT)
    with tempfile.TemporaryDirectory(prefix="calendar-incident-", dir=parent) as scratch:
        SCRATCH = Path(scratch)
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IncidentTests))
        sys.exit(not result.wasSuccessful())
