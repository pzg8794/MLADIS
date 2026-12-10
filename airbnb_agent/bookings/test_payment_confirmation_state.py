from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    BookableItem, BookingInquiry, BookingCategory, BookingStatus, DamageDeposit,
    DepositStatus, ReservationPaymentHold,
)


class PaymentConfirmationStateTests(TestCase):
    def setUp(self):
        check_in = timezone.localdate() + timedelta(days=14)
        self.inquiry = BookingInquiry.objects.create(
            guest_name="Synthetic receipt QA", email="receipt@example.test",
            check_in=check_in, check_out=check_in + timedelta(days=2), guests=2,
            subtotal_cents=24000, deposit_cents=20000, total_cents=44000,
        )
        self.url = reverse("bookings:payment-confirmation", kwargs={"token": self.inquiry.payment_confirmation_token})

    def test_unpaid_inquiry_does_not_claim_a_payment_or_reservation(self):
        response = self.client.get(self.url)
        self.assertContains(response, "No payment authorization recorded")
        self.assertContains(response, "Reservation status: New")
        self.assertNotContains(response, "Your payment method was authorized")
        self.assertNotContains(response, "Share your confirmation")
        self.assertIn("no-store", response.headers["Cache-Control"])
        download = self.client.get(self.url, {"download": "1"})
        self.assertContains(download, "Total authorized or captured: $0.00 USD")
        self.assertNotContains(download, "$240.00")
        self.assertNotContains(download, "$200.00")
        self.assertFalse(self.inquiry.damage_deposits.exists())
        self.assertFalse(self.inquiry.payment_holds.exists())

    def test_deposit_only_does_not_confirm_the_reservation(self):
        DamageDeposit.objects.create(
            inquiry=self.inquiry, amount_cents=201, currency="usd",
            status=DepositStatus.REQUIRES_CAPTURE,
        )
        ReservationPaymentHold.objects.create(
            inquiry=self.inquiry, amount_cents=700, currency="usd",
            status=DepositStatus.CHECKOUT_CREATED,
        )
        response = self.client.get(self.url)
        self.assertContains(response, "Payment authorization recorded")
        self.assertContains(response, "Reservation status: New")
        self.assertContains(response, "$2.01 USD")
        self.assertContains(response, "Checkout created")
        self.assertNotContains(response, "your reservation is confirmed")
        download = self.client.get(self.url, {"download": "1"})
        self.assertContains(download, "Total authorized or captured: $2.01 USD")

    def test_canceled_hold_does_not_count_and_captured_state_is_explicit(self):
        DamageDeposit.objects.create(
            inquiry=self.inquiry, amount_cents=20000, currency="usd",
            status=DepositStatus.CANCELED,
        )
        ReservationPaymentHold.objects.create(
            inquiry=self.inquiry, amount_cents=24000, currency="usd",
            status=DepositStatus.CAPTURED,
        )
        self.inquiry.status = BookingStatus.DECLINED
        self.inquiry.save(update_fields=["status"])
        response = self.client.get(self.url)
        self.assertContains(response, "Payment captured")
        self.assertContains(response, "Reservation status: Declined")
        self.assertContains(response, "Canceled")
        self.assertContains(self.client.get(self.url, {"download": "1"}),
                            "Total authorized or captured: $240.00 USD")

    def test_confirmed_reservation_does_not_imply_payment(self):
        self.inquiry.item = BookableItem.objects.create(
            name="Synthetic receipt stay", slug="synthetic-receipt-stay", category=BookingCategory.STAY,
        )
        self.inquiry.save(update_fields=["item"])
        self.inquiry.status = BookingStatus.CONFIRMED
        self.inquiry.save(update_fields=["status"])
        response = self.client.get(self.url)
        self.assertContains(response, "Reservation status: Confirmed")
        self.assertContains(response, "No payment authorization recorded")
