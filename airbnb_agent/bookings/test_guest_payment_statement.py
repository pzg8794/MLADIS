from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    BookingInquiry, BookingStatus, BookableItem, DamageDeposit, DepositProvider, DepositStatus, ReservationPaymentHold,
)
from .services import BookingEmailService, TransactionDocumentService


class GuestPaymentStatementTests(TestCase):
    @override_settings(BOOKING_INQUIRY_RECIPIENTS=["business@example.invalid"])
    def test_captured_confirmation_mail_is_truthful_for_guest_and_business(self):
        hold, _ = self.records(stay=DepositStatus.CAPTURED)
        self.assertTrue(BookingEmailService().send_reservation_payment_confirmation(hold))
        self.assertEqual([message.to for message in mail.outbox], [
            ["business@example.invalid"], [self.inquiry.email],
        ])
        self.assertIn("status=captured", mail.outbox[0].body)
        self.assertIn("capture recorded", mail.outbox[0].subject)
        self.assertIn("capture is recorded", mail.outbox[1].subject)
        self.assertIn("recorded as captured", mail.outbox[1].body)
        self.assertNotIn("not a final capture", mail.outbox[1].body)
        self.assertNotIn("is captured 24 hours", mail.outbox[1].body)
        self.assertFalse(BookingEmailService().send_reservation_payment_confirmation(hold))
        self.assertEqual(len(mail.outbox), 2)

    def test_account_document_excludes_historical_attempts_and_separates_currency_and_state(self):
        hold, damage = self.records(stay=DepositStatus.CAPTURED, currency="eur")
        ReservationPaymentHold.objects.create(
            **self.identity, inquiry=self.inquiry, status=DepositStatus.CANCELED, amount_cents=99999,
        )
        DamageDeposit.objects.create(
            **self.identity, inquiry=self.inquiry, status=DepositStatus.FAILED, amount_cents=88888,
        )
        document = TransactionDocumentService()._confirmation_document(None, self.inquiry)
        self.assertEqual(document["display_amount"], "Recorded captured: $317.25 USD; Authorized: $200.00 EUR")
        damage.stripe_payment_intent_id = ""
        damage.save(update_fields=["stripe_payment_intent_id"])
        document = TransactionDocumentService()._confirmation_document(None, self.inquiry)
        self.assertEqual(document["display_amount"], "Recorded captured: $317.25 USD")

    def setUp(self):
        start = timezone.localdate() + timedelta(days=10)
        self.identity = {"guest_name": "Synthetic guest", "email": "statement@example.invalid"}
        stay = BookableItem.objects.create(name="Synthetic stay", slug="statement-stay")
        self.inquiry = BookingInquiry.objects.create(
            **self.identity, item=stay, status=BookingStatus.QUOTED,
            check_in=start, check_out=start + timedelta(days=2), subtotal_cents=99999,
        )
        self.url = reverse("bookings:payment-confirmation", args=[self.inquiry.payment_confirmation_token])

    def records(self, stay=DepositStatus.REQUIRES_CAPTURE, deposit=DepositStatus.REQUIRES_CAPTURE, currency="usd"):
        hold = ReservationPaymentHold.objects.create(
            **self.identity, inquiry=self.inquiry, status=stay, amount_cents=31725,
            stripe_payment_intent_id="pi_synthetic_stay" if stay != DepositStatus.CHECKOUT_CREATED else "",
        )
        damage = DamageDeposit.objects.create(
            **self.identity, inquiry=self.inquiry, status=deposit, amount_cents=20000, currency=currency,
            stripe_payment_intent_id="pi_synthetic_damage" if deposit != DepositStatus.CHECKOUT_CREATED else "",
        )
        return hold, damage

    def assert_statement(self, heading, stay_status, deposit_status, totals=(), absent=()):
        page = self.client.get(self.url)
        download = self.client.get(self.url, {"download": "1"})
        self.assertIn("no-store", page.headers["Cache-Control"])
        self.assertIn("no-store", download.headers["Cache-Control"])
        self.assertIn("attachment;", download.headers["Content-Disposition"])
        self.assertContains(page, f'<h1 id="confirmation-title">{heading}</h1>', html=True)
        self.assertContains(download, f"Reservation status: {heading}")
        for response in (page, download):
            for expected in (self.inquiry.request_key, stay_status, deposit_status, *totals):
                self.assertContains(response, expected)
            for forbidden in ("Payment authorization confirmed!", "Total authorized today", *absent):
                self.assertNotContains(response, forbidden)
        return download

    def test_authorized_quote_is_pending_then_tracks_existing_staff_confirmation(self):
        self.records()
        self.assert_statement(
            "Reservation pending confirmation", "Authorized (hold open)", "Authorized (hold open)",
            ("Total currently authorized", "$517.25 USD"), ("Confirmation #",),
        )
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, BookingStatus.QUOTED)
        self.inquiry.status = BookingStatus.CONFIRMED
        self.inquiry.save(update_fields=["status"])
        self.assert_statement(
            "Reservation confirmed", "Authorized (hold open)", "Authorized (hold open)",
            ("Total currently authorized", "$517.25 USD"),
        )

    def test_canceled_with_both_holds_released_excludes_them_from_totals(self):
        self.records(DepositStatus.CANCELED, DepositStatus.CANCELED)
        self.inquiry.cancel()
        download = self.assert_statement(
            "Reservation canceled", "Authorization canceled or released", "Authorization canceled or released",
            absent=("Total currently authorized", "Total recorded as captured", "$517.25", "refunded"),
        )
        self.assertContains(download, "Stay payment: Authorization canceled or released | $317.25 USD")
        self.assertContains(download, "Damage deposit: Authorization canceled or released | $200.00 USD")

    def test_cancellation_after_capture_keeps_only_recorded_capture_in_total(self):
        self.records(DepositStatus.CAPTURED, DepositStatus.CANCELED)
        self.inquiry.cancel()
        download = self.assert_statement(
            "Reservation canceled", "Captured", "Authorization canceled or released",
            ("Total recorded as captured", "$317.25 USD"),
            ("Total currently authorized", "$517.25", "refunded"),
        )
        self.assertContains(download, "Stay payment: Captured | $317.25 USD")

    def test_cancellation_does_not_claim_release_when_hold_is_still_open(self):
        self.records(DepositStatus.REQUIRES_CAPTURE, DepositStatus.CHECKOUT_CREATED)
        self.inquiry.cancel()
        download = self.assert_statement(
            "Reservation canceled", "Authorized (hold open)", "Authorization pending",
            ("Total currently authorized", "$317.25 USD"), ("released", "$517.25", "refunded"),
        )
        self.assertContains(download, "Total currently authorized: $317.25 USD")

    def test_missing_and_unconfirmed_records_never_use_inquiry_amounts(self):
        download = self.assert_statement(
            "Reservation pending confirmation", "Not recorded", "Not recorded",
            absent=("Total currently authorized", "Total recorded as captured", "$999.99"),
        )
        self.assertContains(download, "Stay payment: Not recorded")
        self.assertContains(download, "Damage deposit: Not recorded")

    def test_mixed_currencies_are_not_summed_together(self):
        self.records(currency="eur")
        download = self.assert_statement(
            "Reservation pending confirmation", "Authorized (hold open)", "Authorized (hold open)",
            ("$317.25 USD", "$200.00 EUR"), ("$517.25",),
        )
        self.assertContains(download, "Total currently authorized: $317.25 USD")
        self.assertContains(download, "Total currently authorized: $200.00 EUR")

    def test_missing_reference_excludes_only_unverified_stay_from_authorized_total(self):
        hold, _ = self.records()
        hold.stripe_payment_intent_id = ""
        hold.stripe_checkout_session_id = "cs_synthetic_checkout_only"
        hold.save(update_fields=["stripe_payment_intent_id", "stripe_checkout_session_id"])
        download = self.assert_statement(
            "Reservation pending confirmation", "Authorization unverified", "Authorized (hold open)",
            ("Total currently authorized", "$200.00 USD"), ("$517.25",),
        )
        self.assertContains(download, "Stay payment: Authorization unverified | $317.25 USD")
        self.assertContains(download, "Total currently authorized: $200.00 USD")
        self.assertNotContains(download, "Total currently authorized: $317.25 USD")

    def test_wrong_provider_reference_does_not_verify_open_holds(self):
        hold, damage = self.records()
        hold.payment_provider = DepositProvider.PAYPAL
        hold.save(update_fields=["payment_provider"])
        damage.stripe_payment_intent_id = " "
        damage.paypal_authorization_id = "synthetic_unrelated_paypal_reference"
        damage.save(update_fields=["stripe_payment_intent_id", "paypal_authorization_id"])
        download = self.assert_statement(
            "Reservation pending confirmation", "Authorization unverified", "Authorization unverified",
            absent=("Authorized (hold open)", "Total currently authorized"),
        )
        self.assertContains(download, "Stay payment: Authorization unverified")
        self.assertContains(download, "Damage deposit: Authorization unverified")
        damage.status = DepositStatus.CANCELED
        damage.save(update_fields=["status"])
        self.inquiry.cancel()
        self.assert_statement(
            "Reservation canceled", "Authorization unverified", "Canceled (no authorization recorded)",
            absent=("released", "Total currently authorized", "refunded"),
        )
