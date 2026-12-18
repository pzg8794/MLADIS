import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import transaction
from django.test import TransactionTestCase, SimpleTestCase

from .property_sync import Drive, GitHub, PropertyQueue, PropertyPublisher, REGISTRY, digest, encode
from .test_ops_properties_workspace import fixtures


class QueueTests(TransactionTestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pending = self.root / "pending"
        self.pending.mkdir()
        (self.root / "config.json").touch(mode=0o600)
        _, self.items = fixtures()
        root = patch.object(PropertyQueue, "root", self.root)
        root.start()
        self.addCleanup(root.stop)

    def test_disabled_for_test_databases(self):
        self.items[0].save()
        self.assertFalse(list(self.pending.iterdir()))
        with self.assertRaises(ValueError):
            PropertyQueue.run()

    def test_commit_rollback_coalesce_and_retry(self):
        with patch.object(PropertyQueue, "config", return_value={"parent": "original"}), \
                patch("bookings.property_sync.Drive"), \
                patch.object(PropertyPublisher, "publish") as publish, \
                self.settings(RUNNING_TESTS=False):
            with transaction.atomic():
                self.items[0].save()
                transaction.set_rollback(True)
            self.assertFalse(list(self.pending.iterdir()))
            with transaction.atomic():
                self.items[0].save()
                self.items[0].gallery_images.first().save()
                self.assertFalse(list(self.pending.iterdir()))
            self.assertEqual(len(list(self.pending.iterdir())), 1)
            self.items[2].short_description = "Combined only"
            self.items[2].save()
            self.assertEqual(len(list(self.pending.iterdir())), 2)
            publish.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                PropertyQueue.run()
            self.assertEqual(len(list(self.pending.iterdir())), 2)
            publish.side_effect = None
            publish.return_value = {"parent": "next", "hashes": {}}
            self.assertEqual(PropertyQueue.run(), "next")
            self.assertFalse(list(self.pending.iterdir()))
            first, second = (call.args[0] for call in publish.call_args_list[-2:])
            self.assertEqual(first["G-101"], second["G-101"])
            self.assertNotEqual(first["G-101-G-102"], second["G-101-G-102"])
            PropertyQueue.enqueue()
            PropertyQueue.run()
            self.assertEqual(publish.call_count, 3)

    def test_each_child_and_parent_advance_independently(self):
        from .property_sync import PropertyExport
        records = PropertyExport.records(REGISTRY / "bindings.json")
        bindings = json.loads((REGISTRY / "bindings.json").read_text())
        rows = [dict(id=b["id"], repository=b["repo"], revision="initial", path="properties/" + b["id"],
                     inventory=b["components"] or [b["id"]], drive={"folder": b["id"], "name": "version-old"})
                for b in bindings]
        index = dict(properties=rows, feature="ops.properties.workspace")
        config = dict(folders={r["id"]: r["id"] for r in rows})
        verified = dict(parent="base", hashes=dict.fromkeys([*records, "parent", "collected", "prepared", "mined"], "old"))
        with patch("bookings.property_sync.GitHub") as git, patch("bookings.property_sync.Drive") as drive:
            git.read.return_value = encode(index)
            git.tree.return_value = {r["path"]: ("160000", "initial") for r in rows}
            verified["hashes"]["parent"] = digest(encode(index))
            drive.put.side_effect = lambda key, data, *args: dict(name="version-new", sha=digest(data), size=len(data))
            git.publish.side_effect = ["one", "two", "three", "parent"]
            result = PropertyPublisher(git, drive, config, verified).publish(records)
            self.assertEqual(result["parent"], "parent")
            self.assertEqual(git.publish.call_args.args[3], {r["path"]: rev for r, rev in zip(rows, ("one","two","three"))})
            self.assertEqual(drive.put.call_args.args[0], "parent")
            records["G-101-G-102"]["mined"]["inventory"] = ["G-101"]
            with self.assertRaises(ValueError):
                PropertyPublisher(git, drive, config, verified).publish(records)
            self.assertEqual(git.publish.call_count, 4)


class PublicationTests(SimpleTestCase):
    def test_reject_unknown_permissions_and_drift(self):
        drive = Drive(dict(remote="test", acl="not-approved", folder="bound"))
        with patch.object(drive, "run", return_value=encode([
            {"Name":"index.json", "Metadata":{"permissions":json.dumps([{"type":"anyone"}])}}
        ])):
            with self.assertRaises(ValueError):
                drive.check()
        git = GitHub()
        with patch.object(git, "api", return_value={"private": False}):
            with self.assertRaises(ValueError):
                git.head("test/repo")

    def test_quota_retry_verifies_ambiguous_upload(self):
        drive = Drive(dict(remote="test", acl="acl", folder="bound"))
        error = subprocess.CalledProcessError(1, ["rclone"], stderr=b"rateLimitExceeded")
        name = "version-" + digest(b"test") + ".json"
        result = {name: {"ID":"example", "Hashes":{"sha256":digest(b"test")}, "Size":4}}
        with patch.object(drive, "scan", side_effect=[{}, result, result]), \
                patch.object(drive, "run", side_effect=error) as run, patch("time.sleep"):
            self.assertEqual(drive.put("G-101", b"test")["id"], "example")
            self.assertEqual(run.call_count, 1)
        with patch("subprocess.run", side_effect=error) as run, patch("time.sleep"):
            with self.assertRaises(subprocess.CalledProcessError):
                drive.run("lsjson", "test:")
            self.assertEqual(run.call_count, 3)

    def test_git_retry_and_divergence(self):
        git = GitHub()
        import hashlib
        blob = hashlib.sha1(b"blob 2\0{}", usedforsecurity=False).hexdigest()
        with patch.object(git, "head", return_value="new"), \
                patch.object(git, "tree", return_value={"index.json": ("100644", blob)}), \
                patch.object(git, "api", return_value={"parents":[{"sha":"old"}]}) as api:
            self.assertEqual(git.publish("repo", "old", b"{}"), "new")
            self.assertEqual(api.call_count, 1)
            with self.assertRaises(ValueError):
                git.publish("repo", "old", b"different")
            with self.assertRaises(ValueError):
                git.publish("repo", "unrelated", b"{}")
