"""Unprivileged primitives tests. None are native-authority qualification."""

import copy
import errno
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from native_local_maintenance import (
    CALENDAR, CredentialLease, EvidenceJournal, MaintenanceError, NativeCredentialController,
    Relocation, confined_directory, exclusive_rename, packed, physical,
)


CREDS = {"migration_uid": 200001, "probe_uid": 200002, "gid": 200003}


class NativePrimitivesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mladis-native-primitives-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.evidence = self.root / "private-evidence"
        self.evidence.mkdir(mode=0o700)
        self.store = EvidenceJournal(self.evidence, os.getuid())
        self.plan = {"source_sha": CALENDAR, "manifest_sha256": "a" * 64,
                     "transaction_plan_sha256": "b" * 64,
                     "transaction_journal": str(self.root / "pending.json")}
        self.doc = self.store.create(self.plan, "fixture-boot", CREDS)

    def inventory(self):
        return {"directory_uids": [], "directory_gids": [], "process_uids": [], "process_gids": [],
                "job_uids": [], "job_gids": [], "complete": True}

    def source(self):
        path = self.root / "db.sqlite3"
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE synthetic (id INTEGER PRIMARY KEY, value TEXT)")
            db.execute("INSERT INTO synthetic(value) VALUES ('original')")
        return path

    def test_fresh_process_authenticates_original_evidence(self):
        code = "from native_local_maintenance import *; import json,os,sys; print(json.dumps(EvidenceJournal(sys.argv[1],os.getuid()).load(json.loads(sys.argv[2]),boot_id='fixture-boot')))"
        result = subprocess.run([sys.executable, "-B", "-c", code, str(self.evidence), json.dumps(self.plan)],
                                cwd=Path(__file__).parent, capture_output=True, text=True, timeout=10, check=True)
        self.assertEqual(json.loads(result.stdout), self.doc)

    def test_original_authority_cannot_be_recreated(self):
        with self.assertRaisesRegex(MaintenanceError, "recovered"):
            self.store.create(self.plan, "fixture-boot", CREDS)

    def test_tampered_evidence_rejected(self):
        raw = json.loads(self.store.path.read_bytes())
        raw["document"]["phase"] = "reopened"
        self.store.path.write_bytes(packed(raw))
        with self.assertRaisesRegex(MaintenanceError, "authenticate"):
            self.store.load(self.plan, boot_id="fixture-boot")

    def test_previous_boot_rejected(self):
        with self.assertRaisesRegex(MaintenanceError, "authenticate"):
            self.store.load(self.plan, boot_id="new-boot")

    def test_wrong_plan_rejected(self):
        with self.assertRaises(MaintenanceError):
            self.store.load({**self.plan, "manifest_sha256": "c" * 64}, boot_id="fixture-boot")

    def test_wrong_evidence_mode_rejected(self):
        self.store.path.chmod(0o644)
        with self.assertRaisesRegex(MaintenanceError, "mode"):
            self.store.load(self.plan, boot_id="fixture-boot")

    def test_alias_and_hardlink_evidence_rejected(self):
        backup = self.evidence / "original.json"
        self.store.path.rename(backup)
        self.store.path.symlink_to(backup.name)
        with self.assertRaises(OSError):
            self.store.load(self.plan, boot_id="fixture-boot")
        self.store.path.unlink()
        os.link(backup, self.store.path)
        with self.assertRaisesRegex(MaintenanceError, "type"):
            self.store.load(self.plan, boot_id="fixture-boot")

    def test_stale_update_and_lease_change_rejected(self):
        after = {**self.doc, "phase": "isolated-fixture-drained"}
        self.store.update(self.doc, after)
        with self.assertRaisesRegex(MaintenanceError, "stale"):
            self.store.update(self.doc, {**self.doc, "phase": "other"})
        with self.assertRaisesRegex(MaintenanceError, "immutable"):
            self.store.update(after, {**after, "lease": "replacement"})

    def test_original_transaction_bytes_retained(self):
        raw = packed({"plan_sha256": "b" * 64, "backup": {"fixture": True}, "writer_fence": self.doc["lease"]})
        updated = self.store.bind_transaction(self.doc, raw)
        self.assertEqual(self.store.bind_transaction(updated, raw), updated)
        changed = packed({"plan_sha256": "b" * 64, "backup": {"replacement": True}, "writer_fence": self.doc["lease"]})
        with self.assertRaisesRegex(MaintenanceError, "changed"):
            self.store.bind_transaction(updated, changed)

    def test_unbound_transaction_rejected(self):
        for raw in (packed({}), packed({"plan_sha256": "b" * 64, "backup": True, "writer_fence": "foreign"})):
            with self.assertRaises(MaintenanceError):
                self.store.bind_transaction(self.doc, raw)

    def test_transaction_proof_cannot_be_erased_through_general_update(self):
        raw = packed({"plan_sha256": "b" * 64, "backup": {"fixture": True}, "writer_fence": self.doc["lease"]})
        current = self.store.bind_transaction(self.doc, raw)
        for proof in ({}, {"transaction_sha256": "f" * 64}):
            with self.assertRaisesRegex(MaintenanceError, "proof changed"):
                self.store.update(current, {**current, "proofs": proof})

    def test_exclusive_rename_preserves_inode(self):
        source = self.source()
        before = source.stat()
        destination = self.evidence / "database"
        exclusive_rename(source, destination)
        self.assertFalse(source.exists())
        self.assertEqual((before.st_dev, before.st_ino), (destination.stat().st_dev, destination.stat().st_ino))

    def test_exclusive_rename_never_overwrites_destination(self):
        source, destination = self.source(), self.evidence / "database"
        destination.write_bytes(b"keep me")
        with self.assertRaises(OSError) as error:
            exclusive_rename(source, destination)
        self.assertEqual(error.exception.errno, errno.EEXIST)
        self.assertTrue(source.exists())
        self.assertEqual(destination.read_bytes(), b"keep me")

    def test_exclusive_rename_rejects_symlink_parent(self):
        source = self.source()
        alias = self.root / "alias"
        alias.symlink_to(self.evidence, target_is_directory=True)
        with self.assertRaises(MaintenanceError):
            exclusive_rename(source, alias / "database")
        self.assertTrue(source.exists())

    def test_interruption_before_move_recovers_original_intent(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        def interrupt(label):
            if label == "intent":
                raise RuntimeError("fixture interruption")
        relocation = Relocation(self.store, self.doc)
        with self.assertRaises(RuntimeError):
            relocation.move("database-out", source, destination, expected, checkpoint=interrupt)
        document = EvidenceJournal(self.evidence, os.getuid()).load(self.plan, boot_id="fixture-boot")
        Relocation(self.store, document).move("database-out", source, destination, expected)
        self.assertEqual(destination.stat().st_ino, expected["inode"])

    def test_interruption_after_move_recovers_current_data(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        def interrupt(label):
            if label == "renamed":
                raise RuntimeError("fixture interruption")
        with self.assertRaises(RuntimeError):
            Relocation(self.store, self.doc).move("database-out", source, destination, expected, checkpoint=interrupt)
        with sqlite3.connect(destination) as db:
            db.execute("INSERT INTO synthetic(value) VALUES ('newer legitimate data')")
        document = self.store.load(self.plan, boot_id="fixture-boot")
        relocation = Relocation(self.store, document)
        relocation.move("database-out", source, destination, expected)
        relocated = physical(destination)
        relocation.move("database-return", destination, source, relocated)
        with sqlite3.connect(source) as db:
            self.assertEqual(db.execute("SELECT value FROM synthetic ORDER BY id").fetchall(),
                             [("original",), ("newer legitimate data",)])
        self.assertEqual(source.stat().st_ino, expected["inode"])

    def test_recovery_return_collision_keeps_both_objects(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        relocation = Relocation(self.store, self.doc)
        relocation.move("database-out", source, destination, expected)
        source.write_bytes(b"unauthorized replacement")
        with self.assertRaisesRegex(MaintenanceError, "destination exists"):
            relocation.move("database-return", destination, source, physical(destination))
        self.assertEqual(source.read_bytes(), b"unauthorized replacement")
        self.assertTrue(destination.is_file())

    def test_completed_outbound_move_cannot_relocate_returned_database(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        relocation = Relocation(self.store, self.doc)
        relocation.move("database-out", source, destination, expected)
        relocation.move("database-return", destination, source, physical(destination))
        with self.assertRaisesRegex(MaintenanceError, "cannot be replayed"):
            relocation.move("database-out", source, destination, expected)
        self.assertTrue(source.is_file())
        self.assertFalse(destination.exists())

    def test_retained_move_cannot_be_deleted_or_retargeted(self):
        source = self.source()
        relocation = Relocation(self.store, self.doc)
        relocation.move("database-out", source, self.evidence / "database", physical(source))
        current = relocation.document
        for moves in ({}, {"database-out": {**current["moves"]["database-out"], "status": "intent"}},
                      {"database-out": {**current["moves"]["database-out"], "destination": "/different"}}):
            with self.assertRaisesRegex(MaintenanceError, "relocation identity"):
                self.store.update(current, {**current, "moves": moves})

    def test_destination_only_recovery_syncs_both_parents(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        def interrupt(label):
            if label == "renamed":
                raise RuntimeError("fixture interruption")
        with self.assertRaises(RuntimeError):
            Relocation(self.store, self.doc).move("database-out", source, destination, expected, checkpoint=interrupt)
        current = self.store.load(self.plan, boot_id="fixture-boot")
        from native_local_maintenance import sync_directory
        with patch("native_local_maintenance.sync_directory", wraps=sync_directory) as sync:
            Relocation(self.store, current).move("database-out", source, destination, expected)
        self.assertEqual(sync.call_args_list[0].args, (source.parent,))
        self.assertEqual(sync.call_args_list[1].args, (destination.parent,))

    def test_working_directory_must_be_physical_and_confined(self):
        inner = self.evidence / "stage"
        inner.mkdir()
        self.assertEqual(confined_directory(inner, self.evidence)["path"], str(inner))
        for bad in (inner / ".." / "..", self.root):
            with self.assertRaises(MaintenanceError):
                confined_directory(bad, self.evidence)
        (self.evidence / "escape").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(MaintenanceError):
            confined_directory(self.evidence / "escape", self.evidence)

    def test_missing_both_or_duplicated_path_rejected(self):
        source = self.source()
        expected = physical(source)
        destination = self.evidence / "database"
        def interrupt(_):
            raise RuntimeError("fixture")
        with self.assertRaises(RuntimeError):
            Relocation(self.store, self.doc).move("database-out", source, destination, expected, checkpoint=interrupt)
        source.unlink()
        document = self.store.load(self.plan, boot_id="fixture-boot")
        with self.assertRaisesRegex(MaintenanceError, "ambiguous"):
            Relocation(self.store, document).move("database-out", source, destination, expected)

    def test_numeric_credentials_and_complete_inventory_required(self):
        CredentialLease.qualify(CREDS, self.inventory())
        for bad in (None, {}, {**CREDS, "probe_uid": CREDS["migration_uid"]}, {**CREDS, "gid": 70}):
            with self.assertRaises(MaintenanceError):
                CredentialLease.validate(bad)
        with self.assertRaisesRegex(MaintenanceError, "complete"):
            CredentialLease.qualify(CREDS, {**self.inventory(), "complete": False})

    def test_every_identity_namespace_rejects_collision(self):
        for key in ("directory_uids", "process_uids", "job_uids", "directory_gids", "process_gids", "job_gids"):
            inventory = self.inventory()
            inventory[key] = [CREDS["gid"] if key.endswith("gids") else CREDS["probe_uid"]]
            with self.subTest(key=key), self.assertRaisesRegex(MaintenanceError, "already in use"):
                CredentialLease.qualify(CREDS, inventory)

    def test_numeric_string_identity_cannot_evade_collision(self):
        for key in ("directory_uids", "process_uids", "job_uids", "directory_gids", "process_gids", "job_gids"):
            inventory = self.inventory()
            inventory[key] = [str(CREDS["gid"] if key.endswith("gids") else CREDS["probe_uid"])]
            with self.subTest(key=key), self.assertRaisesRegex(MaintenanceError, "integer identifiers"):
                CredentialLease.qualify(CREDS, inventory)

    def test_malformed_identity_collections_fail_closed(self):
        for bad in (None, "200002", 200002, (200002,), {200002}, {"uid": 200002},
                    [True], [None], [-1], [2**31], [200002.0]):
            with self.subTest(value=bad), self.assertRaisesRegex(MaintenanceError, "integer identifiers"):
                CredentialLease.qualify(CREDS, {**self.inventory(), "process_uids": bad})
        for inventory in (None, [], "complete"):
            with self.subTest(inventory=inventory), self.assertRaises(MaintenanceError):
                CredentialLease.qualify(CREDS, inventory)

    def test_child_drop_order_and_regain_rejection_unit_only(self):
        calls = []
        def setuid(uid):
            calls.append(("uid", uid))
            if uid == 0:
                raise PermissionError(errno.EPERM, "fixture")
        with patch("os.geteuid", side_effect=[0, 200001]), patch("os.getuid", return_value=200001), \
                patch("os.getgid", return_value=200003), patch("os.getegid", return_value=200003), \
                patch("os.getgroups", return_value=[]), patch("os.setgroups", side_effect=lambda g: calls.append(("groups", g))), \
                patch("os.setgid", side_effect=lambda g: calls.append(("gid", g))), patch("os.setuid", side_effect=setuid):
            CredentialLease.drop(200001, 200003)
        self.assertEqual(calls, [("groups", []), ("gid", 200003), ("uid", 200001), ("uid", 0)])

    def test_unprivileged_controller_cannot_claim_native_authority(self):
        with patch("os.getuid", return_value=501), patch("os.geteuid", return_value=501):
            with self.assertRaisesRegex(MaintenanceError, "authentication"):
                NativeCredentialController(self.evidence, self.plan, "fixture-boot", object())
        with patch("os.geteuid", return_value=501):
            with self.assertRaisesRegex(MaintenanceError, "root"):
                CredentialLease.drop(200001, 200003)


if __name__ == "__main__":
    unittest.main()
