from hashlib import sha256
from pathlib import Path
import json
import tempfile
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils import timezone

from scripts.airbnb_paid_export import checkpoint, run, validate
from .calendar_paid import PaidHistory, encoded


class PaidExportTests(SimpleTestCase):
    def setUp(self):
        self.mapping = {"North": "1", "Outside": "other"}
        self.line = ["1", "2022-01-01", "2022-01-03"]
        self.ledger = dict(rows=[[f"2022-01-0{i}", 100, [self.line]] for i in [4, 3, 2, 1]],
                           canceled=[self.line], as_of="2022-01-04", usd_cents=400, listings=["1"])
        self.day = timezone.localdate().isoformat()
        self.raw = b"Date,Type,Start date,End date,Listing,Currency,Amount,Paid out\n" + b"".join(
            self.payout(i) for i in range(5, 0, -1))

    def payout(self, i):
        return (f"01/0{i}/2022,Payout,,,,USD,,1.00\n"
                f"01/0{i}/2022,Reservation,01/01/2022,01/03/2022,North,USD,1.00,\n").encode()

    def control(self, **overrides):
        return dict(dict(as_of=self.day, usd_cents=500, csv_sha256=sha256(self.raw).hexdigest()), **overrides)

    def check(self, **changes):
        return validate(self.raw, self.control(**changes), checkpoint(self.ledger), self.mapping)

    def test_delta_and_historical_cancellation(self):
        result = PaidHistory.advance(self.ledger, self.check(), ["1"])
        self.assertEqual(len(result["rows"]), 5)
        self.assertEqual(result["canceled"], [self.line])
        self.ledger = result
        self.assertEqual(PaidHistory.advance(result, self.check(), ["1"]), result)

    def test_history_includes_recovered_parts_and_signed_amounts(self):
        key = sha256(encoded(self.ledger["rows"][-1])).hexdigest()
        self.ledger["reviewed_spans"] = {key: [self.line]}
        self.raw = self.raw[:-6] + b"1.20,\n01/01/2022,Adjustment,01/01/2022,01/03/2022,North,USD,-0.20,\n"
        self.assertEqual(len(self.check()["rows"]), 4)

    def test_reject_wrong_total_hash_or_day(self):
        for changes in [dict(usd_cents=499), dict(csv_sha256="0"*64), dict(as_of="2022-01-01")]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check(**changes)

    def test_no_partial_unknown_mixed_private_or_unbalanced_exports(self):
        original = self.raw
        for before, after in [(b"Date,", b"Guest,Date,"), (b"Reservation", b"Notice"),
                              (b"North", b"Unknown"), (b"USD", b"EUR"), (b"1.00,", b"1.01,"),
                              (b"1.00,", b"1.001,"), (b",,,,USD", b",,,Private,USD"),
                              (self.payout(3), b"")]:
            self.raw = original.replace(before, after, 1)
            with self.subTest(before=before), self.assertRaises(ValueError):
                self.check()

    def test_duplicate_and_historical_span_change_rejected(self):
        original = self.raw
        self.raw += self.payout(1)
        with self.assertRaises(ValueError):
            self.check(usd_cents=600)
        self.raw = original.replace(self.payout(1), self.payout(1).replace(b"01/03/", b"01/04/"))
        with self.assertRaises(ValueError):
            self.check()

    def test_interrupted_receipt_retry_and_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root/"lock").touch(mode=0o600)
            inbox, out = root/"incoming", root/"prepared"
            inbox.mkdir(mode=0o700)
            out.mkdir(mode=0o700)
            marker = inbox/"ready.json"
            for name, data in [("ready.json", encoded(self.control())), ("listings.json", encoded(self.mapping)),
                               ("checkpoint.json", encoded(checkpoint(self.ledger))), (self.day+".csv", self.raw)]:
                (inbox/name).write_bytes(data)
                (inbox/name).chmod(0o600)
            payload = out/f"paid-{self.day}.json"
            receipt = out/f"verified-{self.day}.json"
            import os
            link = os.link
            def fail_once(src, dest):
                if dest == receipt:
                    raise OSError
                return link(src, dest)
            with patch("scripts.airbnb_paid_export.os.link", side_effect=fail_once), self.assertRaises(OSError):
                run(root, "a"*32)
            self.assertTrue(marker.exists())
            self.assertEqual(json.loads(payload.read_bytes()), self.check())
            run(root, "b"*32)
            self.assertFalse(marker.exists())
            marker.write_bytes(encoded(self.control()))
            marker.chmod(0o600)
            run(root, "c"*32)
            self.assertEqual(json.loads(receipt.read_bytes())["invocation"], "b"*32)
            self.assertEqual(payload.stat().st_mode & 0o777, 0o600)
