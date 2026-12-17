import copy
from unittest.mock import Mock

from django.test import SimpleTestCase

from scripts import airbnb_notices as job
from scripts.refresh_guests_linux import GmailReader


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
            reader.notice.return_value = dict(notice, subject="Reservation confirmed: Example Guest arrives",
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
            reader.notice.assert_called_once()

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

    def test_payout_metadata_only(self):
        reader = object.__new__(GmailReader)
        reader.get = Mock(return_value=dict(id="abc", internalDate=str(self.now*1000),
            payload={"headers": [{"name": name, "value": "fixture"} for name in
                                  ("Message-ID", "From", "Delivered-To", "Subject", "Authentication-Results")]}))
        self.assertNotIn("text", reader.payout_notice("abc"))
        self.assertEqual(reader.get.call_args.kwargs["format"], "metadata")
