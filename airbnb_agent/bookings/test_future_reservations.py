"""Exercise the real local Calendar, guest cursor, Paid command and Reports API together."""
from datetime import timedelta
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from scripts import refresh_airbnb_guests as daily, refresh_guests_linux as linux
from .calendar_reservations import ReservationRefresh
from .calendar_import import AirbnbICalSyncService
from .calendar_mirror import CalendarMirror, CalendarAnalytics
from .calendar_paid import PaidHistory
from .data_lake import DataLakeDriveMirror
from .guest_gmail import GuestMailbox
from .management.commands.sync_calendar_feeds import Command as Sync
from .models import (AirbnbGuestRecord, AvailabilityBlock, BookableItem, BookingInquiry,
                     CalendarFeed, CustomerProfile, Invoice)
from .ops_finance import PaymentsTransactionsService
from .test_calendar_sync import EVENT, LINK, ics
from .test_calendar_workspace import calendar_stay
from .test_ops_deposits_workspace import operator
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES, EMAIL_HOST_USER="agent@example.test",
                   MLADIS_WORKBOARD_OWNER_USERNAMES=["guest-manager"],
                   MLADIS_WORKBOARD_OWNER_EMAILS=["staff@example.test", "host@example.test"])
class FutureReservations(TestCase):
    def setUp(self):
        self.owner = operator()
        self.owner.is_superuser = True
        self.owner.save()
        self.client.force_login(self.owner)
        BookableItem.objects.update(is_active=False)
        self.item = calendar_stay("future", bedrooms=3, airbnb_listing_id="123")
        CalendarFeed.objects.create(item=self.item, airbnb_ical_url=LINK)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(self.settings(MLADIS_CALENDAR_ROOT=str(root / "calendar"),
                                        MLADIS_CALENDAR_DRIVE_FOLDER_ID="fixture", MLADIS_GUEST_ROOT=root))
        self.enterContext(patch.object(DataLakeDriveMirror, "copy_path", side_effect=lambda p, calendar: str(p.relative_to(root / "calendar"))))
        self.fetch = self.enterContext(patch.object(AirbnbICalSyncService, "fetch"))
        self.backup = self.enterContext(patch.object(daily, "backup_local"))
        self.agent = self.enterContext(patch.object(daily, "agent_mail", return_value={}))
        self.box = GuestMailbox()
        self.cursor = self.box.folder / "daily-private.json"
        (self.box.folder / "gmail.lock").touch()
        self.clock = self.enterContext(patch.object(daily, "time"))
        self.clock.time.return_value = int(timezone.now().timestamp())
        self.today = timezone.localdate()
        start = self.today - timedelta(days=2)
        self.event = (EVENT.replace("20380610", start.strftime("%Y%m%d"))
                      .replace("20380612", self.today.strftime("%Y%m%d"))
                      .replace("DO NOT EXPORT", "HM12345678"))
        self.notice = dict(text=f"HM12345678 airbnb.com/rooms/123 Check-in Check-out "
                           f"{start:%a, %b %d} {self.today:%a, %b %d}",
                           subject="Reservation confirmed: Example Guest arrives", sender="n@airbnb.com",
                           delivered="host@example.test", authentication="mx.google.com; dmarc=pass header.from=airbnb.com;",
                           received=self.clock.time.return_value - 3 * 86400)
        self.box._save(self.box.file, dict(through=self.clock.time.return_value - 2 * 86400,
                       pending={}, held=[], seen=[], mailbox=daily.digest("staff@example.test")))
        self.box._save(self.box.folder / "gmail-progress.json", dict(sha256=daily.digest(self.box.file.read_text())))
        addresses = {"personal": "staff@example.test", "workspace": "host@example.test", "agent": "agent@example.test"}
        self.box._save(self.cursor, dict(through=self.clock.time.return_value - 2 * 86400, held_names=[],
                       bindings={k: daily.digest(v) for k, v in addresses.items()}, seen={r: [] for r in addresses}))
        self.saved = self.cursor.read_bytes()
        self.mirror = CalendarMirror()
        (self.mirror.root / "paid.lock").touch()
        self.history = PaidHistory(self.mirror.root)
        self.anchor = [[f"2022-01-0{i}", 100, [["123", f"2022-01-0{i}", f"2022-01-0{i+1}"]]] for i in (5, 4, 3)]
        self.history.commit(dict(rows=self.anchor, canceled=[row[2][0] for row in self.anchor], usd_cents=300, listings=["123"],
                                 as_of="2022-01-06"), self.mirror)
        self.mirror.drain(False)
        self.mirror._write("paid-refresh.json", dict(status="unchanged", checked_at=timezone.now().isoformat(),
                           as_of="2022-01-06", source_sha256="stale", rows=3))
        self.delta = dict(as_of=str(self.today), usd_cents=1250,
                          rows=[[str(self.today), 950, [["123", str(start), str(self.today)]]], *self.anchor])
        self.dates = dict(start=str(start), end=str(self.today))
        self.refresh(self.event)

    def refresh(self, event):
        self.fetch.return_value = ics(event)
        Sync(stdout=io.StringIO()).refresh({"123"})
        self.mirror.drain(False)

    def batch(self):
        plan = daily.run("plan", {})
        for role, email in (("personal", "staff@example.test"), ("workspace", "host@example.test")):
            plan[role] = dict(email=email, query=plan["queries"][role], complete=True, ids=[])
        plan["workspace"].update(ids=["mail"], notices={"mail": self.notice})
        return plan

    def linux_register(self):
        from scripts import guest_pipeline
        row = daily.confirmation(self.notice, "host@example.test", 0, [])
        key = guest_pipeline.reference(row)
        return dict(through=self.clock.time.return_value, guests={"unscoped_hold": False},
                    spans={key: ["123", self.dates["start"], self.dates["end"]]},
                    batch={"rows": [row], "review": 0})

    def test_linux_guests_insert_replay_and_reports_without_paid_or_mac_mail(self):
        from scripts.pull_gmail_pipeline import reconcile
        register = self.linux_register()
        self.assertEqual(reconcile(self.box, register)["added"], 1)
        self.assertEqual(reconcile(self.box, register)["existing"], 1)
        self.backup.assert_called_once()
        self.agent.assert_not_called()
        self.assertEqual(self.cursor.read_bytes(), self.saved)
        self.verify(0, "ical")

    def test_linux_guests_refuse_held_unbound_and_backup_failure(self):
        from scripts.pull_gmail_pipeline import reconcile
        register = self.linux_register()
        register["guests"]["unscoped_hold"] = True
        self.assertEqual(reconcile(self.box, register)["deferred"], 1)
        register = self.linux_register()
        next(iter(register["spans"].values()))[0] = "999"
        self.assertEqual(reconcile(self.box, register)["deferred"], 1)
        self.backup.assert_not_called()
        self.backup.side_effect = OSError
        with self.assertRaises(OSError):
            reconcile(self.box, self.linux_register())
        self.assertFalse(AirbnbGuestRecord.objects.exists())

    def pay(self, batch):
        with patch.object(sys, "stdin", io.StringIO(json.dumps(batch))):
            call_command("refresh_calendar_paid", "--apply", stdout=io.StringIO())

    def verify(self, cents, source):
        data = self.client.get(reverse("bookings:ops-reports-api"), self.dates).json()
        metrics = {card["label"]: card["value"] for card in data["summary_cards"]}
        self.assertEqual((metrics["Stay arrivals"], metrics["Booked nights"], metrics["Airbnb guest links"]),
                         (1, 2, "1 of 1"))
        self.assertEqual(metrics["Airbnb host payouts"], f"{cents/100:.2f} USD" if cents else "Outside coverage")
        paid = PaymentsTransactionsService().payout_report(self.owner, {
            "date_from": self.dates["start"], "date_to": self.dates["end"]})
        self.assertEqual((len(paid["rows"]), paid["total"]), (int(bool(cents)), f"{cents/100:.2f} USD"))
        self.assertEqual(CalendarAnalytics.project([self.item])["stays"][-1]["source"], source)
        self.assertEqual(AirbnbGuestRecord.objects.count(), 1)
        self.assertEqual(CustomerProfile.objects.filter(name="Example Guest").count(), 1)
        self.assertEqual((BookingInquiry.objects.count(), Invoice.objects.count()), (0, 0))

    @patch.dict(os.environ, MLADIS_WORKER_RELEASE="a"*40, INVOCATION_ID="1"*32, MLADIS_LISTINGS="123")
    def test_linux_pending_confirmation_can_be_checked_but_not_consumed(self):
        self.box._save(self.box.folder / "reviewed.json", {})
        ReservationRefresh(self.box.root).run({"123": LINK}, "a"*40)
        with self.assertRaises(ValueError):
            linux.verified_feeds(self.box.root)
        ids, pending = linux.verified_feeds(self.box.root, review=True)
        self.assertEqual(list(pending), ["host-" + daily.digest("HM12345678")])
        with self.assertRaises(ValueError):
            daily.calendar(ids)  # No current Paid receipt for a normal checkpoint.
        addresses = dict(personal="staff@example.test", workspace="host@example.test", agent="agent@example.test")
        readers = {r: Mock() for r in addresses}
        for role in ("personal", "workspace"):
            readers[role].search.side_effect = lambda q, a: dict(
                email=a, query=q, complete=True, ids=["abc"] if a == addresses["workspace"] else [], notices={})
        for code, count in (("HM87654321", 0), ("HM12345678", 1), ("HM12345678", 1)):
            msg = self.notice | dict(text=self.notice["text"].replace("HM12345678", code))
            readers["workspace"].notice.return_value = msg
            readers["agent"].agent_mail.return_value = {"other": msg | dict(delivered=addresses["agent"])}
            result = linux.collect(readers, addresses, ids, pending=pending)
            self.assertEqual((result["pending"], result["exact_candidates"]), (1, count))
            self.assertTrue(result["review_required"])
            self.assertFalse(result["advanced"] or result["paid_current"])
            self.assertNotIn(code, json.dumps(result))
            self.assertNotIn("Example Guest", json.dumps(result))
            self.assertEqual(self.cursor.read_bytes(), self.saved)
            self.assertFalse(AirbnbGuestRecord.objects.exists())
        self.backup.assert_not_called()
        path = self.box.folder / "reservations.json"
        payload = json.loads(path.read_bytes())
        for status in ("ambiguous", "changed", "server_link"):
            payload["active"][0]["status"] = status
            self.box._save(path, payload)
            with self.assertRaises(ValueError):
                linux.verified_feeds(self.box.root, review=True)

    def test_replay_across_sources_then_anchored_payment_and_checkout(self):
        self.refresh(self.event)
        self.assertEqual(AvailabilityBlock.objects.filter(item=self.item).count(), 1)
        self.agent.return_value = {"second": self.notice | dict(delivered="agent@example.test")}
        result = daily.run("sync", self.batch())
        self.assertTrue(result["advanced"], result)
        self.assertFalse(result["paid_current"])
        self.assertEqual(result["added"], 1)
        self.verify(0, "ical")
        self.cursor.write_bytes(self.saved)  # commit succeeded but checkpoint was lost
        self.assertEqual(daily.run("sync", self.batch())["added"], 0)
        self.backup.assert_called_once()
        self.assertNotIn(b"HM12345678", self.cursor.read_bytes())
        self.assertNotIn(b"Example Guest", self.cursor.read_bytes())
        self.pay(self.delta)
        self.verify(950, "paid")
        with self.assertRaises(CommandError):
            self.pay(self.delta)
        self.pay(self.delta | {"rows": self.delta["rows"][:3]})
        self.refresh("")
        self.verify(950, "paid")
        self.assertEqual(len(self.history.current()["rows"]), 4)
        self.assertTrue(daily.calendar()["paid_current"])

    def test_future_arrival_and_late_mail(self):
        start = self.today + timedelta(days=10)
        end = start + timedelta(days=2)
        self.refresh(EVENT.replace("20380610", start.strftime("%Y%m%d")).replace(
            "20380612", end.strftime("%Y%m%d")).replace("DO NOT EXPORT", "HM12345678"))
        batch = self.batch()
        batch["workspace"]["ids"] = []
        self.assertFalse(daily.run("sync", batch)["advanced"])
        self.notice["text"] = (f"HM12345678 airbnb.com/rooms/123 Check-in Check-out "
                               f"{start:%a, %b %d} {end:%a, %b %d}")
        self.dates = dict(start=str(start), end=str(end))
        self.assertEqual(daily.run("sync", self.batch())["added"], 1)
        self.verify(0, "ical")
        self.clock.time.return_value += 5
        self.assertEqual(daily.run("select", self.batch())["workspace"], [])
        self.assertEqual(daily.run("sync", self.batch())["added"], 0)
        self.verify(0, "ical")

    def test_missing_guest_and_incomplete_sources_keep_cursor(self):
        batch = self.batch()
        batch["workspace"]["ids"] = []
        self.assertFalse(daily.run("sync", batch)["advanced"])
        for change in (dict(complete=False), dict(email="wrong@example.test")):
            batch = self.batch()
            batch["workspace"].update(change)
            with self.assertRaises(ValueError):
                daily.run("sync", batch)
        self.assertEqual(self.cursor.read_bytes(), self.saved)
        self.backup.assert_not_called()

    def test_conflicting_or_missing_code_canceled_and_forged_never_insert(self):
        for event in ("", self.event.replace("HM12345678", "HM87654321"),
                      self.event.replace("HM12345678", ""), self.event + self.event.replace("abc", "xyz")):
            self.fetch.return_value = ics(event)
            with self.assertRaises(ValueError):
                daily.run("sync", self.batch())
        for change in (dict(subject="Reservation canceled"), dict(authentication="")):
            batch = self.batch()
            batch["workspace"]["notices"]["mail"] = self.notice | change
            with self.assertRaises(ValueError):
                daily.run("sync", batch)
        self.assertEqual(self.cursor.read_bytes(), self.saved)
        self.backup.assert_not_called()
        self.assertFalse(AirbnbGuestRecord.objects.exists())

    def test_backup_failure_or_changed_calendar_blocks_insert(self):
        self.backup.side_effect = OSError
        with self.assertRaises(OSError):
            daily.run("sync", self.batch())
        self.backup.side_effect = lambda: self.refresh("")
        with self.assertRaises(ValueError):
            daily.run("sync", self.batch())
        self.assertFalse(AirbnbGuestRecord.objects.exists())
        self.assertEqual(self.cursor.read_bytes(), self.saved)
