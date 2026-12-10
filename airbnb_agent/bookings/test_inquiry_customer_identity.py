from datetime import timedelta

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    BookingInquiry, ClientSegment, CustomerProfile, DamageDeposit, Invoice, MarketingConsentStatus, ReservationPaymentHold,
)
from .services import CustomerAccountService


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class InquiryCustomerIdentityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("fixture-owner", email="owner@example.com")
        self.other = get_user_model().objects.create_user("fixture-other", email="other@example.com")
        self.today = timezone.localdate()

    def submit(self, email):
        return self.client.post(reverse("bookings:inquiry-create"), {
            "guest_name": "Test guest", "email": email,
            "check_in": self.today + timedelta(days=5), "check_out": self.today + timedelta(days=7), "guests": 2,
        }, HTTP_ACCEPT="application/json")

    def summary(self):
        return self.client.get(reverse("bookings:account-summary-api")).json()

    def test_first_and_repeat_booking_keep_profile_and_separate_contact_email(self):
        self.client.force_login(self.user)
        first = self.submit("initial-contact@example.com")
        self.assertEqual(first.status_code, 201)
        profile = CustomerProfile.objects.get(user=self.user)
        self.assertEqual(profile.email, self.user.email)
        profile.segment = ClientSegment.VIP
        profile.marketing_consent_status = MarketingConsentStatus.OPTED_OUT
        profile.save()
        second = self.submit("updated-contact@example.com")
        self.assertEqual(second.status_code, 201)
        self.assertEqual(CustomerProfile.objects.filter(user=self.user).count(), 1)
        self.assertFalse(CustomerProfile.objects.filter(email__in=[
            "initial-contact@example.com", "updated-contact@example.com",
        ]).exists())
        self.assertEqual(BookingInquiry.objects.filter(user=self.user, customer_profile=profile).count(), 2)
        self.assertEqual(BookingInquiry.objects.latest("pk").email, "updated-contact@example.com")
        profile.refresh_from_db()
        self.assertEqual(profile.segment, ClientSegment.VIP)
        self.assertEqual(profile.marketing_consent_status, MarketingConsentStatus.OPTED_OUT)
        self.assertFalse(ReservationPaymentHold.objects.exists())
        self.assertFalse(DamageDeposit.objects.exists())

    def test_conflicting_contact_stops_without_reassigning_any_profile(self):
        other_profile = CustomerProfile.objects.create(user=self.other, email=self.other.email)
        self.client.force_login(self.user)
        response = self.submit(self.other.email)
        self.assertEqual(response.status_code, 400)
        self.assertIn("associated with another account", str(response.json()))
        other_profile.refresh_from_db()
        self.assertEqual(other_profile.user, self.other)
        self.assertFalse(BookingInquiry.objects.exists())
        self.assertFalse(getattr(mail, "outbox", []))

    def test_owned_records_follow_owner_and_unassigned_history_remains_visible(self):
        own = BookingInquiry.objects.create(
            user=self.user, guest_name="Owned", email=self.other.email, guests=1,
            check_in=self.today + timedelta(days=1), check_out=self.today + timedelta(days=2),
        )
        existing_invoice = Invoice.objects.create(inquiry=own, recipient_email=self.other.email)
        historical = BookingInquiry.objects.create(
            guest_name="Historical", email=self.other.email, guests=1,
            check_in=self.today + timedelta(days=3), check_out=self.today + timedelta(days=4),
        )
        self.client.force_login(self.other)
        self.assertEqual(self.summary()["reservations"], [])
        EmailAddress.objects.create(user=self.other, email=self.other.email, verified=True, primary=True)
        self.assertEqual([r["id"] for r in self.summary()["reservations"]], [historical.pk])
        self.assertEqual(self.summary()["invoices"], [])
        self.assertEqual(self.client.get(reverse("bookings:reservation-detail", args=[own.pk])).status_code, 404)
        CustomerAccountService().link_user(self.other)
        own.refresh_from_db()
        historical.refresh_from_db()
        self.assertEqual(own.user, self.user)
        self.assertEqual(historical.user, self.other)
        self.client.force_login(self.user)
        self.assertEqual(self.summary()["invoices"][0]["id"], existing_invoice.pk)

    def test_anonymous_inquiry_does_not_bind_account_identity(self):
        r = self.submit("walk-in@example.com")
        self.assertEqual(r.status_code, 201)
        inquiry = BookingInquiry.objects.get()
        self.assertIsNone(inquiry.user_id)
        self.assertIsNone(inquiry.customer_profile.user_id)
        self.assertFalse(DamageDeposit.objects.exists())
