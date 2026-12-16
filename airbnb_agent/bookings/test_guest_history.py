from datetime import datetime, timedelta, timezone

from django.test import SimpleTestCase
from scripts.reconcile_guest_history import GuestHistory


class GuestHistoryTests(SimpleTestCase):
    def setUp(self):
        self.key = "host-" + "a"*64
        self.now = datetime.now(timezone.utc)
        self.span = ["123", "2024-01-02", "2024-01-05"]
        self.history = dict(as_of="2024-01-06", payout_rows=3, paid={self.key: self.span}, held=[])
        self.receipt = dict(checked_at=self.now.isoformat(), release="release", invocation="a"*32,
                            feeds=1, pending=0, absent=0, reserved=0, matched=0)
        self.current = dict(receipt=self.receipt, active=[], missing=[])

    def load(self):
        return GuestHistory(self.history, self.current, "release", {"123"}, self.now)

    def test_span_does_not_link_a_person(self):
        result = self.load().compare([(1, None, *self.span, 1), (2, self.key, *self.span, 2),
                                      (3, self.key, *self.span, None), (4, "old", "123", "2024-01-05", "2024-01-06", 1),
                                      (5, "old", "123", "2024-01-04", "2024-01-06", 1)])
        self.assertEqual(result["counts"], dict(verified_link=1, review_link=1, same_span_only=1,
                                                unmatched=1, overlap_only=1))
        self.assertNotIn(self.key, str(result))

    def test_held_mail_never_counts_as_an_identity_link(self):
        self.history["held"] = [self.key]
        result = self.load().compare([(1, self.key, *self.span, 1), (2, None, *self.span, 2)])
        self.assertEqual(result["counts"], {"mail_hold": 2})

    def test_receipt_identity_and_freshness(self):
        for field, value in [("release", "other"), ("invocation", ""), ("feeds", 2), ("matched", 2),
                             ("checked_at", (self.now-timedelta(hours=3)).isoformat())]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.current["receipt"] = self.receipt | {field: value}
                self.load()

    def test_unreviewed_calendar_rows_and_conflicting_references(self):
        self.current["active"] = [dict(status="review")]
        self.receipt.update(reserved=1, pending=1)
        self.assertEqual(self.load().unresolved, 1)
        self.receipt.update(matched=1, pending=0)
        self.current["active"] = [dict(status="reviewed_reference", key="host-"+"b"*64, span=self.span)]
        with self.assertRaises(ValueError):
            self.load()

    def test_wrong_listing_and_duplicate_history(self):
        for span in [self.span, ["999", *self.span[1:]], ["123", "2024-01-02", "2024-01-01"]]:
            self.history["paid"]["host-"+"b"*64] = span
            with self.assertRaises(ValueError):
                self.load()
