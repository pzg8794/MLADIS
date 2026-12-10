from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookingInquiry, DamageDeposit, DepositStatus, Invoice, InvoiceStatus, ReservationPaymentHold


class PaymentStatusSemanticsTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("payment-status-staff", is_staff=True))
        self.api = reverse("bookings:ops-payments-api")
        self.page = reverse("bookings:ops-payments")
        self.identity = {"guest_name": "Fixture Guest", "email": "finance@example.invalid"}

    def hold(self, status, inquiry=None, session=""):
        return ReservationPaymentHold.objects.create(
            **self.identity, amount_cents=12000, status=status, inquiry=inquiry, stripe_checkout_session_id=session,
        )

    def invoice(self, status, inquiry=None):
        return Invoice.objects.create(
            recipient_name="Fixture Guest", recipient_email="finance@example.invalid",
            status=status, total_cents=12000, inquiry=inquiry,
        )

    def pair(self, hold_status, deposit_status, *, matching_session=True):
        day = timezone.localdate() + timedelta(days=5)
        inquiry = BookingInquiry.objects.create(**self.identity, check_in=day, check_out=day + timedelta(days=1))
        hold = self.hold(hold_status, inquiry, "fixture-combined-session")
        deposit = DamageDeposit.objects.create(
            **self.identity, amount_cents=20000, inquiry=inquiry, status=deposit_status,
            stripe_checkout_session_id=hold.stripe_checkout_session_id if matching_session else "fixture-other-session",
        )
        return hold, deposit

    def test_hold_status_label_detail_and_filter_agree(self):
        for state, label, amount_label in (
            (DepositStatus.NEW, "Pending", "Requested amount"),
            (DepositStatus.REQUIRES_CAPTURE, "Authorized", "Authorized amount"),
            (DepositStatus.CAPTURED, "Captured", "Captured amount"),
            (DepositStatus.CANCELED, "Released", "Released amount"),
            (DepositStatus.FAILED, "Failed", "Requested amount"),
        ):
            with self.subTest(state=state):
                hold = self.hold(state)
                params = {"transaction": f"payment-hold-{hold.pk}", "status": label}
                data = self.client.get(self.api, params).json()
                self.assertEqual(data["total_results"], 1)
                self.assertEqual(data["rows"][0]["status"], label)
                self.assertEqual(data["detail"]["amount_label"], amount_label)
                self.assertEqual(data["transactions"][0]["status"], state)
                page = self.client.get(self.page, params)
                self.assertContains(page, amount_label)
                self.assertNotContains(page, "Total Paid")
                self.assertNotContains(page, "Refunded")
                self.assertNotContains(page, "Amount due")
                hold.refresh_from_db()
                self.assertEqual(hold.status, state)

    def test_only_canceled_invoice_is_not_refund_and_pending_invoice_is_not_paid(self):
        canceled = self.invoice(InvoiceStatus.CANCELED)
        pending = self.invoice(InvoiceStatus.SENT)
        for invoice, label, recorded in ((canceled, "Canceled", "Canceled"), (pending, "Pending", "Sent")):
            with self.subTest(state=invoice.status):
                params = {"transaction": f"invoice-{invoice.pk}", "status": label}
                data = self.client.get(self.api, params).json()
                self.assertEqual(data["total_results"], 1)
                self.assertEqual(data["rows"][0]["status"], label)
                self.assertEqual(data["detail"]["invoice"]["status"], recorded)
                self.assertEqual(data["detail"]["amount_label"], "Invoice total")
                page = self.client.get(self.page, params)
                self.assertContains(page, "Invoice total")
                self.assertNotContains(page, "Total Paid")
                self.assertNotContains(page, "Refunded")
        self.assertEqual(self.client.get(self.api, {"status": "Refunded"}).json()["total_results"], 0)

    def test_partial_authorization_requires_matching_recorded_checkout(self):
        partial, deposit = self.pair(DepositStatus.REQUIRES_CAPTURE, DepositStatus.CHECKOUT_CREATED)
        separate, _ = self.pair(DepositStatus.REQUIRES_CAPTURE, DepositStatus.CHECKOUT_CREATED, matching_session=False)
        both, _ = self.pair(DepositStatus.REQUIRES_CAPTURE, DepositStatus.REQUIRES_CAPTURE)
        reverse_pair, _ = self.pair(DepositStatus.FAILED, DepositStatus.REQUIRES_CAPTURE)
        expected = "Stay payment: Authorized. Damage deposit: Checkout started."
        data = self.client.get(self.api, {"status": "Partially authorized", "transaction": f"payment-hold-{partial.pk}"}).json()
        self.assertEqual({row["id"] for row in data["rows"]}, {f"payment-hold-{partial.pk}", f"payment-hold-{reverse_pair.pk}"})
        self.assertEqual(data["detail"]["status_context"], expected)
        self.assertContains(self.client.get(self.page, {"transaction": f"payment-hold-{partial.pk}"}), expected)
        self.assertNotIn(f"payment-hold-{separate.pk}", {row["id"] for row in data["rows"]})
        self.assertNotIn(f"payment-hold-{both.pk}", {row["id"] for row in data["rows"]})
        reverse_detail = self.client.get(self.api, {"transaction": f"payment-hold-{reverse_pair.pk}"}).json()["detail"]
        self.assertEqual(reverse_detail["status_context"], "Stay payment: Failed. Damage deposit: Authorized.")
        invoice = self.invoice(InvoiceStatus.DRAFT, partial.inquiry)
        data = self.client.get(self.api, {"transaction": f"invoice-{invoice.pk}"}).json()
        self.assertEqual(data["detail"]["status"], "Partially authorized")
        self.assertEqual(data["detail"]["invoice"]["status"], "Draft")
        self.assertEqual(data["detail"]["status_context"], expected)
        deposit.refresh_from_db()
        self.assertEqual(deposit.status, DepositStatus.CHECKOUT_CREATED)
