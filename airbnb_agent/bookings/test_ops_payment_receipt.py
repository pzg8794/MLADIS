from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BookingInquiry, DamageDeposit, DepositProvider, DepositStatus, Invoice, InvoiceStatus, ReservationPaymentHold


class OpsPaymentReceiptTests(TestCase):
    def setUp(self):
        self.identity = {"guest_name": "Fixture Guest", "email": "receipt@example.invalid"}
        self.staff = get_user_model().objects.create_user("receipt-finance-staff", is_staff=True)
        self.client.force_login(self.staff)
        date = timezone.localdate() + timedelta(days=9)
        self.inquiry = BookingInquiry.objects.create(
            **self.identity, check_in=date, check_out=date + timedelta(days=2),
        )
        self.hold = ReservationPaymentHold.objects.create(
            **self.identity, inquiry=self.inquiry, amount_cents=12000,
            status=DepositStatus.REQUIRES_CAPTURE, stripe_checkout_session_id="fixture-same-checkout",
            stripe_payment_intent_id="pi_fixture_stay",
        )
        self.key = f"payment-hold-{self.hold.pk}"
        self.url = reverse("bookings:ops-payment-receipt", args=[self.key])
        self.api = reverse("bookings:ops-payments-api")

    def deposit(self, status=DepositStatus.REQUIRES_CAPTURE, **overrides):
        return DamageDeposit.objects.create(**{
            **self.identity, "inquiry": self.inquiry, "amount_cents": 20000, "status": status,
            "stripe_checkout_session_id": "fixture-same-checkout",
            "stripe_payment_intent_id": "pi_fixture_damage", **overrides,
        })

    def detail(self, key=None):
        return self.client.get(self.api, {"transaction": key or self.key}).json()["detail"]

    def test_authenticated_staff_download_matches_selected_pair(self):
        self.deposit()
        self.assertEqual(self.detail()["receipt"], {"url": self.url, "unavailable_reason": ""})
        workspace = self.client.get(reverse("bookings:ops-payments"), {"transaction": self.key})
        self.assertContains(workspace, "View payment confirmation")
        self.assertContains(workspace, self.url)
        self.assertNotContains(workspace, self.inquiry.payment_confirmation_token)
        response = self.client.get(self.url)
        self.assertContains(response, self.inquiry.request_key)
        self.assertContains(response, "$120.00 USD")
        self.assertContains(response, "$200.00 USD")
        self.assertContains(response, "$320.00 USD")
        self.assertNotContains(response, "Share your confirmation")
        self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
        self.assertIn("no-store", response.headers["Cache-Control"])
        downloaded = self.client.get(self.url, {"download": "1"})
        self.assertContains(downloaded, f"Reference: {self.inquiry.request_key}")
        self.assertContains(downloaded, "Total authorized or captured: $320.00 USD")
        self.assertIn("attachment;", downloaded.headers["Content-Disposition"])
        self.assertNotContains(downloaded, self.inquiry.payment_confirmation_token)
        self.hold.refresh_from_db()
        self.assertEqual(self.hold.status, DepositStatus.REQUIRES_CAPTURE)

    def test_partial_or_stay_only_excludes_unrecorded_authorization(self):
        self.assertContains(self.client.get(self.url), "Not recorded")
        self.deposit(DepositStatus.CHECKOUT_CREATED)
        response = self.client.get(self.url, {"download": "1"})
        self.assertContains(response, "damage deposit not authorized")
        self.assertContains(response, "Total authorized or captured: $120.00 USD")
        self.assertNotContains(response, "$320.00 USD")

    def test_history_and_currency_prevent_a_mismatched_receipt(self):
        deposit = self.deposit(currency="eur")
        self.assertIn("one currency", self.detail()["receipt"]["unavailable_reason"])
        self.assertEqual(self.client.get(self.url).status_code, 404)
        deposit.currency = "usd"
        deposit.stripe_checkout_session_id = "fixture-different-checkout"
        deposit.save(update_fields=["currency", "stripe_checkout_session_id"])
        self.assertEqual(self.client.get(self.url).status_code, 404)
        deposit.delete()
        ReservationPaymentHold.objects.create(
            **self.identity, inquiry=self.inquiry, amount_cents=13000, status=DepositStatus.CANCELED,
        )
        self.assertEqual(self.detail()["receipt"]["url"], "")
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_paid_invoice_requires_one_matching_captured_stay_payment(self):
        invoice = Invoice.objects.create(
            inquiry=self.inquiry, recipient_name="Fixture Guest", recipient_email=self.inquiry.email,
            status=InvoiceStatus.DRAFT, total_cents=12000,
        )
        key = f"invoice-{invoice.pk}"
        url = reverse("bookings:ops-payment-receipt", args=[key])
        self.assertIn("not marked paid", self.detail(key)["receipt"]["unavailable_reason"])
        self.assertEqual(self.client.get(url).status_code, 404)
        invoice.status = InvoiceStatus.PAID
        invoice.save(update_fields=["status"])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.hold.status = DepositStatus.CAPTURED
        self.hold.save(update_fields=["status"])
        self.assertEqual(self.detail(key)["receipt"]["url"], url)
        self.assertContains(self.client.get(url), "Payment captured")
        self.assertEqual(self.client.get(self.url).status_code, 404)
        invoice.total_cents += 1
        invoice.save(update_fields=["total_cents"])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_unpaid_and_unlinked_holds_are_unavailable(self):
        self.hold.status = DepositStatus.CHECKOUT_CREATED
        self.hold.save(update_fields=["status"])
        self.assertIn("No stay payment authorization", self.detail()["receipt"]["unavailable_reason"])
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.hold.inquiry = None
        self.hold.save(update_fields=["inquiry"])
        self.assertIn("No eligible reservation", self.detail()["receipt"]["unavailable_reason"])

    def test_staff_route_does_not_extend_guest_access(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        guest = get_user_model().objects.create_user("fixture-receipt-guest", email=self.inquiry.email)
        self.client.force_login(guest)
        self.assertEqual(self.client.get(self.url, {"download": "1"}).status_code, 302)
        public = reverse("bookings:payment-confirmation", args=[self.inquiry.payment_confirmation_token])
        self.assertEqual(self.client.get(public).status_code, 200)

    def test_staff_receipt_rejects_missing_or_wrong_provider_authorization_reference(self):
        for reference, provider in (("", DepositProvider.STRIPE), (" ", DepositProvider.STRIPE),
                                    ("pi_fixture_stay", DepositProvider.PAYPAL)):
            with self.subTest(reference=reference, provider=provider):
                self.hold.stripe_payment_intent_id = reference
                self.hold.payment_provider = provider
                self.hold.save(update_fields=["stripe_payment_intent_id", "payment_provider"])
                self.assertEqual(self.detail()["receipt"]["url"], "")
                self.assertIn("authorization reference", self.detail()["receipt"]["unavailable_reason"])
                self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_staff_receipt_does_not_count_an_unverified_damage_authorization(self):
        deposit = self.deposit()
        deposit.stripe_payment_intent_id = " "
        deposit.save(update_fields=["stripe_payment_intent_id"])
        self.assertEqual(self.detail()["receipt"]["url"], "")
        self.assertEqual(self.client.get(self.url, {"download": "1"}).status_code, 404)
        deposit.stripe_payment_intent_id = "pi_fixture_damage"
        deposit.save(update_fields=["stripe_payment_intent_id"])
        self.assertContains(self.client.get(self.url, {"download": "1"}), "Total authorized or captured: $320.00 USD")
