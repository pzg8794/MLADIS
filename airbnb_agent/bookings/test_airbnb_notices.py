import copy
from unittest.mock import Mock

from django.test import SimpleTestCase

from scripts import airbnb_notices as job
from scripts.refresh_guests_linux import GmailReader


PAYOUT_TEXT = """Hoy tramitamos el pago de USD $60.00
Tu dinero se envió el 16 de diciembre y debería llegarte a más tardar el21 de diciembre de 2026.
Bank name
ID de cobro
M-Test000000
Fixture Guest $60.00 USD
Alojamiento • 12/12/2026 - 17/12/2026
Stay (123)
HM12345678
Total pagado: $60.00 USD"""


class NoticeTests(SimpleTestCase):
    def setUp(self):
        self.now = 1797453042
        self.accounts = {role: role+"@example.test" for role in job.daily.ROLES}
        self.readers = {role: Mock() for role in self.accounts}
        self.state = dict(through=self.now-500, payout_through=self.now-500,
                          bindings={r: job.daily.digest(v) for r, v in self.accounts.items()},
                          reservations={}, payouts={}, seen={r: dict(guests=[], payouts=[]) for r in self.accounts})
        self.key = "host-" + job.daily.digest("HM12345678")
        self.span = ["123", "2026-12-26", "2026-12-28"]
        for role, reader in self.readers.items():
            reader.search.side_effect = lambda query, address, payouts: {"ids": ["abc" if payouts else "def"]}
            notice = dict(sender="n@airbnb.com", delivered=self.accounts[role], received=self.now-1,
                          authentication="mx.google.com; dmarc=pass header.from=airbnb.com;")
            reader.payout_notice.return_value = dict(notice, reference="<unique@airbnb.com>",
                                                      subject="Te enviamos un cobro de USD 60")
            reader.notice.return_value = dict(notice, reference="<unique@airbnb.com>", subject="Reservation confirmed: Example Guest arrives",
                text="HM12345678 airbnb.com/rooms/123 Check-in Check-out Sat, Dec 26 Mon, Dec 28")

    def scan(self, active=None, held=()):
        return job.collect(self.readers, self.accounts, self.state,
                           {self.key: self.span} if active is None else active, held, self.now)

    def test_overlap_and_cross_mailbox_duplicates(self):
        self.state = self.scan()
        self.assertEqual(self.state["receipt"]["reservations"], {"calendar_match": 1})
        self.assertEqual(self.state["receipt"]["payout_notices"], {"unconfirmed": 1})
        self.assertFalse(self.state["receipt"]["paid_updated"] or self.state["receipt"]["crm_updated"])
        for private in ("Example Guest", "USD 60", "HM12345678", "unique@", "@example.test"):
            self.assertNotIn(private, str(self.state))
        self.now += 1
        self.assertEqual(self.scan()["payouts"], self.state["payouts"])
        for reader in self.readers.values():
            reader.payout_notice.assert_called_once()
            self.assertEqual(reader.notice.call_count, 2)

    def test_recheck_on_calendar_change_without_new_mail(self):
        self.state = self.scan({})
        self.assertEqual(self.state["receipt"]["reservations"], {"review": 1})
        self.assertEqual(self.scan()["receipt"]["reservations"], {"calendar_match": 1})
        self.assertEqual(self.scan(held={self.key})["receipt"]["reservations"], {"review": 1})
        self.span[0] = "999"
        self.assertEqual(self.scan()["receipt"]["reservations"], {"review": 1})

    def test_conflicting_names_and_changes_require_review(self):
        self.readers["agent"].notice.return_value["subject"] = "Reservation confirmed: Different Guest arrives"
        self.assertEqual(self.scan()["receipt"]["reservations"], {"review": 1})
        self.readers["agent"].notice.return_value["subject"] = "Cancellation"
        self.assertEqual(self.scan()["receipt"]["reservations"], {"review": 1, "calendar_match": 1})

    def test_ambiguous_reference_is_not_a_match(self):
        row = dict(key=self.key, span=self.span, status="review")
        for rows in ([row, row], [dict(row, status="changed")], [row, dict(row, key="host-"+"a"*64)]):
            self.assertEqual(job.candidates({"active": rows}, {"123"}), {})

    def test_source_failure_cannot_mark_batch_consumed(self):
        original = copy.deepcopy(self.state)
        self.readers["agent"].payout_notice.return_value["authentication"] = ""
        with self.assertRaises(ValueError):
            self.scan()
        self.assertEqual(original, self.state)
        self.now += 32*86400
        with self.assertRaises(ValueError):
            self.scan()

    def test_deduplicate_transfers_and_reconcile_without_reread(self):
        stay = {("123", "2026-12-12", "2026-12-17"): self.key}
        for role, reader in self.readers.items():
            reader.payout_notice.return_value["reference"] = role
            reader.notice.return_value.update(text=PAYOUT_TEXT, reference=role)
        self.state = self.scan()
        self.assertEqual(len(self.state["payouts"]), 3)
        self.assertEqual(len(self.state["payout_details"]), 1)
        row = next(iter(self.state["payout_details"].values()))
        self.assertEqual((row["usd_cents"], row["sent"], row["expected"]), (6000, "2026-12-16", "2026-12-21"))
        for value in ("HM12345678", "M-Test000000", "Fixture Guest", "Bank name"):
            self.assertNotIn(value, str(self.state))
        self.assertNotIn("6000", str(self.state["receipt"]))
        for reader in self.readers.values():
            reader.notice.side_effect = AssertionError("duplicate read")
        for held, count in ((set(), 1), ({self.key}, 0)):
            new = job.collect(self.readers, self.accounts, self.state, {}, held, self.now+1, stay)
            self.assertEqual(new["receipt"]["payout_details"]["matched"], count)
            self.assertFalse(new["receipt"]["paid_updated"])

    def test_rejected_or_unbalanced_messages_and_changed_replay(self):
        for wrong in ("USD", "HM12345678", "Total pagado: $60.00", "ID de cobro", "Alojamiento"):
            details = {}
            job.payout_notices.ingest(details, "hash", PAYOUT_TEXT.replace(wrong, "?"), self.now)
            self.assertEqual(details, {"review-hash": {"review": True}})
        details = {}
        for body in (PAYOUT_TEXT, PAYOUT_TEXT.replace("60.00", "61.00"), PAYOUT_TEXT):
            job.payout_notices.ingest(details, "hash", body, self.now)
        self.assertEqual(len(details), 1)
        self.assertTrue(next(iter(details.values()))["review"])

    def test_multi_line_and_december_rollover(self):
        extra = "Other Guest $5.00 USD\nAlojamiento • 13/12/2026 - 18/12/2026\nStay (124)\nHM12345679\n"
        body = PAYOUT_TEXT.replace("60.00", "65.00").replace("Guest $65.00", "Guest $60.00")
        body = body.replace("Total pagado:", extra + "Total pagado:").replace("21 de diciembre de 2026", "6 de enero de 2027")
        _, row = job.payout_notices.parse(body, self.now)
        self.assertEqual((len(row["parts"]), row["usd_cents"], row["expected"]), (2, 6500, "2027-01-06"))

    def test_message_mismatch_cannot_advance(self):
        self.readers["workspace"].notice.return_value["reference"] = "<different>"
        with self.assertRaises(ValueError):
            self.scan()
        self.assertNotIn("payout_details", self.state)

    def test_local_pull_is_opt_in_and_preserves_snapshot_on_failure(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import subprocess
        from .calendar_notice_sync import pull
        from .calendar_mirror import CalendarMirror
        from .calendar_paid import encoded
        with TemporaryDirectory() as folder, self.settings(
                MLADIS_CALENDAR_ROOT=folder, MLADIS_CALENDAR_DRIVE_FOLDER_ID="test"), \
                patch("bookings.calendar_notice_sync.time.time", return_value=self.now), \
                patch("bookings.calendar_notice_sync.subprocess.check_output") as ssh:
            mirror = CalendarMirror()
            self.assertIsNone(pull(mirror))
            ssh.assert_not_called()
            mirror._write("collected/notice-worker.json", {"host": "owner@fixture.test"})
            dest = Path(folder)/"prepared/payout-notices.json"
            dest.parent.mkdir(mode=0o700)
            key, row = job.payout_notices.parse(PAYOUT_TEXT, self.now)
            data = {"through": self.now-10, "records": {key: row}}
            ssh.return_value = encoded(data)
            self.assertEqual(pull(mirror), "updated")
            snapshot = dest.read_bytes()
            self.assertEqual(pull(mirror), "unchanged")
            for bad in [dict(data, through=self.now-7300), dict(data, through=self.now-20),
                        dict(data, extra="private"), dict(data, records={key: dict(row, usd_cents=1)}),
                        dict(data, through=self.now, records={})]:
                ssh.return_value = encoded(bad)
                with self.assertRaises((KeyError, ValueError)):
                    pull(mirror)
            ssh.side_effect = subprocess.TimeoutExpired("ssh", 2)
            with self.assertRaises(subprocess.TimeoutExpired):
                pull(mirror)
            self.assertEqual(dest.read_bytes(), snapshot)
            self.assertEqual(dest.stat().st_mode & 0o777, 0o600)

    def test_payout_metadata_only(self):
        reader = object.__new__(GmailReader)
        reader.get = Mock(return_value=dict(id="abc", internalDate=str(self.now*1000),
            payload={"headers": [{"name": name, "value": "fixture"} for name in
                                  ("Message-ID", "From", "Delivered-To", "Subject", "Authentication-Results")]}))
        self.assertNotIn("text", reader.payout_notice("abc"))
        self.assertEqual(reader.get.call_args.kwargs["format"], "metadata")
