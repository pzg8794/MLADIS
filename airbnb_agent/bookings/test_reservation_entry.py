import json
import os
import subprocess
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.core.exceptions import PermissionDenied
from django.db.utils import OperationalError
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .forms import BookingInquiryForm, OpsReservationCreateForm
from .models import BookableItem, BookingCategory, BookingInquiry, BookingStatus, CustomerProfile, DamageDeposit, ReservationPaymentHold
from .services import StaffReservationRequestService, StayAvailabilityService
from .test_signin_contracts import TEST_STORAGES


def entry_stay(name="Synthetic G-101", slug="entry-g101", **extra):
    return BookableItem.objects.create(
        name=name, slug=slug, category=BookingCategory.STAY,
        short_description="Isolated QA only", is_active=True, starting_price=100,
        max_guests=7, bedrooms=3, location_label="Synthetic location", **extra,
    )


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ReservationEntryTests(TestCase):
    def setUp(self):
        self.operator = get_user_model().objects.create_user(
            "entry-operator", email="operator@example.test", first_name="Staff", is_staff=True,
        )
        self.operator.user_permissions.add(Permission.objects.get(codename="add_bookinginquiry"))
        self.client.force_login(self.operator)
        self.item = entry_stay()
        self.url = reverse("bookings:ops-reservation-create")
        self.data = {
            "item": str(self.item.pk), "guest_name": "Synthetic New Guest",
            "email": "newguest@example.test", "phone": "", "check_in": "2038-01-02",
            "check_out": "2038-01-06", "guests": "4", "message": "Synthetic request",
        }

    def test_form_inherits_validation_and_does_not_default_guest_to_operator(self):
        self.assertTrue(issubclass(OpsReservationCreateForm, BookingInquiryForm))
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        payload = response.context["reservation_entry"]
        self.assertEqual(payload["fields"]["guest_name"]["value"], "")
        self.assertEqual(payload["fields"]["email"]["value"], "")
        self.assertEqual(payload["properties"][0]["max_guests"], 7)
        self.assertNotIn("status", payload["fields"])
        self.assertNotIn("total_cents", payload["fields"])
        self.assertIn("no-store", response.headers["Cache-Control"])

    @patch("bookings.marketing.record_marketing_event")
    def test_creation_is_new_payment_free_and_auditable_not_operator_owned(self, marketing):
        with TemporaryDirectory() as root, self.settings(MLADIS_DATASTORE_ROOT=root, MLADIS_DATASTORE_LIVE_SYNC_DRIVE=False):
            response = self.client.post(self.url, self.data, follow=True)
            self.assertEqual(response.status_code, 200)
            inquiry = BookingInquiry.objects.get(email=self.data["email"])
            self.assertEqual(inquiry.status, BookingStatus.NEW)
            self.assertIsNone(inquiry.user_id)
            self.assertEqual(inquiry.customer_profile.email, self.data["email"])
            self.assertEqual(inquiry.marketing_attribution, {})
            self.assertEqual(inquiry.customer_profile.user_id, None)
            self.assertIn(inquiry.request_key, response.context["reservation_notice"])
            self.assertIn("No payment", response.context["reservation_notice"])
            events = [json.loads(line) for path in Path(root).rglob("_events.jsonl") for line in path.read_text().splitlines()]
            created = next(record for record in events if record["data"].get("event_name") == "ops.reservation_request.created")
            self.assertEqual(created["data"]["request_user_id"], self.operator.pk)
            self.assertEqual(created["data"]["object_pk"], inquiry.pk)
        marketing.assert_not_called()
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())
        self.assertFalse(getattr(mail, "outbox", []))

    def test_existing_guest_profile_is_reused_without_relinking_operator(self):
        guest = get_user_model().objects.create_user("actual-guest", email=self.data["email"])
        profile = CustomerProfile.objects.create(name="Existing guest", email=guest.email, user=guest)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 302)
        inquiry = BookingInquiry.objects.get()
        self.assertEqual(inquiry.user_id, guest.pk)
        self.assertEqual(inquiry.customer_profile_id, profile.pk)
        profile.refresh_from_db()
        self.assertEqual(profile.user_id, guest.pk)
        self.assertEqual(profile.name, "Existing guest")

    def test_system_fields_cannot_be_overposted(self):
        data = {**self.data, "status": "confirmed", "total_cents": "1", "deposit_cents": "1",
                "user": str(self.operator.pk), "customer_profile": "99999", "marketing_attribution": '{"utm_source":"fake"}',
                "accepted_property_rules_version": "fake", "email_delivery_status": "sent"}
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        inquiry = BookingInquiry.objects.get()
        self.assertEqual(inquiry.status, BookingStatus.NEW)
        self.assertIsNone(inquiry.user_id)
        self.assertNotEqual(inquiry.total_cents, 1)
        self.assertEqual(inquiry.marketing_attribution, {})
        self.assertEqual(inquiry.accepted_property_rules_version, "")
        self.assertEqual(inquiry.email_delivery_status, "pending")

    def test_invalid_values_retain_fields_and_render_server_errors(self):
        response = self.client.post(self.url, {**self.data, "guests": "8", "check_out": "2038-01-01"})
        self.assertEqual(response.status_code, 422)
        payload = response.context["reservation_entry"]
        for name in ("guests", "check_out"):
            self.assertTrue(payload["fields"][name]["errors"])
        self.assertEqual(payload["fields"]["email"]["value"], self.data["email"])
        self.assertEqual(payload["fields"]["guests"]["value"], "8")
        self.assertFalse(BookingInquiry.objects.exists())

    def test_inherited_date_email_coupon_and_capacity_validation(self):
        for patch_data, error_field in [
            ({"check_in": "2000-01-01"}, "check_in"), ({"email": "not-an-email"}, "email"),
            ({"coupon_code": "NO-SUCH-COUPON"}, "coupon_code"), ({"guests": "8"}, "guests"),
            ({"guests": "0"}, "guests"), ({"guests": "-1"}, "guests"),
        ]:
            with self.subTest(patch_data=patch_data):
                form = OpsReservationCreateForm({**self.data, **patch_data}, user=self.operator)
                self.assertFalse(form.is_valid())
                self.assertIn(error_field, form.errors)

    def test_only_active_stays_are_selectable(self):
        inactive = entry_stay("Inactive stay", "entry-inactive")
        inactive.is_active = False
        inactive.save()
        other = BookableItem.objects.create(name="Not a stay", slug="entry-other", category=BookingCategory.SERVICE, short_description="QA")
        for item in (inactive, other):
            response = self.client.post(self.url, {**self.data, "item": item.pk})
            self.assertEqual(response.status_code, 422)
            self.assertTrue(response.context["form"].errors["item"])

    def test_submission_rechecks_availability_after_form_validation(self):
        before_profiles = CustomerProfile.objects.count()
        with patch.object(StayAvailabilityService, "is_available", side_effect=[True, False]):
            response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 422)
        self.assertIn("no longer available", str(response.context["form"].non_field_errors()))
        self.assertFalse(BookingInquiry.objects.exists())
        self.assertEqual(CustomerProfile.objects.count(), before_profiles)

    def test_database_busy_returns_retained_form_instead_of_500(self):
        with patch("bookings.services.ReservationRequestService.create_from_form", side_effect=OperationalError("database is locked")):
            response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 422)
        self.assertIn("database is busy", str(response.context["form"].non_field_errors()))
        self.assertEqual(response.context["reservation_entry"]["fields"]["guest_name"]["value"], self.data["guest_name"])
        self.assertFalse(BookingInquiry.objects.exists())

    def test_combined_creation_uses_existing_physical_inventory_mapping(self):
        second = entry_stay("Synthetic G-102", "entry-g102")
        combined = entry_stay("Synthetic combined", "entry-combined")
        combined.max_guests = 14
        combined.save()
        combined.physical_components.add(self.item, second)
        BookingInquiry.objects.create(item=second, guest_name="Synthetic confirmed", email="confirmed@example.test",
                                      check_in=date(2038, 1, 2), check_out=date(2038, 1, 6), status=BookingStatus.CONFIRMED)
        response = self.client.post(self.url, {**self.data, "item": combined.pk, "guests": "14"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(BookingInquiry.objects.count(), 1)

    def test_test_request_uses_existing_test_semantics(self):
        response = self.client.post(self.url, {**self.data, "is_admin_test": "on"})
        self.assertEqual(response.status_code, 302)
        inquiry = BookingInquiry.objects.get()
        self.assertTrue(inquiry.is_admin_test)
        self.assertEqual(inquiry.total_cents, 0)
        self.assertTrue(StayAvailabilityService().is_available(self.item, inquiry.check_in, inquiry.check_out))

    def test_staff_without_add_permission_is_denied_on_get_and_post(self):
        no_add = get_user_model().objects.create_user("read-only-staff", is_staff=True)
        self.client.force_login(no_add)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url, self.data).status_code, 403)
        with self.assertRaises(PermissionDenied):
            StaffReservationRequestService().create_from_form(None, SimpleNamespace(user=no_add))
        self.assertFalse(BookingInquiry.objects.exists())

    def test_anonymous_and_guest_cannot_create(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        guest = get_user_model().objects.create_user("non-staff-guest")
        self.client.force_login(guest)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 302)
        self.assertFalse(BookingInquiry.objects.exists())

    def test_csrf_is_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.operator)
        self.assertEqual(client.post(self.url, self.data).status_code, 403)

    def test_script_payload_is_escaped(self):
        response = self.client.post(self.url, {**self.data, "guest_name": "</script><script>alert(1)</script>", "guests": "8"})
        self.assertEqual(response.status_code, 422)
        self.assertNotContains(response, "</script><script>alert(1)</script>", status_code=422)


@skipUnless(os.environ.get("MLADIS_RESERVATION_ENTRY_BROWSER") == "1", "Explicit isolated browser run")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ReservationEntryBrowserTests(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_real_django_reservation_entry(self):
        staff = get_user_model().objects.create_user("entry-manager", password="Synthetic-Entry-Only-492!", email="operator@example.test", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="add_bookinginquiry"))
        item = entry_stay()
        second = entry_stay("Synthetic G-102", "entry-g102")
        combined = entry_stay("Synthetic combined", "entry-combined")
        combined.max_guests = 14
        combined.bedrooms = 6
        combined.save()
        combined.physical_components.add(item, second)
        BookingInquiry.objects.create(item=item, guest_name="Synthetic existing", email="blocked@example.test", check_in=date(2039, 1, 2), check_out=date(2039, 1, 5), status=BookingStatus.CONFIRMED)
        root = Path(__file__).resolve().parents[2]
        subprocess.run([os.environ.get("QA_NODE", "/opt/homebrew/bin/node"), str(root / "frontend/tests/reservation-entry.test.cjs"), os.environ["QA_OUTPUT"]],
                       env={**os.environ, "QA_ORIGIN": self.live_server_url}, check=True, timeout=180)
        for width in (1440, 834, 390):
            inquiry = BookingInquiry.objects.get(guest_name=f"Synthetic Entry {width}")
            self.assertEqual(inquiry.status, BookingStatus.NEW)
            self.assertEqual(inquiry.item_id, combined.pk)
            self.assertEqual(inquiry.guests, 14)
            self.assertIsNone(inquiry.user_id)
        self.assertEqual(BookingInquiry.objects.count(), 4)
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())
        self.assertFalse(getattr(mail, "outbox", []))
