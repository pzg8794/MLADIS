import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock

from django.test import TestCase, override_settings

from bookings.guest_gmail import GuestMailbox
from bookings.guest_intake import ReviewedGuestImport
from bookings.models import AirbnbGuestRecord
from bookings.test_reservation_entry import entry_stay
from scripts import refresh_airbnb_guests as daily
from scripts import refresh_guests_linux as linux


@override_settings(MLADIS_WORKBOARD_OWNER_EMAILS=["owner@example.test", "host@example.test"],
                   EMAIL_HOST_USER="agent@example.test")
class DailyGuestsTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(override_settings(MLADIS_GUEST_ROOT=Path(folder.name).resolve()))
        self.box = GuestMailbox()
        self.cursor = self.box.folder / "daily-private.json"
        (self.box.folder / "gmail.lock").touch()
        self.time = self.enterContext(patch.object(daily, "time"))
        self.time.time.return_value = 1797452779
        self.box._save(self.box.file, dict(through=1797451287, pending={}, held=[], seen=["known"],
                                           mailbox=daily.digest("owner@example.test")))
        self.before = self.box.file.read_bytes()
        self.box._save(self.box.folder / "gmail-progress.json", dict(sha256=hashlib.sha256(self.before).hexdigest()))
        self.agent = self.enterContext(patch.object(daily, "agent_mail", return_value={}))
        self.coverage = self.enterContext(patch.object(daily, "calendar", return_value=dict(gaps=0, duplicates=0)))
        self.notice = dict(text="HM12345678 airbnb.com/rooms/123 Check-in Check-out sáb, 26 dic lun, 28 dic",
                           subject="Reservación confirmada: Example Guest llega",
                           sender="example@airbnb.com", delivered="host@example.test",
                           authentication="mx.google.com; dmarc=pass header.from=airbnb.com;",
                           received=1797452778)
        self.batch = self.plan(True)

    def plan(self, first):
        plan = daily.run("plan", {}, first)
        for role, email in (("personal", "owner@example.test"), ("workspace", "host@example.test")):
            plan[role] = dict(email=email, query=plan["queries"][role], complete=True, ids=[])
        return plan

    def test_three_sources_overlap_replay_and_stale_plan(self):
        self.batch["personal"]["ids"] = ["known"]
        self.assertEqual(daily.run("select", self.batch, True)["personal"], [])
        self.assertTrue(daily.run("record", self.batch, True)["advanced"])
        self.agent.assert_called_once()
        self.time.time.return_value += 86400
        second = self.plan(False)
        self.assertTrue(second["personal"]["query"].endswith(str(self.batch["start"] - 172800)))
        self.assertTrue(daily.run("record", second)["advanced"])
        self.assertEqual(self.cursor.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(ValueError):
            daily.run("record", second)
        self.assertEqual(self.before, self.box.file.read_bytes())

    def test_linux_agent_checkpoint_replay_and_failed_search(self):
        self.assertTrue(daily.run("record", self.batch, True)["advanced"])
        self.agent.reset_mock()
        checkpoint = json.loads(self.cursor.read_bytes())
        checkpoint["seen"]["agent"] = [daily.digest("255")]
        self.box._save(self.cursor, checkpoint)
        self.time.time.return_value += 300
        addresses = dict(personal="owner@example.test", workspace="host@example.test", agent="agent@example.test")
        readers = {}
        for role, address in addresses.items():
            session = Mock()
            session.get.return_value.status_code = 200
            session.get.return_value.json.side_effect = [
                {"emailAddress": address}, {"messages": [{"id": "ff"}] if role == "agent" else []}]
            with patch.object(Path, "read_bytes", return_value=b'{"client_id":"x","client_secret":"x","refresh_token":"x"}'), \
                    patch.dict(os.environ, CREDENTIALS_DIRECTORY="/test"):
                session.post.return_value.status_code = 200
                session.post.return_value.json.return_value = {
                    "scope": "https://www.googleapis.com/auth/gmail.readonly", "access_token": "test"}
                readers[role] = linux.GmailReader(session, role)
        result = linux.collect(readers, addresses, {42})
        self.assertTrue(result["advanced"])
        self.assertEqual(result["agent"], {"hits": 1, "new": 0})
        self.agent.assert_not_called()
        for reader in readers.values():
            self.assertEqual(reader.session.get.call_count, 2)
        before = self.cursor.read_bytes()
        self.time.time.return_value += 300
        readers["personal"].session.get.return_value.status_code = 403
        with self.assertRaises(ValueError):
            linux.collect(readers, addresses, {42})
        self.assertEqual(before, self.cursor.read_bytes())

    def test_incomplete_or_swapped_source_never_advances(self):
        for bad in (dict(complete=False), dict(email="owner@example.test"), dict(query="from:airbnb.com")):
            with self.assertRaises(ValueError):
                daily.run("record", self.batch | {"workspace": self.batch["workspace"] | bad}, True)
        self.agent.side_effect = OSError
        with self.assertRaises(OSError):
            daily.run("record", self.batch, True)
        self.assertFalse(self.cursor.exists())

    def test_calendar_failure_or_gaps_hold(self):
        self.coverage.return_value = dict(gaps=1, duplicates=0)
        self.assertFalse(daily.run("record", self.batch, True)["advanced"])
        self.coverage.side_effect = ValueError("stale")
        with self.assertRaises(ValueError):
            daily.run("record", self.batch, True)
        self.assertFalse(self.cursor.exists())

    def test_no_reseed_on_loss(self):
        with self.assertRaises(FileNotFoundError):
            self.plan(False)
        self.box.file.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.plan(True)

    def test_unsafe_notices(self):
        for change in (dict(authentication=""), dict(delivered="wrong"), dict(subject="Reservation canceled"),
                       dict(text="HM87654321 " + self.notice["text"]), dict(received=1)):
            with self.assertRaises(ValueError):
                daily.confirmation(self.notice | change, "host@example.test", 10, [])
        with self.assertRaises(ValueError):
            daily.confirmation(self.notice, "host@example.test", 10, ["HM12345678"])
        self.assertEqual(daily.labels("Check-in Check-out Sat, Dec 26 Mon, Dec 28"), ["Sat, Dec 26", "Mon, Dec 28"])

    @patch("bookings.calendar_mirror.CalendarAnalytics.project")
    def test_workspace_to_reviewed_import_then_agent_duplicate_and_name_hold(self, project):
        item = entry_stay(airbnb_listing_id="123")
        project.return_value = dict(as_of="2026-12-16", stays=[
            dict(item_id=item.pk, start="2026-12-26", end="2026-12-28", source="ical")])
        self.batch["workspace"].update(ids=["first"], notices={"first": self.notice})
        self.assertEqual(daily.run("record", self.batch, True)["outcomes"], {"Ready": 1})
        self.assertFalse(self.cursor.exists())
        raw = json.dumps([daily.confirmation(self.notice, "host@example.test", 10, [])])
        svc = ReviewedGuestImport()
        self.assertEqual(svc.apply(raw, svc.preview(raw)["digest"]), 1)
        self.assertEqual(daily.run("record", self.batch, True)["outcomes"], {"Already loaded": 1})
        self.time.time.return_value += 60
        second = self.plan(False)
        second["workspace"]["ids"] = ["first"]
        self.assertEqual(daily.run("select", second)["workspace"], [])
        self.agent.return_value = {"second": self.notice | dict(delivered="agent@example.test",
                                                               subject="Reservation confirmed: Example arrives")}
        result = daily.run("record", second)
        self.assertEqual(result["name_reviews"], 1)
        self.assertEqual(AirbnbGuestRecord.objects.get().guest_name, "Example Guest")
        self.assertNotIn(b"Example", self.cursor.read_bytes())
