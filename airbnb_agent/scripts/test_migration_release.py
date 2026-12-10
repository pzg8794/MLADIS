"""Run via MLADIS_RELEASE_MODE=migration-rehearsal; no live adapter exists."""

from contextlib import closing, contextmanager
import fcntl
from http.server import BaseHTTPRequestHandler
from io import BytesIO
import json
import os
from pathlib import Path
from selectors import DefaultSelector, EVENT_READ
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from code_only_transaction import ReleaseError, digest, file_state, json_bytes, replace
from migration_operational_contract import OperationalAdapter, OperationalManifest, WriterObservation
from migration_release import BASE, CANDIDATE, FALLBACK, NEW, OLD, MigrationTransaction, ReleaseArtifacts, SQLiteMigrationState
from migration_rehearsal_runtime import RehearsalRuntime
from rehearse_code_only_release import verify_sandbox
from test_code_only_release import backup_fixture


def fixture_manifest():
    return {
        "mode": "migration-capable", "base": BASE, "target": CANDIDATE, "fallback": FALLBACK,
        "migration": ["bookings", OLD, NEW],
        "tags": {"base": "release/fixture-base", "target": "release/fixture-candidate",
                 "fallback": "release/fixture-fallback"},
        "writers": {"web": "fixture-web", "scheduled_payments": "fixture-lifecycle",
                    "manual_and_external": "fixture-operator-work"},
        "rollback_scopes": ["ops.deposits.receipt_availability"],
    }


class MockWriterFence:
    def __init__(self, manifest):
        self.inventory = dict(manifest.writers)
        self.active = False
        self.completed = 0
        self.id = "fixture-retained-admission"
        self.observations = [WriterObservation(writer, "drained", True) for writer in self.inventory.values()]

    def acquire_fence(self, manifest_sha, inventory):
        assert manifest_sha and dict(inventory) == self.inventory
        self.active = True
        return self.id

    def observe(self, lease):
        assert self.active and lease == self.id
        return self.observations

    def mark_verified(self, lease, side, database_id):
        assert self.active and lease == self.id
        assert side in {"base", "target", "fallback"} and database_id
        self.completed += 1


FIXTURE_WRITER = """
import fcntl, json, sqlite3, sys
from pathlib import Path

root, database, writer, event, hold = sys.argv[1:]
root = Path(root)
marker = root / (writer + ".active")
with (root / "admission.lock").open("rb") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    if (root / "retained-fence.json").exists():
        print("retry" if writer == "fixture-web" else "deferred")
        sys.exit(75)
    marker.touch(exist_ok=False)
try:
    if hold == "queued":
        print("admitted-not-running", flush=True)
        sys.stdin.read()
    with sqlite3.connect(database) as db:
        db.execute("BEGIN IMMEDIATE")
        if hold == "yes":
            print("in-flight", flush=True)
            sys.stdin.read()
        db.execute("INSERT OR IGNORE INTO fixture_events VALUES (?, ?)", (writer, event))
    print("accepted")
finally:
    marker.unlink()
"""


class ProcessWriterFence:
    """Persistent admission model for subprocess fixtures, not an OS controller."""

    def __init__(self, root, database):
        self.root = root
        self.database = database
        self.lock = root / "admission.lock"
        self.lock.touch(mode=0o600)
        self.state = root / "retained-fence.json"
        self.scheduler = root / "timer.fixture"
        if not self.scheduler.exists():
            self.scheduler.write_bytes(b"enabled; every five minutes\n")

    def acquire_fence(self, manifest_sha, inventory):
        expected = {"manifest": manifest_sha, "writers": sorted(inventory.values()), "verified": False}
        with self.lock.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if self.state.exists():
                current = json.loads(self.state.read_bytes())
                if {**current, "verified": False} != expected:
                    raise ReleaseError("original fixture fence required")
            else:
                replace(self.state, json_bytes(expected), 0o600)
        return manifest_sha

    def observe(self, lease):
        state = json.loads(self.state.read_bytes())
        if state["manifest"] != lease:
            raise ReleaseError("original fixture fence required")
        return [WriterObservation(writer, "active" if (self.root / f"{writer}.active").exists() else "drained", True)
                for writer in state["writers"]]

    def mark_verified(self, lease, side, database_id):
        state = json.loads(self.state.read_bytes())
        if state["manifest"] != lease or not database_id or side not in {"base", "target", "fallback"}:
            raise ReleaseError("cannot record a verified release")
        replace(self.state, json_bytes({**state, "verified": True}), 0o600)

    def reopen(self, *, approved, journal):
        with self.lock.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            state = json.loads(self.state.read_bytes())
            if not approved or not state["verified"] or journal.exists():
                raise ReleaseError("admission cannot reopen without explicit verification")
            self.state.unlink()

    def command(self, writer, event, *, hold=False):
        return [sys.executable, "-B", "-c", FIXTURE_WRITER, str(self.root), str(self.database), writer,
                event, "yes" if hold else "no"]

    def attempt(self, writer, event, expected):
        result = subprocess.run(self.command(writer, event), capture_output=True, text=True, timeout=12)
        if result.returncode != expected:
            raise AssertionError(f"writer outcome was {result.returncode}: {result.stderr}")
        return result.stdout.strip()

    @contextmanager
    def start_writer(self, writer, event, phase="yes"):
        """Wait for a known fixture phase and always reap the owned subprocess."""
        command = self.command(writer, event, hold=True)
        command[-1] = phase
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as running:
            try:
                ready = "in-flight" if phase == "yes" else "admitted-not-running"
                with DefaultSelector() as selector:
                    selector.register(running.stdout, EVENT_READ)
                    if not selector.select(timeout=12) or running.stdout.readline().strip() != ready:
                        raise AssertionError("fixture writer never reached the expected phase")
                yield
            finally:
                # EOF lets the fixture finish normally, even after an assertion.
                try:
                    stdout, stderr = running.communicate(input="", timeout=12)
                except subprocess.TimeoutExpired:
                    running.kill()
                    running.communicate()
                    raise
                if running.returncode or stdout.strip() != "accepted":
                    raise AssertionError(f"fixture writer did not finish: {stderr}")


class FixtureIngress(BaseHTTPRequestHandler):
    """Exercise HTTP wire responses in memory; no sockets, Caddy or provider."""

    def setup(self):
        self.rfile, self.wfile = self.request

    def finish(self):
        self.wfile.flush()

    def log_message(self, *_args):
        pass

    def dispatch(self):
        fence, writer, event = self.client_address
        if fence.state.exists():
            status, headers = 503, {"Retry-After": "120", "Cache-Control": "no-store"}
        elif self.command == "POST":
            fence.attempt(writer, event, 0)
            status, headers = 204, {}
        else:
            status, headers = 200, {}
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()

    do_GET = do_POST = dispatch

    @classmethod
    def request_bytes(cls, fence, writer, method, path, event):
        incoming = BytesIO(f"{method} {path} HTTP/1.0\r\nHost: fixture.invalid\r\n\r\n".encode())
        outgoing = BytesIO()
        cls((incoming, outgoing), (fence, writer, event), None)
        return outgoing.getvalue()

SYNTHETIC_RECORDS = """
import json
from datetime import timedelta
import django
django.setup()
from django.contrib.auth import get_user_model
from django.utils import timezone
from bookings.models import (
    BookingInquiry, BookableItem, BookingCategory, CustomerProfile, DamageDeposit, DepositStatus,
    Invoice, ReservationPaymentHold, SiteSettings,
)

operation = __import__("sys").argv[1]
email = "migration-fixture@example.invalid"
staff = get_user_model().objects.create_user("fixture-staff", is_staff=True) if operation == "seed-records" else get_user_model().objects.get(username="fixture-staff")
profile, _ = CustomerProfile.objects.get_or_create(user=staff, defaults={"name": "Fixture", "email": email})
stay, _ = BookableItem.objects.get_or_create(slug="fixture-stay", defaults={
    "name": "Synthetic stay", "category": BookingCategory.STAY, "is_active": True, "max_guests": 7,
})
date = timezone.localdate() + timedelta(days=21 if operation == "seed-records" else 28)
booking = BookingInquiry.objects.create(
    item=stay, user=staff, customer_profile=profile, guest_name="Fixture", email=email,
    check_in=date, check_out=date + timedelta(days=2), guests=2,
)
if operation == "post-migration-records":
    from bookings.reviewed_quotes import ReviewedQuoteService
    booking = ReviewedQuoteService.issue(
        booking, user=staff, stay_cents=17825, note="Synthetic reviewed terms",
        review_key=ReviewedQuoteService.review_key(booking, SiteSettings.current()),
    )
for model in (DamageDeposit, ReservationPaymentHold):
    model.objects.create(inquiry=booking, item=stay, guest_name="Fixture", email=email,
                         amount_cents=17825, status=DepositStatus.CHECKOUT_CREATED)
Invoice.objects.create(inquiry=booking, customer_profile=profile, recipient_name="Fixture",
                       recipient_email=email, total_cents=17825)
"""


def seed_sources(side, app, artifacts):
    for name, (content, mode) in artifacts.files[side].items():
        path = app / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        path.chmod(mode)


def records(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        return {
            name: db.execute(f"SELECT * FROM bookings_{name} ORDER BY id").fetchall()
            for name in ("bookinginquiry", "customerprofile", "damagedeposit", "reservationpaymenthold", "invoice")
        }


class MigrationRehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifacts = ReleaseArtifacts(ROOT)
        path = SCRATCH / "baseline"
        path.mkdir()
        cls.seeded = path / "airbnb_agent"
        seed_sources("base", cls.seeded, cls.artifacts)
        runtime = RehearsalRuntime(path, cls.seeded, "")
        runtime.spawn("seed")
        runtime.spawn("seed-records", code=SYNTHETIC_RECORDS)

    def setUp(self):
        item = tempfile.TemporaryDirectory(prefix="fixture-", dir=SCRATCH)
        self.addCleanup(item.cleanup)
        self.scratch = Path(item.name)
        self.app = self.scratch / "airbnb_agent"
        shutil.copytree(self.seeded, self.app)
        self.database = self.app / "db.sqlite3"
        self.schema = SQLiteMigrationState(self.database)
        self.gate = self.scratch / "writers.lock"
        self.gate.touch(mode=0o600)
        self.identity = self.app / MigrationTransaction.IDENTITY
        self.starting = records(self.database)
        self.protected = {}
        for name, data in ((".env", b"# synthetic runtime marker\n"), ("media/preserve", b"fixture media")):
            path = self.app / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            self.protected[path] = file_state(path)
        self.identity.write_bytes(json_bytes({"commit_sha": BASE, "release": "rehearsal/base"}))
        self.capture = self.make_backup("base")

    def tearDown(self):
        self.assertEqual({path: file_state(path) for path in self.protected}, self.protected)

    def make_backup(self, side):
        p = backup_fixture(self.app, self.artifacts.plan[f"{side}_sha"], self.artifacts.plan[f"{side}_tag"], private=True)
        return str(p)

    def tx(self, **options):
        return MigrationTransaction(self.artifacts, RehearsalRuntime(self.scratch, self.app, self.capture, **options))

    def assert_state(self, side, schema):
        tx = self.tx()
        tx.verify(side)
        self.assertEqual(json.loads(self.identity.read_text())["commit_sha"], self.artifacts.plan[f"{side}_sha"])
        self.assertEqual(self.schema.schema(self.schema.database_id()), schema)
        self.assertFalse(tx.journal.exists())

    def crash(self, checkpoint):
        result = subprocess.run(
            [sys.executable, "-B", __file__, str(ROOT), str(SCRATCH), str(self.scratch), self.capture, checkpoint],
            capture_output=True, timeout=75,
        )
        self.assertEqual(result.returncode, 85, result.stderr.decode())
        self.assertTrue(self.tx().journal.is_file())

    def test_forward_exact_bundle_and_rollback_preserve_post_migration_records(self):
        tx = self.tx()
        tx.run("forward")
        self.assert_state("target", "0034")
        upgraded = records(self.database)
        for table, rows in self.starting.items():
            if table == "bookinginquiry":
                self.assertEqual([row[:-1] for row in upgraded[table]], rows)
            else:
                self.assertEqual(upgraded[table], rows)
        tx.adapter.spawn("post-migration-records", code=SYNTHETIC_RECORDS)
        quote_state = records(self.database)
        self.assertTrue(any("Synthetic reviewed terms" in str(row[-1]) for row in quote_state["bookinginquiry"]))
        self.capture = self.make_backup("target")
        self.tx().run("rollback")
        self.assert_state("fallback", "0034")
        self.assertEqual(records(self.database), quote_state)
        self.capture = self.make_backup("fallback")
        self.tx().run("forward")
        self.assert_state("target", "0034")
        self.assertEqual(records(self.database), quote_state)

    def test_process_exit_before_migration_recovers_baseline(self):
        self.crash("before-migration")
        self.assertEqual(self.schema.schema(self.schema.database_id()), "0033")
        with self.assertRaisesRegex(ReleaseError, "requires recover"):
            self.tx().run("forward")
        self.tx().run("recover")
        self.assert_state("base", "0033")
        self.assertEqual(records(self.database), self.starting)

    def test_process_exit_after_migration_uses_compatible_fallback(self):
        self.crash("after-migration")
        self.assertEqual(self.schema.schema(self.schema.database_id()), "0034")
        upgraded = records(self.database)
        self.tx().run("recover")
        self.assert_state("fallback", "0034")
        self.assertEqual(records(self.database), upgraded)

    def test_process_exit_after_identity_write_is_idempotently_recoverable(self):
        self.crash("identity-written")
        self.assertEqual(json.loads(self.identity.read_text())["commit_sha"], CANDIDATE)
        self.tx().run("recover")
        self.assert_state("fallback", "0034")
        with self.assertRaisesRegex(ReleaseError, "no migration release to recover"):
            self.tx().run("recover")

    def test_failed_recovery_keeps_journal_and_retries_without_losing_records(self):
        self.crash("after-migration")
        upgraded = records(self.database)
        with self.assertRaisesRegex(ReleaseError, "failed health"):
            self.tx(failure="fallback-health").run("recover")
        self.assertTrue(self.tx().journal.is_file())
        self.assertEqual(records(self.database), upgraded)
        self.tx().run("recover")
        self.assert_state("fallback", "0034")
        self.assertEqual(records(self.database), upgraded)

    def test_recovery_cannot_use_another_release_plan(self):
        self.crash("after-migration")
        tx = self.tx()
        saved = tx.journal.read_bytes()
        record = json.loads(saved)
        record["plan_sha256"] = "0" * 64
        tx.journal.write_bytes(json_bytes(record))
        with self.assertRaisesRegex(ReleaseError, "original migration plan"):
            tx.run("recover")
        self.assertTrue(tx.journal.exists())
        tx.journal.write_bytes(saved)
        self.tx().run("recover")
        self.assert_state("fallback", "0034")

    def test_recovery_cannot_silently_operate_on_a_replaced_sqlite_file(self):
        self.crash("after-migration")
        old_database = self.scratch / "renamed-fixture.sqlite3"
        self.database.rename(old_database)
        shutil.copyfile(old_database, self.database)
        with self.assertRaisesRegex(ReleaseError, "file identity changed"):
            self.tx().run("recover")
        self.assertTrue(self.tx().journal.exists())
        old_database.replace(self.database)
        self.tx().run("recover")
        self.assert_state("fallback", "0034")

    def test_writer_gate_rejects_ongoing_coordinated_writer(self):
        with self.tx().adapter.quiesced():
            with self.assertRaisesRegex(ReleaseError, "writers are not quiesced"):
                self.tx().run("forward")
        self.assert_state("base", "0033")

    def test_orphaned_migration_child_retains_writer_gate(self):
        # Use a real child with the same inherited descriptor used by Django.
        command = """
import fcntl, os, subprocess, sys
fd = os.open(sys.argv[1], os.O_RDWR)
fcntl.flock(fd, fcntl.LOCK_EX)
with subprocess.Popen([sys.executable, "-c", "import sys; print('ready', flush=True); sys.stdin.read()"],
                      pass_fds=(fd,)) as child:
    os._exit(0)
"""
        with subprocess.Popen(
            [sys.executable, "-B", "-c", command, str(self.gate)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        ) as parent:
            self.assertEqual(parent.stdout.readline().strip(), "ready")
            self.assertEqual(parent.wait(timeout=10), 0)
            with self.assertRaisesRegex(ReleaseError, "writers are not quiesced"):
                self.tx().run("forward")
            parent.stdin.close()
            self.assertEqual(parent.stdout.read(), "")
        self.assert_state("base", "0033")

    def test_sqlite_active_writer_rejects_even_with_free_coordinator(self):
        with closing(sqlite3.connect(self.database)) as writer:
            writer.execute("BEGIN IMMEDIATE")
            with self.assertRaisesRegex(ReleaseError, "SQLite is busy"):
                self.tx().run("forward")
        self.assert_state("base", "0033")

    def test_exact_schema_and_reviewed_artifact_gate(self):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("INSERT INTO django_migrations(app, name, applied) VALUES ('bookings', '9999_fixture', '2026-01-01')")
        with self.assertRaisesRegex(ReleaseError, "isolated Django plan failed"):
            self.tx().run("forward")
        self.assert_state("base", "0033")
        path = self.app / "bookings/models.py"
        path.write_bytes(path.read_bytes() + b"\n# unexpected fixture mutation\n")
        with self.assertRaisesRegex(ReleaseError, "unexpected source"):
            self.tx().run("forward")

    def test_pair_of_migration_history_and_columns_must_agree(self):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("ALTER TABLE bookings_bookinginquiry ADD COLUMN reviewed_quote TEXT")
        with self.assertRaisesRegex(ReleaseError, "quote column disagree"):
            self.tx().run("forward")
        self.assertFalse(self.tx().journal.exists())

    def test_missing_and_mismatched_backups_stop_before_migration(self):
        path = Path(self.capture)
        receipt = json.loads(path.read_bytes())
        receipt["sha256"] = "0" * 64
        path.write_bytes(json_bytes(receipt))
        with self.assertRaisesRegex(ReleaseError, "backup digest"):
            self.tx().run("forward")
        self.capture = str(path.with_name("missing-fixture.json"))
        with self.assertRaises(FileNotFoundError):
            self.tx().run("forward")
        self.assert_state("base", "0033")

    def test_static_or_startup_failure_recovers_without_unsafe_commands(self):
        for failure in ("static", "target-health"):
            with self.subTest(failure=failure):
                if failure == "target-health":
                    self.capture = self.make_backup("fallback")
                calls = []
                tx = self.tx(failure=failure)
                original = tx.adapter.spawn

                def trace(operation, **kwargs):
                    calls.append(operation)
                    return original(operation, **kwargs)

                with patch.object(tx.adapter, "spawn", side_effect=trace):
                    with self.assertRaisesRegex(ReleaseError, "failed health|static collection"):
                        tx.run("forward")
                self.assert_state("fallback", "0034")
                self.assertEqual(calls, ["plan", "migrate", "plan", "prepare", "health"] if failure == "static"
                                 else ["plan", "prepare", "plan", "prepare", "health"])

    def operational(self, *, failure=None):
        manifest = OperationalManifest.parse(json_bytes(fixture_manifest()))
        artifacts = ReleaseArtifacts(ROOT, manifest)
        fence = MockWriterFence(manifest)
        capture = backup_fixture(self.app, BASE, manifest.tags[0])
        self.identity.write_bytes(json_bytes({"commit_sha": BASE, "release": manifest.tags[0]}))
        runtime = RehearsalRuntime(self.scratch, self.app, str(capture), failure=failure)
        adapter = OperationalAdapter(manifest, runtime, fence)
        return MigrationTransaction(artifacts, adapter), fence

    def test_operational_manifest_has_scope_and_artifact_identity(self):
        config = fixture_manifest()
        with (patch("migration_operational_contract.git", return_value=json_bytes(config)) as git,
              patch("migration_operational_contract.resolve_tag", side_effect=[BASE, CANDIDATE, FALLBACK])):
            manifest = OperationalManifest.load(ROOT, "2" * 40, "docs/releases/fixture.json")
            git.assert_called_once_with(ROOT, "show", f"{'2' * 40}:docs/releases/fixture.json")
        artifacts = ReleaseArtifacts(ROOT, manifest)
        self.assertEqual(artifacts.plan["manifest_sha256"], manifest.checksum)
        self.assertEqual(artifacts.plan["target_sha"], CANDIDATE)
        with (patch("migration_operational_contract.git", return_value=json_bytes(config)),
              patch("migration_operational_contract.resolve_tag", return_value=CANDIDATE)):
            with self.assertRaisesRegex(ReleaseError, "tag does not match"):
                OperationalManifest.load(ROOT, "2" * 40, "docs/releases/fixture.json")
        config["writers"].pop("scheduled_payments")
        with self.assertRaisesRegex(ReleaseError, "invalid operational"):
            OperationalManifest.parse(json_bytes(config))

    def test_contract_rejects_missing_active_unknown_or_unfenced_writers(self):
        tx, fence = self.operational()
        inventory = fence.observations
        for label, seen in (
            ("missing", inventory[:-1]),
            ("unknown writer", [*inventory, WriterObservation("extra-fixture", "drained", True)]),
            ("active", [*inventory[:-1], WriterObservation(inventory[-1].writer, "active", False)]),
            ("unknown", [*inventory[:-1], WriterObservation(inventory[-1].writer, "unknown", True)]),
            ("unfenced", [*inventory[:-1], WriterObservation(inventory[-1].writer, "drained", False)]),
        ):
            with self.subTest(label=label):
                fence.observations = seen
                with self.assertRaisesRegex(ReleaseError, "retained admission fence"):
                    tx.run("forward")
                self.assertFalse(tx.journal.exists())
                self.assertEqual(self.schema.schema(self.schema.database_id()), "0033")
                self.assertTrue(fence.active)
                self.assertEqual(fence.completed, 0)

    def test_operational_rechecks_fence_before_activation(self):
        tx, fence = self.operational()
        first = list(fence.observations)
        observations = iter([first] * 4)
        with patch.object(fence, "observe", side_effect=lambda lease: next(observations, [])):
            with self.assertRaisesRegex(ReleaseError, "retained admission fence"):
                tx.run("forward")
        self.assertTrue(tx.journal.exists())
        self.assertTrue(fence.active)
        self.assertEqual(fence.completed, 0)

    def test_operational_unknown_post_migration_failure_requires_scoped_recovery(self):
        tx, fence = self.operational(failure="target-health")
        with self.assertRaisesRegex(ReleaseError, "fix forward"):
            tx.run("forward")
        self.assertTrue(tx.journal.exists())
        self.assertTrue(fence.active)
        tx.verify("target")
        self.assertEqual(self.schema.schema(self.schema.database_id()), "0034")
        written = records(self.database)
        tx.adapter.failure_scope = "booking.quote_checkout"
        with self.assertRaisesRegex(ReleaseError, "fix forward"):
            tx.run("recover")
        tx.adapter.failure_scope = "ops.deposits.receipt_availability"
        fence.id = "another-fence"
        with self.assertRaisesRegex(ReleaseError, "original retained writer fence"):
            tx.run("recover")
        fence.id = "fixture-retained-admission"
        tx.run("recover")
        tx.verify("fallback")
        self.assertEqual(records(self.database), written)
        self.assertEqual(self.schema.schema(self.schema.database_id()), "0034")
        self.assertFalse(tx.journal.exists())
        self.assertTrue(fence.active)  # No reopening of admission in this local contract.
        self.assertEqual(fence.completed, 1)

    def test_operational_identity_write_can_recover_with_same_retained_fence(self):
        tx, fence = self.operational()
        def interrupt(label):
            if label == "identity-written":
                raise KeyboardInterrupt

        with patch.object(tx.adapter.runtime, "checkpoint", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                tx.run("forward")
        self.assertTrue(fence.active)
        self.assertTrue(tx.journal.exists())
        self.assertEqual(fence.completed, 0)
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], CANDIDATE)
        tx.adapter.failure_scope = "ops.deposits.receipt_availability"
        tx.run("recover")
        tx.verify("fallback")
        self.assertTrue(fence.active)
        self.assertFalse(tx.journal.exists())
        self.assertEqual(fence.completed, 1)

    def test_process_writer_drain_retains_admission_through_recovery_and_verified_replay(self):
        manifest = OperationalManifest.parse(json_bytes(fixture_manifest()))
        artifacts = ReleaseArtifacts(ROOT, manifest)
        fence = ProcessWriterFence(self.scratch, self.database)
        scheduler_before = fence.scheduler.read_bytes()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("CREATE TABLE fixture_events (writer TEXT, event TEXT, PRIMARY KEY (writer, event))")
        self.identity.write_bytes(json_bytes({"commit_sha": BASE, "release": manifest.tags[0]}))
        web, payment, manual = (manifest.writers[name] for name in ("web", "scheduled_payments", "manual_and_external"))

        def transaction(adapter, *, scope=None):
            # The fresh fixture backup comes after verified drain, not while a writer is active.
            capture = self.capture
            runtime = RehearsalRuntime(self.scratch, self.app, str(capture))
            return MigrationTransaction(artifacts, OperationalAdapter(manifest, runtime, adapter, failure_scope=scope))

        with fence.start_writer(web, "existing"):
            tx = transaction(fence)
            with self.assertRaisesRegex(ReleaseError, "retained admission fence"):
                tx.run("forward")
            self.assertFalse(tx.journal.exists())
            self.assert_maintenance(fence, web)
            self.assertEqual(fence.attempt(payment, "scheduled", 75), "deferred")
            self.assertEqual(fence.attempt(manual, "manual", 75), "deferred")

        self.capture = backup_fixture(self.app, BASE, manifest.tags[0], private=True)
        tx = transaction(fence)
        def interrupt(label):
            if label == "after-migration":
                raise KeyboardInterrupt

        with patch.object(tx.adapter.runtime, "checkpoint", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                tx.run("forward")
        resumed_fence = ProcessWriterFence(self.scratch, self.database)
        self.assertTrue(tx.journal.exists())
        self.assertTrue(resumed_fence.state.exists())
        self.assertEqual(resumed_fence.attempt(payment, "scheduled", 75), "deferred")
        with self.assertRaisesRegex(ReleaseError, "cannot reopen"):
            resumed_fence.reopen(approved=True, journal=tx.journal)
        resumed = transaction(resumed_fence, scope="ops.deposits.receipt_availability")
        resumed.run("recover")
        resumed.verify("fallback")
        self.assertEqual(self.schema.schema(self.schema.database_id()), "0034")
        self.assert_maintenance(resumed_fence, web)
        with self.assertRaisesRegex(ReleaseError, "cannot reopen"):
            resumed_fence.reopen(approved=False, journal=resumed.journal)
        resumed_fence.reopen(approved=True, journal=resumed.journal)
        for _ in range(2):
            response = FixtureIngress.request_bytes(resumed_fence, web, "POST", "/stripe/webhook/", "callback")
            self.assertTrue(response.startswith(b"HTTP/1.0 204 "))
        response = FixtureIngress.request_bytes(resumed_fence, web, "GET", "/", "unused")
        self.assertTrue(response.startswith(b"HTTP/1.0 200 "))
        for writer, event in ((payment, "scheduled"), (manual, "manual")) * 2:
            self.assertEqual(resumed_fence.attempt(writer, event, 0), "accepted")
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(set(db.execute("SELECT writer,event FROM fixture_events")),
                             {(web, "existing"), (web, "callback"), (payment, "scheduled"), (manual, "manual")})
        self.assertEqual(resumed_fence.scheduler.read_bytes(), scheduler_before)

    def assert_maintenance(self, fence, writer):
        for method, path in (("GET", "/"), ("POST", "/inquiry"), ("POST", "/stripe/webhook/")):
            response = FixtureIngress.request_bytes(fence, writer, method, path, "callback")
            self.assertTrue(response.startswith(b"HTTP/1.0 503 "))
            self.assertIn(b"\r\nRetry-After: 120\r\n", response)
            self.assertIn(b"\r\nCache-Control: no-store\r\n", response)

    def test_payment_fence_waits_for_admitted_and_running_jobs_before_forward(self):
        for phase in ("queued", "yes"):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory(dir=self.scratch) as directory:
                manifest = OperationalManifest.parse(json_bytes(fixture_manifest()))
                fence = ProcessWriterFence(Path(directory), self.database)
                timer_before = fence.scheduler.read_bytes()
                web, payment = (manifest.writers[name] for name in ("web", "scheduled_payments"))
                runtime = RehearsalRuntime(self.scratch, self.app, str(self.capture))
                transaction = MigrationTransaction(
                    ReleaseArtifacts(ROOT, manifest), OperationalAdapter(manifest, runtime, fence))
                with closing(sqlite3.connect(self.database)) as db, db:
                    db.execute("CREATE TABLE IF NOT EXISTS fixture_events "
                               "(writer TEXT, event TEXT, PRIMARY KEY (writer, event))")
                with fence.start_writer(payment, phase, phase=phase):
                    with self.assertRaisesRegex(ReleaseError, "retained admission fence"):
                        transaction.run("forward")
                    self.assertFalse(transaction.journal.exists())
                    self.assert_maintenance(fence, web)
                    self.assertEqual(fence.attempt(payment, "next-tick", 75), "deferred")
                self.assertEqual(fence.attempt(payment, "next-tick", 75), "deferred")
                with closing(sqlite3.connect(self.database)) as db:
                    self.assertEqual(list(db.execute("SELECT event FROM fixture_events WHERE event = ?", (phase,))),
                                     [(phase,)])
                    self.assertEqual(list(db.execute("SELECT event FROM fixture_events WHERE event = 'next-tick'")), [])
                self.assertEqual(fence.scheduler.read_bytes(), timer_before)


if __name__ == "__main__":
    ROOT = Path(sys.argv[1]).resolve()
    SCRATCH = Path(sys.argv[2]).resolve()
    verify_sandbox(SCRATCH, ROOT)
    if len(sys.argv) == 6:
        _, _, _, fixture, capture, checkpoint = sys.argv
        path = Path(fixture)
        if path.parent != SCRATCH or not path.name.startswith("fixture-") or path.resolve() != path:
            raise SystemExit("fixture must be inside the rehearsal sandbox")
        adapter = RehearsalRuntime(path, path / "airbnb_agent", capture, interrupt=checkpoint)
        MigrationTransaction(ReleaseArtifacts(ROOT), adapter).run("forward")
        raise SystemExit("expected interruption was not triggered")
    if len(sys.argv) != 3:
        raise SystemExit("migration rehearsal does not accept a runtime target")
    unittest.main(argv=[sys.argv[0]], verbosity=2)
