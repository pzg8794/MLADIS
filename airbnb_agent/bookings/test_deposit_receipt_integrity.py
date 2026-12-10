from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookingInquiry, DamageDeposit, DepositStatus, Invoice, InvoiceStatus, ReservationPaymentHold


class DepositReceiptIntegrityTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("deposit-document-staff", is_staff=True)
        self.identity = {"guest_name": "Synthetic receipt fixture", "email": "receipt@example.invalid"}
        self.inquiry = BookingInquiry.objects.create(
            **self.identity, check_in=timezone.localdate() + timedelta(days=7),
            check_out=timezone.localdate() + timedelta(days=9),
        )
        self.endpoint = reverse("bookings:ops-deposits-api")

    def test_both_hold_types_have_no_receipt_without_a_verified_document(self):
        self.client.force_login(self.staff)
        for model, status in (
            (DamageDeposit, DepositStatus.NEW),
            (ReservationPaymentHold, DepositStatus.CANCELED),
        ):
            model.objects.create(**self.identity, status=status)
        response = self.client.get(self.endpoint)
        self.assertEqual(response.status_code, 200)
        rows = response.json()["rows"]
        self.assertEqual({row["source"] for row in rows}, {"damage", "stay"})
        for row in rows:
            receipt = row["receipt"]
            self.assertFalse(receipt["can_generate"])
            self.assertFalse(receipt["view_url"])
            self.assertFalse(receipt["download_url"])
            self.assertIn("No verified receipt is linked", receipt["disabled_reason"])

    def test_matching_stay_confirmation_and_paid_invoice_do_not_become_deposit_receipts(self):
        self.client.force_login(self.staff)
        checkout = "fixture-checkout"
        hold = ReservationPaymentHold.objects.create(
            **self.identity, inquiry=self.inquiry, amount_cents=12000, status=DepositStatus.CAPTURED,
            stripe_checkout_session_id=checkout, stripe_payment_intent_id="fixture-stay-intent",
        )
        deposit = DamageDeposit.objects.create(
            **self.identity, inquiry=self.inquiry, status=DepositStatus.CAPTURED,
            stripe_checkout_session_id=checkout, stripe_payment_intent_id="fixture-damage-intent",
        )
        invoice = Invoice.objects.create(
            inquiry=self.inquiry, recipient_name=self.identity["guest_name"], recipient_email=self.identity["email"],
            status=InvoiceStatus.PAID, subtotal_cents=12000, total_cents=hold.amount_cents,
        )
        url = reverse("bookings:ops-payment-receipt", args=[f"invoice-{invoice.pk}"])
        self.assertEqual(self.client.get(url).status_code, 200)
        before = DamageDeposit.objects.values().get(pk=deposit.pk)
        response = self.client.get(self.endpoint)
        self.assertEqual(response.status_code, 200)
        for row in response.json()["rows"]:
            self.assertFalse(row["receipt"]["view_url"])
            self.assertFalse(row["receipt"]["download_url"])
            self.assertFalse(row["receipt"]["can_generate"])
        self.assertEqual(DamageDeposit.objects.values().get(pk=deposit.pk), before)

    def test_guest_cannot_open_staff_deposit_documents(self):
        guest = get_user_model().objects.create_user("deposit-document-guest", email=self.inquiry.email)
        self.client.force_login(guest)
        response = self.client.get(self.endpoint)
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(b"receipt", response.content)
