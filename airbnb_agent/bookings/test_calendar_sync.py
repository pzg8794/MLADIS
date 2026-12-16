import hashlib
import json
import os
from io import StringIO
from datetime import date
from decimal import Decimal
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command, CommandError
from django.db import transaction
from django.test import Client, TestCase
from django.urls import reverse

from .calendar_import import AirbnbICalSyncService as Sync
from .calendar_mirror import CalendarAnalytics, CalendarMirror
from .data_lake import DataLakeDriveMirror
from .management.commands.sync_calendar_feeds import Command as SyncCommand
from .models import AvailabilityBlock, CalendarFeed
from .services import BookingCalendarService, StayAvailabilityService
from .test_calendar_workspace import calendar_reservation, calendar_stay


def ics(events):
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Airbnb Inc//EN\r\n" + events + "END:VCALENDAR\r\n").encode()


EVENT = ("BEGIN:VEVENT\r\nUID:abc\r\nDTSTART;VALUE=DATE:20380610\r\n"
         "DTEND;VALUE=DATE:20380612\r\nSUMMARY:Reserved\r\n"
         "DESCRIPTION:DO NOT EXPORT\r\nEND:VEVENT\r\n")
LINK = "https://www.airbnb.com/calendar/ical/123.ics?s=privateExample"


class CalendarSyncTests(TestCase):
    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_private_feeds_are_atomic_and_do_not_publish_urls(self, fetch):
        CalendarFeed.objects.exclude(pk=self.feed.pk).update(is_active=False)
        other = calendar_stay("other", airbnb_listing_id="456")
        second = CalendarFeed.objects.create(item=other)
        links = {"123": LINK, "456": LINK.replace("123", "456")}
        for bad in ({"123": LINK}, {"123": LINK, "456": LINK}):
            with self.assertRaises(ValidationError):
                Sync.sync_private_feeds(bad)
        fetch.assert_not_called()
        self.assertEqual(Sync.sync_private_feeds(links), [1, 1])
        self.assertEqual(Sync.sync_private_feeds(links), [1, 1])
        self.assertEqual(AvailabilityBlock.objects.count(), 2)
        self.assertFalse(CalendarFeed.objects.filter(is_active=True).exclude(airbnb_ical_url="").exists())
        self.assertFalse(CalendarFeed.objects.filter(is_active=True, last_checked_at=None).exists())
        with self.assertRaises(ValidationError):
            Sync.sync_private_feeds(dict(links, missing=LINK))
        fetch.side_effect = [ics(""), b"invalid"]
        with self.assertRaises(ValidationError):
            Sync.sync_private_feeds(links)
        self.assertEqual(AvailabilityBlock.objects.count(), 2)
        other.availability_blocks.update(notes="airbnb:v1:invalid")
        fetch.side_effect = [ics(""), ics("")]
        with self.assertRaises(ValidationError):
            Sync.sync_private_feeds(links)
        self.assertEqual(AvailabilityBlock.objects.count(), 2)
        second.airbnb_ical_url = LINK
        second.save()
        with self.assertRaises(ValidationError):
            Sync.sync_private_feeds(links)

    def setUp(self):
        self.item = calendar_stay("sync", bedrooms=3, airbnb_listing_id="123")
        self.feed = CalendarFeed.objects.create(item=self.item)
        self.url = reverse("bookings:ops-calendar-airbnb-api")
        self.user = get_user_model().objects.create_user("staff-sync", is_staff=True, is_superuser=True)
        self.client.force_login(self.user)

    def refresh_root(self):
        CalendarFeed.objects.exclude(pk=self.feed.pk).update(is_active=False)
        from .models import BookableItem
        BookableItem.objects.exclude(pk=self.item.pk).update(is_active=False)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        folder = root / "prepared"
        folder.mkdir(mode=0o700)
        key = "host-" + hashlib.sha256(b"HM12345678").hexdigest()
        path = folder / "reviewed.json"
        path.write_text(json.dumps({key: ["123", "2038-06-10", "2038-06-12"]}))
        path.chmod(0o600)
        return root

    @patch.object(Sync, "fetch")
    @patch.dict(os.environ, MLADIS_WORKER_RELEASE="a"*40, INVOCATION_ID="1"*32, MLADIS_LISTINGS="123")
    def test_private_calendar_reconciles_guests_only_on_bound_receipt(self, fetch):
        from scripts.refresh_guests_linux import verified_feeds
        from .guest_intake import ReviewedGuestImport
        from .calendar_reservations import ReservationRefresh
        root = self.refresh_root()
        fetch.return_value = ics(EVENT.replace("DO NOT EXPORT", "HM12345678"))
        ReservationRefresh(root).run({"123": LINK}, "a"*40)
        ids = verified_feeds(root)
        self.assertEqual(ids, {self.item.pk})
        self.assertFalse(ReviewedGuestImport.calendar_matches()[1])
        spans = ReviewedGuestImport.calendar_matches(private_feed_ids=ids)[1]
        self.assertEqual(spans, {(self.item.pk, "2038-06-10", "2038-06-12"): "ical"})
        for wrong in [dict(MLADIS_WORKER_RELEASE="b"*40), dict(MLADIS_LISTINGS="999")]:
            with patch.dict(os.environ, wrong), self.assertRaises(ValueError):
                verified_feeds(root)
        CalendarFeed.objects.filter(pk=self.feed.pk).update(last_checked_at=None)
        with self.assertRaises(ValueError):
            verified_feeds(root)

    @patch.object(Sync, "fetch")
    def test_linux_reservation_projection_tracks_feed_removals_without_creating_guests(self, fetch):
        from .calendar_reservations import ReservationRefresh
        from .models import AirbnbGuestRecord, BookingInquiry
        before = (AirbnbGuestRecord.objects.count(), BookingInquiry.objects.count())
        root = self.refresh_root()
        worker = ReservationRefresh(root)
        path = root / "prepared/reservations.json"
        fetch.return_value = ics(EVENT.replace("DO NOT EXPORT", "HM12345678"))
        for _ in range(2):
            result = worker.run({"123": LINK}, "test")
            self.assertEqual((result["matched"], result["server_links"], result["pending"]), (1, 0, 0))
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("HM12345678", path.read_text())
        self.assertEqual(len(json.loads(path.read_bytes())["active"]), 1)
        previous = path.read_bytes()
        fetch.return_value = b"broken"
        with self.assertRaises(ValidationError):
            worker.run({"123": LINK}, "test")
        self.assertEqual(path.read_bytes(), previous)
        fetch.return_value = ics(EVENT.replace("Reserved", "Not available"))
        result = worker.run({"123": LINK}, "test")
        self.assertEqual((result["ranges"], result["reserved"], result["absent"]), (1, 0, 1))
        self.assertEqual((AirbnbGuestRecord.objects.count(), BookingInquiry.objects.count()), before)

    @patch.object(Sync, "fetch")
    def test_linux_reservation_refresh_holds_ambiguous_unknown_changed_and_direct_conflicts(self, fetch):
        from .calendar_reservations import ReservationRefresh
        root = self.refresh_root()
        worker = ReservationRefresh(root)
        event = EVENT.replace("DO NOT EXPORT", "HM12345678")
        for content in [EVENT, event.replace("20380612", "20380613"), event.replace("78", "99"),
                        event + event.replace("UID:abc", "UID:xyz")]:
            fetch.return_value = ics(content)
            result = worker.run({"123": LINK}, "test")
            self.assertEqual(result["matched"], 0)
            self.assertGreater(result["pending"], 0)
        fetch.return_value = ics("")
        self.assertEqual(worker.run({"123": LINK}, "test")["ranges"], 0)
        calendar_reservation(self.item)
        fetch.return_value = ics(event)
        self.assertEqual(worker.run({"123": LINK}, "test")["pending"], 1)

    def submit(self, link=LINK):
        return self.client.post(self.url, {"id": self.item.pk, "link": link}, content_type="application/json")

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_channel_status_does_not_turn_unavailability_into_bookings(self, fetch):
        def report():
            return self.client.get(reverse("bookings:ops-calendar-api"), {"date": "2038-06-10"}).json()["analytics"]

        self.assertEqual(self.submit().status_code, 200)
        key = self.item.availability_blocks.get().pk
        self.assertEqual(report()["reserved_blocks"], [key])
        self.assertEqual(report()["stays"], [{"item_id": self.item.pk, "source": "ical",
                                             "start": "2038-06-10", "end": "2038-06-12"}])
        for value in ("Airbnb (Not available)", "Not Reserved", "Reserved\r\nSTATUS:TENTATIVE"):
            fetch.return_value = ics(EVENT.replace("Reserved", value))
            self.assertEqual(self.submit("").status_code, 200)
            self.assertEqual(report()["stays"], [])
            self.assertEqual(self.item.availability_blocks.get().pk, key)
        fetch.return_value = ics(EVENT.replace("Reserved", "Reserved\r\nSTATUS:CANCELLED"))
        self.assertEqual(self.submit("").json(), {"count": 0})
        self.assertFalse(self.item.availability_blocks.exists())
        self.item.availability_blocks.create(start_date=date(2038,6,10), end_date=date(2038,6,11),
                                             reason=Sync.reserved_label)
        self.assertEqual(report()["stays"], [])

    def test_lake_integrity_listing_and_overlap_exclusions(self):
        combined = calendar_stay("pair", airbnb_listing_id="456")
        combined.physical_components.add(self.item)
        with tempfile.TemporaryDirectory() as root, self.settings(MLADIS_CALENDAR_ROOT=root):
            folder = Path(root) / "collected"
            folder.mkdir(mode=0o700)
            source = folder / "airbnb-paid.json"
            checksum = source.with_suffix(".sha256")
            stays = [{"listing_id": listing, "check_in": f"2022-06-{start}", "check_out": f"2022-06-{end}"}
                     for listing, start, end in [("123",10,12), ("123",10,12), ("456",12,14),
                                                 ("123",13,16), ("999",17,18)]]
            source.write_text(json.dumps(dict(object="ops.calendar", source="airbnb.paid", schema_version=1,
                                              as_of="2022-07-01", stays=stays)))
            checksum.write_text(hashlib.sha256(source.read_bytes()).hexdigest())
            for path in (source, checksum):
                path.chmod(0o600)
            report = CalendarAnalytics.project([self.item, combined])
            self.assertEqual(report["excluded"], 3)
            self.assertEqual(report["stays"], [dict(item_id=self.item.pk, start="2022-06-10",
                                                    end="2022-06-12", source="paid")])
            self.assertFalse(AvailabilityBlock.objects.exists())
            source.write_text("{}")
            self.assertIsNone(CalendarAnalytics.project([self.item])["as_of"])

    def test_direct_channel_priority_and_privacy(self):
        calendar_reservation(self.item)
        calendar_reservation(self.item, is_admin_test=True, start=date(2039,1,1), end=date(2039,1,3))
        calendar_reservation(self.item, status="new", start=date(2040,1,1), end=date(2040,1,3))
        with patch.object(CalendarAnalytics, "history", return_value=("2038-07-01", "hash", {
            ("123", date(2038,6,10), date(2038,6,13)),
        })):
            data = CalendarAnalytics.project([self.item])
        self.assertEqual(data["stays"], [dict(item_id=self.item.pk, start="2038-06-10",
                                              end="2038-06-13", source="direct")])

    def test_rates_follow_policy_without_overwriting_configured_rates(self):
        self.assertEqual(BookingCalendarService.default_price(self.item), Decimal("100"))
        self.item.starting_price = None
        for beds, expected in [(3, 50), (6, 100), (2, None)]:
            self.item.bedrooms = beds
            self.assertEqual(BookingCalendarService.default_price(self.item), expected)

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_import_is_idempotent_private_and_protects_checkout_and_manual_records(self, fetch):
        combined = calendar_stay("both")
        combined.physical_components.add(self.item)
        manual = AvailabilityBlock.objects.create(item=self.item, start_date=date(2038,5,1), end_date=date(2038,5,1))
        self.assertEqual(self.submit().json(), {"count": 1})
        block = self.item.availability_blocks.exclude(pk=manual.pk).get()
        self.assertEqual(block.end_date, date(2038,6,11))
        self.assertNotIn("EXPORT", block.notes)
        self.assertEqual(self.submit("").status_code, 200)
        self.assertEqual(self.item.availability_blocks.exclude(pk=manual.pk).get().pk, block.pk)
        check = StayAvailabilityService().is_available
        self.assertFalse(check(combined, date(2038,6,11), date(2038,6,12)))
        self.assertTrue(check(combined, date(2038,6,12), date(2038,6,13)))
        response = self.client.get(reverse("bookings:ops-calendar-api"), {"date":"2038-06-10"})
        self.assertNotContains(response, "privateExample")
        self.assertNotContains(response, block.notes)
        self.assertContains(response, "Airbnb iCal")
        self.assertContains(response, "Airbnb imported")
        self.assertEqual(self.client.delete(reverse("bookings:ops-calendar-blocks-api"),
                                            {"id":block.pk}, content_type="application/json").status_code, 409)
        fetch.return_value = ics(EVENT.replace("0612", "0613"))
        self.assertEqual(self.submit("").status_code, 200)
        block.refresh_from_db()
        self.assertEqual(block.end_date, date(2038,6,12))
        fetch.return_value = ics("")
        self.assertEqual(self.submit("").json(), {"count": 0})
        self.assertEqual(self.item.availability_blocks.get(), manual)

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_failed_refresh_preserves_existing_calendar_and_link(self, fetch):
        self.assertEqual(self.submit().status_code, 200)
        for bad in (b"error", ics(EVENT)[:-7], ics(EVENT + EVENT), ics(EVENT.replace("0612","0609")),
                    ics(EVENT.replace("SUMMARY:", "RRULE:FREQ=DAILY\r\nSUMMARY:"))):
            fetch.return_value = bad
            self.assertEqual(self.submit(LINK+"2").status_code, 400)
            self.feed.refresh_from_db()
            self.assertEqual(self.feed.airbnb_ical_url, LINK)
            self.assertEqual(self.item.availability_blocks.count(), 1)

    @patch.object(Sync,"fetch")
    def test_scoped_link_permission_csrf(self, fetch):
        self.assertEqual(self.submit({"bad": "link"}).status_code, 400)
        for bad in (LINK.replace("123","999"),LINK.replace("www.airbnb.com","example.org"),LINK.replace("https","http")):
            self.assertEqual(self.submit(bad).status_code, 400)
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url, {"id":self.item.pk,"link":LINK}).status_code,403)
        self.user.is_superuser = False
        self.user.save()
        self.assertEqual(self.submit().status_code,403)
        fetch.assert_not_called()

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_token_export_is_scoped_to_one_stay(self, fetch):
        link = "https://www.airbnb.com/calendar/ical/t/" + "a" * 32 + ".ics"
        for bad in (link+"?redirect=1", link+"#", link.replace("/t/", "/other/"),
                    link.replace("www.", "fake."), link.replace(".ics", "b.ics")):
            self.assertEqual(self.submit(bad).status_code, 400)
        fetch.assert_not_called()
        self.assertEqual(self.submit(link).json(), {"count": 1})
        self.assertEqual(self.submit("").json(), {"count": 1})
        other = CalendarFeed.objects.create(item=calendar_stay("different", airbnb_listing_id="456"))
        with self.assertRaises(ValidationError):
            Sync.sync(other, link)
        other.refresh_from_db()
        self.assertFalse(other.is_configured)
        self.assertFalse(other.item.availability_blocks.exists())
        self.assertEqual(self.item.availability_blocks.count(), 1)

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_concurrent_update_rejected(self, fetch):
        CalendarFeed.objects.filter(pk=self.feed.pk).update(airbnb_ical_url=LINK+"2")
        with self.assertRaises(ValidationError):
            Sync.sync(self.feed, LINK)

    @patch.object(Sync, "fetch", return_value=ics(EVENT))
    def test_scheduled_refresh_requires_database_and_exact_connected_listings(self, fetch):
        with self.assertRaises(CommandError):
            call_command("sync_calendar_feeds", "--listing", "123", "--local-db", "/missing/local.sqlite3")
        command = SyncCommand(stdout=StringIO(), stderr=StringIO())
        with self.assertRaises(CommandError):
            command.refresh({"123"})
        fetch.assert_not_called()
        self.feed.airbnb_ical_url = LINK
        self.feed.save()
        other = calendar_stay("second", airbnb_listing_id="456")
        CalendarFeed.objects.create(item=other, airbnb_ical_url=LINK.replace("123","456"))
        with self.assertRaises(CommandError):
            command.refresh({"123","999"})
        fetch.assert_not_called()
        command.refresh({"123"})
        self.assertEqual(self.item.availability_blocks.count(), 1)
        self.assertFalse(other.availability_blocks.exists())
        fetch.side_effect = [ValidationError("bad feed"), ics(EVENT)]
        with self.assertRaises(CommandError):
            command.refresh({"123","456"})
        self.assertEqual(self.item.availability_blocks.count(), 1)
        self.assertEqual(other.availability_blocks.count(), 1)
        self.assertNotIn("privateExample", command.stdout.getvalue() + command.stderr.getvalue())

    @patch("bookings.calendar_import.requests.Session")
    def test_redirect_denied(self, session):
        client = session.return_value.__enter__.return_value
        get = client.get
        get.return_value.__enter__.return_value.status_code=302
        with self.assertRaises(ValidationError):
            Sync._direct_fetch(LINK)
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
        self.assertFalse(client.trust_env)
        self.assertTrue(get.call_args.kwargs.get("verify", True))

    @patch("bookings.calendar_import.sys.platform", "darwin")
    @patch("bookings.calendar_import.subprocess.run")
    def test_native_download_uses_private_stdin(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = ics(EVENT)
        self.assertEqual(Sync.fetch(LINK), ics(EVENT))
        self.assertNotIn(LINK, str(run.call_args.args))
        self.assertEqual(run.call_args.kwargs["input"], LINK.encode())
        self.assertEqual(run.call_args.kwargs["env"], {})
        run.return_value.returncode = 1
        with self.assertRaises(ValidationError):
            Sync.fetch(LINK)

    def test_mirror_commit_rollback_and_privacy(self):
        with tempfile.TemporaryDirectory() as root, self.settings(
            MLADIS_CALENDAR_DRIVE_FOLDER_ID="test", MLADIS_CALENDAR_ROOT=root
        ), patch.object(CalendarMirror, "enqueue") as push:
            with self.captureOnCommitCallbacks(execute=True):
                with transaction.atomic():
                    self.item.save()
                    transaction.set_rollback(True)
            push.assert_not_called()
            with self.captureOnCommitCallbacks(execute=True):
                self.feed.airbnb_ical_url=LINK
                self.feed.save()
            push.assert_called_once()
            mirror = CalendarMirror()
            with patch.object(DataLakeDriveMirror, "copy_path", return_value=None):
                with self.assertRaises(RuntimeError):
                    mirror.drain(False)
            self.assertTrue(mirror.pending.exists())
            with patch.object(DataLakeDriveMirror, "copy_path", return_value="sent") as send:
                mirror.drain(False)
                mirror.pending.touch()
                mirror.drain(True)
            self.assertFalse(mirror.pending.exists())
            self.assertEqual(send.call_count, 2)
            receipt = json.loads((Path(root)/"collected/current.json").read_bytes())
            data = (Path(root)/receipt["prepared"]).read_bytes()
            self.assertNotIn(b"privateExample", data)
            self.assertEqual(receipt["sha256"],hashlib.sha256(data).hexdigest())
