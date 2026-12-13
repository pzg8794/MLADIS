"""Offline tests for the release controller, durable transaction and service adapters."""

import fcntl
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import secrets
from select import select
import signal
import shutil
import socket
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
from time import monotonic
import unittest
from unittest.mock import patch

import code_only_release as controller
import code_only_transaction as transaction_module
from code_only_runtime import (
    PROBE, STATIC_DIR, FencedSystemd, LocalCheckout, LocalGunicorn, Runtime, Systemd, WriterSupervisor,
    inspect_backup_archive, verify_backup_receipt,
)
from code_only_transaction import (
    AGENT_PROMPT_BASE_TAG, AGENT_PROMPT_PROFILE, FenceLost, ReleaseError, Transaction, digest, encoded, file_state, json_bytes,
    remove, replace,
)

BASE = "1" * 40
TARGET = "2" * 40
FIRST = "bookings/agent_faq.py"
SECOND = "bookings/agent_inquiry_guidance.py"
ENV = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}


def _fixture_logical_snapshot(database, *, timeout=1, on_pinned=None):
    """Diagnostic only: compare snapshots of ordinary SQLite tables in a disposable fixture."""
    deadline = monotonic() + timeout

    def check_time():
        if monotonic() >= deadline:
            raise ReleaseError("SQLite diagnostic ran out of time")

    def quote(name):
        return '"' + name.replace('"', '""') + '"'

    def typed(value):
        if isinstance(value, bytes):
            return ["blob", value.hex()]
        if isinstance(value, float):
            return ["real", value.hex()]
        return [type(value).__name__, value]

    try:
        with (
            closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=0)) as source,
            closing(sqlite3.connect(":memory:")) as copy,
        ):
            source.execute("PRAGMA query_only=ON")
            source.execute("BEGIN")
            source.execute("SELECT name FROM main.sqlite_schema").fetchone()
            if on_pinned:
                on_pinned()
            source.backup(copy, pages=32, sleep=0, progress=lambda *_: check_time())
            source.rollback()
            copy.set_progress_handler(lambda: int(monotonic() >= deadline), 1000)
            if copy.execute("PRAGMA main.integrity_check").fetchall() != [("ok",)]:
                raise ReleaseError("SQLite diagnostic integrity check failed")
            if copy.execute("PRAGMA main.foreign_key_check").fetchone() is not None:
                raise ReleaseError("SQLite diagnostic foreign key check failed")
            schema = list(copy.execute(
                "SELECT type, name, tbl_name, sql FROM main.sqlite_schema ORDER BY type, name"
            ))
            headers = [copy.execute(f"PRAGMA main.{name}").fetchone()[0]
                       for name in ("application_id", "user_version", "encoding")]
            tables = {}
            for _, name, table_type, _, without_rowid, _ in copy.execute("PRAGMA main.table_list"):
                check_time()
                if table_type == "view" or name in {"sqlite_schema", "sqlite_temp_schema"}:
                    continue
                if table_type != "table":
                    raise ReleaseError("SQLite diagnostic does not support virtual or shadow tables")
                columns = [row[1] for row in copy.execute(f"PRAGMA main.table_xinfo({quote(name)})")]
                selected = [quote(c) for c in columns]
                if not without_rowid:
                    rowid = next((key for key in ("rowid", "_rowid_", "oid")
                                  if key not in {col.lower() for col in columns}), None)
                    if rowid is None:
                        raise ReleaseError("SQLite diagnostic cannot identify rowids")
                    selected.insert(0, rowid)
                rows = []
                for row in copy.execute(f'SELECT {", ".join(selected)} FROM main.{quote(name)}'):
                    check_time()
                    rows.append(digest(json_bytes([typed(value) for value in row])))
                tables[name] = (len(rows), digest(json_bytes(sorted(rows))))
            check_time()
            return {"schema": digest(json_bytes([headers, schema])), "tables": tables}
    except sqlite3.Error as error:
        # Never treat a missing, locked or corrupt snapshot as evidence of equality.
        raise ReleaseError("SQLite diagnostic could not take a trustworthy snapshot") from error


class SQLitePreservationDiagnostics(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="sqlite-preservation-")
        self.addCleanup(scratch.cleanup)
        self.database = Path(scratch.name).resolve() / "db.sqlite3"
        self.writer = sqlite3.connect(self.database)
        self.addCleanup(self.writer.close)
        self.writer.executescript(
            "CREATE TABLE reservations (id INTEGER PRIMARY KEY, state TEXT);"
            "INSERT INTO reservations VALUES (1, 'requested');"
            "CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT, note TEXT);"
        )

    def snapshot(self, **kwargs):
        return _fixture_logical_snapshot(self.database, **kwargs)

    def wal(self):
        self.assertEqual(self.writer.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        self.writer.execute("PRAGMA wal_autocheckpoint=0")

    def insert_event(self):
        with self.writer:
            self.writer.execute("INSERT INTO events(note) VALUES ('synthetic background commit')")

    def raw(self):
        return hashlib.sha256(self.database.read_bytes()).hexdigest()

    def test_page_size_and_vacuum_change_bytes_without_logical_change(self):
        original = self.snapshot()
        raw_before = self.raw()
        original_size = self.writer.execute("PRAGMA page_size").fetchone()[0]
        size = 4096 if original_size != 4096 else 8192
        self.writer.execute(f"PRAGMA page_size={size}")
        self.writer.execute("VACUUM")
        self.assertNotEqual(self.raw(), raw_before)
        self.assertEqual(self.snapshot(), original)

    def test_wal_commit_changes_rows_before_main_file_and_checkpoint_only_changes_bytes(self):
        self.wal()
        original = self.snapshot()
        raw_before = self.raw()
        self.insert_event()
        committed = self.snapshot()
        self.assertEqual(self.raw(), raw_before)
        self.assertNotEqual(committed["tables"]["events"], original["tables"]["events"])
        self.assertEqual(committed["tables"]["reservations"], original["tables"]["reservations"])
        self.assertEqual(committed["schema"], original["schema"])
        wal = self.database.with_suffix(".sqlite3-wal")
        self.assertGreater(wal.stat().st_size, 0)
        self.assertEqual(self.writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone(), (0, 0, 0))
        self.assertNotEqual(self.raw(), raw_before)
        self.assertEqual(wal.stat().st_size, 0)
        self.assertEqual(self.snapshot(), committed)

    def test_writer_commits_during_pinned_snapshot_but_cannot_change_that_view(self):
        self.wal()
        original = self.snapshot()

        def commit_other_connection():
            with closing(sqlite3.connect(self.database, timeout=0)) as other, other:
                other.execute("INSERT INTO events(note) VALUES ('known fixture writer')")

        self.assertEqual(self.snapshot(on_pinned=commit_other_connection), original)
        self.assertNotEqual(self.snapshot(), original)

    def test_same_committed_delta_does_not_identify_writer(self):
        self.wal()
        original = self.snapshot()
        alternate = self.database.with_name("alternate.sqlite3")
        with closing(sqlite3.connect(alternate)) as other:
            self.writer.backup(other)
        self.insert_event()  # The known fixture background actor.
        with closing(sqlite3.connect(alternate)) as other, other:
            # The same SQL could also be reached from the release or new worker.
            other.execute("INSERT INTO events(note) VALUES ('synthetic background commit')")
        self.assertNotEqual(self.snapshot(), original)
        self.assertEqual(self.snapshot(), _fixture_logical_snapshot(alternate))

    def test_unauthorized_same_count_row_edit_and_schema_edit_are_detectable(self):
        original = self.snapshot()
        with self.writer:
            self.writer.execute("UPDATE reservations SET state='confirmed' WHERE id=1")
        mutated = self.snapshot()
        self.assertEqual(mutated["schema"], original["schema"])
        self.assertEqual(mutated["tables"]["reservations"][0], original["tables"]["reservations"][0])
        self.assertNotEqual(mutated["tables"]["reservations"][1], original["tables"]["reservations"][1])
        self.writer.execute("CREATE INDEX reservation_state ON reservations(state)")
        schema_changed = self.snapshot()
        self.assertNotEqual(schema_changed["schema"], mutated["schema"])
        self.assertEqual(schema_changed["tables"], mutated["tables"])

    def test_typed_values_duplicate_rows_and_without_rowid_keys(self):
        self.writer.executescript(
            'CREATE TABLE "by key" (unit TEXT, day TEXT, value, PRIMARY KEY(unit, day)) WITHOUT ROWID;'
            'INSERT INTO "by key" VALUES (\'G-101\', \'2026-12-12\', 1);'
            "CREATE TABLE duplicates (value);"
            "INSERT INTO duplicates VALUES (X'31'), ('1'), ('1');"
        )
        original = self.snapshot()
        with self.writer:
            self.writer.execute('UPDATE "by key" SET value=1.0')
            self.writer.execute("DELETE FROM duplicates WHERE rowid=3")
        updated = self.snapshot()
        self.assertNotEqual(updated["tables"]["by key"], original["tables"]["by key"])
        self.assertEqual(updated["tables"]["duplicates"][0], 2)
        self.assertNotEqual(updated["tables"]["duplicates"], original["tables"]["duplicates"])

    def test_committed_transient_edit_is_not_visible_to_endpoint_comparison(self):
        self.wal()
        original = self.snapshot()
        with closing(sqlite3.connect(self.database.as_uri() + "?mode=ro", uri=True)) as observer:
            before = observer.execute("PRAGMA data_version").fetchone()
            with self.writer:
                self.writer.execute("UPDATE reservations SET state='confirmed'")
            self.assertNotEqual(self.snapshot(), original)
            with self.writer:
                self.writer.execute("UPDATE reservations SET state='requested'")
            self.assertNotEqual(observer.execute("PRAGMA data_version").fetchone(), before)
        self.assertEqual(self.snapshot(), original)

    def test_writer_exclusion_can_cover_snapshots_but_blocks_background_commits(self):
        self.wal()
        original = self.snapshot()
        self.writer.execute("BEGIN IMMEDIATE")
        try:
            with closing(sqlite3.connect(self.database, timeout=0)) as other:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    other.execute("BEGIN IMMEDIATE")
            self.assertEqual(self.snapshot(), original)
        finally:
            self.writer.rollback()
        self.insert_event()
        self.assertNotEqual(self.snapshot(), original)

    def test_corrupt_missing_locked_and_timed_out_snapshots_never_return_evidence(self):
        corrupt = self.database.with_name("corrupt.sqlite3")
        corrupt.write_bytes(b"not SQLite" * 1000)
        for path in (corrupt, self.database.with_name("missing.sqlite3")):
            with self.subTest(path=path.name), self.assertRaisesRegex(ReleaseError, "trustworthy snapshot"):
                _fixture_logical_snapshot(path)
        self.writer.execute("BEGIN EXCLUSIVE")
        try:
            with self.assertRaisesRegex(ReleaseError, "trustworthy snapshot"):
                self.snapshot()
        finally:
            self.writer.rollback()
        with self.assertRaisesRegex(ReleaseError, "ran out of time"):
            self.snapshot(timeout=0)

    def test_corrupt_table_page_with_valid_sqlite_header_is_not_comparable(self):
        page_number = self.writer.execute(
            "SELECT rootpage FROM sqlite_schema WHERE name='reservations'"
        ).fetchone()[0]
        page_size = self.writer.execute("PRAGMA page_size").fetchone()[0]
        damaged = self.database.with_name("damaged-table.sqlite3")
        shutil.copyfile(self.database, damaged)
        with damaged.open("r+b") as file:
            file.seek((page_number - 1) * page_size)
            file.write(b"\0")
        self.assertTrue(damaged.read_bytes().startswith(b"SQLite format 3\0"))
        with self.assertRaisesRegex(ReleaseError, "integrity check failed|trustworthy snapshot"):
            _fixture_logical_snapshot(damaged)

    def test_foreign_key_violations_and_virtual_tables_are_not_comparable(self):
        self.writer.executescript(
            "CREATE TABLE child (reservation_id INT REFERENCES reservations(id));"
            "INSERT INTO child VALUES (99);"
        )
        with self.assertRaisesRegex(ReleaseError, "foreign key check"):
            self.snapshot()
        self.writer.executescript("DELETE FROM child; CREATE VIRTUAL TABLE boxes USING rtree(id, lo, hi);")
        with self.assertRaisesRegex(ReleaseError, "virtual or shadow tables"):
            self.snapshot()


def backup_fixture(app, sha, tag, *, stamp=None, manifest_sha=None, binding=None, db_source=None, media_source=None):
    parent = binding.backups if binding else app / "runtime_backups"
    db, media = (binding.db, binding.media) if binding else (app / "db.sqlite3", app / "media")
    parent.mkdir(exist_ok=True)
    archive = parent / "mladis-runtime-fixture.tar.gz"
    with tarfile.open(archive, "w:gz") as output:
        output.add(db_source or db, arcname="fixture/db.sqlite3")
        output.add(media_source or media, arcname="fixture/media")
        now = stamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        content = (
            f"created_at_utc={now}\napp_dir={app}\ndb_path={db}\n"
            f"media_dir={media}\ngit_commit={manifest_sha or sha}\n"
        ).encode()
        member = tarfile.TarInfo("fixture/manifest.txt")
        member.size = len(content)
        output.addfile(member, io.BytesIO(content))
    archive.chmod(0o600)
    receipt = parent / "fixture-receipt.json"
    receipt.write_bytes(json_bytes({
        "archive": archive.name, "sha256": digest(archive.read_bytes()),
        "bytes": archive.stat().st_size, "starting_sha": sha, "starting_tag": tag,
    }))
    receipt.chmod(0o600)
    return receipt


class FixtureWriterWindow:
    """Model a single-inode writer reservation plus durable cooperative admission."""

    def __init__(self, root):
        self.root = root
        self.db = root / "db.sqlite3"
        self.admission = root / "admission"
        self.slot = root / "writer-admission.lock"
        self.slot.touch(mode=0o600)
        self.publish(b"open")
        self.drained = None
        self.writer = None
        self.verified = False

    def publish(self, state):
        pending = self.admission.with_suffix(".tmp")
        with pending.open("xb") as gate:
            os.fchmod(gate.fileno(), 0o600)
            gate.write(state)
            gate.flush()
            os.fsync(gate.fileno())
        pending.replace(self.admission)
        fd = os.open(self.root, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def identity(self):
        info = self.db.lstat()
        return info.st_dev, info.st_ino

    def pause(self, *, inventory_complete):
        self.publish(b"closed")
        if not inventory_complete:
            raise ReleaseError("unmanaged writer coverage is incomplete")
        try:
            self.drained = self.slot.open("rb")
            fcntl.flock(self.drained, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.starting_identity = self.identity()
            self.writer = sqlite3.connect(self.db, timeout=0)
            self.writer.execute("BEGIN IMMEDIATE")
            self.check()
        except (OSError, sqlite3.Error, ReleaseError) as error:
            self.disconnect()
            raise ReleaseError("could not establish writer exclusion; admission stays closed") from error

    def check(self):
        if (self.writer is None or not self.writer.in_transaction
                or self.admission.read_bytes() != b"closed" or self.identity() != self.starting_identity):
            raise ReleaseError("writer exclusion proof was lost")

    def activate(self):
        self.check()
        (self.root / "fixture-activated").touch(exist_ok=False)

    def disconnect(self):
        if self.writer is not None:
            self.writer.close()
            self.writer = None
        if self.drained is not None:
            self.drained.close()
            self.drained = None
        self.verified = False

    def resume(self):
        if not self.verified:
            raise ReleaseError("verification is incomplete; admission stays closed")
        self.check()
        # Publish the grant while the cooperative writer slot is still exclusive.
        self.writer.rollback()
        self.publish(b"open")
        self.disconnect()


class SQLiteWriterExclusionFeasibility(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="sqlite-writer-exclusion-")
        self.addCleanup(scratch.cleanup)
        self.window = FixtureWriterWindow(Path(scratch.name).resolve())
        self.addCleanup(self.window.disconnect)
        with closing(sqlite3.connect(self.window.db)) as db, db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
            db.execute("CREATE TABLE writes (name TEXT PRIMARY KEY)")

    def actor(self, name, *, direct=False, stall=False):
        # Each process opens a separate SQLite connection to the same file.
        entry = """
import fcntl, sqlite3, sys
from pathlib import Path
root, name, direct, stall = sys.argv[1:]
root = Path(root)
with (root / "writer-admission.lock").open("rb") as slot:
    if direct == "False":
        if (root / "admission").read_bytes() != b"open":
            sys.exit(11)
        try:
            fcntl.flock(slot, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit(11)
        if (root / "admission").read_bytes() != b"open":
            sys.exit(11)
    db = sqlite3.connect(root / "db.sqlite3", timeout=0)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO writes VALUES (?)", (name,))
        if stall == "True":
            print("transaction open", flush=True)
            sys.stdin.readline()
        db.commit()
    except sqlite3.OperationalError as error:
        if getattr(error, "sqlite_errorcode", None) != sqlite3.SQLITE_BUSY:
            raise
        sys.exit(12)
    finally:
        db.close()
"""
        args = [sys.executable, "-B", "-c", entry, str(self.window.root), name, str(direct), str(stall)]
        if stall:
            return subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        return subprocess.run(args, capture_output=True, timeout=5).returncode

    def hold_actor(self, name, *, direct=False):
        actor = self.actor(name, direct=direct, stall=True)
        self.addCleanup(actor.__exit__, None, None, None)
        self.addCleanup(self.stop, actor)
        self.assertTrue(select([actor.stdout], [], [], 5)[0], "fixture actor did not open a transaction")
        self.assertEqual(actor.stdout.readline(), "transaction open\n")
        return actor

    @staticmethod
    def stop(actor):
        if actor.poll() is None:
            actor.kill()
            actor.wait(timeout=5)

    def rows(self):
        with closing(sqlite3.connect(self.window.db)) as db:
            return db.execute("SELECT name FROM writes ORDER BY name").fetchall()

    def test_two_writers_and_late_scheduler_are_denied_until_verified_resume(self):
        self.assertEqual(self.actor("web"), 0)
        self.assertEqual(self.actor("scheduler"), 0)
        self.window.pause(inventory_complete=True)
        original = _fixture_logical_snapshot(self.window.db)
        for name in ("web", "scheduler", "late-after-preflight"):
            self.assertEqual(self.actor(name), 11)
        self.assertEqual(self.actor("direct-same-inode", direct=True), 12)
        self.window.activate()
        self.assertEqual(_fixture_logical_snapshot(self.window.db), original)
        with self.assertRaisesRegex(ReleaseError, "verification is incomplete"):
            self.window.resume()
        self.window.verified = True
        self.window.resume()
        self.assertEqual(self.actor("resumed-scheduler"), 0)
        self.assertEqual(self.rows(), [("resumed-scheduler",), ("scheduler",), ("web",)])

    def test_stalled_admitted_transaction_keeps_gate_closed_until_drained(self):
        actor = self.hold_actor("admitted")
        with self.assertRaisesRegex(ReleaseError, "could not establish"):
            self.window.pause(inventory_complete=True)
        with self.assertRaisesRegex(ReleaseError, "proof was lost"):
            self.window.activate()
        self.assertFalse((self.window.root / "fixture-activated").exists())
        self.assertEqual(self.actor("scheduler-race"), 11)
        self.assertEqual(self.actor("independent-contender", direct=True), 12)
        self.assertEqual(self.rows(), [])
        actor.communicate("\n", timeout=5)
        self.assertEqual(actor.returncode, 0)
        self.window.pause(inventory_complete=True)
        self.window.check()
        self.assertEqual(self.rows(), [("admitted",)])

    def test_unmanaged_inflight_writer_or_incomplete_inventory_fail_closed(self):
        with self.assertRaisesRegex(ReleaseError, "unmanaged writer coverage"):
            self.window.pause(inventory_complete=False)
        self.assertEqual(self.actor("new-scheduled"), 11)
        actor = self.hold_actor("unmanaged", direct=True)
        with self.assertRaisesRegex(ReleaseError, "could not establish"):
            self.window.pause(inventory_complete=True)
        self.stop(actor)
        self.assertEqual(self.rows(), [])

    def test_checkpoint_cannot_complete_while_reservation_is_held(self):
        with closing(sqlite3.connect(self.window.db, timeout=0)) as db:
            db.execute("PRAGMA wal_autocheckpoint=0")
            with db:
                db.execute("INSERT INTO writes VALUES ('committed before pause')")
            wal = self.window.db.with_suffix(".sqlite3-wal")
            self.assertGreater(wal.stat().st_size, 0)
            self.window.pause(inventory_complete=True)
            original = _fixture_logical_snapshot(self.window.db)
            self.assertEqual(db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0], 1)
            self.assertGreater(wal.stat().st_size, 0)
            self.assertEqual(_fixture_logical_snapshot(self.window.db), original)
            self.window.verified = True
            self.window.resume()
            self.assertEqual(db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone(), (0, 0, 0))
            self.assertEqual(wal.stat().st_size, 0)
        self.assertEqual(_fixture_logical_snapshot(self.window.db), original)

    def test_release_recheck_rejects_inode_replacement_and_grant_drift(self):
        self.window.pause(inventory_complete=True)
        self.window.verified = True
        self.window.publish(b"open")
        with self.assertRaisesRegex(ReleaseError, "proof was lost"):
            self.window.resume()
        self.window.publish(b"closed")
        self.window.db.rename(self.window.db.with_name("old.sqlite3"))
        self.window.db.touch()
        with self.assertRaisesRegex(ReleaseError, "proof was lost"):
            self.window.activate()
        self.assertFalse((self.window.root / "fixture-activated").exists())
        with self.assertRaisesRegex(ReleaseError, "proof was lost"):
            self.window.resume()
        self.assertEqual(self.window.admission.read_bytes(), b"closed")

    def test_coordinator_kill_keeps_admission_closed_but_loses_engine_lock(self):
        self.window.publish(b"closed")
        script = (
            "import fcntl, sqlite3, sys; from pathlib import Path; r=Path(sys.argv[1]); "
            "slot=(r/'writer-admission.lock').open('rb'); fcntl.flock(slot,fcntl.LOCK_EX); "
            "db=sqlite3.connect(r/'db.sqlite3'); db.execute('BEGIN IMMEDIATE'); "
            "print('reserved',flush=True); sys.stdin.readline()"
        )
        actor = subprocess.Popen([sys.executable, "-B", "-c", script, str(self.window.root)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(actor.__exit__, None, None, None)
        self.addCleanup(self.stop, actor)
        self.assertTrue(select([actor.stdout], [], [], 5)[0], "coordinator did not hold the reservation")
        self.assertEqual(actor.stdout.readline(), "reserved\n")
        self.assertEqual(self.actor("direct-before-crash", direct=True), 12)
        self.stop(actor)
        self.assertEqual(self.actor("scheduler-after-crash"), 11)
        self.assertEqual(self.actor("unmanaged-after-crash", direct=True), 0)
        with self.assertRaisesRegex(ReleaseError, "verification is incomplete"):
            self.window.resume()
        self.assertEqual(self.rows(), [("unmanaged-after-crash",)])

    def test_resume_slot_blocks_cooperating_jobs_but_cannot_block_direct_access(self):
        self.window.pause(inventory_complete=True)
        self.window.verified = True
        publish = self.window.publish

        def between_release_and_open(grant):
            self.assertEqual(self.window.admission.read_bytes(), b"closed")
            self.assertEqual(self.actor("scheduled-before-open"), 11)
            self.assertEqual(self.actor("direct-between", direct=True), 0)
            publish(grant)
            self.assertEqual(self.actor("scheduled-after-open-before-unlock"), 11)

        # A cooperative fence cannot substitute for OS access controls.
        with patch.object(self.window, "publish", side_effect=between_release_and_open):
            self.window.resume()
        self.assertEqual(self.actor("scheduled-after-unlock"), 0)
        self.assertEqual(self.rows(), [("direct-between",), ("scheduled-after-unlock",)])

    def test_private_reads_work_but_hidden_health_writes_fail(self):
        self.window.pause(inventory_complete=True)
        with closing(sqlite3.connect(self.window.db.as_uri() + "?mode=ro", uri=True)) as reader:
            self.assertEqual(reader.execute("SELECT count(*) FROM writes").fetchone(), (0,))
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                reader.execute("INSERT INTO writes VALUES ('hidden lazy initialization')")
        self.assertEqual(self.actor("implicit-health-write", direct=True), 12)
        self.window.check()
        self.assertEqual(self.rows(), [])


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_ISOLATED_UID_FIXTURE") == "1",
    "requires explicit opt-in inside a disposable Linux guest with setuid/setgid capability",
)
class OSStorageSeparation(unittest.TestCase):
    """Use kernel DAC under synthetic UIDs, with root only as the fixture supervisor."""

    OPERATOR, WRITER, COORDINATOR, PROBE = range(61001, 61005)
    OPEN = b"mladis-writers-open-v1\n"
    CLOSED = b"fixture-closed:" + TARGET.encode() + b"\n"

    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="mladis-os-storage-")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.root.chmod(0o755)
        self.store = self.root / "storage"
        self.store.mkdir()
        self.control = self.root / "control"
        self.control.mkdir(mode=0o755)
        os.chown(self.control, self.COORDINATOR, self.COORDINATOR)
        self.grant = self.control / "admission"
        self.slot = self.root / "writer.lock"
        self.slot.touch(mode=0o644)
        self.db = self.store / "fixture.sqlite3"
        self.wal, self.shm = (Path(str(self.db) + suffix) for suffix in ("-wal", "-shm"))
        self.app = self.root / "app"
        self.app.mkdir(mode=0o755)
        self.source, self.asset = self.app / "source.py", self.app / "app.css"
        self.source.write_text("READY = True\n")
        self.asset.write_text("main { display: block; }\n")
        self.approved = (digest(self.source.read_bytes()), digest(self.asset.read_bytes()))
        self.journal = self.root / "pending"
        self.proof = self.root / "verified"
        self.supervised = self.root / "supervisor-open"
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE completed (name TEXT)")
        self.original = self.identity()
        self.permissions(frozen=False)
        self.publish(self.OPEN)
        replace(self.supervised, self.OPEN, 0o600)

    def identity(self):
        info = self.db.stat()
        return info.st_dev, info.st_ino, info.st_nlink

    def permissions(self, *, frozen):
        group = self.PROBE if frozen else self.WRITER
        # Never grant directory ownership: ancestor rename is checked by the kernel.
        os.chown(self.store, 0, group)
        os.chown(self.db, 0, group)
        self.store.chmod(0o750 if frozen else 0o2770)
        self.db.chmod(0o440 if frozen else 0o660)

    def actor(self, uid, code, *args, stream=False, pass_fds=()):
        options = dict(user=uid, group=uid, extra_groups=(), cwd="/", umask=0o077,
                       env={"PATH": "/usr/local/bin:/usr/bin:/bin"})
        identity_check = ("import os, sys\n"
                          "assert os.getuid() == os.geteuid() == os.getgid() == int(sys.argv.pop(1))\n"
                          "assert not os.getgroups()\n")
        cmd = [sys.executable, "-IB", "-c", identity_check + code, str(uid), *map(str, args)]
        if not stream:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=8, **options)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, pass_fds=pass_fds, **options)
        self.addCleanup(process.__exit__, None, None, None)
        self.addCleanup(SQLiteWriterExclusionFeasibility.stop, process)
        return process

    def publish(self, value, *, stall=False):
        code = """
from pathlib import Path
import tempfile
dest = Path(sys.argv[1])
fd, name = tempfile.mkstemp(dir=dest.parent)
with os.fdopen(fd, 'wb') as f:
    os.fchmod(f.fileno(), 0o644)
    f.write(bytes.fromhex(sys.argv[2]))
    f.flush()
    os.fsync(f.fileno())
os.replace(name, dest)
fd = os.open(dest.parent, os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
if sys.argv[3] == 'True':
    print('published', flush=True)
    sys.stdin.readline()
"""
        return self.actor(self.COORDINATOR, code, self.grant, value.hex(), stall, stream=stall)

    def grant_is(self, value):
        try:
            with os.fdopen(os.open(self.grant, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
                info = os.fstat(f.fileno())
                return (stat.S_ISREG(info.st_mode) and info.st_uid == self.COORDINATOR
                        and stat.S_IMODE(info.st_mode) == 0o644 and info.st_nlink == 1
                        and f.read(len(value) + 1) == value)
        except OSError:
            return False

    def locked(self):
        handle = self.slot.open("rb")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BlockingIOError as error:
            handle.close()
            raise ReleaseError("admitted writer still active") from error

    def start_writer(self, *, stall=False):
        with self.locked() as handle:
            if (not self.grant_is(self.OPEN) or self.journal.exists()
                    or file_state(self.supervised) != [digest(self.OPEN), 0o600]
                    or self.supervised.stat().st_uid != 0):
                raise ReleaseError("admission closed")
            code = """
from contextlib import closing
import fcntl, sqlite3
path, stall, inherited = sys.argv[1:]
fcntl.flock(int(inherited), fcntl.LOCK_EX | fcntl.LOCK_NB)
with closing(sqlite3.connect(path, timeout=0)) as db:
    assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    with db:
        db.execute("INSERT INTO completed VALUES ('reviewed fixture job')")
        if stall == 'True':
            print('transaction open', flush=True)
            assert sys.stdin.readline() == '\\n'
    assert db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone() == (0, 0, 0)
    # Keep this disposable readiness input self-contained without immutable=1.
    assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
"""
            return self.actor(self.WRITER, code, self.db, stall, handle.fileno(), stream=True,
                              pass_fds=(handle.fileno(),))

    def denied(self, uid, *, include_control=True):
        code = """
from contextlib import closing
from pathlib import Path
import sqlite3, tempfile
db, wal, shm, store, grant, alias = map(Path, sys.argv[1:7])
def deny(operation, *, absent=False):
    try:
        operation()
    except PermissionError:
        return
    except FileNotFoundError:
        if absent:
            return
        raise
    raise AssertionError("OS unexpectedly authorized storage mutation")
def edit(path):
    os.close(os.open(path, os.O_RDWR | os.O_CREAT, 0o600))
for path in (db, wal, shm, alias):
    deny(lambda: edit(path))
    absent = str(path) in sys.argv[8:]
    deny(path.unlink, absent=absent)
    deny(lambda: path.rename(store / "replacement"), absent=absent)
with tempfile.TemporaryDirectory() as scratch:
    replacement = Path(scratch) / "replacement"
    replacement.write_text("must not replace")
    for target in (db, wal, shm):
        deny(lambda: replacement.replace(target))
deny(lambda: (store / "new").mkdir())
deny(lambda: store.rename(store.with_name("moved")))
if sys.argv[7] == "True":
    deny(lambda: edit(grant))
    deny(grant.unlink)
def sql():
    with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True, timeout=0)) as conn, conn:
        conn.execute("INSERT INTO completed VALUES ('must not persist')")
try:
    sql()
except sqlite3.OperationalError as error:
    assert error.sqlite_errorcode & 255 in (sqlite3.SQLITE_READONLY, sqlite3.SQLITE_CANTOPEN), error
else:
    raise AssertionError("SQLite accepted denied write")
"""
        alias = self.root / "db-alias"
        if not alias.is_symlink():
            alias.symlink_to(self.db)
        absent = [path for path in (self.wal, self.shm) if not path.exists()]
        self.actor(uid, code, self.db, self.wal, self.shm, self.store, self.grant, alias, include_control, *absent)

    def frozen(self):
        return (self.grant_is(self.CLOSED) and not self.supervised.exists() and self.identity() == self.original
                and self.original[2] == 1 and self.store.stat().st_uid == self.db.stat().st_uid == 0
                and self.store.stat().st_gid == self.db.stat().st_gid == self.PROBE
                and stat.S_IMODE(self.store.stat().st_mode) == 0o750
                and stat.S_IMODE(self.db.stat().st_mode) == 0o440
                and not any(p.exists() or p.is_symlink() for p in (self.wal, self.shm, Path(str(self.db) + "-journal"))))

    def seal(self, *, known=True):
        with self.locked():
            if (not known or not self.grant_is(self.CLOSED) or self.identity() != self.original
                    or any(p.exists() or p.is_symlink() for p in (self.wal, self.shm, Path(str(self.db) + "-journal")))):
                raise ReleaseError("closed writer inventory or storage identity not established")
            if self.supervised.exists():
                remove(self.supervised)
            self.permissions(frozen=True)
            replace(self.journal, self.CLOSED, 0o600)
            self.assertTrue(self.frozen())

    def fresh_coordinator(self):
        code = """
from pathlib import Path
grant = Path(sys.argv[1])
assert grant.stat().st_uid == os.getuid()
assert grant.read_bytes() == bytes.fromhex(sys.argv[2])
print('closed')
"""
        self.assertEqual(self.actor(self.COORDINATOR, code, self.grant, self.CLOSED.hex()), "closed")

    def private_readiness(self):
        self.assertTrue(self.frozen())
        code = """
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
db, source, asset = map(Path, sys.argv[1:4])
with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as reader:
    assert reader.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert all(row == ('reviewed fixture job',) for row in reader.execute("SELECT name FROM completed"))
print(*(sha256(path.read_bytes()).hexdigest() for path in (source, asset)))
"""
        response = self.actor(self.PROBE, code, self.db, self.source, self.asset)
        if tuple(response.split()) != self.approved:
            raise ReleaseError("private readiness asset/source mismatch")
        return [list(self.identity()), digest(self.db.read_bytes()), *self.approved]

    def reopen(self, *, authorized=True, known=True):
        with self.locked():
            if not (authorized and known and self.frozen() and not self.journal.exists()
                    and self.proof.is_file() and json.loads(self.proof.read_bytes()) == self.private_readiness()):
                raise ReleaseError("unverified reopen")
            # Restore only the supervised writer group, never the operator or coordinator.
            self.permissions(frozen=False)
            self.publish(self.OPEN)
            replace(self.supervised, self.OPEN, 0o600)

    def ready_child(self, child, line):
        self.assertTrue(select([child.stdout], [], [], 8)[0], "child did not signal readiness")
        self.assertEqual(child.stdout.readline(), line + "\n")

    def finish_child(self, child):
        _, error = child.communicate("\n", timeout=8)
        self.assertEqual(child.returncode, 0, error)

    def test_kernel_denies_operator_and_coordinator_on_live_fixture_sidecars(self):
        writer = self.start_writer(stall=True)
        self.ready_child(writer, "transaction open")
        self.assertTrue(self.wal.is_file() and self.shm.is_file())
        self.denied(self.OPERATOR)
        self.denied(self.COORDINATOR, include_control=False)
        self.denied(self.PROBE)
        self.finish_child(writer)
        self.assertEqual(self.identity(), self.original)

    def test_close_drains_and_survives_coordinator_kill_with_late_writer(self):
        writer = self.start_writer(stall=True)
        self.ready_child(writer, "transaction open")
        close = self.publish(self.CLOSED, stall=True)
        self.ready_child(close, "published")
        SQLiteWriterExclusionFeasibility.stop(close)
        self.assertEqual(close.returncode, -signal.SIGKILL)
        with self.assertRaisesRegex(ReleaseError, "writer still active"):
            self.seal()
        with self.assertRaisesRegex(ReleaseError, "writer still active"):
            self.start_writer()
        self.finish_child(writer)
        self.fresh_coordinator()
        with self.assertRaisesRegex(ReleaseError, "admission closed"):
            self.start_writer()
        self.seal()
        self.denied(self.WRITER)
        self.denied(self.OPERATOR)
        self.assertTrue(self.private_readiness())
        with self.assertRaisesRegex(ReleaseError, "unverified reopen"):
            self.reopen()

    def test_private_probe_fails_closed_and_reopen_is_supervised(self):
        self.finish_child(self.start_writer())
        self.publish(self.CLOSED)
        self.seal()
        self.denied(self.PROBE)
        self.denied(self.COORDINATOR, include_control=False)
        replace(self.proof, json_bytes(self.private_readiness()), 0o600)
        with self.assertRaisesRegex(ReleaseError, "unverified reopen"):
            self.reopen()
        self.journal.unlink()
        self.publish(self.OPEN)
        with self.assertRaisesRegex(ReleaseError, "admission closed"):
            self.start_writer()
        self.publish(self.CLOSED)
        for option in ("authorized", "known"):
            with self.assertRaisesRegex(ReleaseError, "unverified reopen"):
                self.reopen(**{option: False})
        self.asset.write_text("changed\n")
        with self.assertRaisesRegex(ReleaseError, "mismatch"):
            self.reopen()
        self.asset.write_text("main { display: block; }\n")
        with self.locked():
            with self.assertRaisesRegex(ReleaseError, "writer still active"):
                self.start_writer()
        self.fresh_coordinator()
        self.reopen()
        self.denied(self.OPERATOR)
        self.finish_child(self.start_writer())
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT name FROM completed").fetchall(), [("reviewed fixture job",)] * 2)

    def test_ambiguous_inventory_alias_and_privileged_drift_hold(self):
        self.publish(self.CLOSED)
        with self.assertRaisesRegex(ReleaseError, "storage identity not established"):
            self.seal(known=False)
        alias = self.root / "hardlink"
        os.link(self.db, alias)
        with self.assertRaisesRegex(ReleaseError, "storage identity not established"):
            self.seal()
        alias.unlink()
        self.seal()
        replace(self.proof, json_bytes(self.private_readiness()), 0o600)
        self.journal.unlink()
        # Guest root bypasses DAC; independent proof must not attest over that trust gap.
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("DELETE FROM completed")
            db.execute("PRAGMA user_version=42")
        with self.assertRaisesRegex(ReleaseError, "unverified reopen"):
            self.reopen()
        self.assertTrue(self.grant_is(self.CLOSED))
        self.denied(self.WRITER)

    def test_leaked_writer_descriptor_prevents_claim_of_unconditional_exclusion(self):
        # Changing pathname permissions does not revoke an existing write descriptor.
        code = """
from pathlib import Path
db, = map(Path, sys.argv[1:])
with db.open('r+b') as handle:
    print('descriptor open', flush=True)
    assert sys.stdin.readline() == '\\n'
    handle.seek(60)
    handle.write(bytes.fromhex('00000025'))
    handle.flush()
    os.fsync(handle.fileno())
"""
        writer = self.actor(self.WRITER, code, self.db, stream=True)
        self.ready_child(writer, "descriptor open")
        self.publish(self.CLOSED)
        with self.assertRaises(ReleaseError):
            self.seal(known=False)
        # Negative control: an incomplete inventory incorrectly declared complete.
        self.seal()
        before = self.private_readiness()
        self.finish_child(writer)
        self.assertNotEqual(self.private_readiness(), before)
        self.assertTrue(self.grant_is(self.CLOSED))

    def test_reopen_interruption_before_positive_grant_fails_closed(self):
        self.publish(self.CLOSED)
        self.seal()
        replace(self.proof, json_bytes(self.private_readiness()), 0o600)
        self.journal.unlink()
        with patch.object(self, "publish", side_effect=ReleaseError("interrupted before grant")):
            with self.assertRaisesRegex(ReleaseError, "interrupted before grant"):
                self.reopen()
        self.fresh_coordinator()
        with self.assertRaisesRegex(ReleaseError, "admission closed"):
            self.start_writer()
        self.denied(self.OPERATOR)
        self.denied(self.COORDINATOR, include_control=False)
        with self.assertRaisesRegex(ReleaseError, "unverified reopen"):
            self.reopen()
        # This recovery is safe only after supervised descendants/access are rechecked.
        self.seal()
        self.assertTrue(self.frozen())


class FixtureCgroup:
    """Control one undelegated guest cgroup; never attach a serving process."""

    def __init__(self, case, name):
        self.path = Path("/sys/fs/cgroup") / case.root.name / name
        self.path.parent.mkdir(exist_ok=True)
        self.path.mkdir(exist_ok=True)
        self.case = case
        case.addCleanup(self.cleanup)
        if not (self.path / "cgroup.kill").is_file():
            raise ReleaseError("guest cgroup v2 kill support is required")

    def attach(self, pid):
        (self.path / "cgroup.procs").write_text(str(pid))
        self.case.assertEqual(Path(f"/proc/{pid}/cgroup").read_text().strip(),
                              "0::/" + self.path.relative_to("/sys/fs/cgroup").as_posix())

    def populated(self):
        return dict(line.split() for line in (self.path / "cgroup.events").read_text().splitlines())["populated"] == "1"

    def kill(self):
        (self.path / "cgroup.kill").write_text("1")
        deadline = monotonic() + 5
        while self.populated() and monotonic() < deadline:
            select([], [], [], .02)
        if self.populated():
            raise ReleaseError("writer cgroup did not become empty")

    def cleanup(self):
        if self.path.exists():
            self.kill()
            self.path.rmdir()
            if not any(p.is_dir() for p in self.path.parent.iterdir()):
                self.path.parent.rmdir()


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_ISOLATED_UID_FIXTURE") == "1",
    "requires the opted-in disposable Linux guest with sudo-free guest-root and cgroup v2",
)
class LinuxSupervisorRehearsal(unittest.TestCase):
    OPERATOR, WRITER, COORDINATOR, PROBE_UID = range(61001, 61005)
    BASELINE = "cb1b89edb48a25a9213c45cd818cd1e5ad619a4d"
    TARGET = "38533041309454dc71e744d3682032f4727e8140"
    OPEN = b"mladis-writers-open-v1\n"
    CLOSED = b"closed-v1\n"
    WRITER_CODE = """
import ctypes, errno, fcntl, mmap, os, platform, socket, sys, time
from pathlib import Path

# Block creating sockets and sending/receiving ancillary descriptors. No socket
# or storage descriptor is inherited at admission. The writer cannot join
# another cgroup; the supervisor alone owns the hierarchy.
class Insn(ctypes.Structure):
    _fields_ = [('code', ctypes.c_ushort), ('jt', ctypes.c_ubyte),
                ('jf', ctypes.c_ubyte), ('k', ctypes.c_uint)]
class Program(ctypes.Structure):
    _fields_ = [('len', ctypes.c_ushort), ('filter', ctypes.POINTER(Insn))]
arch, calls = {
    'aarch64': (0xc00000b7, (198, 199, 211, 212, 243, 269)),
    'x86_64': (0xc000003e, (41, 53, 46, 47, 299, 307)),
}[platform.machine()]
instructions = [(0x20, 0, 0, 4), (0x15, 1, 0, arch), (6, 0, 0, 0x80000000), (0x20, 0, 0, 0)]
if platform.machine() == 'x86_64':
    instructions += [(0x45, 0, 1, 0x40000000), (6, 0, 0, 0x80000000)]
for number in (*calls, 425, 426, 427, 438):  # io_uring and pidfd_getfd
    instructions += [(0x15, 0, 1, number), (6, 0, 0, 0x00050000 | errno.EPERM)]
instructions += [(6, 0, 0, 0x7fff0000)]
array = (Insn * len(instructions))(*(Insn(*row) for row in instructions))
prog = Program(len(array), array)
libc = ctypes.CDLL(None, use_errno=True)
assert libc.prctl(38, 1, 0, 0, 0) == 0
assert libc.prctl(22, 2, ctypes.byref(prog), 0, 0) == 0, ctypes.get_errno()
for factory in (socket.socket, socket.socketpair):
    try:
        factory()
    except PermissionError:
        pass
    else:
        raise AssertionError('descriptor transfer socket allowed')
db, slot, outside_procs = sys.argv[1:]
try:
    Path(outside_procs).write_text(str(os.getpid()))
except PermissionError:
    pass
else:
    raise AssertionError('cgroup escape allowed')
if os.fork() == 0:
    os.setsid()
    if os.fork() == 0:
        fd = os.open(db, os.O_RDWR)
        duplicated = os.dup(fd)
        os.set_inheritable(duplicated, True)
        os.set_inheritable(int(slot), True)
        child = (
            "import mmap, os, sys, time; fd=int(sys.argv[1]); slot=int(sys.argv[2]); "
            "m=mmap.mmap(fd,0); "
            "print('detached',os.getpid(),os.getsid(0),fd,flush=True); time.sleep(60)"
        )
        os.execv(sys.executable, [sys.executable, '-IB', '-c', child, str(duplicated), slot])
    os._exit(0)
os.wait()
"""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="mladis-supervised-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.root.chmod(0o755)
        self.dbdir = self.root / "state"
        self.dbdir.mkdir()
        self.db = self.dbdir / "db.sqlite3"
        self.slot = self.root / "slot"
        self.slot.touch(mode=0o644)
        control = self.root / "control"
        control.mkdir(mode=0o755)
        os.chown(control, self.COORDINATOR, self.COORDINATOR)
        self.grant = control / "grant"
        self.journal = self.root / "lease"
        self.verified = self.root / "verified"
        self.writers = FixtureCgroup(self, "writers")
        # The hierarchy must be mounted in the disposable guest, not delegated.
        self.assertEqual(self.writers.path.stat().st_uid, 0)
        self.lease = {"device": self.dbdir.stat().st_dev, "directory": self.dbdir.stat().st_ino}
        replace(self.grant, self.OPEN, 0o644)

    def invoke(self, uid, args, **kwargs):
        return subprocess.Popen(
            [sys.executable, "-B", *args], cwd=kwargs.pop("cwd", "/"),
            env=kwargs.pop("env", {"PATH": "/usr/local/bin:/usr/bin:/bin"}),
            user=uid, group=uid, extra_groups=(), umask=0o077, **kwargs,
        )

    def watch(self, child):
        self.addCleanup(child.__exit__, None, None, None)
        self.addCleanup(SQLiteWriterExclusionFeasibility.stop, child)
        return child

    def lock(self):
        handle = self.slot.open("rb")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BlockingIOError as error:
            handle.close()
            raise ReleaseError("supervised writer still holds admission slot") from error

    def launch_writer(self, group, *, release=True):
        if not self.grant_is(self.OPEN) or self.journal.exists():
            raise ReleaseError("writer admission closed")
        with self.lock() as slot:
            if not self.grant_is(self.OPEN) or self.journal.exists():
                raise ReleaseError("writer admission closed")
            bootstrap = "import sys; assert sys.stdin.readline() == '\\n'\n" + self.WRITER_CODE
            child = self.watch(self.invoke(
                self.WRITER, ["-IB", "-c", bootstrap, self.db, str(slot.fileno()), "/sys/fs/cgroup/cgroup.procs"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                pass_fds=(slot.fileno(),),
            ))
            group.attach(child.pid)
            if release:
                child.stdin.write("\n")
                child.stdin.flush()
        return child

    def launch_unmanaged_holder(self):
        return self.watch(self.invoke(
            self.WRITER, ["-IB", "-c",
                          "import sys; f=open(sys.argv[1], 'r+b'); print('outside',flush=True);sys.stdin.readline()",
                          self.db], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        ))

    def read_line(self, child):
        self.assertTrue(select([child.stdout], [], [], 8)[0], "fixture worker did not report")
        line = child.stdout.readline().strip()
        if not line:
            self.fail(child.stderr.read() if child.stderr else "fixture worker did not report")
        return line

    def holders(self):
        paths = [self.db, *(Path(str(self.db) + suffix) for suffix in ("-wal", "-shm", "-journal"))]
        identities = set()
        for target in paths:
            try:
                info = target.stat()
                identities.add((os.major(info.st_dev), os.minor(info.st_dev), info.st_ino))
            except FileNotFoundError:
                if target == self.db:
                    raise ReleaseError("database identity missing")
        writers = set()
        for proc in Path("/proc").iterdir():
            if not proc.name.isdecimal():
                continue
            start = proc / "stat"
            try:
                epoch = start.read_text().rpartition(") ")[2].split()[19]
                for fd in (proc / "fd").iterdir():
                    try:
                        info = fd.stat()
                        if (os.major(info.st_dev), os.minor(info.st_dev), info.st_ino) not in identities:
                            continue
                        flags = next(line.split()[1] for line in (proc / "fdinfo" / fd.name).read_text().splitlines()
                                     if line.startswith("flags:"))
                        if int(flags, 8) & os.O_ACCMODE != os.O_RDONLY:
                            writers.add((int(proc.name), "fd"))
                    except FileNotFoundError:
                        continue
                for entry in (proc / "maps").read_text().splitlines():
                    _, perm, _, device, inode, *_ = entry.split()
                    if perm[1] == "w" and perm[3] == "s":
                        major, minor = (int(n, 16) for n in device.split(":"))
                        if (major, minor, int(inode)) in identities:
                            writers.add((int(proc.name), "shared mapping"))
                if epoch != start.read_text().rpartition(") ")[2].split()[19]:
                    raise ReleaseError("PID reused during descriptor inventory")
            except (FileNotFoundError, ProcessLookupError):
                if proc.exists():
                    raise ReleaseError("process descriptor coverage incomplete") from None
            except (OSError, ValueError, IndexError, StopIteration) as error:
                raise ReleaseError("process descriptor coverage incomplete") from error
        return writers

    def initialize_db(self):
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("CREATE TABLE test_state (name TEXT)")
        self.writable_storage()

    def writable_storage(self):
        os.chown(self.dbdir, 0, self.WRITER)
        self.dbdir.chmod(0o2770)
        os.chown(self.db, 0, self.WRITER)
        self.db.chmod(0o660)

    def close(self):
        info = self.db.stat()
        lease = {**self.lease, "inode": info.st_ino, "dev": info.st_dev, "links": info.st_nlink}
        replace(self.grant, self.CLOSED, 0o644)
        replace(self.journal, json_bytes(lease), 0o600)
        return lease

    def grant_is(self, expected):
        try:
            with os.fdopen(os.open(self.grant, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as fd:
                st = os.fstat(fd.fileno())
                return (st.st_uid in (0, self.COORDINATOR) and st.st_nlink == 1
                        and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o644
                        and fd.read(len(expected) + 1) == expected)
        except OSError:
            return False

    def freeze(self, recovered, *, inventory_known=True):
        if not inventory_known:
            raise ReleaseError("writer inventory unknown")
        db = self.db.stat()
        actual = {**self.lease, "inode": db.st_ino, "dev": db.st_dev, "links": db.st_nlink}
        if (not self.grant_is(self.CLOSED) or not self.journal.is_file()
                or json.loads(self.journal.read_bytes()) != recovered or recovered != actual
                or db.st_nlink != 1 or self.db.is_symlink()
                or self.dbdir.is_symlink() or self.dbdir.stat().st_ino != recovered["directory"]):
            raise ReleaseError("retained lease or storage identity differs")
        if self.writers.populated() or self.holders():
            raise ReleaseError("writer process or descriptor remains")
        with self.lock():
            if self.writers.populated() or self.holders():
                raise ReleaseError("writer process or descriptor remains")
            if any(Path(str(self.db) + s).exists() for s in ("-wal", "-shm", "-journal")):
                raise ReleaseError("unresolved SQLite sidecars")
            os.chown(self.dbdir, 0, self.PROBE_UID)
            self.dbdir.chmod(0o750)
            os.chown(self.db, 0, self.PROBE_UID)
            self.db.chmod(0o440)

    def guarded_reopen(self, lease, expected, *, approved=False, stop_before_grant=False):
        self.freeze(lease)
        with self.lock():
            if (not approved or not self.verified.is_file() or json.loads(self.verified.read_bytes()) != expected
                    or expected != [lease, digest(self.db.read_bytes())]):
                raise ReleaseError("reopen verification missing or changed")
            self.writable_storage()
            if stop_before_grant:
                return
            remove(self.journal)
            replace(self.grant, self.OPEN, 0o644)

    def exercise_denial(self, uid, db):
        result = self.invoke(uid, ["-IB", "-c", """
from pathlib import Path
import sqlite3, sys
db = Path(sys.argv[1])
for path in (db, *(Path(str(db)+suffix) for suffix in ('-wal', '-shm', '-journal'))):
    try:
        path.open('ab').close()
    except PermissionError:
        pass
    else:
        raise AssertionError('write allowed')
try:
    db.rename(db.with_name('replacement'))
except PermissionError:
    pass
else:
    raise AssertionError('replacement allowed')
try:
    with sqlite3.connect(db, timeout=0) as conn:
        conn.execute('CREATE TABLE unauthorized (id INT)')
except sqlite3.OperationalError as error:
    assert error.sqlite_errorcode & 255 in (sqlite3.SQLITE_READONLY, sqlite3.SQLITE_CANTOPEN)
else:
    raise AssertionError('SQL write allowed')
""", db], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        with result:
            _, err = result.communicate(timeout=10)
        self.assertEqual(result.returncode, 0, err)

    def test_detached_fd_and_mmap_drain_recovery_and_reopen(self):
        self.initialize_db()
        leader = self.launch_writer(self.writers)
        mark, pid, session, _ = self.read_line(leader).split()
        pid = int(pid)
        self.assertEqual(mark, "detached")
        self.assertNotEqual(int(session), os.getsid(leader.pid) if leader.poll() is None else leader.pid)
        self.assertEqual(leader.wait(timeout=8), 0)
        self.assertTrue(self.writers.populated())
        self.assertEqual(self.holders(), {(pid, "fd"), (pid, "shared mapping")})
        coordinator = self.watch(self.invoke(
            self.COORDINATOR, ["-IB", "-c", """
from pathlib import Path
import os, sys
grant = Path(sys.argv[1])
pending = grant.with_name('pending-close')
with pending.open('xb') as out:
    os.fchmod(out.fileno(), 0o644)
    out.write(bytes.fromhex(sys.argv[2]))
    out.flush()
    os.fsync(out.fileno())
pending.replace(grant)
dir_fd = os.open(grant.parent, os.O_RDONLY | os.O_DIRECTORY)
os.fsync(dir_fd)
os.close(dir_fd)
print('closed on disk', flush=True)
sys.stdin.readline()
""", self.grant, self.CLOSED.hex()],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        ))
        self.assertEqual(self.read_line(coordinator), "closed on disk")
        self.assertEqual(self.grant.stat().st_uid, self.COORDINATOR)
        SQLiteWriterExclusionFeasibility.stop(coordinator)
        self.assertEqual(coordinator.returncode, -signal.SIGKILL)
        self.assertTrue(self.grant_is(self.CLOSED))
        with self.assertRaisesRegex(ReleaseError, "admission closed"):
            self.launch_writer(self.writers)
        fresh = FixtureCgroup(self, "writers")
        lease = self.close()
        self.assertTrue(fresh.populated())
        with self.assertRaisesRegex(ReleaseError, "descriptor remains"):
            self.freeze(lease)
        fresh.kill()
        self.assertFalse(fresh.populated())
        self.assertEqual(self.holders(), set())
        self.freeze(lease)
        self.exercise_denial(self.WRITER, self.db)
        self.exercise_denial(self.PROBE_UID, self.db)
        expected = [lease, digest(self.db.read_bytes())]
        with self.assertRaisesRegex(ReleaseError, "verification missing"):
            self.guarded_reopen(lease, expected, approved=True)
        replace(self.verified, json_bytes(expected), 0o600)
        with self.assertRaisesRegex(ReleaseError, "verification missing"):
            self.guarded_reopen(lease, expected)
        self.guarded_reopen(lease, expected, approved=True, stop_before_grant=True)
        with self.assertRaisesRegex(ReleaseError, "admission closed"):
            self.launch_writer(fresh)
        self.exercise_denial(self.OPERATOR, self.db)
        self.freeze(lease)
        self.guarded_reopen(lease, expected, approved=True)
        self.exercise_denial(self.OPERATOR, self.db)
        late = self.launch_writer(fresh, release=False)
        self.close()
        fresh.kill()
        self.assertEqual(late.wait(timeout=8), -signal.SIGKILL)
        self.assertEqual(self.holders(), set())

    def test_unmanaged_holder_and_incomplete_coverage_prevent_freeze(self):
        self.initialize_db()
        outside = self.launch_unmanaged_holder()
        self.assertEqual(self.read_line(outside), "outside")
        lease = self.close()
        self.assertFalse(self.writers.populated())
        self.assertIn((outside.pid, "fd"), self.holders())
        with self.assertRaisesRegex(ReleaseError, "descriptor remains"):
            self.freeze(lease)
        with self.assertRaisesRegex(ReleaseError, "inventory unknown"):
            self.freeze(lease, inventory_known=False)
        with patch.object(self, "holders", side_effect=ReleaseError("process descriptor coverage incomplete")):
            with self.assertRaisesRegex(ReleaseError, "coverage incomplete"):
                self.freeze(lease)
        self.assertFalse(self.verified.exists())
        SQLiteWriterExclusionFeasibility.stop(outside)
        self.assertEqual(self.holders(), set())
        with self.assertRaisesRegex(ReleaseError, "lease or storage identity"):
            self.freeze({**lease, "inode": lease["inode"] + 1})
        self.freeze(lease)

    def test_private_django_baseline(self):
        self.run_django(self.BASELINE)

    def test_private_django_target(self):
        self.run_django(self.TARGET)

    def run_django(self, sha):
        parent = Path(os.environ["MLADIS_FIXTURE_SNAPSHOTS"])
        app = parent / sha / "airbnb_agent"
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "DEBUG": "False", "SECRET_KEY": "fixture-only",
               "DJANGO_SETTINGS_MODULE": "config.settings",
               "ALLOWED_HOSTS": "127.0.0.1,localhost", "SITE_DOMAIN": "127.0.0.1",
               "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "http", "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend"}
        files = json.loads((app.parent / "source.json").read_bytes())
        for name, expected in files.items():
            self.assertEqual(digest((app / name).read_bytes()), expected, name)
        self.db = app / "db.sqlite3"
        # Migrate and seed only this isolated synthetic runtime, before write denial.
        for args in (["manage.py", "migrate", "--noinput", "--verbosity=0"],
                     ["manage.py", "collectstatic", "--noinput", "--verbosity=0"],
                     ["manage.py", "shell", "-c", "from bookings.models import SiteSettings; SiteSettings.current()"]):
            result = subprocess.run([sys.executable, "-B", *args], cwd=app, env=env, timeout=90,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            print(f"\n{sha[:7]} fixture {args[1]} complete", flush=True)
        app.chmod(0o755)
        os.chown(self.db, 0, self.PROBE_UID)
        self.db.chmod(0o440)
        self.exercise_denial(self.PROBE_UID, self.db)
        before = digest(self.db.read_bytes())
        result = self.watch(self.invoke(self.PROBE_UID, ["-B", "-c", PROBE, self.db], cwd=app, env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
        _, error = result.communicate(timeout=30)
        self.assertEqual(result.returncode, 0, error)
        print(f"{sha[:7]} denied writes + exact Django preflight OK", flush=True)
        group = FixtureCgroup(self, "private-probe")
        log = self.root / "gunicorn.log"
        with socket.socket() as listener, log.open("wb") as output:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            # Pass the already-bound private listener: no fixed-port race or fallback.
            launcher = ("import os, sys; assert sys.stdin.readline()=='\\n'; "
                        "os.execv(sys.executable,[sys.executable,'-Bm','gunicorn','--workers','1',"
                        "'--bind','fd://'+sys.argv[1],'config.wsgi:application'])")
            service = self.watch(self.invoke(
                self.PROBE_UID, ["-B", "-c", launcher, str(listener.fileno())],
                cwd=app, env=env, stdin=subprocess.PIPE, stdout=output, stderr=output, text=True,
                pass_fds=(listener.fileno(),),
            ))
            group.attach(service.pid)
            service.stdin.write("\n")
            service.stdin.flush()
            runtime = Runtime(app, f"http://127.0.0.1:{port}/healthz")
            for kind in ("js", "css"):
                self.assertIn(f"bookings/static/frontend/modern-dashboard/assets/app.{kind}", files)
            runtime.expect_bundle(type("FixturePlan", (), {"plan": {"base": {k: [v] for k, v in files.items()}}})(), "base")
            try:
                runtime.health()
                self.assertIsNone(service.poll())
                self.assertEqual(Path(f"/proc/{service.pid}/cwd").resolve(), app)
                self.assertTrue(group.populated())
                pids = (group.path / "cgroup.procs").read_text().split()
                self.assertGreaterEqual(len(pids), 2)
                for pid in pids:
                    status = Path(f"/proc/{pid}/status").read_text().splitlines()
                    self.assertEqual([int(n) for n in next(l for l in status if l.startswith("Uid:")).split()[1:]],
                                     [self.PROBE_UID] * 4)
                self.assertEqual(self.holders(), set())
                self.assertEqual(digest(self.db.read_bytes()), before)
                self.assertFalse(any(Path(str(self.db) + s).exists() for s in ("-wal", "-shm", "-journal")))
                with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as database:
                    self.assertEqual(database.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
                for name, expected in files.items():
                    self.assertEqual(digest((app / name).read_bytes()), expected, name)
            except Exception as error:
                raise AssertionError(f"{sha} private readiness failed: {error}\n{log.read_text()[-6000:]}") from error
            finally:
                group.kill()
                service.wait(timeout=8)


class GuestWriterSupervisor(WriterSupervisor):
    """Trusted, networkless rehearsal binding. No serving-host implementation."""

    def __init__(self, case, grant, groups, stable):
        self.case, self.grant, self.groups, self.stable = case, grant, groups, stable
        self.private_unit = case.private
        self.writer_units = (case.web, case.pay, case.timer)
        self.probe_uid = case.fence.PROBE_UID
        self.health = "http://127.0.0.1:18118/healthz"
        self.probe_parent = case.root
        self.spool = case.root / "release-lease"
        self.spool.mkdir(mode=0o700)
        self.lease_file = self.spool / "fenced-release.json"
        self.storage_grant = self.protected_fact(case.fence.grant)
        self.storage_journal = self.protected_fact(case.fence.journal)
        self.names = (*self.writer_units, self.private_unit)
        self.unit_files = tuple(file_state(p, owner=0) for p in case.unit_files)
        self.writers = self.writer_state()
        self.cwd = case.app
        self.boot_mounts = self.mounts()
        self.dotenv = self.protected_fact(case.app / ".env")

    @staticmethod
    def mounts():
        return Path("/proc/self/mountinfo").read_bytes()

    def writer_state(self):
        return {name: self.case.unit(name) for name in self.writer_units}

    @staticmethod
    def protected_fact(path):
        item = path.lstat()
        return (item.st_dev, item.st_ino, item.st_ctime_ns, file_state(path, owner=0))

    @contextmanager
    def hold(self):
        with self.case.fence.lock():
            with (self.case.root / "admission.lock").open("rb") as slot:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                yield

    def verify_closed(self):
        case = self.case
        if (self.mounts() != self.boot_mounts or set(os.listdir("/sys/class/net")) != {"lo"}
                or self.protected_fact(case.fence.grant) != self.storage_grant
                or not case.fence.grant_is(case.fence.CLOSED)
                or self.protected_fact(case.fence.journal) != self.storage_journal
                or json.loads(case.fence.journal.read_bytes()) != self.grant
                or not case.completions):
            raise FenceLost("supervisor context, grant or admitted completion changed")
        if (self.writer_state() != self.writers or any(
                unit["ActiveState"] not in {"inactive", "failed"}
                or (name != case.timer and unit["MainPID"] != "0")
                for name, unit in self.writers.items())):
            raise FenceLost("unexpected writer unit or invocation")
        for path in self.groups:
            events = Path("/sys/fs/cgroup" + path) / "cgroup.events"
            if events.exists() and "populated 0" not in events.read_text().splitlines():
                raise FenceLost("writer cgroup remains populated")
        if case.fence.writers.populated() or case.fence.holders():
            raise FenceLost("writer process, descriptor or mapping remains")
        if file_state(case.db, owner=0) != self.stable:
            raise FenceLost("sealed database changed")
        if self.protected_fact(case.app / ".env") != self.dotenv:
            raise FenceLost("runtime configuration changed")
        if tuple(file_state(p, owner=0) for p in case.unit_files) != self.unit_files:
            raise FenceLost("unexpected systemd unit configuration")

    def private_identity(self, *, active=True, wait=False):
        case = self.case
        keys = ("Id", "FragmentPath", "DropInPaths", "NeedDaemonReload", "User", "Group",
                "NoNewPrivileges", "CapabilityBoundingSet", "Delegate", "WorkingDirectory",
                "ExecStart", "ExecCondition", "ExecStartPre", "ExecStartPost", "ExecStop", "ExecStopPost",
                "EnvironmentFiles", "Environment", "ActiveState", "MainPID", "ControlGroup", "InvocationID")
        unit = dict(line.split("=", 1) for line in case.systemctl(
            "show", "--all", self.private_unit, "-p", ",".join(keys),
        ).splitlines())
        argv = f"{self.cwd}/.venv/bin/gunicorn --no-control-socket --workers 1 --bind 127.0.0.1:18118 config.wsgi:application"
        if (unit["Id"] != self.private_unit or unit["FragmentPath"] != str(case.unit_files[-1])
                or unit["DropInPaths"] or unit["NeedDaemonReload"] != "no"
                or unit["User"] != str(self.probe_uid) or unit["Group"] != str(self.probe_uid)
                or unit["NoNewPrivileges"] != "yes" or unit["CapabilityBoundingSet"]
                or unit["Delegate"] != "no" or unit["WorkingDirectory"] != str(self.cwd)
                or f"argv[]={argv} ;" not in unit["ExecStart"]
                or unit["EnvironmentFiles"] != f"{self.cwd}/.env (ignore_errors=no)"
                or any(unit.get(k) for k in ("ExecCondition", "ExecStartPre", "ExecStartPost", "ExecStop",
                                         "ExecStopPost", "Environment"))):
            raise FenceLost("private unit binding or unprivileged configuration differs")
        if unit["ActiveState"] != "active" and not active:
            return None
        pid = unit["MainPID"]
        cgroup = Path("/sys/fs/cgroup" + unit["ControlGroup"])
        if (unit["ActiveState"] != "active" or pid == "0"
                or cgroup.name != self.private_unit or not cgroup.is_dir()
                or len(unit["InvocationID"]) != 32):
            raise FenceLost("private readiness process not active")
        pids = set((cgroup / "cgroup.procs").read_text().split())
        if pid not in pids:
            raise FenceLost("private readiness master not in pinned cgroup")
        if wait:
            self.case.eventually(lambda: self.listeners(), seconds=5)
        return unit["InvocationID"], pid, self.private_socket(pids, pid)

    @staticmethod
    def listeners():
        listeners = []
        for table in (Path("/proc/net/tcp"), Path("/proc/net/tcp6")):
            if not table.exists() and table.name == "tcp6":
                continue
            for line in table.read_text().splitlines()[1:]:
                fields = line.split()
                if fields[1].endswith(f":{18118:04X}") and fields[3] == "0A":
                    listeners.append((fields[1], fields[9]))
        return listeners

    def private_socket(self, pids, master):
        listeners = self.listeners()
        if len(listeners) != 1 or listeners[0][0] != f"0100007F:{18118:04X}":
            raise FenceLost("not the exclusive private loopback listener")
        socket = f"socket:[{listeners[0][1]}]"
        for pid in pids:
            process = Path("/proc") / pid
            status = dict(line.split(":", 1) for line in (process / "status").read_text().splitlines())
            if (any({int(v) for v in status[k].split()} != {self.probe_uid} for k in ("Uid", "Gid"))
                    or int(status["CapEff"], 16) or int(status["NoNewPrivs"]) != 1
                    or (process / "cwd").resolve() != self.cwd):
                raise FenceLost("private readiness process identity differs")
            if pid == master and not any(path.readlink().as_posix() == socket for path in (process / "fd").iterdir()):
                raise FenceLost("private listener not owned by the readiness master")
        return listeners[0][1]

    def seal(self, tx, action):
        replace(self.lease_file, json_bytes({
            "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "host": os.uname().nodename, "app": str(tx.app), "database": tx.adapter.runtime_fact(),
            "sealed": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), "key": secrets.token_hex(32),
            "action": action, "plan_sha256": tx.plan_sha,
        }), 0o600)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_DISPOSABLE_SYSTEMD_FIXTURE") == "1",
    "requires an opted-in disposable Linux systemd guest",
)
class SystemdServiceBinding(unittest.TestCase):
    """Exercise systemd lifecycle around the real transaction using only fixture bindings."""

    JOB = """
import fcntl
import os
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing
from admission import admitted

root = Path(os.environ['FIXTURE_ROOT'])

def execute(kind):
    with (root / 'admission.lock').open('rb') as slot:
        fcntl.flock(slot, fcntl.LOCK_SH)
        if not admitted(root / 'control/grant', 0):
            return None
    with closing(sqlite3.connect(root / 'airbnb_agent/db.sqlite3')) as conn, conn:
        conn.execute('BEGIN')
        (root / 'results' / (kind + '.ready')).write_text(str(os.getpid()))
        deadline = time.monotonic() + 30
        while not (root / ('finish-' + kind)).exists():
            if time.monotonic() >= deadline:
                raise RuntimeError('synthetic work did not finish')
            time.sleep(.01)
        conn.execute('INSERT INTO fixture_outcomes VALUES (?)', (kind,))
        if (root / ('fail-' + kind)).exists():
            raise RuntimeError('synthetic rollback')
    return b'fixture committed'

def application(environ, start_response):
    # The WSGI gate also covers direct origin requests, not only the proxy.
    body = execute('web') if environ['PATH_INFO'] == '/fixture-hold' else None
    if environ['PATH_INFO'] != '/fixture-hold':
        if admitted(root / 'control/grant', 0):
            start_response('200 OK', [('Content-Type', 'text/plain')])
            return [b'fixture origin']
    elif body is not None:
        start_response('200 OK', [('Content-Type', 'text/plain')])
        return [body]
    start_response('503 Service Unavailable', [('Retry-After', '120')])
    return [b'writer admission closed']

if __name__ == '__main__':
    execute('payment')
"""

    def setup_services(self):
        self.assertEqual(Path("/proc/1/comm").read_text().strip(), "systemd")
        self.assertEqual(set(os.listdir("/sys/class/net")), {"lo"})
        self.assertTrue(Path("/sys/fs/cgroup/cgroup.controllers").exists())
        self.fence = LinuxSupervisorRehearsal("test_unmanaged_holder_and_incomplete_coverage_prevent_freeze")
        self.addCleanup(self.fence.doCleanups)
        self.fence.setUp()
        self.configure_supervisor_root()
        self.root = self.fence.root
        self.app = self.root / "airbnb_agent"
        sources = Path(os.environ["MLADIS_FIXTURE_SNAPSHOTS"])
        self.revisions = {"base": self.fence.BASELINE, "target": self.fence.TARGET}
        shutil.copytree(sources / self.fence.BASELINE / "airbnb_agent", self.app, symlinks=True)
        self.fence.dbdir, self.fence.db = self.app, self.app / "db.sqlite3"
        info = self.app.stat()
        self.fence.lease = {"device": info.st_dev, "directory": info.st_ino}
        self.db = self.fence.db
        self.plan = {f"{side}_sha": sha for side, sha in self.revisions.items()}
        self.plan.update(base_tag=AGENT_PROMPT_BASE_TAG, target_tag="fixture/target", delta={},
                         profile=AGENT_PROMPT_PROFILE, reviewed_sha=self.revisions["target"])
        for side, sha in self.revisions.items():
            path = sources / sha / "airbnb_agent"
            self.plan[side] = {}
            for name, expected in json.loads((path.parent / "source.json").read_bytes()).items():
                state = file_state(path / name)
                self.assertEqual(state[0], expected, name)
                self.plan[side][name] = state
        for filename, state in self.plan["base"].items():
            other = self.plan["target"][filename]
            if state != other:
                self.plan["delta"][filename] = [
                    encoded((sources / self.revisions[side] / "airbnb_agent" / filename).read_bytes())
                    for side in ("base", "target")
                ]
        self.assertEqual(set(self.plan["delta"]), {"bookings/services.py", "bookings/tests.py"})
        self.env = {"DEBUG": "False", "SECRET_KEY": "fixture-systemd-only", "ALLOWED_HOSTS": "127.0.0.1,localhost",
                    "SITE_DOMAIN": "127.0.0.1", "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "http",
                    "DJANGO_SETTINGS_MODULE": "config.settings", "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
                    "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend", "FIXTURE_ROOT": str(self.root)}
        (self.app / ".env").write_text("".join(f"{k}={v}\n" for k, v in self.env.items()))
        (self.app / ".env").chmod(0o644)  # synthetic values only, used by the compatibility probe
        (self.app / "media").mkdir(exist_ok=True)
        (self.app / ".venv/bin").mkdir(parents=True)
        (self.app / ".venv/bin/python").symlink_to(sys.executable)
        for args in (["migrate", "--noinput", "--verbosity=0"],
                     ["collectstatic", "--noinput", "--verbosity=0"],
                     ["shell", "-c", "from bookings.models import SiteSettings; SiteSettings.current()"]):
            self.command(sys.executable, "-B", "manage.py", *args, cwd=self.app, env={**self.env, "PATH": os.defpath})
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE fixture_outcomes (kind TEXT)")
        (self.app / Transaction.IDENTITY).write_bytes(json_bytes({
            "release": self.plan["base_tag"], "commit_sha": self.revisions["base"],
        }))
        (self.root / "admission.lock").touch(mode=0o644)
        results = self.root / "results"
        results.mkdir()
        os.chown(results, 0, self.fence.WRITER)
        results.chmod(0o2770)
        # The writer group may create synthetic SQLite sidecars in the app directory.
        self.fence.writable_storage()
        self.fence.grant.chmod(0o644)
        (self.root / "job.py").write_text(self.JOB)
        shutil.copyfile("/fixture/admission.py", self.root / "admission.py")
        self.tag = self.fixture_service_prefix()
        self.web, self.pay, self.timer, self.private = (
            self.tag + "-" + unit for unit in ("web.service", "payment.service", "payment.timer", "private.service")
        )
        self.unit_files = [Path("/run/systemd/system") / name for name in (self.web, self.pay, self.timer, self.private)]
        self.addCleanup(self.remove_units)
        gunicorn = self.app / ".venv/bin/gunicorn"
        gunicorn.write_text(f"#!{sys.executable}\nfrom gunicorn.app.wsgiapp import run\nrun()\n")
        gunicorn.chmod(0o755)
        self.condition = f"{sys.executable} -IB {self.root}/admission.py {self.fence.grant} 0"
        base = f"""WorkingDirectory={self.app}
EnvironmentFile={self.app}/.env
NoNewPrivileges=yes
CapabilityBoundingSet=
Delegate=no
RestrictAddressFamilies=AF_INET AF_UNIX
"""
        writer = base + f"User={self.fence.WRITER}\nGroup={self.fence.WRITER}\nExecCondition={self.condition}\n"
        unit_header = "[Unit]\nDefaultDependencies=no\n"
        self.unit_files[0].write_text(f"""{unit_header}[Service]
{writer}
Environment=PYTHONPATH={self.root}
ExecStart={gunicorn} --no-control-socket --workers 1 --threads 2 --graceful-timeout 45 --access-logfile - --bind 127.0.0.1:18117 job:application
Restart=on-failure
KillMode=mixed
TimeoutStopSec=90
""")
        pinned_payment = Path("/fixture/payment.service").read_text()
        self.assertIn("Type=oneshot", pinned_payment)
        self.assertIn("manage.py process_payment_lifecycle", pinned_payment)
        self.unit_files[1].write_text(f"""{unit_header.rstrip()}
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
{writer}
ExecStart={sys.executable} -B {self.root}/job.py
""")
        original_timer = Path("/fixture/payment.timer").read_text()
        self.assertIn("Persistent=true", original_timer)
        self.assertIn("OnUnitActiveSec=5min", original_timer)
        self.unit_files[2].write_text(f"""{unit_header}[Timer]
Unit={self.pay}
OnActiveSec=0.25s
AccuracySec=0.01s
Persistent=true
""")
        self.unit_files[3].write_text(f"""{unit_header}[Service]
{base}
User={self.fence.PROBE_UID}
Group={self.fence.PROBE_UID}
ExecStart={gunicorn} --no-control-socket --workers 1 --bind 127.0.0.1:18118 config.wsgi:application
""")
        self.systemctl("daemon-reload")
        # Guest-only: no configured NIC exists for the distribution's wait-online job.
        self.systemctl("mask", "--runtime", "systemd-networkd-wait-online.service")

    def configure_supervisor_root(self):
        pass

    def fixture_service_prefix(self):
        return "mladis-fixture-" + self.root.name.rsplit("-", 1)[-1].lower()

    @staticmethod
    def command(*args, **kwargs):
        proc = subprocess.run(args, timeout=90, capture_output=True, text=True, **kwargs)
        if proc.returncode:
            print(f"\nfixture command {args!r}: {proc.stdout}{proc.stderr}", flush=True)
            proc.check_returncode()
        return proc.stdout.strip()

    def systemctl(self, *args):
        return self.command("systemctl", *args)

    def remove_units(self):
        for name in (self.web, self.pay, self.private):
            subprocess.run(["journalctl", "-b", "-u", name, "--no-pager", "-n", "16", "-o", "cat"],
                           timeout=10, check=False)
        subprocess.run(["systemctl", "stop", self.timer, self.web, self.pay, self.private], timeout=40,
                       capture_output=True, check=False)
        for path in self.unit_files:
            path.unlink(missing_ok=True)
        self.systemctl("daemon-reload")

    def unit(self, unit):
        keys = ("ActiveState", "SubState", "MainPID", "ControlGroup", "InvocationID",
                "Type", "Result", "ExecMainStatus", "Slice", "KillMode", "TimeoutStopUSec", "Restart",
                "InactiveEnterTimestampMonotonic", "InactiveExitTimestampMonotonic")
        return dict(line.split("=", 1) for line in self.systemctl("show", unit, "-p", ",".join(keys)).splitlines())

    def eventually(self, predicate, seconds=12):
        deadline = monotonic() + seconds
        while monotonic() < deadline:
            value = predicate()
            if value:
                return value
            select([], [], [], .025)
        self.fail("timed out waiting for a fixture observation")

    @staticmethod
    def request(port, path):
        with closing(HTTPConnection("127.0.0.1", port, timeout=15)) as conn:
            conn.request("GET", path, headers={"DNT": "1", "Sec-GPC": "1"})
            with conn.getresponse() as response:
                return response.status, response.read()

    def web_reply(self, expected):
        try:
            return self.request(18117, "/")[0] == expected
        except (ConnectionError, TimeoutError):
            return False

    def assert_drained(self, lease, group_paths):
        for path in group_paths:
            events = Path("/sys/fs/cgroup" + path) / "cgroup.events"
            if events.exists() and "populated 1" in events.read_text().splitlines():
                raise ReleaseError("service cgroup still populated")
        # A later gated start changes systemd Result to exec-condition. Retain
        # completion proof of the admitted invocation, not a status read later.
        if (not self.completions or any(self.unit(name)["Result"] not in {"success", "exec-condition"}
                                        for name in (self.web, self.pay))):
            raise ReleaseError("no successful writer completion proof")
        self.fence.freeze(lease)

    def outcomes(self):
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as conn:
            return conn.execute("SELECT kind FROM fixture_outcomes ORDER BY kind").fetchall()

    def test_graceful_services_and_fenced_release(self):
        self.setup_services()
        self.completions = False
        self.systemctl("start", self.web)
        self.eventually(lambda: self.web_reply(200))
        web = self.unit(self.web)
        self.assertEqual((web["KillMode"], web["TimeoutStopUSec"], web["Restart"]), ("mixed", "1min 30s", "on-failure"))
        client = self.fence.watch(subprocess.Popen(
            [sys.executable, "-IB", "-c", "from urllib.request import urlopen; "
             "print(urlopen('http://127.0.0.1:18117/fixture-hold', timeout=20).read().decode())"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ))
        self.eventually((self.root / "results/web.ready").is_file)
        self.systemctl("start", self.timer)
        self.eventually((self.root / "results/payment.ready").is_file)
        pay = self.unit(self.pay)
        self.assertEqual((pay["Type"], pay["ActiveState"]), ("oneshot", "activating"))
        paths = (web["ControlGroup"], pay["ControlGroup"])
        for unit in (web, pay):
            self.assertRegex(unit["InvocationID"], r"^[0-9a-f]{32}$")
            self.assertTrue((Path("/sys/fs/cgroup" + unit["ControlGroup"]) / "cgroup.procs").read_text().split())
        for kind, unit in (("web", web), ("payment", pay)):
            pid = int((self.root / f"results/{kind}.ready").read_bytes())
            self.assertIn(str(pid), (Path("/sys/fs/cgroup" + unit["ControlGroup"]) / "cgroup.procs").read_text().split())
            self.assertIn((pid, "fd"), self.fence.holders())
            print(f"\n{kind} invocation={unit['InvocationID']} slice={unit['Slice']} "
                  f"cgroup={unit['ControlGroup']} pid={pid}", flush=True)
        timer = self.systemctl("show", self.timer, "-p", "Triggers,LastTriggerUSecMonotonic,ActiveState")
        self.assertIn(self.pay, timer)
        print(timer, flush=True)
        closed_at = monotonic()
        broker = self.fence.watch(subprocess.Popen([sys.executable, "-IB", "-c", """
import os, sys
from pathlib import Path
grant = Path(sys.argv[1])
tmp = grant.with_name('close-pending')
with tmp.open('xb') as handle:
    handle.write(b'closed-v1\\n')
    os.fchmod(handle.fileno(), 0o644)
    handle.flush()
    os.fsync(handle.fileno())
tmp.replace(grant)
directory = os.open(grant.parent, os.O_RDONLY | os.O_DIRECTORY)
os.fsync(directory)
os.close(directory)
print('closed', flush=True)
sys.stdin.readline()
""", str(self.fence.grant)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.PIPE, text=True))
        self.assertEqual(self.fence.read_line(broker), "closed")
        SQLiteWriterExclusionFeasibility.stop(broker)
        self.assertEqual(broker.returncode, -signal.SIGKILL)
        lease = self.fence.close()
        with self.assertRaisesRegex(ReleaseError, "populated"):
            self.assert_drained(lease, paths)
        self.assertEqual(self.request(18117, "/fixture-hold")[0], 503)
        self.systemctl("stop", "--no-block", self.web)
        self.assertIsNone(client.poll())
        (self.root / "finish-web").touch()
        out, err = client.communicate(timeout=15)
        self.assertEqual(client.returncode, 0, err)
        self.assertEqual(out.strip(), "fixture committed")
        self.eventually(lambda: self.unit(self.web)["ActiveState"] == "inactive")
        web_ms = round((monotonic() - closed_at) * 1000)
        (self.root / "finish-payment").touch()
        self.eventually(lambda: self.unit(self.pay)["ActiveState"] == "inactive")
        pay_ms = round((monotonic() - closed_at) * 1000)
        log = self.command("journalctl", "--no-pager", "-o", "cat", "_SYSTEMD_INVOCATION_ID=" + web["InvocationID"])
        self.assertIn("Handling signal: term", log)
        self.assertIn("Shutting down: Master", log)
        self.assertIn(f"Worker exiting (pid: {int((self.root / 'results/web.ready').read_bytes())})", log)
        self.assertNotRegex(log, r"SIGKILL|WORKER TIMEOUT|force killing")
        self.completions = all(self.unit(name)["Result"] == "success" for name in (self.web, self.pay))
        self.assertTrue(self.completions)
        self.assertEqual(self.outcomes(), [("payment",), ("web",)])
        # Prove the positive gate independently, while the writer still has
        # filesystem access. Once frozen, CHDIR denial is a second barrier.
        self.assertEqual(self.fence.holders(), set())
        self.systemctl("restart", self.timer)
        self.eventually(lambda: self.unit(self.timer)["SubState"] == "elapsed")
        self.systemctl("restart", self.web)
        self.systemctl("start", self.pay)
        for name in (self.web, self.pay):
            self.assertEqual(self.unit(name)["ActiveState"], "inactive")
            history = self.command("journalctl", "--no-pager", "-o", "cat", "-u", name)
            self.assertIn("Skipped due to 'exec-condition'", history)
            self.assertNotIn("Failed at step CHDIR", history)
        with self.assertRaises(ConnectionError):
            self.request(18117, "/fixture-hold")
        self.assertEqual(self.outcomes(), [("payment",), ("web",)])
        self.assert_drained(lease, paths)
        self.fence.exercise_denial(self.fence.PROBE_UID, self.db)
        stable = file_state(self.db)
        print(f"\nGraceful web retirement={web_ms}ms payment retirement={pay_ms}ms, empty cgroups + writable FD scan",
              flush=True)
        self.rehearse_transaction(lease, paths, stable)

    def rehearse_transaction(self, lease, groups, stable):
        self.systemctl("stop", self.timer)
        self.systemctl("start", self.private)
        self.eventually(lambda: GuestWriterSupervisor.listeners())
        strict = Systemd(self.app, self.web, "http://127.0.0.1:18118/healthz")
        with self.assertRaisesRegex(ReleaseError, "not a verified direct Gunicorn service"):
            strict.validate(recovery=False)

        supervisor = GuestWriterSupervisor(self, lease, groups, stable)
        runtime = FencedSystemd(self.app, supervisor.health, "", supervisor)
        runtime.backup_receipt = str(self.app / "missing-backup-receipt.json")
        transaction = Transaction(self.app, self.plan, runtime)
        with self.assertRaisesRegex(FenceLost, "authenticated fenced journal"):
            runtime.activate()
        supervisor.seal(transaction, "forward")
        with self.assertRaisesRegex(ReleaseError, "backup"):
            transaction.run("forward")
        self.assertFalse(transaction.journal.exists())
        for action, before, after in (("forward", "base", "target"), ("rollback", "target", "base")):
            supervisor.seal(transaction, action)
            runtime.backup_receipt = str(backup_fixture(self.app, self.revisions[before], self.plan[before + "_tag"]))
            started = monotonic()
            transaction.run(action)
            print(f"\nFenced {action} including private readiness={round((monotonic()-started)*1000)}ms", flush=True)
            transaction.verify(after)
            self.assertEqual(transaction.read_identity()[2], after)
            self.assertFalse(transaction.journal.exists())
            self.assertEqual(file_state(self.db), stable)
        supervisor.seal(transaction, "forward")
        runtime.backup_receipt = str(backup_fixture(self.app, self.revisions["base"], self.plan["base_tag"]))
        self.fenced_failure_cases(transaction, supervisor)
        for boundary in ("file", "identity"):
            self.controller_kill_and_recover(transaction, supervisor, boundary)
        self.assertFalse(transaction.journal.exists())
        transaction.verify("base")
        self.assertEqual(transaction.read_identity()[2], "base")
        self.assertEqual(file_state(self.db), stable)
        self.assertEqual(supervisor.writer_state(), supervisor.writers)
        self.systemctl("stop", self.private, self.timer)
        proof = [lease, digest(self.db.read_bytes())]
        replace(self.fence.verified, json_bytes(proof), 0o600)
        with self.assertRaisesRegex(ReleaseError, "verification missing"):
            self.fence.guarded_reopen(lease, proof)
        self.fence.guarded_reopen(lease, proof, approved=True, stop_before_grant=True)
        self.systemctl("start", self.pay)
        self.assertEqual(self.outcomes(), [("payment",), ("web",)])
        self.fence.guarded_reopen(lease, proof, approved=True)
        self.fence.exercise_denial(self.fence.OPERATOR, self.db)
        self.systemctl("start", self.web)
        self.eventually(lambda: self.web_reply(200))
        (self.root / "fail-payment").touch()
        with self.assertRaises(subprocess.CalledProcessError):
            self.systemctl("start", self.pay)
        self.assertEqual(self.unit(self.pay)["Result"], "exit-code")
        self.assertEqual(self.outcomes(), [("payment",), ("web",)])
        failed = self.fence.close()
        self.systemctl("stop", self.web)
        with self.assertRaisesRegex(ReleaseError, "successful writer completion"):
            self.assert_drained(failed, groups)
        self.assertTrue(self.fence.grant_is(self.fence.CLOSED))
        self.assertEqual(digest(self.db.read_bytes()), stable[0])
        self.assertEqual(stat.S_IMODE(self.db.stat().st_mode), 0o660)  # guarded reopen restored writer mode

    def controller_kill_and_recover(self, tx, supervisor, boundary):
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read_fd)
            original = transaction_module.replace

            def interrupt(path, *args, **kwargs):
                original(path, *args, **kwargs)
                if path == (tx.identity if boundary == "identity" else self.app / "bookings/services.py"):
                    os.write(write_fd, b"!")
                    signal.pause()

            try:
                with patch.object(transaction_module, "replace", side_effect=interrupt):
                    tx.run("forward")
            except BaseException:
                import traceback
                traceback.print_exc()
            os._exit(1)
        os.close(write_fd)
        try:
            self.assertTrue(select([read_fd], [], [], 30)[0], "controller did not reach the durable boundary")
            self.assertEqual(os.read(read_fd, 1), b"!")
        finally:
            os.close(read_fd)
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGKILL)
        self.assertTrue(tx.journal.exists())
        self.assertEqual(tx.read_identity()[2], "target" if boundary == "identity" else "base")
        self.assertTrue(self.fence.grant_is(self.fence.CLOSED))
        with self.assertRaisesRegex(ReleaseError, "fenced journal"):
            Transaction(self.app, self.plan, Systemd(self.app, self.web, supervisor.health)).run("recover")
        receipt = tx.adapter.backup_receipt
        pid = os.fork()
        if pid == 0:
            try:
                fresh = FencedSystemd(self.app, supervisor.health, str(receipt), supervisor)
                Transaction(self.app, self.plan, fresh).run("recover")
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)
        tx.verify("base")
        self.assertFalse(tx.journal.exists())
        print(f"\nActual controller SIGKILL at {boundary}; fresh process recovered to base", flush=True)

    def fenced_failure_cases(self, tx, supervisor):
        appeared = supervisor.lease_file
        moved = appeared.with_suffix(".saved")
        appeared.rename(moved)
        try:
            with self.assertRaises(FenceLost):
                tx.run("forward")
        finally:
            moved.rename(appeared)
        appeared.chmod(0o644)
        try:
            with self.assertRaisesRegex(FenceLost, "unprotected writer lease"):
                tx.run("forward")
        finally:
            appeared.chmod(0o600)
        self.assertFalse(tx.journal.exists())
        before = file_state(appeared)
        tx.adapter.backup_receipt = str(backup_fixture(self.app, self.revisions["base"], self.plan["base_tag"],
                                                       stamp="20000101T000000Z"))
        with self.assertRaisesRegex(ReleaseError, "preceding hour"):
            tx.run("forward")
        self.assertEqual(file_state(appeared), before)
        tx.adapter.backup_receipt = str(backup_fixture(self.app, self.revisions["base"], self.plan["base_tag"]))
        with self.db.open("r+b") as leaked:
            with self.assertRaisesRegex(FenceLost, "descriptor"):
                tx.run("forward")
            self.assertFalse(leaked.closed)
        self.db.chmod(0o640)
        try:
            with self.assertRaisesRegex(FenceLost, "modes"):
                tx.run("forward")
        finally:
            self.db.chmod(0o440)
        with self.assertRaisesRegex(FenceLost, "protected runtime changed"):
            tx.run("forward")
        supervisor.seal(tx, "forward")
        tx.adapter.backup_receipt = str(backup_fixture(self.app, self.revisions["base"], self.plan["base_tag"]))
        with self.assertRaisesRegex(FenceLost, "plan and action"):
            tx.run("rollback")
        self.assertFalse(tx.journal.exists())

        with patch.object(supervisor, "boot_mounts", b"unknown fixture inventory"):
            with self.assertRaisesRegex(FenceLost, "supervisor context"):
                tx.run("forward")
        with patch.object(supervisor, "probe_uid", self.fence.OPERATOR):
            with self.assertRaisesRegex(FenceLost, "modes"):
                tx.run("forward")
        with patch.object(supervisor, "listeners", return_value=[("00000000:46C6", "1")]):
            with self.assertRaisesRegex(FenceLost, "private loopback listener"):
                tx.run("forward")
        self.assertFalse(tx.journal.exists())

        # Simulate an independent observer losing proof immediately after a
        # durable source write. A new transaction must authenticate the journal.
        def lose_after_file():
            raise FenceLost("fixture lost proof after source write")

        with patch.object(tx.adapter, "after_file", side_effect=lose_after_file):
            with self.assertRaisesRegex(FenceLost, "lost proof"):
                tx.run("forward")
        self.assertTrue(tx.journal.is_file())
        self.assertNotEqual(file_state(self.app / "bookings/services.py"), tx.plan["base"]["bookings/services.py"])
        record = tx.journal.read_bytes()
        replacement_dir = supervisor.spool / "substitute"
        replacement_dir.mkdir(mode=0o700)
        replacement = replacement_dir / appeared.name
        replace(replacement, appeared.read_bytes(), 0o600)
        with patch.object(supervisor, "lease_file", replacement):
            with self.assertRaisesRegex(FenceLost, "not authenticated"):
                tx.run("recover")
        replacement.unlink()
        replacement_dir.rmdir()
        corrupted = json.loads(record)
        corrupted["backup"]["bytes"] += 1
        tx.journal.write_bytes(json_bytes(corrupted))
        with self.assertRaisesRegex(FenceLost, "not authenticated"):
            tx.run("recover")
        tx.journal.write_bytes(record)
        with patch.object(supervisor, "verify_closed", side_effect=FenceLost("unknown writer during recovery")):
            with self.assertRaisesRegex(FenceLost, "unknown writer"):
                tx.run("recover")
        self.assertTrue(tx.journal.exists())
        tx.run("recover")
        tx.verify("base")
        self.assertFalse(tx.journal.exists())

        def lose_during_preflight(*_):
            self.db.chmod(0o640)

        try:
            with patch.object(tx.adapter, "preflight", side_effect=lose_during_preflight):
                with self.assertRaisesRegex(FenceLost, "modes"):
                    tx.run("forward")
        finally:
            self.db.chmod(0o440)
        self.assertFalse(tx.journal.exists())
        with self.assertRaisesRegex(FenceLost, "protected runtime changed"):
            tx.run("forward")
        supervisor.seal(tx, "forward")
        tx.adapter.backup_receipt = str(backup_fixture(self.app, self.revisions["base"], self.plan["base_tag"]))
        print("\nRejected missing/weak lease, wrong action, old backup, leaked FD, mode drift, "
              "unknown inventory, wrong private binding and altered recovery journal", flush=True)

        # Force a bad expectation for an actual served asset only after the
        # candidate is installed; restoration prepares the original expectation.
        old_health = tx.adapter.health
        original_source = tx.plan["base"]["bookings/services.py"]

        def fail_candidate_health():
            if file_state(self.app / "bookings/services.py") != original_source:
                tx.adapter.bundle = {**tx.adapter.bundle, "js": "0" * 64}
            old_health()

        with patch.object(tx.adapter, "health", side_effect=fail_candidate_health):
            with self.assertRaisesRegex(ReleaseError, "served js bundle differs"):
                tx.run("forward")
        tx.verify("base")
        self.assertFalse(tx.journal.exists())
        print("\nFailed private health verification restored base without starting writers", flush=True)

        real_replace = transaction_module.replace
        verify_closed = supervisor.verify_closed
        proof_unavailable = False

        def drift_at_commit(path, *args, **kwargs):
            nonlocal proof_unavailable
            real_replace(path, *args, **kwargs)
            if path == tx.identity:
                proof_unavailable = True

        def read_proof_at_commit():
            if proof_unavailable:
                raise FenceLost("fixture lost observation at commit")
            verify_closed()

        with patch.object(supervisor, "verify_closed", side_effect=read_proof_at_commit):
            with patch.object(transaction_module, "replace", side_effect=drift_at_commit):
                with self.assertRaisesRegex(FenceLost, "lost observation at commit"):
                    tx.run("forward")
            with self.assertRaisesRegex(FenceLost, "lost observation at commit"):
                tx.run("recover")
        self.assertTrue(tx.journal.exists())
        self.assertEqual(tx.read_identity()[2], "target")
        tx.run("recover")
        self.assertEqual(tx.read_identity()[2], "base")
        self.assertFalse(tx.journal.exists())
        print("\nLost commit observation retained journal; unchanged lease and storage required for recovery", flush=True)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_DISPOSABLE_SYSTEMD_FIXTURE") == "1",
    "requires an opted-in disposable Linux systemd guest",
)
class StandaloneSupervisorQualification(unittest.TestCase):
    """The harness arranges the guest; the separately exec'd supervisor owns the proof."""

    def test_fresh_exec_retains_original_systemd_drain(self):
        import code_only_writer_supervisor as supervisor

        class Guest(SystemdServiceBinding):
            JOB = SystemdServiceBinding.JOB.replace(
                "    execute('payment')", "    execute('payment')\n    print('synthetic job completed', flush=True)",
            )

            def configure_supervisor_root(self):
                old = self.fence.root
                self.addCleanup(shutil.rmtree, supervisor.ROOT)
                old.rename(supervisor.ROOT)
                self.fence.root = supervisor.ROOT
                self.fence.slot = supervisor.ROOT / "slot"
                self.fence.grant = supervisor.GRANT
                self.fence.verified = supervisor.ROOT / "verified"
                self.fence.journal = supervisor.ROOT / "lease"
                os.chown(supervisor.GRANT.parent, 0, 0)

        case = Guest("test_graceful_services_and_fenced_release")
        self.addCleanup(case.doCleanups)
        case.setup_services()
        self.assertEqual((case.web, case.pay, case.timer, case.private), supervisor.UNITS)
        supervisor.STATE.mkdir(mode=0o700)
        replace(supervisor.STATE / "authority.key", os.urandom(32), 0o600)
        replace(supervisor.STATE / "plan.json", json_bytes(case.plan), 0o600)
        (case.root / "admission.lock").chmod(0o644)
        self.addCleanup((case.root / "finish-payment").touch)
        self.addCleanup((case.root / "finish-web").touch)
        script = supervisor.INSTALL / "code_only_writer_supervisor.py"
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}

        def run(action, *, ok=True):
            result = subprocess.run([str(supervisor.PYTHON), "-IB", str(script), action],
                                    env=env, text=True, capture_output=True, timeout=40)
            if ok and result.returncode:
                (case.root / "finish-web").touch()
                (case.root / "finish-payment").touch()
            self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
            return result.stderr

        def exec_test(code):
            return subprocess.Popen(
                [str(supervisor.PYTHON), "-IB", "-c",
                 f"import sys; sys.path.insert(0, {str(supervisor.INSTALL)!r}); " + code],
                env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )

        def backup(side):
            return backup_fixture(case.app, case.revisions[side], case.plan[side + "_tag"])

        case.systemctl("start", case.web)
        case.eventually(lambda: case.web_reply(200))
        visitor = case.fence.watch(subprocess.Popen(
            [sys.executable, "-IB", "-c", "from urllib.request import urlopen; "
             "print(urlopen('http://127.0.0.1:18117/fixture-hold', timeout=25).read().decode())"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ))
        case.eventually((case.root / "results/web.ready").is_file)
        case.systemctl("start", case.timer)
        case.eventually((case.root / "results/payment.ready").is_file)
        began = monotonic()
        run("close")
        intent = file_state(supervisor.StandaloneSupervisor.intent)
        self.assertIn("not drained", run("seal", ok=False))
        self.assertEqual(case.request(18117, "/fixture-hold")[0], 503)
        case.systemctl("stop", "--no-block", case.web)
        (case.root / "finish-web").touch()
        self.assertIn("fixture committed", visitor.communicate(timeout=20)[0])
        case.eventually(lambda: case.unit(case.web)["ActiveState"] == "inactive")
        (case.root / "finish-payment").touch()
        case.eventually(lambda: case.unit(case.pay)["ActiveState"] == "inactive")
        case.systemctl("stop", case.timer)
        self.assertEqual(case.outcomes(), [("payment",), ("web",)])
        with case.db.open("r+b") as holder:
            self.assertIn("writable SQLite descriptor", run("seal", ok=False))
            self.assertFalse(holder.closed)
        import mmap
        with case.db.open("r+b") as handle:
            mapping = mmap.mmap(handle.fileno(), 0)
        with mapping:
            # The kernel may retain a writable duplicate as well as the map.
            self.assertRegex(run("seal", ok=False), "writable (SQLite descriptor|shared SQLite mapping)")
        run("seal")
        print(f"\nStandalone closed and sealed in {round((monotonic()-began)*1000)}ms", flush=True)
        drain = file_state(supervisor.StandaloneSupervisor.drain)
        stable = file_state(case.db)
        case.systemctl("start", case.private)
        case.eventually(GuestWriterSupervisor.listeners)
        case.fence.exercise_denial(supervisor.PROBE, case.db)
        unsafe = """
from unittest.mock import patch
import code_only_writer_supervisor as s
original = s.systemd_show
def wrong_user(unit):
    props = original(unit)
    return dict(props, User="0") if unit == s.PRIVATE else props
with patch.object(s, 'systemd_show', wrong_user):
    s.StandaloneSupervisor().private_identity()
"""
        with exec_test(unsafe) as proc:
            _, err = proc.communicate(timeout=15)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("unsafe private service", err)

        # Non-login identities cannot use direct storage, admission or service-control paths.
        denied = """
from pathlib import Path
import os, subprocess, sys
root, script = map(Path, sys.argv[1:])
app = root / "airbnb_agent"
for path in (app / "db.sqlite3", app / "db.sqlite3-wal", app / "db.sqlite3-shm",
             root / "control/grant", root / "release-lease/fenced-release.json", script):
    try: path.open("ab").close()
    except PermissionError: pass
    else: raise AssertionError("write allowed")
try: app.rename(app.with_name("replacement"))
except PermissionError: pass
else: raise AssertionError("directory replacement allowed")
try: os.setuid(61002)
except PermissionError: pass
else: raise AssertionError("writer identity acquired")
r = subprocess.run(["/usr/bin/systemctl", "--no-ask-password", "start",
                    "mladis-fixture-standalone-payment.service"], capture_output=True, timeout=8)
assert r.returncode
"""
        for uid in (case.fence.OPERATOR, case.fence.COORDINATOR):
            with case.fence.invoke(uid, ["-IB", "-c", denied, str(case.root), str(script)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
                _, err = proc.communicate(timeout=15)
                self.assertEqual(proc.returncode, 0, err)
        self.assertIn("operation", run("/usr/bin/id", ok=False))
        run("prepare-forward")
        backup("base")
        before = case.unit(case.web), case.unit(case.pay), case.unit(case.timer)
        fixture = supervisor.StandaloneSupervisor()
        with patch.object(fixture, "lease_file", supervisor.STATE / "missing-lease.json"):
            with self.assertRaises(FileNotFoundError):
                fixture.execute("forward")
        run("forward")
        run("prepare-rollback")
        backup("target")
        run("rollback")
        self.assertEqual((case.unit(case.web), case.unit(case.pay), case.unit(case.timer)), before)
        print("\nIndependent CLI forward and rollback passed; writer invocations unchanged", flush=True)
        run("prepare-forward")
        backup("base")
        failed_health = """
import code_only_writer_supervisor as s
from code_only_runtime import FencedSystemd
from unittest.mock import patch
old = FencedSystemd.health
def reject(self):
    if s.file_state(s.APP / 'bookings/services.py') == self.supervisor.plan['target']['bookings/services.py']:
        self.bundle['js'] = '0' * 64
    return old(self)
with patch.object(FencedSystemd, 'health', reject):
    s.StandaloneSupervisor().execute('forward')
"""
        with exec_test(failed_health) as proc:
            _, err = proc.communicate(timeout=30)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("served js bundle differs", err)
        self.assertFalse((case.app / ".mladis-code-only/pending.json").exists())
        self.assertEqual(file_state(case.db), stable)
        print("\nReal private asset mismatch restored the original source and identity", flush=True)

        interruption = """
import os, signal
from unittest.mock import patch
import code_only_writer_supervisor as s
import code_only_transaction as t
old = t.replace
def pause(path, *args, **kwargs):
    old(path, *args, **kwargs)
    if path == s.APP / 'bookings/services.py':
        print("durable source write", flush=True)
        signal.pause()
with patch.object(t, 'replace', pause):
    s.StandaloneSupervisor().execute('forward')
"""
        guest = case.fence.watch(exec_test(interruption))
        self.assertTrue(select([guest.stdout], [], [], 30)[0], "exec controller did not reach source write")
        self.assertEqual(guest.stdout.readline().strip(), "durable source write", guest.stderr.read() if guest.poll() else "")
        guest.kill()
        self.assertEqual(guest.wait(timeout=8), -signal.SIGKILL)
        pending = case.app / ".mladis-code-only/pending.json"
        self.assertTrue(pending.exists())
        self.assertEqual(file_state(supervisor.StandaloneSupervisor.intent), intent)
        self.assertEqual(file_state(supervisor.StandaloneSupervisor.drain), drain)
        self.assertIn("unfinished", run("prepare-forward", ok=False))
        run("reopen", ok=False)
        lost = """
from unittest.mock import patch
import code_only_writer_supervisor as s
with patch.object(s.StandaloneSupervisor, 'drain', s.STATE / 'missing-drain.json'):
    s.StandaloneSupervisor().execute('recover')
"""
        with exec_test(lost) as proc:
            _, err = proc.communicate(timeout=25)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("missing-drain.json", err)
        self.assertTrue(pending.exists())
        self.assertTrue(case.fence.grant_is(case.fence.CLOSED))
        proof = supervisor.StandaloneSupervisor.drain
        saved = proof.read_bytes()
        bad = supervisor.STATE / "bad-drain.json"
        replace(bad, saved.replace(b'"mac":"', b'"mac":"0'), 0o600)
        tamper = """
from unittest.mock import patch
import code_only_writer_supervisor as s
with patch.object(s.StandaloneSupervisor, 'drain', s.STATE / 'bad-drain.json'):
    s.StandaloneSupervisor().execute('recover')
"""
        with exec_test(tamper) as proc:
            _, err = proc.communicate(timeout=25)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("authentication failed", err)
        self.assertTrue(pending.exists())
        run("recover")
        self.assertFalse(pending.exists())
        self.assertEqual(file_state(case.db), stable)
        self.assertEqual(case.outcomes(), [("payment",), ("web",)])
        print("\nFresh exec recovered after controller SIGKILL without sampling a new drain", flush=True)
        run("reopen", ok=False)
        fixture = supervisor.StandaloneSupervisor()
        release_lease = supervisor.read(fixture.lease_file, 0o600)[0]
        supervisor.publish(supervisor.STATE / "reopen.json", [release_lease, fixture.tx.read_identity()[2]])
        run("reopen")
        self.assertTrue(case.fence.grant_is(case.fence.OPEN))
        self.assertIn("original admission context changed", run("reopen", ok=False))
        self.assertEqual(digest(case.db.read_bytes()), stable[0])
        self.assertEqual(case.unit(case.web)["ActiveState"], "inactive")
        self.assertEqual(case.unit(case.pay)["ActiveState"], "inactive")
        case.fence.exercise_denial(case.fence.OPERATOR, case.db)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_SPLIT_DISK_FIXTURE") == "1",
    "requires networkless systemd guest with a disposable persistent disk",
)
class SplitInstallationRehearsal(unittest.TestCase):
    BASELINE = "cb1b89edb48a25a9213c45cd818cd1e5ad619a4d"
    TAG = "release/2026.12.12-3"
    ROOT = Path("/rehearsal")
    OLD_UID, WEB, PROBE, PAYMENT, DATA = 61001, 61002, 61004, 61005, 61006
    PRIVATE = "fixture-cutover-private.service"
    WRITER = "fixture-cutover-web.service"
    ORIGIN_UNIT = "fixture-cutover-origin.service"
    JOB = "fixture-cutover-payment.service"
    TIMER = "fixture-cutover-payment.timer"
    SYNTHETIC = """
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

root = Path("/rehearsal")
grant = root / "grant"
marker = root / "signals"
mode = sys.argv[1]
if not grant.is_file() or grant.read_bytes() != b"open\\n":
    raise SystemExit(77)
db, media = map(Path, sys.argv[2:4])
if mode.startswith("job"):
    marker.joinpath(mode + ".ready").touch()
    limit = time.monotonic() + 12
    while mode == "job-held" and not marker.joinpath("complete").exists():
        if time.monotonic() > limit:
            raise SystemExit(2)
        time.sleep(.025)
    if mode == "job-failed":
        print("OUTCOME synthetic failure", flush=True)
        raise SystemExit(3)
    with closing(sqlite3.connect(db)) as conn, conn:
        for item in ("event-A", "event-A", "event-B"):
            conn.execute("INSERT OR IGNORE INTO callbacks VALUES (?)", (item,))
    print("OUTCOME committed event-A event-B", flush=True)
else:
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE fixture_rows SET value='new-value' WHERE id='edit'")
        conn.execute("DELETE FROM fixture_rows WHERE id='delete'")
        conn.execute("INSERT INTO fixture_rows VALUES ('new', 'post-reopen')")
    media.joinpath("edit.txt").write_bytes(b"new-media")
    media.joinpath("delete.txt").unlink()
    media.joinpath("new.txt").write_bytes(b"post-reopen-media")
    print("OUTCOME web committed newer rows and media", flush=True)
"""
    ORIGIN = """
import time
from pathlib import Path
from config.wsgi import application as django

def application(environ, start_response):
    grant = Path("/rehearsal/grant")
    if not grant.is_file() or grant.read_bytes() != b"open\\n":
        start_response("503 Service Unavailable", [("Retry-After", "120"), ("Cache-Control", "no-store")])
        return [b"fixture maintenance"]
    if environ["PATH_INFO"] == "/fixture-admitted":
        signals = Path("/rehearsal/signals")
        signals.joinpath("web.ready").touch()
        limit = time.monotonic() + 10
        while not signals.joinpath("web.finish").exists():
            if time.monotonic() >= limit:
                raise RuntimeError("synthetic admitted request timed out")
            time.sleep(.025)
        start_response("200 OK", [])
        return [b"admitted before closure"]
    return django(environ, start_response)
"""

    def setUp(self):
        self.assertEqual(Path("/proc/1/comm").read_text().strip(), "systemd")
        self.assertEqual(os.listdir("/sys/class/net"), ["lo"])
        self.assertNotEqual(self.ROOT.stat().st_dev, Path("/").stat().st_dev)
        self.assertTrue(any(" /rehearsal " in line and " - ext4 /dev/vda " in line
                            for line in Path("/proc/self/mountinfo").read_text().splitlines()))
        self.old = self.ROOT / "legacy/airbnb_agent"
        self.new = self.ROOT / "opt/airbnb_agent"
        self.store = self.ROOT / "var/data"
        self.state = self.ROOT / "install-state"
        self.conf = self.ROOT / "config"
        self.grant = self.ROOT / "grant"
        self.boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.units = (self.PRIVATE, self.ORIGIN_UNIT, self.WRITER, self.JOB, self.TIMER)
        self.addCleanup(self.remove_units)

    @staticmethod
    def shell(*args, **kwargs):
        return subprocess.run(args, text=True, capture_output=True, timeout=45,
                              env={"PATH": "/usr/local/bin:/usr/bin:/bin"}, **kwargs)

    def command(self, *args, **kwargs):
        proc = self.shell(*args, **kwargs)
        self.assertEqual(proc.returncode, 0, f"{args}: {proc.stdout} {proc.stderr}")
        return proc.stdout.strip()

    def systemd(self, *args):
        return self.command("/usr/bin/systemctl", *args)

    def show(self, service):
        out = self.systemd("show", "--all", service, "-p",
                           "MainPID,ActiveState,SubState,ControlGroup,InvocationID,Result,User,ConditionResult")
        return dict(line.split("=", 1) for line in out.splitlines())

    def wait_until(self, callback, timeout=10):
        until = monotonic() + timeout
        while monotonic() < until:
            result = callback()
            if result:
                return result
            select([], [], [], .025)
        self.fail("timed out waiting for guest observation")

    def remove_units(self):
        for unit in self.units:
            reported = self.shell("/usr/bin/journalctl", "-u", unit, "-n", "12", "-o", "cat", "--no-pager")
            if reported.stdout.strip() != "-- No entries --":
                print(reported.stdout.strip(), flush=True)
            self.shell("/usr/bin/systemctl", "stop", unit)
            (Path("/run/systemd/system") / unit).unlink(missing_ok=True)
        self.shell("/usr/bin/systemctl", "daemon-reload")

    def unit(self, name, settings):
        path = Path("/run/systemd/system") / name
        replace(path, ("[Unit]\nDefaultDependencies=no\n" + settings).encode(), 0o644)

    def binding(self, side):
        app = self.old if side == "legacy" else self.new
        data = app if side == "legacy" else self.store
        return app, data / "db.sqlite3", data / "media"

    def write_binding(self, side, db, media):
        app, _, _ = self.binding(side)
        # This module is fixture service configuration, not a changed app file.
        # Use pinned settings and supply only relocated DB/media and offline test policy.
        replace(self.conf / "fixture_settings.py", f"""
from config.settings import *
DATABASES = {{'default': {{'ENGINE': 'django.db.backends.sqlite3', 'NAME': {db.as_uri() + '?mode=ro'!r},
                          'OPTIONS': {{'uri': True}}}}}}
MEDIA_ROOT = {str(media)!r}
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
""".encode(), 0o644)
        self.unit(self.PRIVATE, f"""[Service]
User={self.PROBE}
Group={self.PROBE}
WorkingDirectory={app}
Environment=PYTHONPATH={self.conf} DJANGO_SETTINGS_MODULE=fixture_settings
Environment=SECRET_KEY=synthetic-only DEBUG=False ALLOWED_HOSTS=127.0.0.1 SITE_DOMAIN=127.0.0.1
NoNewPrivileges=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_UNIX
ExecStart={sys.executable} -B -m gunicorn --no-control-socket --workers 1 --bind 127.0.0.1:18118 config.wsgi:application
""")
        self.systemd("daemon-reload")

    def exercise_origin(self, side, db, media):
        app, _, _ = self.binding(side)
        self.write_binding(side, db, media)
        uid = self.OLD_UID if side == "legacy" else self.WEB
        self.unit(self.ORIGIN_UNIT, f"""[Service]
User={uid}
Group={uid}
SupplementaryGroups={self.DATA} {self.PROBE}
WorkingDirectory={app}
Environment=PYTHONPATH={self.conf} DJANGO_SETTINGS_MODULE=fixture_settings
Environment=SECRET_KEY=synthetic-only DEBUG=False ALLOWED_HOSTS=127.0.0.1 SITE_DOMAIN=127.0.0.1
NoNewPrivileges=yes
CapabilityBoundingSet=
KillMode=mixed
TimeoutStopSec=15
ExecStart={sys.executable} -B -m gunicorn --no-control-socket --workers 1 --threads 2 --bind 127.0.0.1:18117 fixture_origin:application
""")
        self.systemd("daemon-reload")
        self.systemd("start", self.ORIGIN_UNIT)

        def response():
            try:
                return SystemdServiceBinding.request(18117, "/healthz")[0]
            except (OSError, TimeoutError):
                return None
        self.assertEqual(self.wait_until(response), 503)
        # This fixture gate admits GET only to a read-only Django binding.
        replace(self.grant, b"open\n", 0o644)
        try:
            self.assertEqual(response(), 200)
            running = self.show(self.ORIGIN_UNIT)
            signals = self.ROOT / "signals"
            for item in ("web.ready", "web.finish"):
                (signals / item).unlink(missing_ok=True)
            with subprocess.Popen([sys.executable, "-IB", "-c",
                                   "from urllib.request import urlopen; "
                                   "print(urlopen('http://127.0.0.1:18117/fixture-admitted', timeout=10).read().decode())"],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as client:
                self.wait_until((signals / "web.ready").exists)
                replace(self.grant, b"closed\n", 0o644)
                self.assertEqual(response(), 503)
                self.systemd("stop", "--no-block", self.ORIGIN_UNIT)
                self.assertIsNone(client.poll())
                (signals / "web.finish").touch()
                out, err = client.communicate(timeout=12)
                self.assertEqual(client.returncode, 0, err)
                self.assertEqual(out.strip(), "admitted before closure")
        finally:
            replace(self.grant, b"closed\n", 0o644)
        self.wait_until(lambda: self.show(self.ORIGIN_UNIT)["ActiveState"] == "inactive")
        log = self.command("/usr/bin/journalctl", "-o", "cat", "--no-pager",
                           "_SYSTEMD_INVOCATION_ID=" + running["InvocationID"])
        self.assertIn("Shutting down: Master", log)
        print(f"{side} origin: 503 closed, 200 admitted, 503 on drain, graceful stopped unit", flush=True)

    def verify_readiness(self, side, db, media):
        app, _, _ = self.binding(side)
        frozen = self.manifest(db, media)
        self.write_binding(side, db, media)
        self.systemd("restart", self.PRIVATE)
        start = monotonic()
        runtime = Runtime(app, "http://127.0.0.1:18118/healthz")
        runtime.bundle = {kind: digest((app / "bookings" / "static" / STATIC_DIR / f"app.{kind}").read_bytes())
                          for kind in ("js", "css")}
        runtime.health()
        status = self.show(self.PRIVATE)
        pid = status["MainPID"]
        self.assertEqual(status["User"], str(self.PROBE))
        self.assertEqual(Path(f"/proc/{pid}/cwd").resolve(), app)
        verify = """
import django, os, sqlite3, sys
from pathlib import Path
from django.conf import settings
django.setup()
db, media = map(Path, sys.argv[1:])
with sqlite3.connect(settings.DATABASES['default']['NAME'], uri=True) as conn:
    assert Path(conn.execute('PRAGMA database_list').fetchone()[2]) == db
    assert conn.execute('PRAGMA quick_check').fetchone() == ('ok',)
    assert Path(settings.MEDIA_ROOT) == media
    try: conn.execute('CREATE TABLE forbidden (x)')
    except sqlite3.OperationalError as exc: assert 'readonly' in str(exc)
    else: raise AssertionError('private SQL write allowed')
assert media.joinpath('edit.txt').is_file()
try: os.open(db, os.O_RDWR)
except PermissionError: pass
else: raise AssertionError('probe can open db writable')
for path in (Path(str(db)+'-wal'), Path(str(db)+'-shm'), media/'edit.txt'):
    try: path.open('ab').close()
    except PermissionError: pass
    else: raise AssertionError('probe can write to '+str(path))
"""
        proc = subprocess.run([sys.executable, "-B", "-c", verify, str(db), str(media)],
                              cwd=app, user=self.PROBE, group=self.PROBE, extra_groups=[],
                              env={"PATH": os.defpath, "PYTHONPATH": str(self.conf),
                                   "DJANGO_SETTINGS_MODULE": "fixture_settings", "SECRET_KEY": "synthetic-only"},
                              capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(frozen, self.manifest(db, media))
        self.systemd("stop", self.PRIVATE)
        print(f"private {side} health/home/assets/binding passed: {round((monotonic()-start)*1000)}ms", flush=True)

    def sidecars_absent(self, db):
        self.assertFalse(any(os.path.lexists(str(db) + s) for s in ("-wal", "-shm", "-journal")))

    def manifest(self, db, media):
        self.sidecars_absent(db)
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            self.assertEqual(conn.execute("PRAGMA quick_check").fetchall(), [("ok",)])
            return {
                "db_sha256": digest(db.read_bytes()), "db_size": db.stat().st_size,
                "logical_sha256": digest(json_bytes(list(conn.iterdump()))),
                "rows": conn.execute("SELECT * FROM fixture_rows ORDER BY id").fetchall(),
                "callbacks": conn.execute("SELECT * FROM callbacks ORDER BY event").fetchall(),
                "media": {str(p.relative_to(media)): [p.stat().st_size, digest(p.read_bytes())]
                          for p in sorted(media.rglob("*")) if p.is_file()},
            }

    def publish(self, stage, **facts):
        record = {"boot": self.boot, "stage": stage, **facts}
        dst = self.state / (stage + ".json")
        self.assertFalse(os.path.lexists(dst))
        replace(dst, json_bytes(record), 0o600)
        return dst

    def interrupt_controller(self, boundary):
        """Real child death, with no writer grant and no fabricated release journal."""
        state = self.state / (boundary + ".json")
        script = """
import os, signal, sys
from pathlib import Path
from code_only_transaction import replace
path = Path(sys.argv[1])
if sys.argv[2] == 'publish':
    replace(path, b'{"installation_fixture":"completed"}\\n', 0o600)
print('at boundary', flush=True)
signal.pause()
"""
        hooks = str(Path(__file__).parent)
        with subprocess.Popen(
            [sys.executable, "-B", "-c", script, str(state), "publish" if boundary == "after-complete" else "wait"],
            env={"PATH": os.defpath, "PYTHONPATH": hooks}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as child:
            try:
                self.assertTrue(select([child.stdout], [], [], 8)[0])
                self.assertEqual(child.stdout.readline().strip(), "at boundary")
            finally:
                child.kill()
                child.wait(timeout=8)
        self.assertEqual(child.returncode, -signal.SIGKILL)
        self.assertEqual(self.grant.read_bytes(), b"closed\n")
        self.assertEqual(state.exists(), boundary == "after-complete")
        print(f"controller SIGKILL at {boundary}: positive grant absent", flush=True)

    def stage_source(self):
        sources = Path("/snapshots") / self.BASELINE
        manifest = json.loads((sources / "source.json").read_bytes())
        for app in (self.old, self.new):
            app.parent.mkdir(parents=True)
            shutil.copytree(sources / "airbnb_agent", app)
            self.verify_source(app, manifest)
            replace(app / Transaction.IDENTITY,
                    json_bytes({"release": self.TAG, "commit_sha": self.BASELINE}), 0o644)
            (app / ".venv/bin").mkdir(parents=True)
            (app / ".venv/bin/python").symlink_to(sys.executable)
            # Only synthetic fixture values are readable by the private probe.
            replace(app / ".env", b"SECRET_KEY=synthetic-only\nDEBUG=False\nALLOWED_HOSTS=127.0.0.1\n", 0o644)
            env = {"PATH": os.defpath, "DEBUG": "False", "SECRET_KEY": "synthetic-only"}
            if app == self.old:
                # Build a synthetic baseline database, never advance the baseline afterward.
                self.command(sys.executable, "-B", "manage.py", "migrate", "--noinput", "--verbosity=0", cwd=app)
                self.command(sys.executable, "-B", "manage.py", "shell", "-c",
                             "from bookings.models import SiteSettings; SiteSettings.current()", cwd=app)
            proc = subprocess.run([sys.executable, "-B", "manage.py", "collectstatic", "--noinput", "--verbosity=0"],
                                  cwd=app, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        return manifest

    def verify_source(self, app, manifest):
        for rel, sha in manifest.items():
            self.assertEqual(digest((app / rel).read_bytes()), sha, rel)

    def freeze(self, db, media):
        self.sidecars_absent(db)
        os.chown(db.parent, 0, self.PROBE)
        db.parent.chmod(0o750)
        os.chown(db, 0, self.PROBE)
        db.chmod(0o440)
        for path in (media, *media.rglob("*")):
            os.chown(path, 0, self.PROBE)
            path.chmod(0o750 if path.is_dir() else 0o440)

    def verify_trusted_tools(self):
        import pwd

        for uid in (self.OLD_UID, self.WEB, self.PAYMENT, self.PROBE, 61003):
            self.assertEqual(pwd.getpwuid(uid).pw_shell, "/usr/sbin/nologin")
        targets = (Path(sys.executable).resolve(), Path(sys.prefix) / "lib/python3.13",
                   self.conf, self.new, self.state)
        for target in targets:
            for path in (target, *target.parents):
                info = path.lstat()
                self.assertEqual(info.st_uid, 0, str(path))
                self.assertFalse(info.st_mode & 0o022, str(path))

    def permissions_for_writes(self, db, media, *, legacy=False):
        owner, group = (self.OLD_UID, self.OLD_UID) if legacy else (0, self.DATA)
        for path in (db.parent, db, media, *media.rglob("*")):
            os.chown(path, owner, group)
            path.chmod((0o755 if legacy else 0o2770) if path.is_dir() else (0o644 if legacy else 0o660))

    def move_data(self, source, destination):
        _, db, media = self.binding(source)
        _, target_db, target_media = self.binding(destination)
        self.assertEqual(self.grant.read_bytes(), b"closed\n")
        self.assertTrue(db.is_file() and media.is_dir() and not db.is_symlink() and not media.is_symlink())
        self.assertFalse(os.path.lexists(target_db) or os.path.lexists(target_media))
        self.sidecars_absent(db)
        db.rename(target_db)
        media.rename(target_media)
        for folder in (db.parent, target_db.parent):
            transaction_module.sync_dir(folder)
        self.assertFalse(os.path.lexists(db) or os.path.lexists(media))
        self.assertEqual(target_db.stat().st_nlink, 1)
        return target_db, target_media

    def require_no_writers(self, db):
        from code_only_writer_supervisor import writer_holders

        st = db.stat()
        writer_holders({(os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)})
        for unit in (self.WRITER, self.ORIGIN_UNIT, self.JOB, self.TIMER):
            self.assertNotIn(self.show(unit).get("ActiveState"), ("active", "activating", "deactivating"))

    def check_actor_denials(self, db, media):
        script = """
import os, sys
from pathlib import Path
db, media, old, config, control, grant = map(Path, sys.argv[1:])
for path in (db, Path(str(db)+'-wal'), Path(str(db)+'-shm'), media/'edit.txt', old,
             config/'fixture_settings.py', control/'override.json', grant):
    try: path.open('ab').close()
    except PermissionError: pass
    else: raise AssertionError(str(path))
for path in (db.parent, media):
    try: path.rename(path.with_name('replaced'))
    except PermissionError: pass
    else: raise AssertionError('replace: '+str(path))
try: os.setuid(61002)
except PermissionError: pass
else: raise AssertionError('writer identity allowed')
"""
        for uid in (self.OLD_UID, 61003):
            r = subprocess.run([sys.executable, "-IB", "-c", script, str(db), str(media),
                                str(self.old / "db.sqlite3"), str(self.conf), str(self.state), str(self.grant)],
                               user=uid, group=uid, extra_groups=[], capture_output=True, text=True, timeout=10)
            self.assertEqual(r.returncode, 0, r.stderr)

    def write_job(self, name, mode, db, media, *, uid=None):
        uid = self.PAYMENT if uid is None else uid
        self.unit(name, f"""[Service]
Type=oneshot
User={uid}
Group={uid}
SupplementaryGroups={self.DATA}
NoNewPrivileges=yes
CapabilityBoundingSet=
ExecCondition={sys.executable} -I -c "import sys; from pathlib import Path; sys.exit(0 if Path('/rehearsal/grant').read_bytes()==bytes((111,112,101,110,10)) else 1)"
ExecStart={sys.executable} -IB {self.conf}/synthetic.py {mode} {db} {media}
""")
        self.systemd("daemon-reload")

    def check_skipped(self, unit):
        reported = self.show(unit)
        self.assertEqual(reported["ActiveState"], "inactive")
        log = self.command("/usr/bin/journalctl", "-o", "cat", "--no-pager", "-u", unit)
        self.assertIn("Skipped due to 'exec-condition'", log)

    def job_outcomes(self, db, media):
        self.write_job(self.JOB, "job-held", db, media)
        self.unit(self.TIMER, f"[Timer]\nUnit={self.JOB}\nOnActiveSec=0.05s\nAccuracySec=0.01s\n")
        self.systemd("daemon-reload")
        self.assertEqual(self.show(self.JOB)["ActiveState"], "inactive")
        # A real timer queues the oneshot behind an ordering dependency; the
        # execution condition must sample the closed grant when it is released.
        blocker = "fixture-cutover-queue.service"
        self.addCleanup((Path("/run/systemd/system") / blocker).unlink, missing_ok=True)
        self.unit(blocker, "[Service]\nType=oneshot\nExecStart=/usr/bin/sleep 1\n")
        path = Path("/run/systemd/system") / self.JOB
        replace(path, path.read_bytes().replace(b"[Service]", f"After={blocker}\n[Service]".encode()), 0o644)
        self.systemd("daemon-reload")
        self.systemd("start", "--no-block", blocker, self.JOB)
        self.wait_until(lambda: self.JOB in self.systemd("list-jobs", "--no-legend", "--no-pager"))
        replace(self.grant, b"closed\n", 0o644)
        self.wait_until(lambda: self.JOB not in self.systemd("list-jobs", "--no-legend", "--no-pager"))
        self.check_skipped(self.JOB)
        self.assertFalse((self.ROOT / "signals/job-held.ready").exists())
        self.write_job(self.JOB, "job-held", db, media)
        replace(self.grant, b"open\n", 0o644)
        self.systemd("start", self.TIMER)
        self.wait_until((self.ROOT / "signals/job-held.ready").exists)
        original = self.show(self.JOB)
        self.assertEqual(original["ActiveState"], "activating")
        replace(self.grant, b"closed\n", 0o644)
        self.systemd("stop", self.TIMER)
        (self.ROOT / "signals/complete").touch()
        self.wait_until(lambda: self.show(self.JOB)["ActiveState"] == "inactive")
        self.systemd("start", self.JOB)
        self.check_skipped(self.JOB)
        history = self.command("/usr/bin/journalctl", "-o", "cat", "--no-pager",
                               "_SYSTEMD_INVOCATION_ID=" + original["InvocationID"])
        self.assertIn("OUTCOME committed event-A event-B", history)
        group = Path("/sys/fs/cgroup") / original["ControlGroup"].lstrip("/") / "cgroup.events"
        if group.exists():
            self.assertIn("populated 0", group.read_text())
        self.write_job(self.JOB, "job-failed", db, media)
        replace(self.grant, b"open\n", 0o644)
        self.systemd("start", "--no-block", self.JOB)
        self.wait_until(lambda: self.show(self.JOB)["ActiveState"] == "failed")
        failed = self.show(self.JOB)
        self.assertEqual(failed["Result"], "exit-code")
        failure = self.command("/usr/bin/journalctl", "-o", "cat", "--no-pager",
                               "_SYSTEMD_INVOCATION_ID=" + failed["InvocationID"])
        self.assertIn("OUTCOME synthetic failure", failure)
        replace(self.grant, b"closed\n", 0o644)
        self.assertNotEqual(original["InvocationID"], failed["InvocationID"])
        print("idle, queued denial, timer-active original commit, later gated start and failed epoch distinct", flush=True)

    def adapter_refusals(self, db, media, receipt):
        import code_only_writer_supervisor as standalone
        baseline_only = {"profile": "installation-baseline-only", "target_sha": self.BASELINE}
        s = object.__new__(standalone.StandaloneSupervisor)
        adapter = FencedSystemd(self.new, s.health, str(receipt), s)
        self.assertNotEqual(db, self.new / "db.sqlite3")
        self.assertNotEqual(media, self.new / "media")
        with self.assertRaisesRegex(FenceLost, "unexpected supervisor directory mode") as mode:
            adapter.runtime_fact()
        self.new.chmod(0o750)
        try:
            with self.assertRaises(FileNotFoundError) as absent:
                adapter.runtime_fact()
        finally:
            self.new.chmod(0o755)
        self.assertEqual(Path(absent.exception.filename), self.new / "db.sqlite3")
        staged_receipt = self.state / receipt.name
        replace(staged_receipt, receipt.read_bytes(), 0o600)
        with self.assertRaisesRegex(ReleaseError, "existing runtime backup directory") as incompatible:
            verify_backup_receipt(self.new, staged_receipt, self.BASELINE, self.TAG, self.state)
        with self.assertRaisesRegex(FenceLost, "exact isolated application pair") as profile:
            with adapter.hold_fence(type("BaselineOnly", (), {"plan": baseline_only, "app": self.new})(), "forward"):
                self.fail("unchanged fenced release accepted an installation action")
        cmd = [sys.executable, "-IB", str(standalone.INSTALL / "code_only_writer_supervisor.py"), "seal"]
        result = self.shell(*cmd)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"'{standalone.ROOT}'", result.stderr)
        for error in (mode.exception, absent.exception, incompatible.exception, profile.exception):
            print(f"UNCHANGED CONTRACT HOLD: {error}", flush=True)
        print("UNCHANGED SUPERVISOR HOLD: " + result.stderr.strip(), flush=True)
        self.assertFalse((self.new / ".mladis-code-only/pending.json").exists())

    def test_install_inverse_with_newer_data(self):
        if os.getenv("MLADIS_REHEARSAL_REBOOT") == "1":
            record = self.state / "reboot-record.json"
            proof = json.loads(record.read_bytes())
            self.assertNotEqual(proof["boot"], self.boot)
            self.assertEqual(self.grant.read_bytes(), b"closed\n")
            for unit in self.units:
                self.assertNotIn(self.show(unit).get("ActiveState"), ("active", "activating"))
            db, media = self.binding("legacy")[1:]
            self.assertEqual(json_bytes(self.manifest(db, media)), json_bytes(proof["manifest"]))
            self.assertFalse((self.store / "db.sqlite3").exists())
            self.assertEqual(file_state(record)[1], 0o600)
            print("REBOOT PASS: different boot ID, retained current dataset and original record, admission closed, no new lease", flush=True)
            return

        self.state.mkdir(mode=0o700)
        self.conf.mkdir(mode=0o755)
        self.store.mkdir(parents=True, mode=0o755)
        signals = self.ROOT / "signals"
        signals.mkdir()
        os.chown(signals, 0, self.DATA)
        signals.chmod(0o2770)
        replace(self.conf / "synthetic.py", self.SYNTHETIC.encode(), 0o644)
        replace(self.conf / "fixture_origin.py", self.ORIGIN.encode(), 0o644)
        replace(self.grant, b"closed\n", 0o644)
        sources = self.stage_source()
        self.verify_trusted_tools()
        app, db, media = self.binding("legacy")
        media.mkdir(exist_ok=True)
        for name, data in {"edit.txt": b"old-media", "delete.txt": b"remove-media",
                           "retained.bin": b"fixture-media\0" * (1 << 16)}.items():
            (media / name).write_bytes(data)
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.executescript("""
                CREATE TABLE fixture_rows (id TEXT PRIMARY KEY, value TEXT);
                INSERT INTO fixture_rows VALUES ('edit','old'), ('delete','remove'), ('keep','stable');
                CREATE TABLE callbacks (event TEXT PRIMARY KEY);
                CREATE TABLE padding (payload BLOB);
                INSERT INTO padding VALUES (zeroblob(1048576));
            """)
        self.permissions_for_writes(db, media, legacy=True)
        os.chown(app.parent, self.OLD_UID, self.OLD_UID)
        self.assertEqual((app.parent.stat().st_uid, app.stat().st_uid, db.stat().st_uid), (self.OLD_UID,) * 3)
        can_replace = subprocess.run(
            [sys.executable, "-IB", "-c",
             "import os,sys; from pathlib import Path; p=Path(sys.argv[1]); "
             "assert os.access(p,os.W_OK) and os.access(p.parent,os.W_OK) and os.access(p.parent.parent,os.W_OK)",
             str(db)], user=self.OLD_UID, group=self.OLD_UID, extra_groups=[], capture_output=True, timeout=10,
        )
        self.assertEqual(can_replace.returncode, 0, can_replace.stderr)
        os.chown(app.parent, 0, 0)
        self.freeze(db, media)
        sealed = self.manifest(db, media)
        identity = file_state(app / Transaction.IDENTITY)
        receipt = backup_fixture(app, self.BASELINE, self.TAG)
        self.assertEqual(verify_backup_receipt(app, receipt, self.BASELINE, self.TAG, self.state)["starting_sha"],
                         self.BASELINE)
        backup_identity = file_state(receipt)
        self.publish("closed-intent", baseline=self.BASELINE)
        self.verify_readiness("legacy", db, media)
        self.exercise_origin("legacy", db, media)
        self.require_no_writers(db)
        self.interrupt_controller("before-staging")
        print(f"sealed source SQLite={sealed['db_size']} bytes; media={sum(i[0] for i in sealed['media'].values())} bytes", flush=True)
        start = monotonic()
        db, media = self.move_data("legacy", "split")
        self.freeze(db, media)
        self.publish("staged", baseline=self.BASELINE)
        self.interrupt_controller("after-staging")
        self.adapter_refusals(db, media, receipt)
        self.check_actor_denials(db, media)
        self.assertEqual(sealed, self.manifest(db, media))
        db, media = self.move_data("split", "legacy")
        self.freeze(db, media)
        self.assertEqual(sealed, self.manifest(db, media))
        self.verify_readiness("legacy", db, media)
        self.exercise_origin("legacy", db, media)
        print(f"pre-write inverse restored exact legacy baseline: {round((monotonic()-start)*1000)}ms", flush=True)

        db, media = self.move_data("legacy", "split")
        self.freeze(db, media)
        self.verify_readiness("split", db, media)
        self.exercise_origin("split", db, media)
        self.interrupt_controller("before-complete")
        self.publish("private-ready", baseline=self.BASELINE)
        self.interrupt_controller("after-complete")
        self.permissions_for_writes(db, media)
        self.interrupt_controller("during-reopen")
        # Partial ACL restoration is not positive admission. Real unit start is gated.
        self.write_job(self.WRITER, "web", db, media, uid=self.WEB)
        self.systemd("start", self.WRITER)
        self.check_skipped(self.WRITER)
        self.assertEqual(sealed, self.manifest(db, media))
        self.publish("reopen-authorized", baseline=self.BASELINE, db=sealed["db_sha256"])
        replace(self.grant, b"open\n", 0o644)
        self.systemd("start", self.WRITER)
        self.assertEqual(self.show(self.WRITER)["Result"], "success")
        self.job_outcomes(db, media)
        self.freeze(db, media)
        self.require_no_writers(db)
        current = self.manifest(db, media)
        self.assertNotEqual(sealed, current)
        self.assertEqual(current["rows"], [("edit", "new-value"), ("keep", "stable"), ("new", "post-reopen")])
        self.assertEqual(current["callbacks"], [("event-A",), ("event-B",)])
        expected_callbacks = {"event-A", "event-B", "event-C"}
        self.assertEqual(expected_callbacks - {event for (event,) in current["callbacks"]}, {"event-C"})
        print("synthetic reconciliation: delayed event-A deduplicated; event-C remains missing, no replay", flush=True)
        self.assertEqual(set(current["media"]), {"edit.txt", "new.txt", "retained.bin"})
        self.assertEqual(current["media"]["new.txt"][1], digest(b"post-reopen-media"))
        self.assertEqual(current["media"]["edit.txt"][1], digest(b"new-media"))
        self.assertEqual(current["media"]["retained.bin"], sealed["media"]["retained.bin"])
        start = monotonic()
        # An unexplained second entry must stop the inverse before either move.
        ambiguous = app / "db.sqlite3"
        replace(ambiguous, b"uncertain fixture entry", 0o600)
        with self.assertRaises(AssertionError):
            self.move_data("split", "legacy")
        self.assertEqual(self.grant.read_bytes(), b"closed\n")
        self.assertEqual(current, self.manifest(db, media))
        ambiguous.unlink()  # exact fixture-created negative case
        print("ambiguous destination refused without reopening or changing current dataset", flush=True)
        db, media = self.move_data("split", "legacy")
        self.freeze(db, media)
        self.assertEqual(current, self.manifest(db, media))
        self.assertEqual(file_state(app / Transaction.IDENTITY), identity)
        self.assertEqual(file_state(receipt), backup_identity)
        self.verify_source(app, sources)
        self.verify_source(self.new, sources)
        self.verify_readiness("legacy", db, media)
        self.exercise_origin("legacy", db, media)
        self.assertEqual(current, self.manifest(db, media))
        print(f"post-write inverse preserved edit/delete/new SQL and media; no archive restore: {round((monotonic()-start)*1000)}ms", flush=True)
        self.publish("reboot-record", manifest=current)


class SplitBindingFixture:
    def setup_split_guest(self, *, retain=False):
        import code_only_writer_supervisor as supervisor
        from code_only_runtime import SPLIT_GUEST_PATHS as paths
        from unittest.mock import patch

        class Guest(SystemdServiceBinding):
            JOB = SystemdServiceBinding.JOB.replace(
                "root / 'airbnb_agent/db.sqlite3'", "root / 'var/sqlite/db.sqlite3'",
            ).replace("    execute('payment')", "    execute('payment')\n    print('synthetic job completed', flush=True)")

            def fixture_service_prefix(self):
                return paths.unit.removesuffix("-private.service")

            def configure_supervisor_root(self):
                original = self.fence.root
                shutil.copytree(original, paths.root, symlinks=True)
                if not retain:
                    self.addCleanup(shutil.rmtree, paths.root)
                self.fence.root = paths.root
                self.fence.slot = paths.root / "slot"
                self.fence.grant = paths.root / "control/grant"
                os.chown(self.fence.grant.parent, 0, 0)

            def setup_services(self):
                super().setup_services()
                paths.app.parent.mkdir(mode=0o755)
                self.app.rename(paths.app)
                self.app = paths.app
                paths.db.parent.mkdir(parents=True, mode=0o755)
                (paths.app / "db.sqlite3").rename(paths.db)
                (paths.app / "media").rename(paths.media)
                self.db = paths.db
                self.fence.dbdir, self.fence.db = paths.db.parent, paths.db
                self.fence.writable_storage()
                os.chown(paths.app, 0, 0)
                paths.app.chmod(0o755)
                paths.config.mkdir(mode=0o755)
                paths.stage.mkdir(mode=0o755)
                paths.backups.mkdir(mode=0o700)
                env = (paths.app / ".env").read_text().splitlines()
                replace(paths.dotenv, ("\n".join(line for line in env
                                                  if not line.startswith("DJANGO_SETTINGS_MODULE=")) + "\n").encode(), 0o644)
                (paths.app / ".env").unlink()
                shutil.rmtree(paths.app / ".venv")
                replace(paths.settings, paths.settings_source(), 0o644)
                replace(paths.media / "sentinel.txt", b"frozen synthetic media\n", 0o440)
                for path in (paths.media, paths.media / "sentinel.txt"):
                    os.chown(path, 0, paths.uid)
                paths.media.chmod(0o750)
                for unit in self.unit_files:
                    raw = unit.read_text().replace(str(paths.root / "airbnb_agent/.venv/bin/gunicorn"),
                                                   f"{paths.python} -B -m gunicorn")
                    raw = raw.replace(str(paths.root / "airbnb_agent/.env"), str(paths.dotenv))
                    raw = raw.replace(str(paths.root / "airbnb_agent"), str(paths.app))
                    if unit.name == paths.unit:
                        raw = raw.replace("[Service]\n", f"[Service]\nEnvironment=PYTHONPATH={paths.config} "
                                          "DJANGO_SETTINGS_MODULE=fixture_split_settings\n")
                    replace(unit, raw.encode(), 0o644)
                self.systemctl("daemon-reload")

        # The harness opts in explicitly. No public command or env variable selects this adapter.
        self.assertNotEqual(Path("/rehearsal").stat().st_dev, Path("/").stat().st_dev)
        case = Guest("test_graceful_services_and_fenced_release")
        self.addCleanup(case.doCleanups)
        case.setup_services()
        cls = supervisor.SplitGuestSupervisor
        self.assertEqual((case.web, case.pay, case.timer, case.private), cls.units)
        cls.state.mkdir(mode=0o700)
        replace(cls.state / "authority.key", os.urandom(32), 0o600)
        replace(cls.state / "plan.json", json_bytes(case.plan), 0o600)
        (paths.root / "admission.lock").chmod(0o644)
        if not retain:
            self.addCleanup((paths.root / "finish-payment").touch)
            self.addCleanup((paths.root / "finish-web").touch)
        return case

    @staticmethod
    def exec_split(body):
        from code_only_runtime import SPLIT_GUEST_PATHS

        preamble = (
            "import sys; sys.path.insert(0, '/fixture/airbnb_agent/scripts'); "
            "import code_only_writer_supervisor as s; "
            "import code_only_transaction as t; "
            "from code_only_runtime import FencedSystemd; "
            "from unittest.mock import patch; instance = s.SplitGuestSupervisor()\n"
        )
        return subprocess.Popen([str(SPLIT_GUEST_PATHS.python), "-IB", "-c", preamble + body],
                                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def run_split(self, body, failure=None):
        with self.exec_split(body) as process:
            try:
                out, err = process.communicate(timeout=50)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise
        if failure is None:
            self.assertEqual(process.returncode, 0, out + err)
        else:
            self.assertNotEqual(process.returncode, 0, out + err)
            self.assertIn(failure, err)
        return out

    def drain_split(self, case):
        from code_only_runtime import SPLIT_GUEST_PATHS as paths
        case.systemctl("start", case.web)
        case.eventually(lambda: case.web_reply(200))
        visitor = case.fence.watch(subprocess.Popen(
            [sys.executable, "-IB", "-c", "from urllib.request import urlopen; "
             "print(urlopen('http://127.0.0.1:18117/fixture-hold',timeout=25).read().decode())"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ))
        case.eventually((paths.root / "results/web.ready").is_file)
        case.systemctl("start", case.timer)
        case.eventually((paths.root / "results/payment.ready").is_file)
        self.run_split("instance.close()")
        case.systemctl("stop", case.timer)
        self.assertEqual(case.request(18117, "/fixture-hold")[0], 503)
        case.systemctl("stop", "--no-block", case.web)
        (paths.root / "finish-web").touch()
        self.assertIn("fixture committed", visitor.communicate(timeout=20)[0])
        case.eventually(lambda: case.unit(case.web)["ActiveState"] == "inactive")
        (paths.root / "finish-payment").touch()
        case.eventually(lambda: case.unit(case.pay)["ActiveState"] == "inactive")
        self.run_split("instance.seal()")
        case.systemctl("start", case.private)
        case.eventually(GuestWriterSupervisor.listeners)
        case.fence.exercise_denial(paths.uid, paths.db)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_SPLIT_DISK_FIXTURE") == "1",
    "requires the networkless split-binding guest",
)
class SplitBindingReleaseRehearsal(SplitBindingFixture, unittest.TestCase):
    def test_exact_split_release_and_retained_recovery(self):
        from code_only_writer_supervisor import SplitGuestSupervisor as cls
        from code_only_runtime import SPLIT_GUEST_PATHS as paths

        case = self.setup_split_guest()
        run, exec_test = self.run_split, self.exec_split

        def backup(side, **kwargs):
            return backup_fixture(paths.app, case.revisions[side], case.plan[side + "_tag"], binding=paths, **kwargs)

        self.drain_split(case)
        initial = paths.frozen()
        drained = file_state(cls.drain)
        writers = [case.unit(unit) for unit in cls.writer_units]
        instance = cls()
        tx = instance.tx
        tx.verify("base")
        self.assertEqual(case.outcomes(), [("payment",), ("web",)])
        # Operate against the actual inode and permissions, before authorizing
        # any release lease. A replacement is never accepted as the same proof.
        alias = paths.root / "foreign-binding"
        alias.symlink_to(paths.db)
        try:
            with self.assertRaisesRegex(FenceLost, "split path alias"):
                paths.file_fact(alias, 0o440)
        finally:
            alias.unlink()
        duplicate = paths.app / "db.sqlite3"
        sample = paths.root / "unrelated-protected-file"
        replace(sample, b"synthetic hard-link test only", 0o440)
        try:
            os.link(sample, duplicate)
            with self.assertRaisesRegex(FenceLost, "alternate app-relative"):
                paths.frozen()
            with self.assertRaisesRegex(FenceLost, "hard link"):
                paths.file_fact(sample, 0o440)
        finally:
            duplicate.unlink(missing_ok=True)
            sample.unlink()
        paths.config.chmod(0o775)
        try:
            with self.assertRaisesRegex(FenceLost, "writable ancestry"):
                paths.context()
        finally:
            paths.config.chmod(0o755)
        print("\nSplit fixture admitted writers drained; real private service started with frozen data", flush=True)

        run("instance.prepare('forward')")
        backup("base")
        run("""
with patch.object(instance.adapter, 'backup_receipt', str(instance.split_paths.root / 'wrong.json')):
    instance.execute('forward')
""", "split backup receipt or sealed dataset not bound")
        run("""
with patch.object(instance.adapter, 'python', instance.split_paths.root / 'foreign-python'):
    from code_only_runtime import FencedSystemd
    with instance.adapter.hold_fence(instance.tx, 'forward'):
        FencedSystemd.preflight(instance.adapter, instance.tx, 'target')
""", "interpreter")
        run("instance.execute('forward')")
        tx.verify("target")
        self.assertEqual(tx.read_identity()[2], "target")
        run("instance.prepare('rollback')")
        backup("target")
        run("instance.execute('rollback')")
        tx.verify("base")
        self.assertEqual(tx.read_identity()[2], "base")
        self.assertEqual(paths.frozen(), initial)
        print("\nExact agent-prompt forward and rollback passed with split private Django and receipts", flush=True)

        run("instance.prepare('forward')")
        run("""
with patch.object(instance.adapter, 'compatibility_inputs', return_value=(
    instance.split_paths.dotenv, instance.split_paths.db,
    {'DJANGO_SETTINGS_MODULE':'config.settings'}, (str(instance.split_paths.dotenv),
    str(instance.split_paths.media), str(instance.split_paths.python), str(instance.split_paths.settings)))):
    instance.execute('forward')
""", "Django compatibility preflight failed")
        backup("base", stamp="20000101T000000Z")
        run("instance.execute('forward')", "preceding hour")
        backup("base", manifest_sha="unknown")
        run("instance.execute('forward')", "backup payload does not match")
        alien = paths.root / "other-db.sqlite3"
        shutil.copyfile(paths.db, alien)
        with closing(sqlite3.connect(alien)) as conn, conn:
            conn.execute("CREATE TABLE foreign_fixture (id INT)")
        backup("base", db_source=alien)
        run("instance.execute('forward')", "differs from the sealed database or media")
        alien.unlink()
        empty = paths.root / "empty-media"
        empty.mkdir()
        backup("base", media_source=empty)
        run("instance.execute('forward')", "differs from the sealed database or media")
        empty.rmdir()
        backup("base")
        self.assertFalse(tx.journal.exists())
        print("\nSplit backup stale, wrong release, other dataset and missing media refused", flush=True)

        wrong_unit = run("""
original = s.systemd_show
def altered(unit):
    info = original(unit)
    if unit == instance.private_unit:
        info['User'] = '0'
    return info
with patch.object(s, 'systemd_show', altered):
    instance.execute('forward')
""", "original admission context changed")
        self.assertEqual(wrong_unit, "")
        with patch.object(cls, "split_paths", object()):
            with self.assertRaises((FenceLost, AttributeError)):
                cls()
        run("""
with patch.object(instance, 'lease_file', instance.state / 'missing-binding-lease.json'):
    instance.execute('forward')
""", "missing-binding-lease")
        self.assertTrue(cls.lease_file.is_file())
        run("""
before = instance.adapter.activate
def lost_after_activation():
    before()
    raise t.FenceLost('injected split binding observation loss after activation')
with patch.object(instance.adapter, 'activate', lost_after_activation):
    instance.execute('forward')
""", "observation loss after activation")
        self.assertTrue(tx.journal.is_file())
        tx.verify("target")
        self.assertEqual(tx.read_identity()[2], "base")
        self.assertTrue(case.fence.grant_is(case.fence.CLOSED))
        run("instance.execute('recover')")
        tx.verify("base")
        self.assertFalse(tx.journal.exists())
        run("instance.prepare('forward')")
        backup("base")

        run("""
original = FencedSystemd.health
def bad_after_activate(self):
    if t.file_state(self.app / 'bookings/services.py') == instance.plan['target']['bookings/services.py']:
        self.bundle['js'] = '0' * 64
    return original(self)
with patch.object(FencedSystemd, 'health', bad_after_activate):
    instance.execute('forward')
""", "served js bundle differs")
        tx.verify("base")
        self.assertFalse(tx.journal.exists())
        self.assertEqual(paths.frozen(), initial)
        print("\nPrivate served-asset failure restored the exact baseline under the retained split lease", flush=True)

        interruption = """
import signal
original = t.replace
def pause(path, *args, **kwargs):
    original(path, *args, **kwargs)
    if path == instance.app / t.Transaction.IDENTITY:
        print('durable identity', flush=True)
        signal.pause()
with patch.object(t, 'replace', pause):
    instance.execute('forward')
"""
        with exec_test(interruption) as controller_proc:
            try:
                self.assertTrue(select([controller_proc.stdout], [], [], 45)[0])
                self.assertEqual(controller_proc.stdout.readline().strip(), "durable identity")
            finally:
                controller_proc.kill()
                controller_proc.wait(timeout=10)
        self.assertEqual(controller_proc.returncode, -signal.SIGKILL)
        self.assertTrue(tx.journal.exists())
        self.assertEqual(tx.read_identity()[2], "target")
        run("instance.prepare('rollback')", "unfinished fenced journal")
        journal = tx.journal.read_bytes()
        record = json.loads(journal)
        record["plan_sha256"] = "0" * 64
        tx.journal.write_bytes(json_bytes(record))
        run("instance.execute('recover')", "unexpected fenced journal record")
        tx.journal.write_bytes(journal)
        # With the original evidence temporarily unavailable the controller may
        # not mutate or reopen. Restore the original file, not a new lease.
        run("""
with patch.object(instance, 'lease_file', instance.state / 'missing-lease.json'):
    instance.execute('recover')
""", "missing-lease")
        self.assertTrue(tx.journal.exists())
        run("instance.execute('recover')")
        tx.verify("base")
        self.assertEqual(tx.read_identity()[2], "base")
        self.assertFalse(tx.journal.exists())
        self.assertEqual(file_state(cls.drain), drained)
        self.assertEqual(paths.frozen(), initial)
        self.assertEqual([case.unit(unit) for unit in cls.writer_units], writers)
        self.assertTrue(case.fence.grant_is(case.fence.CLOSED))
        print("\nActual controller SIGKILL after identity write; fresh exec recovered original split evidence", flush=True)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_PERSISTENT_ADMISSION_FIXTURE") == "1",
    "requires the two-boot disposable systemd guest",
)
class PersistentWriterAdmissionRehearsal(SplitBindingFixture, unittest.TestCase):
    UNIT_STORE = Path("/rehearsal/boot-systemd")
    BOOT_UNIT = "fixture-writer-admission.service"
    MARKER = Path("/run/fixture-writer-admission.boot")
    GATE = """
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "/fixture/airbnb_agent/scripts")
from code_only_writer_supervisor import SplitGuestSupervisor as S, authenticated, read
from code_only_transaction import FenceLost, replace

def deny(reason):
    print("fixture writer admission denied: " + reason, flush=True)
    raise SystemExit(1)

boot = Path("/proc/sys/kernel/random/boot_id").read_bytes()
marker = Path("/run/fixture-writer-admission.boot")
root = S.root
try:
    if sys.argv[1:] == ["boot"]:
        if set(os.listdir("/sys/class/net")) != {"lo"} or root.stat().st_dev == Path("/").stat().st_dev:
            deny("unexpected fixture host or mount")
        replace(marker, boot, 0o644)
        print("fixture boot gate initialized (no writer authorization)", flush=True)
        raise SystemExit(0)
    if read(marker, 0o644)[1] != boot:
        deny("boot gate missing or stale")
    grant = authenticated(S.state / "startup.json", S.state)
    if grant["boot"] != boot.decode().strip():
        deny("previous boot")
    if not time.time() < grant["expires"]:
        deny("expired")
    if any(os.path.lexists(path) for path in (
        S.state / "boot-closed", S.intent, S.drain, S.lease_file,
        S.app / ".mladis-code-only/pending.json",
    )):
        deny("protected release evidence or durable closure")
    if read(S.grant, 0o644)[1] != b"mladis-writers-open-v1\\n":
        deny("legacy admission closed")
except FileNotFoundError:
    deny("missing evidence")
except (ValueError, KeyError, TypeError, OSError, RuntimeError, FenceLost):
    deny("invalid evidence")
print("fixture writer admission authorized in installation boot", flush=True)
"""

    @staticmethod
    def control(*args):
        return SystemdServiceBinding.command("systemctl", *args)

    @staticmethod
    def boot_id():
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()

    def persist_units(self, case, paths):
        gate = paths.root / "startup-check.py"
        replace(gate, self.GATE.encode(), 0o644)
        launch = f"{paths.python} -IB {gate}"
        boot = Path("/run/systemd/system") / self.BOOT_UNIT
        replace(boot, f"""[Unit]
DefaultDependencies=no
Before={case.web} {case.pay} {case.timer}
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart={launch} boot
""".encode(), 0o644)
        for unit in case.unit_files[:3]:
            text = unit.read_text().replace("[Unit]\n", f"[Unit]\nRequires={self.BOOT_UNIT}\nAfter={self.BOOT_UNIT}\n")
            if unit.name in {case.web, case.pay}:
                text = text.replace(f"ExecCondition={case.condition}\n", f"ExecCondition=+{launch}\n")
            if unit.name == case.pay:
                # This synthetic payment job has no network dependency. Do not
                # delay the boot-time admission test on an offline wait-online.
                text = text.replace("After=network-online.target\nWants=network-online.target\n", "")
            if unit.name == case.timer:
                text += "OnCalendar=*-*-* *:*:00\n"
            replace(unit, text.encode(), 0o644)
        self.UNIT_STORE.mkdir(mode=0o755)
        enabled = self.UNIT_STORE / "fixture.target.wants"
        enabled.mkdir(mode=0o755)
        for unit in [boot, *case.unit_files]:
            replace(self.UNIT_STORE / unit.name, unit.read_bytes(), 0o644)
        for name in (case.web, case.timer):
            (enabled / name).symlink_to("../" + name)
        self.control("daemon-reload")
        self.control("start", self.BOOT_UNIT)
        self.assertEqual(self.MARKER.read_text().strip(), self.boot_id())

    def log(self, unit):
        return SystemdServiceBinding.command("journalctl", "-b", "-u", unit, "--no-pager", "-o", "cat")

    def denied(self, unit, reason, *, verb="start"):
        self.control("reset-failed", unit)
        message = "fixture writer admission denied: " + reason
        before = self.log(unit).count(message)
        self.control(verb, unit)
        SystemdServiceBinding().eventually(lambda: self.log(unit).count(message) > before)
        info = self.control("show", unit, "-p", "Result", "-p", "MainPID", "-p", "ActiveState")
        self.assertEqual(dict(line.split("=", 1) for line in info.splitlines()),
                         {"Result": "exec-condition", "MainPID": "0", "ActiveState": "inactive"})
        group = Path("/sys/fs/cgroup/system.slice") / unit / "cgroup.events"
        if group.exists():
            self.assertIn("populated 0", group.read_text().splitlines())
        print(f"Denied {verb} {unit}: {reason}; no writer PID", flush=True)

    def signed_startup(self, cls, *, expires):
        import code_only_writer_supervisor as supervisor

        supervisor.publish(cls.state / "startup.json", {"boot": self.boot_id(), "expires": expires}, cls.state)

    def preservation(self, cls, paths):
        current = {}
        for path in (cls.intent, cls.drain, cls.lease_file, cls.state / "prepared.json",
                     cls.state / "plan.json", cls.state / "authority.key", cls.state / "startup.json",
                     cls.state / "boot-closed", paths.app / Transaction.IDENTITY,
                     paths.app / ".mladis-code-only/pending.json", paths.receipt,
                     paths.root / "startup-check.py", cls.grant):
            info = path.stat()
            current[str(path.relative_to(paths.root))] = [
                info.st_ino, info.st_ctime_ns, info.st_uid, info.st_gid, *file_state(path),
            ]
        data = paths.frozen()
        # Device enumeration and the /proc mount identifier can differ at reboot.
        for name in ("db", "dbdir", "media_root"):
            current[name] = [data[name][0], *data[name][2:]]
        current["media"] = {name: [fact[0], *fact[2:]] for name, fact in data["media"].items()}
        current["units"] = {str(path.relative_to(self.UNIT_STORE)):
                            (["link", os.readlink(path)] if path.is_symlink() else file_state(path))
                            for path in sorted(self.UNIT_STORE.rglob("*")) if not path.is_dir()}
        return current

    def assert_storage_denied(self, paths, cls):
        code = """
import errno, os, sys
from pathlib import Path
db, media = map(Path, sys.argv[1:])
for target in (db, media / "sentinel.txt", Path(str(db) + "-journal"),
               Path(str(db) + "-shm"), Path(str(db) + "-wal"), media / "bad-write"):
    try:
        fd = os.open(target, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    except OSError as error:
        assert error.errno in {errno.EPERM, errno.EACCES, errno.EROFS}, (target, error)
    else:
        os.close(fd)
        raise AssertionError("writable: " + str(target))
"""
        for uid in (61001, cls.probe_uid, 61002):
            SystemdServiceBinding.command(str(paths.python), "-IB", "-c", code, str(paths.db), str(paths.media),
                                          user=uid, group=uid, extra_groups=[])
        from code_only_writer_supervisor import writer_holders
        facts = [p.stat() for p in (paths.db, paths.media / "sentinel.txt")]
        writer_holders({(os.major(f.st_dev), os.minor(f.st_dev), f.st_ino) for f in facts})

    def test_writer_admission_survives_coordinator_kill_and_reboot(self):
        import time
        from code_only_runtime import SPLIT_GUEST_PATHS as paths
        from code_only_writer_supervisor import SplitGuestSupervisor as cls, OPEN, CLOSED

        self.assertEqual(set(os.listdir("/sys/class/net")), {"lo"})
        self.assertNotEqual(Path("/rehearsal").stat().st_dev, Path("/").stat().st_dev)
        record = paths.root / "reboot-record.json"
        if record.exists():
            self.verify_new_boot(cls, paths, record, OPEN)
            return

        case = self.setup_split_guest(retain=True)
        self.persist_units(case, paths)
        self.denied(case.web, "missing evidence")
        token = cls.state / "startup.json"
        replace(token, b'{"payload":{},"mac":"tampered"}\n', 0o600)
        self.denied(case.pay, "invalid evidence")
        token.unlink()
        self.signed_startup(cls, expires=int(time.time()) - 10)
        self.denied(case.web, "expired")
        token.unlink()
        self.signed_startup(cls, expires=int(time.time()) + 1800)
        print("First boot: real service starts denied for missing, tampered and expired evidence", flush=True)

        # Keep the one-time boot grant separate from the release supervisor.
        # The latter must capture the original web/payment invocations itself.
        original_run = self.run_split

        def close_with_marker(body, failure=None):
            if body == "instance.close()":
                replace(cls.state / "boot-closed", b"closed\n", 0o600)
            return original_run(body, failure)

        with patch.object(self, "run_split", close_with_marker):
            self.drain_split(case)
        self.assertEqual(case.outcomes(), [("payment",), ("web",)])
        self.run_split("instance.prepare('forward')")
        backup_fixture(paths.app, case.revisions["base"], case.plan["base_tag"], binding=paths)
        self.interrupt_original()
        instance = cls()
        self.check_interrupted_source(instance.tx)
        retained = json.loads(instance.tx.journal.read_bytes())
        with instance.adapter.hold_fence(instance.tx, "recover") as fence:
            fence.checkpoint(instance.tx, retained)
        self.denied(case.web, "protected release evidence or durable closure", verb="restart")
        self.denied(case.pay, "protected release evidence or durable closure")
        self.assert_storage_denied(paths, cls)
        self.assertEqual(cls().grant.read_bytes(), CLOSED)
        # Deliberately leave an old positive legacy grant for boot two. This
        # is a negative fixture input, not a request to open either writer.
        replace(cls.grant, OPEN, 0o644)
        self.denied(case.web, "protected release evidence or durable closure")
        verification = {"boot": self.boot_id(), "state": self.preservation(cls, paths)}
        replace(record, json_bytes(verification), 0o600)
        print("First boot: controller SIGKILL, exact pending journal retained, late starts denied even with old OPEN", flush=True)

    def interrupt_original(self):
        self.kill_at(self.exec_split, self.original_stop_code())

    def original_stop_code(self):
        return """
import signal
original = t.replace
def stop_at_identity(path, *args, **kwargs):
    original(path, *args, **kwargs)
    if path == instance.app / t.Transaction.IDENTITY:
        print("durable boundary", flush=True)
        signal.pause()
with patch.object(t, "replace", stop_at_identity):
    instance.execute("forward")
"""

    def kill_at(self, launcher, body, *, timeout=50):
        with launcher(body) as child:
            try:
                self.assertTrue(select([child.stdout], [], [], timeout)[0], "controller did not reach durable boundary")
                line = child.stdout.readline().strip()
                self.assertTrue(line or child.poll() is None, child.stderr.read() if not line else "")
                self.assertEqual(line, "durable boundary")
            finally:
                child.kill()
                child.wait(timeout=10)
        self.assertEqual(child.returncode, -signal.SIGKILL)

    def check_interrupted_source(self, tx):
        tx.verify("target")
        self.assertEqual(tx.read_identity()[2], "target")

    def verify_new_boot(self, cls, paths, record, old_open):
        before = json.loads(record.read_bytes())
        self.assertNotEqual(self.boot_id(), before["boot"])
        self.assertEqual(self.MARKER.read_text().strip(), self.boot_id())
        self.assertEqual(cls.grant.read_bytes(), old_open)
        # These starts are queued by systemd enablement, not the test.
        web, pay, timer = cls.writer_units
        wait = SystemdServiceBinding()
        wait.eventually(lambda: "fixture writer admission denied: previous boot" in self.log(web))
        wait.eventually(lambda: "fixture writer admission denied: previous boot" in self.log(pay))
        self.assertIn("ActiveState=active", self.control("show", timer, "-p", "ActiveState"))
        self.assertRegex(self.control("show", timer, "-p", "LastTriggerUSecMonotonic"),
                         r"^LastTriggerUSecMonotonic=[^\n]+")
        self.assertIn("fixture boot gate initialized", self.log(self.BOOT_UNIT))
        print("Boot-queued web and timer-triggered payment rejected previous-boot evidence", flush=True)
        self.control("stop", timer)
        for unit, verb in ((web, "start"), (web, "restart"), (pay, "start"), (pay, "restart")):
            self.denied(unit, "previous boot", verb=verb)
        journal = cls().tx.journal
        self.assertTrue(journal.is_file())
        self.run_split("""from pathlib import Path
_, original = instance.adapter.read_lease()
assert original["boot"] != Path("/proc/sys/kernel/random/boot_id").read_text().strip()
assert instance.authenticated(instance.intent)["context"]["boot"] == original["boot"]
instance.execute("recover")
""", "original admission context changed")
        self.run_split("instance.prepare('forward')", "original admission context changed")
        self.run_split("instance.close()", "cannot establish original admission epoch")
        self.run_split("instance.reopen()", "does not authorize a writer reopen")
        self.assertEqual(before["state"], self.preservation(cls, paths))
        self.assert_storage_denied(paths, cls)

        # Restore only writer-group traversal of the outer data directory.
        # Neither the SQLite parent nor media permissions are relaxed.
        parent = paths.db.parent.parent
        group = parent.stat().st_gid
        mode = stat.S_IMODE(parent.stat().st_mode)
        try:
            os.chown(parent, 0, 61002)
            parent.chmod(0o2750)
            self.denied(web, "previous boot")
            self.denied(pay, "previous boot")
            self.assert_storage_denied(paths, cls)
        finally:
            os.chown(parent, 0, group)
            parent.chmod(mode)

        self.control("start", cls.private_unit)
        instance = cls()
        instance.private_identity(wait=True)
        tx = instance.tx
        side = tx.read_identity()[2]
        tx.verify("target")
        self.assertEqual(side, "target")
        instance.adapter.expect_bundle(tx, side)
        instance.adapter.health()
        self.assert_storage_denied(paths, cls)
        self.assertEqual(before["state"], self.preservation(cls, paths))
        self.assertFalse((cls.state / "completed.json").exists())
        self.assertFalse((cls.state / "reopen.json").exists())
        self.assertEqual(cls.grant.read_bytes(), old_open)
        with socket.socket() as listener:
            self.assertNotEqual(listener.connect_ex(("127.0.0.1", 18117)), 0)
        self.control("stop", cls.private_unit)
        print("New boot: enabled service, timer, manual and restart denied; original proof retained; private Django passed", flush=True)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_MAINTENANCE_RECOVERY_FIXTURE") == "1",
    "requires the disposable maintenance-recovery guest",
)
class MaintenanceRecoveryRehearsal(PersistentWriterAdmissionRehearsal):
    """Run the original release and separate maintenance with real process death."""

    @property
    def partial(self):
        return os.getenv("MLADIS_MAINTENANCE_PARTIAL_FIXTURE") == "1"

    def original_stop_code(self):
        if not self.partial:
            return super().original_stop_code()
        return super().original_stop_code().replace(
            'path == instance.app / t.Transaction.IDENTITY',
            'path == instance.app / "bookings/services.py"',
        )

    def check_interrupted_source(self, tx):
        if not self.partial:
            super().check_interrupted_source(tx)
            return
        self.assertEqual(tx.read_identity()[2], "base")
        tx.verify("base", partial=True)
        self.assertEqual(file_state(tx.app / "bookings/services.py"), tx.plan["target"]["bookings/services.py"])
        self.assertEqual(file_state(tx.app / "bookings/tests.py"), tx.plan["base"]["bookings/tests.py"])
        print("Original controller killed after first source file; mixed approved source proven", flush=True)

    def exec_maintenance(self, body=None):
        from code_only_runtime import SPLIT_GUEST_PATHS as paths

        module = "/fixture/airbnb_agent/scripts"
        if body is None:
            args = [module + "/code_only_maintenance_recovery.py"]
        else:
            args = ["-c", f"import sys; sys.path.insert(0, {module!r}); "
                    "import code_only_maintenance_recovery as m; from unittest.mock import patch\n" + body]
        return subprocess.Popen([str(paths.python), "-IB", *args],
                                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def run_maintenance(self, *, failure=None):
        with self.exec_maintenance() as child:
            try:
                out, err = child.communicate(timeout=90)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()
                raise
        if failure:
            self.assertNotEqual(child.returncode, 0, out + err)
            self.assertIn(failure, err)
            print(f"Maintenance refused: {failure}", flush=True)
        else:
            self.assertEqual(child.returncode, 0, out + err)
            print(out.strip(), flush=True)

    def sign_maintenance(self, recovery, **overrides):
        import hmac
        import time
        from code_only_maintenance_recovery import ACTION

        recovery.historical()
        now = int(time.time())
        payload = {"action": ACTION, "boot": self.boot_id(), "old_boot": recovery.old_boot,
                   "journal": digest(recovery.journal_bytes), "plan": recovery.tx.plan_sha,
                   "issued": now, "expires": now + 800, "gate": digest(json_bytes(recovery.gate())), **overrides}
        mac = hmac.digest(recovery.authority.read_bytes(), json_bytes(payload), "sha256").hex()
        replace(recovery.authorization, json_bytes({"payload": payload, "mac": mac}), 0o600)

    def verify_new_boot(self, cls, paths, record, old_open):
        from code_only_maintenance_recovery import MaintenanceRecovery, stable_data
        from code_only_writer_supervisor import CLOSED

        original = json.loads(record.read_bytes())
        self.assertNotEqual(self.boot_id(), original["boot"])
        self.assertEqual(cls.grant.read_bytes(), old_open)
        web, pay, timer = cls.writer_units
        for unit in (web, pay):
            SystemdServiceBinding().eventually(lambda: "denied: previous boot" in self.log(unit))
        self.control("stop", timer)
        self.denied(web, "previous boot", verb="restart")
        self.denied(pay, "previous boot")
        before = stable_data(paths.frozen())
        self.assertEqual(original["state"], self.preservation(cls, paths))
        r = MaintenanceRecovery()
        r.root.mkdir(mode=0o700)
        replace(r.authority, os.urandom(32), 0o600)
        self.run_maintenance(failure="authorize.json")
        self.sign_maintenance(r, action="open")
        self.run_maintenance(failure="foreign current-boot maintenance authorization")
        self.sign_maintenance(r, boot=original["boot"])
        self.run_maintenance(failure="foreign current-boot maintenance authorization")
        self.sign_maintenance(r, issued=1, expires=2)
        self.run_maintenance(failure="expired or foreign")
        self.sign_maintenance(r)
        tx = r.tx
        historical = tx.journal.read_bytes()
        # Only change fixture evidence at the boundary; restore the *same inode*
        # where its identity is authenticated and verify refusal before writes.
        invalid = json.loads(historical)
        invalid["fence"]["mac"] = "a" * 64
        tx.journal.write_bytes(json_bytes(invalid))
        self.run_maintenance(failure="original journal authentication failed")
        tx.journal.write_bytes(historical)
        aside = r.root / "pending-kept.json"
        tx.journal.rename(aside)
        self.run_maintenance(failure="missing without authenticated disposition")
        aside.rename(tx.journal)
        service_file = paths.app / "bookings/services.py"
        source = service_file.read_bytes()
        service_file.write_bytes(b"invalid synthetic source")
        self.run_maintenance(failure="unexpected source or owner file")
        service_file.write_bytes(source)
        expected_identity = tx.identity.read_bytes()
        tx.identity.write_bytes(b"{}\n")
        self.run_maintenance(failure="current release identity changed")
        tx.identity.write_bytes(expected_identity)
        self.assertFalse(r.archive.exists())
        self.assertFalse(r.disposition.exists())

        def kill_after(path):
            body = f"""
import signal
from pathlib import Path
original = m.replace
def boundary(path, *args, **kwargs):
    original(path, *args, **kwargs)
    if path == Path({str(path)!r}):
        print("durable boundary", flush=True)
        signal.pause()
with patch.object(m, "replace", boundary):
    m.MaintenanceRecovery().run()
"""
            self.kill_at(self.exec_maintenance, body, timeout=90)
            self.assertEqual(tx.journal.read_bytes(), historical)
            self.assertEqual(stable_data(paths.frozen()), before)
            self.assertEqual(cls.grant.read_bytes(), CLOSED)
            print(f"Maintenance SIGKILL at {path.name}; evidence retained and writers closed", flush=True)

        kill_after(service_file)
        self.assertFalse(r.disposition.exists())
        # Refuse continuation while original current proof is missing, even
        # after the first partial source restoration.
        gate_script = paths.root / "startup-check.py"
        saved_gate = paths.root / "saved-startup-check.py"
        gate_script.rename(saved_gate)
        try:
            self.run_maintenance(failure=gate_script.name)
        finally:
            saved_gate.rename(gate_script)
        if not self.partial:
            kill_after(tx.identity)
        kill_after(r.disposition)
        self.assertTrue(r.disposition.is_file())
        self.run_maintenance()
        self.assertFalse(tx.journal.exists())
        self.assertEqual(r.history.read_bytes(), historical)
        self.run_maintenance()
        tx.verify("base")
        self.assertEqual(tx.read_identity()[2], "base")
        self.assertEqual(stable_data(paths.frozen()), before)
        self.assert_storage_denied(paths, cls)
        self.denied(web, "previous boot")
        self.denied(pay, "previous boot")
        self.assertFalse((cls.state / "reopen.json").exists())
        self.assertEqual(cls.grant.read_bytes(), CLOSED)
        self.control("stop", cls.private_unit)
        print("Maintenance recovery verified after reboot: original bytes restored; durable history retained", flush=True)


@unittest.skipUnless(
    sys.platform == "linux" and os.geteuid() == 0 and os.getenv("MLADIS_ADMISSION_ONLY_FIXTURE") == "1",
    "requires the disposable admission-only guest",
)
class WriterAdmissionOnlyRehearsal(MaintenanceRecoveryRehearsal):
    # The unchanged legacy path is still evaluated before an epoch exists.
    GATE = PersistentWriterAdmissionRehearsal.GATE.replace(
        '    grant = authenticated(S.state / "startup.json", S.state)',
        '''    if os.path.lexists(root / "writer-admission/epoch.json"):
        os.execv(sys.executable, [sys.executable, "-IB",
            "/fixture/airbnb_agent/scripts/code_only_writer_admission.py", "check-start"])
    grant = authenticated(S.state / "startup.json", S.state)''',
    )

    def persist_units(self, case, paths):
        # ExecCondition checks the full authenticated epoch for each invocation.
        # Already admitted fixture work additionally honors durable revocation.
        job = paths.root / "job.py"
        script = job.read_text().replace("from admission import admitted", '''from admission import admitted as legacy_admitted

def admitted(grant, owner):
    epoch_root = grant.parent.parent / "writer-admission"
    if not (epoch_root / "epoch.json").exists():
        return legacy_admitted(grant, owner)
    if (epoch_root / "revoked.json").exists():
        return False
    import json
    packet = json.loads((epoch_root / "epoch.json").read_bytes())["payload"]
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return packet["binding"]["boot"] == boot and (grant.read_bytes() == b"closed-v1\\n")''')
        script = script.replace("    with closing(sqlite3.connect(", '''    epoch_root = root / "writer-admission"
    new = (epoch_root / "epoch.json").exists()
    if new and (root / ("admission-failed-" + kind)).exists():
        raise RuntimeError("synthetic startup failure")
    with closing(sqlite3.connect(''')
        script = script.replace("        if (root / ('fail-' + kind)).exists():", '''        if new and kind == "web":
            conn.execute("UPDATE fixture_admission_rows SET value='edited' WHERE id='edit'")
            conn.execute("DELETE FROM fixture_admission_rows WHERE id='delete'")
            conn.execute("INSERT INTO fixture_admission_rows VALUES ('new', 'web')")
        if new and kind == "payment":
            conn.execute("INSERT INTO fixture_admission_rows VALUES ('job', 'scheduled')")
        if (root / ('fail-' + kind)).exists():''')
        script = script.replace("    return b'fixture committed'", '''    if new:
        media = root / "var/media"
        if kind == "web":
            media.joinpath("edit.txt").write_bytes(b"updated media")
            media.joinpath("delete.txt").unlink()
            media.joinpath("new.txt").write_bytes(b"new web media")
            media.joinpath("new.txt").chmod(0o600)
        else:
            media.joinpath("job.txt").write_bytes(b"new timer media")
            media.joinpath("job.txt").chmod(0o600)
    return b'fixture committed' ''')
        replace(job, script.encode(), 0o644)
        with closing(sqlite3.connect(paths.db)) as conn, conn:
            conn.executescript("""
                CREATE TABLE fixture_admission_rows (id TEXT PRIMARY KEY, value TEXT);
                INSERT INTO fixture_admission_rows VALUES ('edit','old'), ('delete','remove');
            """)
        for name in ("edit.txt", "delete.txt"):
            replace(paths.media / name, b"before admission", 0o440)
            os.chown(paths.media / name, 0, paths.uid)
        super().persist_units(case, paths)

    @staticmethod
    def exec_admission(action="open", body=None):
        module = "/fixture/airbnb_agent/scripts"
        args = ([module + "/code_only_writer_admission.py", action] if body is None else
                ["-c", f"import sys; sys.path.insert(0, {module!r}); "
                       "import code_only_writer_admission as a; from unittest.mock import patch\n" + body])
        return subprocess.Popen([sys.executable, "-IB", *args], env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def admission(self, action="open", failure=None):
        with self.exec_admission(action) as child:
            try:
                out, err = child.communicate(timeout=90)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()
                raise
        if failure:
            self.assertNotEqual(child.returncode, 0, out + err)
            self.assertIn(failure, out + err)
            print("Admission refused: " + failure, flush=True)
        else:
            self.assertEqual(child.returncode, 0, out + err)
            print(out.strip(), flush=True)

    def sign_owner(self, a, **overrides):
        import hmac
        import time
        from code_only_maintenance_recovery import release_lock
        from code_only_writer_admission import ACTION

        with release_lock(a.tx), a.s.hold():
            a.bind()
            now = int(time.time())
            payload = {**a.binding, "action": ACTION, "issued": now, "expires": now + 600,
                       "nonce": secrets.token_hex(16), **overrides}
            mac = hmac.digest(a.key_bytes(), json_bytes(payload), "sha256").hex()
            replace(a.permit, json_bytes({"payload": payload, "mac": mac}), 0o600)

    def kill_admission(self, path, *, permissions=False):
        code = f"""
import signal
from pathlib import Path
original = {"a.set_access" if permissions else "a.replace"}
def boundary(path, *args, **kwargs):
    original(path, *args, **kwargs)
    if Path(path) == Path({str(path)!r}):
        print("durable boundary", flush=True)
        signal.pause()
with patch.object({"a, 'set_access'" if permissions else "a, 'replace'"}, boundary):
    a.WriterAdmission().open()
"""
        self.kill_at(lambda body: self.exec_admission(body=body), code, timeout=90)
        print("Admission SIGKILL at " + path.name, flush=True)

    @staticmethod
    def current_contents(paths):
        with closing(sqlite3.connect(paths.db.as_uri() + "?mode=ro", uri=True)) as conn:
            rows = conn.execute("SELECT id, value FROM fixture_admission_rows ORDER BY id").fetchall()
        return {"db": digest(paths.db.read_bytes()), "rows": [list(row) for row in rows],
                "media": {p.name: digest(p.read_bytes()) for p in paths.media.iterdir()}}

    def verify_new_boot(self, cls, paths, record, old_open):
        from code_only_maintenance_recovery import MaintenanceRecovery
        from code_only_writer_admission import WriterAdmission
        from code_only_writer_supervisor import CLOSED

        web, pay, timer = cls.writer_units
        wait = SystemdServiceBinding()
        result_path = paths.root / "admission-reboot.json"
        if result_path.exists():
            expected = json.loads(result_path.read_bytes())
            self.assertNotEqual(expected["boot"], self.boot_id())
            a = WriterAdmission()
            self.assertEqual(a.revoked.exists(), expected["previously_drained"])
            for unit in (web, pay):
                wait.eventually(lambda: "previous boot or expired admission epoch" in self.log(unit))
            self.control("stop", timer)
            self.denied(web, "previous boot or expired admission epoch", verb="restart")
            self.denied(pay, "previous boot or expired admission epoch")
            self.admission(failure="never retry")
            self.admission("close")
            self.assertEqual(expected["data"], self.current_contents(paths))
            self.assertEqual(cls.grant.read_bytes(), CLOSED)
            self.assert_storage_denied(paths, cls)
            print("Third boot denied both stale epoch starts; newer SQLite and media match", flush=True)
            return

        original = json.loads(record.read_bytes())
        self.assertEqual(original["state"], self.preservation(cls, paths))
        self.assertEqual(cls.grant.read_bytes(), old_open)
        for unit in (web, pay):
            wait.eventually(lambda: "denied: previous boot" in self.log(unit))
        self.control("stop", timer)
        rec = MaintenanceRecovery()
        rec.root.mkdir(mode=0o700)
        replace(rec.authority, os.urandom(32), 0o600)
        self.sign_maintenance(rec)
        self.run_maintenance()
        self.assertFalse(rec.tx.journal.exists())
        history = rec.history.read_bytes()
        disposition = rec.disposition.read_bytes()
        (paths.root / "writer-admission").mkdir(mode=0o755)
        a = WriterAdmission()
        replace(a.key, os.urandom(32), 0o600)
        self.admission(failure="authorize.json")
        self.sign_owner(a, issued=1, expires=2)
        self.admission(failure="stale or foreign")
        self.sign_owner(a, boot=original["boot"])
        self.admission(failure="stale or foreign")
        self.sign_owner(a, action="deploy")
        self.admission(failure="stale or foreign")
        self.sign_owner(a)
        rec.disposition.write_bytes(b'{"payload":{},"mac":"tampered"}\n')
        self.admission(failure="maintenance authentication failed")
        rec.disposition.write_bytes(disposition)
        rec.disposition.rename(rec.root / "kept.json")
        self.admission(failure="missing without authenticated disposition")
        (rec.root / "kept.json").rename(rec.disposition)
        rec.tx.journal.write_bytes(history)
        self.admission(failure="pending journal")
        rec.tx.journal.unlink()
        self.assert_storage_denied(paths, cls)

        def issue():
            self.sign_owner(a)
            return a.packet(a.permit)[1]["nonce"]

        first = issue()
        self.kill_admission(a.root / f"{first}.spent")
        self.admission(failure="permit already consumed")
        issue()
        self.kill_admission(paths.db, permissions=True)
        self.denied(web, "previous boot")
        third = issue()
        self.kill_admission(a.root / f"{third}.ready")
        self.assertFalse(a.epoch.exists())
        replace(cls.grant, old_open, 0o644)
        try:
            self.denied(web, "previous boot", verb="restart")
            self.control("start", timer)
            wait.eventually(lambda: self.log(pay).count("denied: previous boot") >= 2)
        finally:
            self.control("stop", timer)
            replace(cls.grant, CLOSED, 0o644)
        issue()
        self.kill_admission(a.epoch)
        self.admission(failure="never retry")
        self.assertEqual(cls.grant.read_bytes(), CLOSED)
        for marker in ("payment.ready", "web.ready"):
            (paths.root / "results" / marker).unlink()
        failed_case = os.getenv("MLADIS_ADMISSION_FAILED_FIXTURE") == "1"
        if failed_case:
            (paths.root / "admission-failed-payment").touch()
        # One real web request always commits, including the failed-job case.
        self.control("start", web)
        wait.eventually(lambda: wait.web_reply(200))
        self.assertEqual(wait.request(18117, "/fixture-hold"), (200, b"fixture committed"))
        self.assertRegex(self.control("show", web, "-p", "MainPID"), r"MainPID=[1-9][0-9]*")
        completed_before = self.log(pay).count("synthetic job completed")
        self.control("start", timer)
        if failed_case:
            wait.eventually(lambda: "synthetic startup failure" in self.log(pay))
            wait.eventually(lambda: "Result=exit-code" in self.control("show", pay, "-p", "Result"))
        else:
            wait.eventually(lambda: self.log(pay).count("synthetic job completed") > completed_before)
        self.control("stop", timer)
        if failed_case:
            self.admission("close")
            self.denied(web, "epoch is closed")
            self.denied(pay, "epoch is closed")
            self.admission(failure="never retry")
        else:
            # Reboot with the positive record still present and not revoked.
            self.control("stop", web, pay)
            self.assertEqual(self.log(pay).count("synthetic job completed"), completed_before + 1)
            self.assertFalse(a.revoked.exists())
        frozen = self.current_contents(paths)
        self.assertEqual(frozen["rows"], [["edit", "edited"], ["new", "web"]] if failed_case
                         else [["edit", "edited"], ["job", "scheduled"], ["new", "web"]])
        self.assertEqual(set(frozen["media"]), {"edit.txt", "new.txt", "sentinel.txt"} if failed_case
                         else {"edit.txt", "job.txt", "new.txt", "sentinel.txt"})
        self.assertEqual(frozen["media"]["edit.txt"], digest(b"updated media"))
        self.assertEqual(frozen["media"]["new.txt"], digest(b"new web media"))
        self.assertEqual(rec.history.read_bytes(), history)
        self.assertEqual(rec.disposition.read_bytes(), disposition)
        if failed_case:
            self.assert_storage_denied(paths, cls)
        replace(result_path, json_bytes({"boot": self.boot_id(), "data": frozen,
                                        "previously_drained": failed_case}), 0o600)
        print("Authorized web executed; timer " + ("failed and was drained" if failed_case else "committed once")
              + "; newer database and media retained", flush=True)


class MockService:
    def __init__(self, app, failure=None):
        self.app = app
        self.failure = failure

    def baseline_identity(self):
        return BASE

    def validate(self, recovery):
        del recovery

    def preflight(self, tx, side):
        del tx, side
        if self.failure == "preflight":
            raise ReleaseError("injected preflight rejection")

    def after_file(self):
        if self.failure == "kill-mid-delta":
            os.kill(os.getpid(), signal.SIGKILL)

    def capture_checkout(self, plan, identity):
        return None

    def verify_checkout(self, state, side, partial=False):
        pass

    def set_checkout(self, state, side, restoring=False):
        pass

    def expect_bundle(self, tx, side):
        self.expected_side = side

    def verify_backup(self, tx, side):
        return {"starting_sha": tx.plan[f"{side}_sha"]}

    def activate(self):
        with (self.app.parent / "service.log").open("a") as out:
            out.write((self.app / FIRST).read_text().strip() + "\n")

    def health(self):
        if self.failure == "health" and (self.app / SECOND).exists():
            raise ReleaseError("injected health failure")


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.app = self.root / "airbnb_agent"
        (self.app / "bookings").mkdir(parents=True)
        (self.app / FIRST).write_bytes(b"old code\n")
        (self.app / FIRST).chmod(0o751)
        self.data = {}
        for name, content in ((".env", b"fixture credential"), ("media/private", b"fixture media"),
                              ("staticfiles/app.js", b"fixture static"), ("runtime_backups/prior", b"fixture backup"),
                              (".venv/marker", b"fixture venv"), ("bookings/owner_file.py", b"kept")):
            file = self.app / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
            file.chmod(0o600)
            self.data[file] = file_state(file)
        with closing(sqlite3.connect(self.app / "db.sqlite3")) as db, db:
            db.execute("CREATE TABLE owner_records (value TEXT)")
            db.execute("INSERT INTO owner_records VALUES ('keep')")
        self.data[self.app / "db.sqlite3"] = file_state(self.app / "db.sqlite3")
        self.plan = {
            "base_sha": BASE, "target_sha": TARGET, "reviewed_sha": TARGET,
            "base_tag": "release/fixture-base", "target_tag": "release/fixture-target",
            "base": {FIRST: file_state(self.app / FIRST)},
            "target": {FIRST: [digest(b"new code\n"), 0o644], SECOND: [digest(b"added code\n"), 0o644]},
            "delta": {FIRST: [encoded(b"old code\n"), encoded(b"new code\n")],
                      SECOND: [None, encoded(b"added code\n")]},
        }
        self.identity = self.app / Transaction.IDENTITY
        self.before = json_bytes({"release": self.plan["base_tag"], "commit_sha": BASE, "extra": "preserve"})
        self.identity.write_bytes(self.before)
        self.identity.chmod(0o600)

    def tearDown(self):
        self.assertEqual({p: file_state(p) for p in self.data}, self.data)
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM owner_records").fetchall(), [("keep",)])

    def tx(self, failure=None):
        return Transaction(self.app, self.plan, MockService(self.app, failure))

    def test_generic_python_plan_cannot_enable_local_mode_preservation(self):
        plan = {**self.plan, "preserve_modes": True}
        self.assertFalse(Transaction(
            self.app, plan, LocalGunicorn(self.app, "http://127.0.0.1:8000/healthz", 2),
        ).preserve_modes)

    def test_forward_and_explicit_rollback(self):
        tx = self.tx()
        tx.run("forward")
        tx.verify("target")
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], TARGET)
        tx.run("rollback")
        tx.verify("base")
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], BASE)

    def test_health_failure_recovers_bytes_modes_and_identity(self):
        tx = self.tx("health")
        with self.assertRaisesRegex(ReleaseError, "health failure"):
            tx.run("forward")
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertEqual(self.identity.stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.root / "service.log").read_text(), "new code\nold code\n")
        self.assertFalse(tx.journal.exists())

    def test_real_sigkill_then_recover_in_fresh_process(self):
        module_dir = str(Path(__file__).parent)
        entry = (
            "import json, os, signal, sys; from pathlib import Path;"
            f"sys.path.insert(0, {module_dir!r});"
            "from code_only_transaction import Transaction;"
            "import code_only_transaction as transaction;"
            "from test_code_only_release import MockService;"
            "app = Path(sys.argv[1]);"
            "exec('if sys.argv[3] == \"kill-after-identity\":\\n"
            " original_remove = transaction.remove\\n"
            " def bound_remove(path):\\n"
            "  if path.name == \"pending.json\": os.kill(os.getpid(), signal.SIGKILL)\\n"
            "  original_remove(path)\\n transaction.remove = bound_remove',"
            " globals());"
            "Transaction(app, json.loads(sys.argv[2]), MockService(app, sys.argv[3])).run(sys.argv[4])"
        )
        cmd = [sys.executable, "-B", "-c", entry, str(self.app), json.dumps(self.plan)]
        killed = subprocess.run([*cmd, "kill-mid-delta", "forward"], timeout=10)
        self.assertEqual(killed.returncode, -signal.SIGKILL)
        tx = self.tx()
        self.assertTrue(tx.journal.is_file())
        self.assertEqual((self.app / FIRST).read_bytes(), b"new code\n")
        self.assertFalse((self.app / SECOND).exists())
        with self.assertRaisesRegex(ReleaseError, "unfinished release"):
            tx.run("forward")
        subprocess.run([*cmd, "normal", "recover"], check=True, timeout=10)
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())
        killed = subprocess.run([*cmd, "kill-after-identity", "forward"], timeout=10)
        self.assertEqual(killed.returncode, -signal.SIGKILL)
        self.assertTrue(tx.journal.is_file())
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], TARGET)
        subprocess.run([*cmd, "normal", "recover"], check=True, timeout=10)
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())

    def test_local_first_release_can_restore_absent_identity(self):
        self.identity.unlink()
        with self.assertRaisesRegex(ReleaseError, "health failure"):
            self.tx("health").run("forward")
        self.assertFalse(self.identity.exists())
        self.tx().verify("base")

    def test_busy_lock_fails_closed(self):
        tx = self.tx()
        tx.state.mkdir(mode=0o700)
        with (tx.state / "lock").open("w") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            with self.assertRaisesRegex(ReleaseError, "holds the runtime lock"):
                tx.run("forward")
        tx.verify("base")

    def test_failed_preflight_cannot_replace_source(self):
        tx = self.tx("preflight")
        with self.assertRaisesRegex(ReleaseError, "preflight rejection"):
            tx.run("forward")
        self.assertFalse(tx.journal.exists())
        self.assertFalse((self.root / "service.log").exists())
        tx.verify("base")

    def test_owner_collision_and_symlink_are_rejected(self):
        path = self.app / SECOND
        path.write_bytes(b"owner override")
        with self.assertRaisesRegex(ReleaseError, "owner file"):
            self.tx().run("forward")
        self.assertEqual(path.read_bytes(), b"owner override")
        path.unlink()
        path.symlink_to(self.app / ".env")
        with self.assertRaisesRegex(ReleaseError, "not an independent regular file"):
            self.tx().run("forward")

    def test_stale_identity_is_rejected(self):
        self.identity.write_bytes(json_bytes({"commit_sha": "outside plan"}))
        with self.assertRaisesRegex(ReleaseError, "does not match"):
            self.tx().run("forward")

    def test_recovery_rechecks_bundle_and_leaves_journal_on_failure(self):
        first = self.tx("health")
        with patch.object(first, "restore", side_effect=RuntimeError("process interrupted before recovery")):
            with self.assertRaisesRegex(RuntimeError, "before recovery"):
                first.run("forward")
        fresh = self.tx()

        def bad_bundle():
            self.assertEqual(fresh.adapter.expected_side, "base")
            raise ReleaseError("restored bundle does not match")

        with patch.object(fresh.adapter, "health", side_effect=bad_bundle):
            with self.assertRaisesRegex(ReleaseError, "restored bundle"):
                fresh.run("recover")
        self.assertTrue(fresh.journal.is_file())
        with patch.object(fresh.adapter, "health") as healthy:
            fresh.run("recover")
            healthy.assert_called_once()
        self.assertFalse(fresh.journal.exists())

    def test_malformed_pending_journal_refuses_activation_and_recovery(self):
        tx = self.tx()
        tx.state.mkdir(mode=0o700)
        malformed = b'{"plan_sha256":'
        tx.journal.write_bytes(malformed)
        tx.journal.chmod(0o600)
        with self.assertRaisesRegex(ReleaseError, "unfinished release"):
            tx.run("forward")
        with self.assertRaises(json.JSONDecodeError):
            tx.run("recover")
        tx.verify("base")
        self.assertEqual(tx.journal.read_bytes(), malformed)
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse((self.root / "service.log").exists())

    def test_backup_gate_refuses_before_any_promotion_write(self):
        tx = self.tx()
        with patch.object(tx.adapter, "verify_backup", side_effect=ReleaseError("missing receipt")):
            with self.assertRaisesRegex(ReleaseError, "missing receipt"):
                tx.run("forward")
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())
        self.assertFalse((self.root / "service.log").exists())

    def test_backup_receipt_requires_fresh_valid_archive_from_starting_release(self):
        receipt = backup_fixture(self.app, BASE, self.plan["base_tag"])
        valid = verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        self.assertEqual(valid["starting_sha"], BASE)
        with self.assertRaisesRegex(ReleaseError, "starting release"):
            verify_backup_receipt(self.app, receipt, TARGET, self.plan["target_tag"], self.root)
        with (receipt.parent / "mladis-runtime-fixture.tar.gz").open("ab") as archive:
            archive.write(b"corruption")
        with self.assertRaisesRegex(ReleaseError, "digest"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        backup_fixture(self.app, BASE, self.plan["base_tag"], stamp="20260101T000000Z")
        with self.assertRaisesRegex(ReleaseError, "preceding hour"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        backup_fixture(self.app, BASE, self.plan["base_tag"], manifest_sha=TARGET)
        with self.assertRaisesRegex(ReleaseError, "payload does not match"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)

    def test_existing_backup_script_to_verified_receipt_in_disposable_checkout(self):
        scripts = self.app / "scripts"
        scripts.mkdir()
        script = scripts / "backup_runtime_state.sh"
        shutil.copyfile(controller.HERE / script.name, script)
        scratch = self.root / "scratch"
        scratch.mkdir(mode=0o700)
        parent = self.app / "runtime_backups"
        parent.chmod(0o700)
        before = self.identity.read_bytes()
        checked_sha, checked_tag = BASE, self.plan["base_tag"]
        subprocess.run(
            ["/bin/bash", str(script)], check=True, capture_output=True, umask=0o077, timeout=45,
            env={**ENV, "PYTHON_BIN": sys.executable, "TMPDIR": str(scratch)},
        )
        self.assertEqual(self.identity.read_bytes(), before)
        archive, = parent.glob("mladis-runtime-*.tar.gz")
        receipt = parent / "checked.json"
        receipt.write_bytes(json_bytes(inspect_backup_archive(self.app, archive, checked_sha, checked_tag, scratch)))
        receipt.chmod(0o600)
        self.assertEqual(verify_backup_receipt(self.app, receipt, checked_sha, checked_tag, scratch)["starting_sha"], BASE)
        archive.chmod(0o644)
        with self.assertRaisesRegex(ReleaseError, "independent private"):
            verify_backup_receipt(self.app, receipt, checked_sha, checked_tag, scratch)

    def local_checkout_fixture(self):
        # The fixture delta is committed, then the checkout returns to its base.
        checkout = LocalCheckout(self.app)
        run = checkout.git
        run("init", "-q", "-b", "owner")
        run("config", "user.name", "Fixture")
        run("config", "user.email", "fixture@example.invalid")
        notes = self.root / "notes.md"
        notes.write_text("starting note\n")
        run("add", "notes.md", "airbnb_agent/" + FIRST)
        run("commit", "-qm", "base")
        base = checkout.head()[0]
        run("switch", "-qc", "reviewed")
        (self.app / FIRST).write_bytes(b"new code\n")
        (self.app / FIRST).chmod(0o644)
        (self.app / SECOND).write_bytes(b"added code\n")
        run("add", "airbnb_agent/" + FIRST, "airbnb_agent/" + SECOND)
        run("commit", "-qm", "candidate")
        target = checkout.head()[0]
        run("switch", "-q", "owner")
        self.plan.update(base_sha=base, target_sha=target)
        self.identity.write_bytes(json_bytes({"release": self.plan["base_tag"], "commit_sha": base}))
        self.plan["base"][FIRST] = file_state(self.app / FIRST)
        notes.write_text("staged owner note\n")
        run("add", "notes.md")
        notes.write_text("unstaged owner note\n")
        fresh = self.root / "untracked.txt"
        fresh.write_text("untracked owner file\n")
        adapter = self.tx().adapter
        adapter.capture_checkout = checkout.capture
        adapter.verify_checkout = checkout.verify
        adapter.set_checkout = checkout.set
        return checkout, Transaction(self.app, self.plan, adapter)

    def test_local_forward_and_rollback_preserve_owner_changes_and_refs(self):
        checkout, tx = self.local_checkout_fixture()
        run = checkout.git
        orig = checkout.head()
        index = run("show", ":notes.md")
        branches = run("for-each-ref", "refs/heads/")
        tx.run("forward")
        self.assertEqual(checkout.head(), [self.plan["target_sha"], None])
        self.assertEqual(run("diff", "--name-only", "HEAD", "--", "airbnb_agent/" + FIRST,
                             "airbnb_agent/" + SECOND), b"")
        tx.run("rollback")
        self.assertEqual(checkout.head(), orig)
        self.assertEqual(run("for-each-ref", "refs/heads/"), branches)
        self.assertEqual(run("show", ":notes.md"), index)
        self.assertEqual((self.root / "notes.md").read_text(), "unstaged owner note\n")
        self.assertEqual((self.root / "untracked.txt").read_text(), "untracked owner file\n")

    def test_local_recovery_restores_original_git_and_index(self):
        checkout, tx = self.local_checkout_fixture()
        original = checkout.head()
        with patch.object(tx.adapter, "activate", side_effect=RuntimeError("interrupted")), patch.object(
            tx, "restore", side_effect=RuntimeError("worker lost")
        ):
            with self.assertRaisesRegex(RuntimeError, "worker lost"):
                tx.run("forward")
        self.assertEqual(checkout.head(), [self.plan["target_sha"], None])
        tx.run("recover")
        self.assertEqual(checkout.head(), original)
        self.assertEqual(checkout.git("diff", "--cached", "--name-only"), b"notes.md\n")


class IntegrationTests(unittest.TestCase):
    def test_pinned_ssh_checks_real_existing_key_without_cloud_lookup(self):
        with tempfile.TemporaryDirectory() as directory:
            key = Path(directory) / "fixture-host"
            subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
            fingerprint = subprocess.check_output(
                ["/usr/bin/ssh-keygen", "-l", "-E", "sha256", "-f", str(key) + ".pub"], text=True,
            ).split()[1]
            known = Path(directory) / "known_hosts"
            known.write_text("192.0.2.123 " + Path(str(key) + ".pub").read_text())
            with patch.dict(os.environ, {
                "MLADIS_CODE_ONLY_VM_DESTINATION": "pinned-ssh",
                "MLADIS_CODE_ONLY_VM_IPV4": "192.0.2.123",
                "MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT": fingerprint,
                "MLADIS_CODE_ONLY_SSH_USER": "fixture",
                "MLADIS_CODE_ONLY_SSH_KEY": str(key),
                "MLADIS_CODE_ONLY_KNOWN_HOSTS": str(known),
            }, clear=True):
                self.assertEqual(controller.vm_destination(known), "192.0.2.123")
                real_run = subprocess.run
                used = []

                def capture_ssh(argv, *args, **kwargs):
                    if argv[0] != "/usr/bin/ssh":
                        return real_run(argv, *args, **kwargs)
                    host_file = Path(next(x.split("=", 1)[1] for x in argv if x.startswith("UserKnownHostsFile=")))
                    self.assertNotEqual(host_file, known)
                    self.assertEqual(host_file.read_text(), known.read_text())
                    self.assertIn("StrictHostKeyChecking=yes", argv)
                    self.assertIn("ClearAllForwardings=yes", argv)
                    self.assertIn("fixture@192.0.2.123", argv)
                    used.append(host_file)
                    return subprocess.CompletedProcess(argv, 0)

                with patch("code_only_release.subprocess.run", side_effect=capture_ssh):
                    controller.invoke_vm("forward", {"fixture": True})
                    self.assertEqual(len(used), 1)
                    self.assertFalse(used[0].exists())
                with patch.dict(os.environ, {"MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT": "SHA256:" + "A" * 43}):
                    with self.assertRaisesRegex(ReleaseError, "reviewed fingerprint"):
                        controller.vm_destination(known)
                with patch.dict(os.environ, {"MLADIS_CODE_ONLY_VM_DESTINATION": "gcloud"}):
                    with self.assertRaisesRegex(ReleaseError, "no implicit fallback"):
                        controller.vm_destination(known)

    def test_restored_http_bundle_must_match_before_health_passes(self):
        adapter = Runtime("/fixture/airbnb_agent", "http://127.0.0.1:8000/healthz")
        tx = type("Plan", (), {"plan": {"base": {
            "bookings/static/frontend/modern-dashboard/assets/app.js": [digest(b"js"), 0o644],
            "bookings/static/frontend/modern-dashboard/assets/app.css": [digest(b"css"), 0o644],
        }}})()
        adapter.expect_bundle(tx, "base")

        class Response(io.BytesIO):
            status = 200

        class FixtureHTTP:
            def open(self, request, timeout):
                del timeout
                return Response({
                    "/healthz": b"ok", "/": (
                        b'<script src="/static/frontend/modern-dashboard/assets/app.js"></script>'
                        b'<link href="/static/frontend/modern-dashboard/assets/app.css">'
                    ),
                    "/static/frontend/modern-dashboard/assets/app.js": b"js",
                    "/static/frontend/modern-dashboard/assets/app.css": b"wrong-css",
                }[request.selector])

        with patch("code_only_runtime.build_opener", return_value=FixtureHTTP()):
            with self.assertRaisesRegex(ReleaseError, "served css bundle differs"):
                adapter.health()

    @unittest.skipUnless(os.environ.get("MLADIS_TEST_EXACT_PAYLOAD") == "1", "requires the existing Django venv")
    def test_exact_candidate_with_real_django_preflight(self):
        from code_only_runtime import Runtime
        from rehearse_code_only_release import BASE as baseline, CANDIDATE, MockRuntime, Release, django_probe

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            base, candidate = (Release.from_git(controller.ROOT, sha) for sha in (baseline, CANDIDATE))
            base.stage(root / "graph")
            migrations = json.loads(django_probe(root / "graph", "graph"))
            mock = MockRuntime(root / "runtime", base, migrations, "integration")
            mock.identity.write_bytes(json_bytes({"release": "release/exact-base", "commit_sha": baseline}))
            names = candidate.changes_from(base)
            plan = {
                "base_sha": baseline, "target_sha": CANDIDATE,
                "base_tag": "release/exact-base", "target_tag": "release/exact-candidate",
                "base": {name: [digest(file.content), file.mode] for name, file in base.files.items()},
                "target": {name: [digest(file.content), file.mode] for name, file in candidate.files.items()},
                "delta": {name: [encoded(base.files[name].content) if name in base.files else None,
                                 encoded(candidate.files[name].content)] for name in names},
            }

            class DisposableAdapter(Runtime):
                def __init__(self, app, health):
                    super().__init__(app, health)
                    self.python = Path(sys.executable)

                def validate(self, recovery):
                    pass

                def activate(self):
                    pass

                def health(self):
                    django_probe(self.app, "health")

                def preflight_failure(self, probe):
                    raise AssertionError(probe.stderr.decode())

            adapter = DisposableAdapter(mock.app, "http://127.0.0.1:8000/healthz")
            adapter.backup_receipt = str(backup_fixture(mock.app, baseline, "release/exact-base"))
            tx = Transaction(mock.app, plan, adapter)
            tx.run("forward")
            candidate.verify(mock.app)
            mock.verify_protected()
            adapter.backup_receipt = str(backup_fixture(mock.app, CANDIDATE, "release/exact-candidate"))
            tx.run("rollback")
            base.verify(mock.app)
            mock.verify_protected()

    def test_real_git_plan_requires_tags_manifest_and_reviewed_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            repo = parent / "source"
            repo.mkdir()

            def git(*args):
                return controller.git(repo, *args).decode().strip()

            git("init", "-q", "-b", "fixture")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("init", "--bare", "-q", str(parent / "origin.git"))
            git("remote", "add", "origin", str(parent / "origin.git"))
            first = repo / "airbnb_agent" / FIRST
            first.parent.mkdir(parents=True)
            first.write_text("before\n")
            git("add", ".")
            git("commit", "-qm", "baseline")
            git("tag", "-am", "fixture", "release/fixture-base")
            base = git("rev-parse", "HEAD")
            first.write_text("after\n")
            git("commit", "-qam", "reviewed")
            reviewed = git("rev-parse", "HEAD")
            manifest = repo / "docs/releases/fixture.md"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                "Release tag: `release/fixture-target`\n"
                "Deployment commit: `release/fixture-target^{commit}`\n"
                "Rollback tag: `release/fixture-base`\nRelease mode: `code-only`\n"
                f"Reviewed app commit: `{reviewed}`\n"
            )
            git("add", ".")
            git("commit", "-qm", "tag metadata")
            target = git("rev-parse", "HEAD")
            git("tag", "release/fixture-target")
            git("push", "--quiet", "origin", "--tags")
            plan = controller.build_plan(repo, "release/fixture-base", "release/fixture-target")
            self.assertEqual((plan["base_sha"], plan["target_sha"], plan["reviewed_sha"]),
                             (base, target, reviewed))
            self.assertEqual(list(plan["delta"]), [FIRST])
            real_git = controller.git
            first.write_text("not reviewed\n")
            git("commit", "-qam", "unreviewed source")
            with self.assertRaisesRegex(ReleaseError, "does not match the local tag"):
                with patch.object(controller, "git", side_effect=lambda root, *args:
                                  b"0" * 40 + b"\trefs/tags/release/fixture-target\n"
                                  if args[0] == "ls-remote" else real_git(root, *args)):
                    controller.build_plan(repo, "release/fixture-base", "release/fixture-target")
            manifest.write_text(manifest.read_text().replace("fixture-target", "fixture-unreviewed"))
            git("commit", "-qam", "unreviewed fixture manifest")
            git("tag", "release/fixture-unreviewed")
            git("push", "--quiet", "origin", "--tags")
            with self.assertRaisesRegex(ReleaseError, "incompatible release input"):
                controller.build_plan(repo, "release/fixture-base", "release/fixture-unreviewed")

    def test_controller_requires_explicit_authorization(self):
        for script in ("run_mladis_live.command", "deploy_mladis_vm.command"):
            result = subprocess.run(
                ["/bin/bash", str(controller.ROOT / script), "forward"],
                env={**ENV, "MLADIS_RELEASE_MODE": "code-only", "PYTHONDONTWRITEBYTECODE": "1"},
                capture_output=True, text=True, timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("explicit authorization is required", result.stderr)

    def test_controller_dispatches_both_adapters_only_after_plan(self):
        plan = {"target_sha": TARGET, "base_sha": BASE}
        for role, fn in (("vm", "code_only_release.invoke_vm"), ("local", "code_only_runtime.local_request")):
            with (patch.dict(os.environ, {"MLADIS_CODE_ONLY_AUTHORIZED": "1"}, clear=True),
                  patch.object(sys, "argv", ["entrypoint", role, "forward"]),
                  patch.object(controller, "build_plan", return_value=plan),
                  patch.object(controller, "require_checkout") as checkout, patch(fn) as adapter):
                controller.main()
                checkout.assert_called_once_with(TARGET)
                adapter.assert_called_once_with("forward", plan)

    def test_systemd_uses_existing_unit_without_provisioning(self):
        adapter = Systemd("/fixture/airbnb_agent", "mladis", "http://127.0.0.1:8000/healthz")
        unit = {"WorkingDirectory": "/fixture/airbnb_agent", "ActiveState": "active",
                "ExecStart": "{ path=/fixture/airbnb_agent/.venv/bin/gunicorn ; config.wsgi:application }",
                "MainPID": "100"}
        with (patch.object(adapter, "inspect", side_effect=[unit, unit, {**unit, "MainPID": "101"}]),
              patch("code_only_runtime.subprocess.run") as command):
            adapter.validate(False)
            adapter.activate()
            self.assertEqual([call.args[0] for call in command.call_args_list], [
                ["sudo", "-n", "-l", "systemctl", "restart", "mladis"],
                ["sudo", "-n", "systemctl", "restart", "mladis"],
            ])
        with patch.object(adapter, "inspect", return_value={**unit, "ExecStartPre": "provision"}):
            with self.assertRaisesRegex(ReleaseError, "not a verified direct Gunicorn"):
                adapter.validate(False)
        with (patch.object(adapter, "inspect", return_value={**unit, "Environment": "PYTHONUNBUFFERED=1"}),
              patch("code_only_runtime.subprocess.run") as command):
            adapter.validate(False)
            command.assert_called_once()
        for inline in ("PYTHONUNBUFFERED=0", "PYTHONUNBUFFERED=1 DATABASE_URL=unexpected", "PYTHONPATH=/fixture"):
            with patch.object(adapter, "inspect", return_value={**unit, "Environment": inline}):
                with self.assertRaisesRegex(ReleaseError, "not a verified direct Gunicorn"):
                    adapter.validate(False)

    def test_local_reloads_only_verified_master(self):
        adapter = LocalGunicorn("/fixture/airbnb_agent", "http://127.0.0.1:8000/healthz", 100)
        with (patch.object(adapter, "process_identity", return_value=["same"]),
              patch.object(adapter, "workers", side_effect=[{"1"}, {"1"}, {"2"}]),
              patch("code_only_runtime.os.kill") as send):
            adapter.validate(False)
            adapter.activate()
            send.assert_called_once_with(100, signal.SIGHUP)

    def test_default_standard_vm_dispatch_is_unchanged(self):
        # A source guard that stops before Git, archive or gcloud operations.
        original = (controller.ROOT / "deploy_mladis_vm.command").read_text()
        dispatch_end = original.index("PROJECT_ROOT=")
        self.assertIn("standard) ;;", original[:dispatch_end])
        self.assertIn("python manage.py sync_socialapps", original[dispatch_end:])
        self.assertIn("sudo systemctl enable --now mladis-payment-lifecycle.timer", original[dispatch_end:])
        local = (controller.ROOT / "run_mladis_live.command").read_text()
        self.assertIn("standard) ;;", local.split("APP_DIR=", 1)[0])
        self.assertIn("bash scripts/ensure_agent_admin_credentials.sh", local.split("APP_DIR=", 1)[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
