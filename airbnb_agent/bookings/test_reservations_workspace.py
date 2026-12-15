import json
import os
import subprocess
from datetime import date, timedelta
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import (
    AirbnbGuestRecord, BookableItem, BookingCategory, BookingInquiry,
    BookingStatus, CustomerProfile, DamageDeposit, DepositStatus, ReservationPaymentHold,
)
from .test_signin_contracts import TEST_STORAGES


def make_stay(slug="workspace-fixture"):
    return BookableItem.objects.create(
        name="Synthetic stay", slug=slug, category=BookingCategory.STAY,
        short_description="Isolated QA", starting_price=100, is_active=True,
    )


def make_inquiry(item, **kwargs):
    values = dict(
        item=item, guest_name="Synthetic Guest", email="guest@example.test",
        check_in=date(2032, 1, 2), check_out=date(2032, 1, 4), guests=2,
    )
    values.update(kwargs)
    return BookingInquiry.objects.create(**values)


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ReservationsWorkspaceTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("workspace-manager", is_staff=True)
        self.client.force_login(self.staff)
        self.item = make_stay()
        self.inquiry = make_inquiry(self.item)

    def payload(self, record_type="direct", pk=None):
        rows = self.client.get(reverse("bookings:ops-reservations-api")).json()["reservations"]
        return next(row for row in rows if row["key"] == f"{record_type}-{pk or self.inquiry.pk}")

    def change(self, status, **extra):
        return self.client.post(
            reverse("bookings:ops-reservation-status-api", args=[self.inquiry.pk]),
            json.dumps({"status": status, **extra}), content_type="application/json",
        )

    def test_missing_amount_country_versions_and_messages_are_not_fabricated(self):
        row = self.payload()
        self.assertEqual(row["guest"]["country"], "Not recorded")
        self.assertEqual(row["payment_plan"]["total"]["amount_cents"], None)
        self.assertEqual(row["payment_plan"]["status"], "not_recorded")
        self.assertEqual(row["payment_plan"]["steps"], [])
        self.assertEqual(row["deposit_hold"]["status"], "not_requested")
        self.assertEqual(row["documents"]["property_rules_version"], "")
        self.assertEqual(row["messages"], {"suggested_draft": "", "items": []})

    def test_imported_amounts_are_unknown_not_generated_from_index(self):
        imported = AirbnbGuestRecord.objects.create(
            guest_name="Synthetic Imported", listing_title="Imported listing",
            check_in=date(2031, 1, 2), check_out=date(2031, 1, 5),
        )
        row = self.payload("airbnb", imported.pk)
        self.assertIsNone(row["payment_plan"]["stay_payment"]["amount_cents"])
        self.assertIsNone(row["payment_plan"]["total"]["amount_cents"])
        self.assertEqual(row["guest"]["country"], "Not recorded")
        self.assertEqual(row["payment_plan"]["status"], "not_recorded")
        self.assertFalse(row["admin"]["can_transition_status"])

    def test_confirmation_does_not_imply_payment_or_create_hold(self):
        self.assertEqual(self.change("confirmed").status_code, 200)
        row = self.payload()
        self.assertEqual(row["status"]["value"], "confirmed")
        self.assertEqual(row["payment_plan"]["status"], "not_recorded")
        self.assertFalse(DamageDeposit.objects.exists())
        self.assertFalse(ReservationPaymentHold.objects.exists())

    def test_authorization_capture_and_cancel_remain_distinct(self):
        hold = ReservationPaymentHold.objects.create(
            inquiry=self.inquiry, guest_name="Synthetic Guest", email=self.inquiry.email,
            amount_cents=12345, status=DepositStatus.REQUIRES_CAPTURE,
        )
        self.assertEqual(self.payload()["payment_plan"]["status"], "requires_capture")
        hold.status = DepositStatus.CAPTURED
        hold.save()
        self.assertEqual(self.payload()["payment_plan"]["status"], "captured")
        self.assertEqual(self.change("cancelled").status_code, 200)
        hold.refresh_from_db()
        self.assertEqual(hold.status, DepositStatus.CAPTURED)
        self.assertEqual(self.payload()["payment_plan"]["status"], "captured")

    def test_messages_only_include_recorded_guest_text(self):
        self.inquiry.message = "Synthetic inquiry message."
        self.inquiry.save()
        row = self.payload()
        self.assertEqual([entry["body"] for entry in row["messages"]["items"]], [self.inquiry.message])
        self.assertTrue(all(not entry["from_staff"] for entry in row["messages"]["items"]))

    def test_manager_can_review_confirm_and_cancel_without_admin_superuser(self):
        self.assertFalse(self.staff.is_superuser)
        for status in ("reviewing", "confirmed", "cancelled"):
            response = self.change(status)
            self.assertEqual(response.status_code, 200)
        self.inquiry.refresh_from_db()
        self.assertIsNotNone(self.inquiry.canceled_at)
        self.assertFalse(self.payload()["admin"]["can_transition_status"])
        self.assertFalse(getattr(mail, "outbox", []))

    def test_confirmation_collision_fails_without_partial_write(self):
        make_inquiry(self.item, guest_name="Existing confirmed", status=BookingStatus.CONFIRMED)
        response = self.change("confirmed")
        self.assertEqual(response.status_code, 409)
        self.assertIn("overlap", response.json()["error"])
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.NEW)

    def test_stale_expected_status_is_rejected(self):
        self.change("reviewing")
        response = self.change("confirmed", expected_status="new")
        self.assertEqual(response.status_code, 409)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.REVIEWING)

    def test_closed_record_cannot_reopen_and_repeat_cancel_is_idempotent(self):
        self.change("cancelled")
        self.inquiry.refresh_from_db()
        before = self.inquiry.updated_at
        self.assertEqual(self.change("cancelled").status_code, 200)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.updated_at, before)
        self.assertEqual(self.change("confirmed").status_code, 409)

    def test_lost_response_retry_with_original_expected_status_is_idempotent(self):
        self.assertEqual(self.change("confirmed", expected_status="new").status_code, 200)
        self.inquiry.refresh_from_db()
        before = self.inquiry.updated_at
        self.assertEqual(self.change("confirmed", expected_status="new").status_code, 200)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.updated_at, before)

    def test_inquiry_currency_is_preserved_without_a_deposit_record(self):
        self.inquiry.currency = "eur"
        self.inquiry.deposit_cents = 12345
        self.inquiry.save()
        row = self.payload()
        self.assertEqual(row["deposit_hold"]["amount"], {"amount_cents": 12345, "currency": "EUR", "display": "123.45"})

    def test_view_profile_permission_preserves_read_only_navigation(self):
        profile = CustomerProfile.objects.create(name="Synthetic profile")
        self.inquiry.customer_profile = profile
        self.inquiry.save()
        self.staff.user_permissions.add(Permission.objects.get(codename="view_customerprofile"))
        url = self.payload()["guest"]["profile_admin_url"]
        self.assertTrue(url)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="_save"')

    def test_invalid_payloads_are_controlled_errors(self):
        url = reverse("bookings:ops-reservation-status-api", args=[self.inquiry.pk])
        for body in ("null", "[]", '"string"', "{", '{"status":"unknown"}'):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(url, body, content_type="application/json").status_code, 400)

    def test_staff_model_permissions_control_admin_links(self):
        self.assertEqual(self.payload()["admin"]["record_url"], "")
        self.assertNotContains(self.client.get(reverse("bookings:ops-reservations")), 'content="true"', html=False)
        self.staff.user_permissions.add(Permission.objects.get(codename="change_bookinginquiry"))
        self.assertTrue(self.payload()["admin"]["record_url"])

    def test_guest_and_anonymous_cannot_read_or_mutate_staff_records(self):
        self.client.logout()
        for path in (reverse("bookings:ops-reservations"), reverse("bookings:ops-reservations-api")):
            self.assertEqual(self.client.get(path).status_code, 302)
        guest = get_user_model().objects.create_user("workspace-guest")
        self.client.force_login(guest)
        self.assertEqual(self.change("confirmed").status_code, 302)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.NEW)

    def test_status_action_retains_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.post(reverse("bookings:ops-reservation-status-api", args=[self.inquiry.pk]),
                               '{"status":"confirmed"}', content_type="application/json")
        self.assertEqual(response.status_code, 403)


@skipUnless(os.environ.get("MLADIS_RESERVATIONS_BROWSER") == "1", "Explicit isolated browser run")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ReservationsWorkspaceBrowserTests(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_actual_django_workspace(self):
        staff = get_user_model().objects.create_user(
            "synthetic-manager", password="Synthetic-Workspace-Only-492!", is_staff=True,
        )
        staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="bookings", codename__in=["add_bookinginquiry", "change_bookinginquiry", "view_bookinginquiry", "view_bookableitem"],
        ))
        item = make_stay()
        for index in range(17):
            make_inquiry(item, guest_name=f"Synthetic Guest {index:02}",
                         check_in=date(2032, 1, 2) + timedelta(days=index * 3),
                         check_out=date(2032, 1, 4) + timedelta(days=index * 3),
                         message="Synthetic inquiry only.")
        alternate = make_stay("alternate-fixture")
        alternate.name = "Synthetic alternate stay"
        alternate.save()
        AirbnbGuestRecord.objects.create(guest_name="Synthetic Imported", item=alternate,
                                        listing_title=alternate.name, message_excerpt="Imported synthetic note.")
        collision = make_inquiry(item, guest_name="Collision candidate", check_in=date(2033, 1, 2), check_out=date(2033, 1, 4))
        make_inquiry(item, guest_name="Existing confirmed", check_in=collision.check_in, check_out=collision.check_out, status=BookingStatus.CONFIRMED)
        held = make_inquiry(item, guest_name="Synthetic authorized hold", check_in=date(2035, 1, 2), check_out=date(2035, 1, 4))
        deposit = DamageDeposit.objects.create(inquiry=held, guest_name=held.guest_name, email=held.email,
                                             amount_cents=5000, status=DepositStatus.REQUIRES_CAPTURE)
        root = Path(__file__).resolve().parents[2]
        environment = {**os.environ, "QA_ORIGIN": self.live_server_url}
        subprocess.run([os.environ.get("QA_NODE", "/opt/homebrew/bin/node"), str(root / "frontend/tests/reservations-workspace.test.cjs"), os.environ["QA_OUTPUT"]], env=environment, check=True, timeout=180)
        for index in range(3):
            changed = BookingInquiry.objects.get(guest_name=f"Synthetic Guest {index:02}")
            self.assertEqual(changed.status, BookingStatus.CANCELED)
            self.assertEqual(changed.guests, 3)
        collision.refresh_from_db()
        self.assertEqual(collision.status, BookingStatus.NEW)
        self.assertEqual(DamageDeposit.objects.count(), 1)
        deposit.refresh_from_db()
        self.assertEqual(deposit.status, DepositStatus.REQUIRES_CAPTURE)
        self.assertFalse(ReservationPaymentHold.objects.exists())
        for width in (1440, 834, 390):
            created = BookingInquiry.objects.get(guest_name=f"Synthetic Created {width}")
            self.assertEqual(created.status, BookingStatus.NEW)
            self.assertEqual(created.item_id, item.pk)
        self.assertFalse(getattr(mail, "outbox", []))
