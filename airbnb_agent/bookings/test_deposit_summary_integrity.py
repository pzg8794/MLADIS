from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import DamageDeposit, DepositProvider, DepositStatus, ReservationPaymentHold


class DepositSummaryIntegrityTests(TestCase):
    def setUp(self):
        staff = get_user_model().objects.create_user("deposit-summary-staff", is_staff=True)
        self.client.force_login(staff)

    def cards(self):
        response = self.client.get(reverse("bookings:ops-deposits-api"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        return {card["label"]: card for card in payload["summary_cards"]}, payload["rows"]

    def hold(self, model, *, status=DepositStatus.REQUIRES_CAPTURE, currency="usd", cents=12000, **references):
        return model.objects.create(
            guest_name="Synthetic deposit guest", email="deposit-report@example.invalid",
            status=status, currency=currency, amount_cents=cents, **references,
        )

    def test_receipted_authorizations_and_pending_requests_are_separate_by_currency(self):
        self.hold(ReservationPaymentHold, stripe_payment_intent_id="fixture-stay-intent")
        self.hold(
            DamageDeposit, currency="eUr", cents=20000, payment_provider=DepositProvider.PAYPAL,
            paypal_authorization_id="fixture-damage-auth",
        )
        self.hold(DamageDeposit, status=DepositStatus.CHECKOUT_CREATED, currency="EUR", cents=4200)
        self.hold(ReservationPaymentHold, status=DepositStatus.NEW, cents=1500)
        self.hold(DamageDeposit, stripe_checkout_session_id="fixture-checkout-only")
        self.hold(DamageDeposit, status=DepositStatus.CAPTURED, stripe_payment_intent_id="fixture-captured")
        self.hold(DamageDeposit, status=DepositStatus.CANCELED)
        self.hold(ReservationPaymentHold, status=DepositStatus.FAILED)

        cards, rows = self.cards()
        self.assertEqual(cards["Recorded Authorizations"]["value"], "2")
        self.assertEqual(
            cards["Recorded Authorizations"]["caption"],
            "200.00 EUR, 120.00 USD; Missing authorization reference on 1",
        )
        self.assertEqual(cards["Pending Requests"]["value"], "2")
        self.assertEqual(cards["Pending Requests"]["caption"], "42.00 EUR, 15.00 USD")
        self.assertEqual(cards["Recent Canceled Records"]["value"], "1")
        self.assertEqual(cards["Recent Canceled Records"]["caption"], "Canceled records updated in the last 7 days")
        self.assertEqual(cards["Failed Holds"]["value"], "1")
        self.assertTrue(all(not row["actions"]["can_approve"] and not row["actions"]["can_release"] for row in rows))

    def test_empty_and_missing_currency_states_differ_from_zero(self):
        cards, _ = self.cards()
        self.assertEqual(cards["Recorded Authorizations"]["value"], "0")
        self.assertEqual(cards["Pending Requests"]["caption"], "No pending requests")
        self.hold(DamageDeposit, currency="", stripe_payment_intent_id="fixture-reference-only")
        self.hold(ReservationPaymentHold, status=DepositStatus.CHECKOUT_CREATED, cents=0)
        cards, _ = self.cards()
        self.assertEqual(cards["Recorded Authorizations"]["value"], "1")
        self.assertEqual(cards["Recorded Authorizations"]["caption"], "Currency unresolved")
        self.assertEqual(cards["Pending Requests"]["caption"], "0.00 USD")

    def test_wrong_provider_reference_is_not_authorization_evidence(self):
        self.hold(
            DamageDeposit, payment_provider=DepositProvider.PAYPAL, stripe_payment_intent_id="fixture-other-provider",
        )
        record = self.hold(DamageDeposit, stripe_checkout_session_id="fixture-checkout-only")
        before = DamageDeposit.objects.values().get(pk=record.pk)

        cards, _ = self.cards()
        self.assertEqual(cards["Recorded Authorizations"]["value"], "0")
        self.assertIn("Missing authorization reference on 2", cards["Recorded Authorizations"]["caption"])
        self.assertEqual(DamageDeposit.objects.values().get(pk=record.pk), before)
