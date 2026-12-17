"""Reports read only the isolated booking database and protected synthetic ledgers."""
from datetime import timedelta
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .calendar_import import AirbnbICalSyncService
from .models import AvailabilityBlock, CalendarFeed
from .calendar_mirror import CalendarMirror
from .calendar_paid import PaidHistory
from .data_lake import DataLakeDriveMirror
from .models import AirbnbGuestRecord, CustomerProfile, AgentConversation, BookableItem, DamageDeposit, PageVisit, ReservationPaymentHold
from .test_calendar_workspace import calendar_reservation, calendar_stay
from .test_ops_deposits_workspace import operator
from .test_signin_contracts import TEST_STORAGES


def sample():
    BookableItem.objects.update(is_active=False)
    first, second, combined = (calendar_stay(name) for name in ("G101", "G102", "combined"))
    combined.physical_components.add(first, second)
    day = timezone.localdate()
    calendar_reservation(combined, day - timedelta(days=2), day)
    calendar_reservation(first, day, day + timedelta(days=3))
    calendar_reservation(second, status="new")
    calendar_reservation(second, day, day + timedelta(days=2), is_admin_test=True)
    PageVisit.objects.create(path="/stays/secret?private=private-address", event_name="landing_visit")
    PageVisit.objects.create(path="/", event_name="inquiry_submitted")
    AgentConversation.objects.create(question_topic="private-address", session_id="offline")
    AgentConversation.objects.create(metadata={"synthetic": True}, session_id="private-address")


@override_settings(STORAGES=TEST_STORAGES, MLADIS_CALENDAR_ROOT="")
class ReportsTests(TestCase):
    def setUp(self):
        self.user = operator()
        self.url = reverse("bookings:ops-reports-api")
        self.client.force_login(self.user)

    def read(self, **query):
        response = self.client.get(self.url, query)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotContains(response, "private-address")
        data = response.json()
        metrics = {m["label"]: m["value"] for m in data["summary_cards"]}
        rows = {c["id"]: [r["total"] for r in c["rows"]] for c in data["charts"]}
        return metrics, rows

    def test_ranges_sources_prior_period_and_exclusions(self):
        sample()
        PageVisit.objects.create(user=self.user, path="/")
        metrics, charts = self.read()
        self.assertEqual((metrics["Stay arrivals"], metrics["Booked nights"], metrics["Direct requests"]), (2, 5, 3))
        self.assertEqual((metrics["Visits"], metrics["Agent chats"]), (1, 1))
        self.assertEqual(len(charts["stay_timeline"]), 30)
        self.assertEqual(charts["night_timeline"][-3:], [2, 2, 1])
        self.assertIn("Partial", metrics["Calendar coverage"])
        metrics, charts = self.read(days=2)
        self.assertEqual(charts["stay_timeline"], [0, 1])
        self.assertEqual(charts["previous_stay_timeline"], [0, 1])
        self.assertEqual(sum(charts["stay_nights"]), 3)
        self.assertEqual(metrics["Booked nights"], 3)
        self.assertEqual(metrics["Stay arrivals"], 1)

    def test_guest_import_route_requires_existing_grants(self):
        self.assertEqual(self.client.get(self.url).json()["guest_import_url"], "/ops/guests/?editor=airbnb")
        self.user.user_permissions.clear()
        self.assertFalse(self.client.get(self.url).json()["guest_import_url"])
        self.assertEqual(self.client.get("/ops/guests/?editor=airbnb").status_code, 403)

    def test_date_validation_and_nonstaff_rejection(self):
        for q in [dict(days=0), dict(days=367), dict(start="bad"), dict(start="2026-06-10", end="2026-06-09"),
                  dict(start="2025-01-01", end="2026-02-04")]:
            self.assertEqual(self.client.get(self.url, q).status_code, 400)
        self.user.is_staff = False
        self.user.save()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_only_completed_direct_payments_not_deposits_or_tests(self):
        for status, token in [("requires_capture", ""), ("captured", "cs_test_offline"), ("captured", "")]:
            ReservationPaymentHold.objects.create(status=status, amount_cents=1234, stripe_checkout_session_id=token)
        DamageDeposit.objects.create(status="captured", amount_cents=4500)
        DamageDeposit.objects.create(status="captured", stripe_checkout_session_id="cs_test_ignore")
        metrics, charts = self.read()
        self.assertEqual(metrics["Direct collections"], "12.34 USD")
        self.assertEqual(sum(charts["deposit_status_chart"]), 1)

    @override_settings(MLADIS_WORKBOARD_OWNER_USERNAMES=["guest-manager"],
                       MLADIS_WORKBOARD_OWNER_EMAILS=["staff@example.test"])
    def test_owner_only_cash_by_sent_date_without_canceled_inventory(self):
        BookableItem.objects.update(is_active=False)
        stay = calendar_stay("paid", airbnb_listing_id="123")
        profile = CustomerProfile.objects.create(name="private-address")
        for n, day in enumerate(("01", "04")):
            AirbnbGuestRecord.objects.create(item=stay, customer_profile=profile, source_message_id=f"host-{n}",
                airbnb_listing_id="123", check_in=f"2022-05-{day}", check_out=["2022-05-03","2022-05-07"][n])
        a = ["123", "2022-05-01", "2022-05-03"]
        b = ["123", "2022-05-04", "2022-05-07"]
        with TemporaryDirectory() as root, self.settings(MLADIS_CALENDAR_ROOT=root, MLADIS_CALENDAR_DRIVE_FOLDER_ID="fake"):
            with patch.object(DataLakeDriveMirror, "copy_path", side_effect=lambda path, calendar: "collected/" + path.name):
                PaidHistory(root).commit(dict(rows=[["2022-05-09", 900, [a]], ["2022-05-08", 800, [b]]],
                    as_of="2022-05-10", usd_cents=1700, listings=["123"], canceled=[a]), CalendarMirror())
            query = dict(start="2022-05-01", end="2022-05-09")
            metrics, _ = self.read(**query)
            self.assertNotIn("Airbnb host payouts", metrics)
            self.assertEqual(metrics["Airbnb guest links"], "1 of 1")
            self.user.is_superuser = True
            self.user.save()
            metrics, _ = self.read(**query)
            self.assertEqual(metrics["Stay arrivals"], 1)
            self.assertEqual(metrics["Airbnb host payouts"], "17.00 USD")
            metrics, _ = self.read(start="2022-05-09", end="2022-05-09")
            self.assertEqual(metrics["Airbnb host payouts"], "9.00 USD")
            self.assertEqual(metrics["Booked nights"], 0)


@skipUnless(os.getenv("MLADIS_REPORT_BROWSER") == "1", "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES, MLADIS_CALENDAR_ROOT="")
class ReportsBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_controls(self):
        operator()
        sample()
        second = BookableItem.objects.get(slug="calendar-qa-G102")
        second.airbnb_listing_id = "123"
        second.save()
        CalendarFeed.objects.create(item=second, airbnb_ical_url="https://example.test/fixture.ics")
        for i in range(3):
            day = timezone.localdate() - timedelta(days=5 + i)
            AvailabilityBlock.objects.create(item=second, start_date=day, end_date=day,
                reason=AirbnbICalSyncService.reserved_label, notes=AirbnbICalSyncService.marker(second.pk, i))
        root = Path(__file__).resolve().parents[2]
        subprocess.run([os.environ["QA_NODE"], str(root / "frontend/tests/reports-workspace.test.cjs"),
                        os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url},
                       check=True, timeout=180)
        self.assertEqual(AirbnbGuestRecord.objects.count(), 3)
