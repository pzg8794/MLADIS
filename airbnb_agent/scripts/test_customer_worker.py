"""Synthetic worker-only regressions. No remote operations or application database."""
from datetime import date
import unittest

from customer_worker import Registry, reconcile, tag, validate


class CustomerWorkerTests(unittest.TestCase):
    def setUp(self):
        self.batch = {"listing":"G101Customers", "objects":{}}
        self.data = {"links":{}, "aliases":{"listing":"G101Customers"},
                     "batches":{"G101Customers":self.batch}, "direct":[]}
        self.span = ["listing", "2030-01-01", "2030-01-05"]
        self.register = {"spans":{"host-"+"a"*64:self.span}, "guests":{"review":0}}
        self.assertEqual(self.sync()["added"], 1)
        self.row = next(iter(self.batch["objects"].values()))

    def sync(self, day=1):
        return reconcile(self.data, self.register, date(2030,1,day))

    def test_replay_and_checkout(self):
        self.assertEqual(self.sync(5)["matched"], 1)
        self.assertFalse(self.row["ready_to_archive"])
        self.sync(6)
        self.assertTrue(self.row["ready_to_archive"])
        self.assertEqual(self.sync(7)["added"], 0)
        self.assertEqual(len(self.batch["objects"]), 1)
        validate(self.batch)

    def test_conflicting_reference_held(self):
        self.register["spans"]["host-"+"b"*64] = self.span
        self.assertEqual(self.sync(7)["held"], 1)
        self.assertFalse(self.row["ready_to_archive"])
        self.assertEqual(len(self.data["links"]), 1)

    def test_changed_stay(self):
        self.span[2] = "2030-01-10"
        with self.assertRaises(ValueError):
            self.sync()

    def test_direct_still_active(self):
        self.data["direct"].append(self.row["customer_id"])
        self.sync(7)
        self.assertFalse(self.row["ready_to_archive"])

    def test_tamper(self):
        self.row["thread"].clear()
        with self.assertRaises(ValueError):
            self.sync()

    def test_receipt_and_target(self):
        git = Registry.__new__(Registry)
        git.refs = {}
        objects = self.batch["objects"]
        self.assertFalse(git.verified("head", objects, "target"))
        git.refs[b"refs/heads/receipts/head"] = b"ack"
        git.repo = {b"ack":type("Commit", (), {"parents":[b"head"]})()}
        git.get = lambda *_: dict(head="head", verified={k:tag(r) for k,r in objects.items()})
        ref = b"refs/tags/" + tag(self.row).encode()
        git.refs[ref] = b"wrong"
        with self.assertRaises(ValueError):
            git.verified("head", objects, "target")
        git.refs[ref] = b"target"
        self.assertTrue(git.verified("head", objects, "target"))
