"""Synthetic worker-only regressions. No remote operations or application database."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from customer_worker import Registry, reconcile, tag, validate, merge_local, digest, encode, receive, read, write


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

    def projection(self):
        self.data["state"] = {"customers":{"G-101":{}}}
        return deepcopy({k:self.data[k] for k in ("links","batches")})

    def test_version_after_publication(self):
        self.sync(7)
        before = self.projection()
        self.data["state"]["customers"]["G-101"][self.row["customer_id"]] = {"released":1}
        after = deepcopy(before)
        row = dict(self.row, ready_to_archive=False)
        after["batches"]["G101Customers"]["objects"] = {digest(encode(row)):row}
        merge_local(self.data, before, after)
        merge_local(self.data, after, after)
        updated, = self.batch["objects"].values()
        self.assertEqual(updated["previous"], tag(self.row))
        self.assertEqual(updated["version"], 2)

    def test_local_import_matches_linux(self):
        after = self.projection()
        uid = str(uuid4())
        row = dict(self.row, customer_id=uid)
        after["batches"]["G101Customers"]["objects"] = {digest(encode(row)):row}
        next(iter(after["links"].values()))[0] = uid
        before = deepcopy(after)
        before["links"].clear()
        with self.assertRaises(ValueError):
            merge_local(self.data, before, after)
        other = dict(self.row, customer_id=str(uuid4()))
        key = digest(encode(other))
        before["batches"]["G101Customers"]["objects"] = {key:other}
        after["batches"]["G101Customers"]["objects"][key] = other
        self.batch["objects"][key] = other
        merge_local(self.data, before, after)
        merge_local(self.data, after, after)
        self.assertEqual(len(self.batch["objects"]), 2)
        self.assertEqual(self.data["local_aliases"][uid], self.row["customer_id"])

    def test_missing_reference_rejected(self):
        before = self.projection()
        after = deepcopy(before)
        after["links"].clear()
        with self.assertRaises(ValueError):
            merge_local(self.data, before, after)

    def test_receive_replay_and_stale(self):
        before = self.projection()
        with TemporaryDirectory() as tmp, patch("customer_worker.STATE", Path(tmp)):
            root = Path(tmp)
            write(root/"seed.json", encode(before))
            write(root/"checkpoint.json", encode(self.data))
            first = receive(dict(previous=None, snapshot=before))
            after = deepcopy(before)
            row = dict(self.row, thread=self.row["thread"] + [
                dict(event_ref="b"*64, reservation_ref=self.row["thread"][0]["reservation_ref"])])
            after["batches"]["G101Customers"]["objects"] = {digest(encode(row)):row}
            payload = dict(previous=first, snapshot=after)
            with self.assertRaises(ValueError):
                receive(payload)
            self.data["local_digest"] = first
            write(root/"checkpoint.json", encode(self.data))
            second = receive(payload)
            self.assertNotEqual(first, second)
            self.assertEqual(receive(payload), second)
            with self.assertRaises(ValueError):
                receive(dict(previous=None, snapshot=before))
            merge_local(self.data, before, read(root/"local.json"))
            self.assertEqual(list(self.batch["objects"].values()), [row])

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
