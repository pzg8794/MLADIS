import json
from io import StringIO
import tempfile
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .calendar_mirror import CalendarAnalytics, CalendarMirror
from .calendar_paid import PaidHistory
from .data_lake import DataLakeDriveMirror
from .models import BookableItem
from .test_calendar_workspace import calendar_stay


class PaidHistoryTests(TestCase):
    def setUp(self):
        BookableItem.objects.update(is_active=False)  # isolate from migration fixtures
        self.item = calendar_stay("paid", bedrooms=3, airbnb_listing_id="123")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        settings = self.settings(MLADIS_CALENDAR_ROOT=tmp.name, MLADIS_CALENDAR_DRIVE_FOLDER_ID="fake")
        settings.enable()
        self.addCleanup(settings.disable)
        self.mirror = CalendarMirror()
        self.store = PaidHistory(tmp.name)
        a = ["123", "2022-05-01", "2022-05-08"]
        b = ["123", "2022-05-02", "2022-05-03"]
        self.anchor = [["2022-05-09", 900, [a]], ["2022-05-08", 800, [b, b]],
                       ["2022-05-04", 400, [["other", *b[1:]]]]]
        self.old = dict(rows=self.anchor, as_of="2022-05-10", usd_cents=2100, listings=["123"], canceled=[a])
        self.new = ["2022-05-12", 200, [["123", "2022-05-10", "2022-05-11"]]]
        self.batch = dict(rows=[self.new, *self.anchor], as_of=timezone.localdate().isoformat(), usd_cents=2300)

    def commit(self):
        with patch.object(DataLakeDriveMirror, "copy_path", side_effect=lambda path, calendar: "collected/" + path.name):
            self.store.commit(self.old, self.mirror)

    def test_reconciled_cancellation_preserves_cash_without_claiming_inventory(self):
        self.commit()
        report = CalendarAnalytics.project([self.item])
        self.assertEqual([s["start"] for s in report["stays"]], ["2022-05-02"])
        self.assertNotIn("payouts", report)
        owner = CalendarAnalytics.project([self.item], owner=True)
        self.assertEqual(sum(p["cents"] for p in owner["payouts"]), 1700)
        self.assertEqual(owner["excluded"], 0)
        self.assertFalse(self.item.availability_blocks.exists())
        clean = (self.store.folder / f"airbnb-paid-{report['source_sha256']}.json").read_text()
        self.assertNotIn("cents", clean)
        self.assertNotIn("other\"", clean)

    def test_reviewed_lines_preserve_paid_rows_and_quarantine_uncertain_status(self):
        from hashlib import sha256
        from .calendar_paid import encoded

        row = self.anchor[0]
        key = sha256(encoded(row)).hexdigest()
        extra = ["123", "2022-05-08", "2022-05-09"]
        self.old.update(canceled=[], pending_review=row[2], reviewed_spans={key: [extra]})
        self.commit()
        report = CalendarAnalytics.project([self.item], owner=True)
        self.assertEqual([s["start"] for s in report["stays"]], ["2022-05-02", "2022-05-08"])
        self.assertEqual(sum(p["cents"] for p in report["payouts"]), 1700)
        self.assertEqual(self.store.current()["rows"], self.anchor)
        updated = self.store.advance(self.old, self.batch, {"123"})
        self.assertEqual(len(self.store.sanitized(updated)["stays"]), 3)
        for change in (dict(canceled=row[2]), dict(pending_review=[self.new[2][0]]),
                       dict(reviewed_spans={"wrong": [extra]}), dict(reviewed_spans={key: [extra, extra]}),
                       dict(reviewed_spans={key: [["other", *extra[1:]]]})):
            with self.assertRaises(ValueError):
                self.store.sanitized({**self.old, **change})

    def test_only_verified_named_owner_receives_uncached_amounts(self):
        self.commit()
        with self.settings(MLADIS_WORKBOARD_OWNER_USERNAMES=["Owner"],
                           MLADIS_WORKBOARD_OWNER_EMAILS=["owner@example.test"]):
            for i, (name, email, verified, admin, expected) in enumerate([
                ("agent-admin", "agent@example.test", True, True, False),
                ("other", "owner@example.test", True, True, False),
                ("owner", "other@example.test", True, True, False),
                ("owner", "owner@example.test", False, True, False),
                ("owner", "owner@example.test", True, False, False),
                ("owner", "owner@example.test", True, True, True),
            ]):
                with self.subTest(case=i):
                    user = get_user_model().objects.create_user(name, email, is_staff=True, is_superuser=admin)
                    EmailAddress.objects.create(user=user, email=email, verified=verified)
                    self.client.force_login(user)
                    response = self.client.get(reverse("bookings:ops-calendar-api"), {"date": "2022-05-01"})
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("no-store", response["Cache-Control"])
                    report = response.json()["analytics"]
                    self.assertEqual(len(report["stays"]), 1)
                    self.assertEqual("payouts" in report, expected)
                    if expected:
                        self.assertEqual(sum(p["cents"] for p in report["payouts"]), 1700)
                    else:
                        self.assertNotIn(b'"cents"', response.content)
                    user.delete()

    def test_anchor_delta_replay_is_idempotent(self):
        ledger = self.store.advance(self.old, self.batch, {"123"})
        again = self.store.advance(ledger, dict(self.batch, rows=ledger["rows"][:3]), {"123"})
        self.assertEqual(again, ledger)
        self.assertEqual(ledger["canceled"], self.old["canceled"])
        self.assertEqual(len(ledger["rows"]), 4)

    def test_reject_bad_control_duplicate_unknown_mixed_stale_and_unexpected_keys(self):
        for change in [dict(usd_cents=2301), dict(guest="private"), dict(as_of="2022-05-01"),
                       dict(rows=self.anchor[::-1]), dict(rows=[self.new, *self.batch["rows"]], usd_cents=2500),
                       dict(rows=[[self.new[0], 200, [["987", *self.new[2][0][1:]]]], *self.anchor]),
                       dict(rows=[[self.new[0], 200, self.new[2] + self.anchor[-1][2]], *self.anchor])]:
            with self.assertRaises(ValueError):
                self.store.advance(self.old, {**self.batch, **change}, {"123"})

    def test_failed_drive_keeps_last_known_good(self):
        self.commit()
        new = self.store.advance(self.old, self.batch, {"123"})
        with patch.object(DataLakeDriveMirror, "copy_path", return_value=None), self.assertRaises(ValueError):
            self.store.commit(new, self.mirror)
        self.assertEqual(self.store.current(), self.old)

    def test_tamper_disables_history_without_falling_back(self):
        self.commit()
        self.store.pointer.write_text('"../bad"')
        self.assertIsNone(CalendarAnalytics.project([self.item])["as_of"])

    def test_apply_then_recheck_and_owner_only_local_ledger(self):
        self.commit()
        def send(path, calendar):
            self.assertNotIn("ledger", path.name)
            return str(path.relative_to(self.mirror.root))
        with patch.object(DataLakeDriveMirror, "copy_path", side_effect=send) as copy:
            for action in ["updated", "unchanged"]:
                with patch("sys.stdin", StringIO(json.dumps(self.batch))):
                    self.assertIn(action, call_command("refresh_calendar_paid", "--apply", traceback=True, stdout=StringIO()))
                check = json.loads((self.mirror.root / "paid-refresh.json").read_bytes())
                self.assertEqual((check["status"], check["added"]), (action, int(action == "updated")))
                self.assertNotIn("cents", json.dumps(check))
                self.batch["rows"] = self.batch["rows"][:3]
            self.assertEqual(copy.call_count, 3)
            self.assertIn("paid_history", json.loads((self.store.folder / "current.json").read_text()))
            self.assertNotIn("payouts", (self.mirror.root / "prepared/current.json").read_text())
            self.assertFalse(self.store.pointer.stat().st_mode & 0o077)

    def test_unverified_projection_cannot_issue_success_receipt(self):
        self.commit()
        batch = dict(self.batch, rows=self.anchor, usd_cents=2100)
        with patch("sys.stdin", StringIO(json.dumps(batch))), patch.object(CalendarMirror, "drain"), \
                patch.object(DataLakeDriveMirror, "copy_path", side_effect=lambda path, calendar: "collected/" + path.name):
            with self.assertRaises(CommandError):
                call_command("refresh_calendar_paid", "--apply", stdout=StringIO())
        self.assertFalse((self.mirror.root / "paid-refresh.json").exists())
        self.assertEqual(self.store.current()["rows"], self.anchor)
