"""Fixtures for the read-only migration runtime probe."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch

from migration_runtime_readback import backup_evidence, observe_unit, runtime_readback, sqlite_evidence


class RuntimeReadbackTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.app = Path(temporary.name).resolve() / "airbnb_agent"
        self.app.mkdir()
        self.db = self.app / "db.sqlite3"
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE django_migrations(id INTEGER, app TEXT, name TEXT)")
            db.execute("INSERT INTO django_migrations VALUES(1, 'bookings', '0033_fixture')")
            db.execute("CREATE TABLE bookings_bookinginquiry(id INTEGER)")
        self.sha = "1" * 40
        self.tag = "release/readback-fixture"

    def test_readback_cannot_mark_a_runtime_ready_and_leaves_database_unchanged(self):
        before = self.db.read_bytes()
        report = runtime_readback(self.app, "local", self.sha, self.tag)
        self.assertFalse(report["ready"])
        self.assertEqual(report["database"]["schema"], "0033_fixture")
        self.assertEqual(report["backup"]["directory"], "absent")
        self.assertFalse((self.app / "runtime_backups").exists())
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(list(self.app.iterdir()), [self.db])

    def test_sqlite_sidecars_are_not_ignored(self):
        self.db.with_name(self.db.name + "-wal").touch()
        result = sqlite_evidence(self.db)
        self.assertEqual(result["schema"], "unknown")
        self.assertIn("sidecar", result["reason"])

    def test_timer_is_observed_without_a_main_pid(self):
        output = "LoadState=loaded\nActiveState=active\nSubState=waiting\nUnitFileState=enabled\n"
        with patch("migration_runtime_readback.subprocess.run", return_value=CompletedProcess([], 0, output)) as command:
            result = observe_unit("mladis-payment-lifecycle.timer")
            self.assertEqual(result["state"], "active")
            self.assertEqual(result["enablement"], "enabled")
            self.assertIsNone(result["has_main_pid"])
            self.assertEqual(command.call_args.args[0][:2], ["systemctl", "show"])

    def test_only_fresh_private_identity_bound_archive_can_match(self):
        directory = self.app / "runtime_backups"
        directory.mkdir(mode=0o700)
        now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
        archive = directory / "mladis-runtime-20261210T120000Z.tar.gz"
        archive.write_bytes(b"synthetic archive bytes; not inspected for integrity")
        archive.chmod(0o600)
        path = directory / "fixture.json"
        receipt = {"archive": archive.name, "starting_sha": self.sha, "starting_tag": self.tag,
                   "bytes": archive.stat().st_size, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
        path.write_text(json.dumps(receipt))
        path.chmod(0o600)
        matched = backup_evidence(directory, self.sha, self.tag, now)
        self.assertEqual(matched["matched"], 1)
        self.assertEqual(matched["archive_integrity"], "not checked")
        self.assertEqual(backup_evidence(directory, self.sha, self.tag, now + timedelta(hours=2))["matched"], 0)
        self.assertEqual(backup_evidence(directory, "2" * 40, self.tag, now)["matched"], 0)
        archive.chmod(0o644)
        self.assertEqual(backup_evidence(directory, self.sha, self.tag, now)["matched"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
