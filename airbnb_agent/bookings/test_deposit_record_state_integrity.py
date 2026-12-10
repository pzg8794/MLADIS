from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import DamageDeposit, DepositProvider, DepositStatus, ReservationPaymentHold


class DepositRecordStateIntegrityTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("deposit-record-staff", is_staff=True))

    def hold(self, model, *, status=DepositStatus.REQUIRES_CAPTURE, **refs):
        record = model.objects.create(
            guest_name="Synthetic record", email="deposit@example.invalid",
            amount_cents=12000, status=status, **refs,
        )
        prefix = "damage" if model is DamageDeposit else "stay"
        return record, f"{prefix}-{record.pk}"

    def snapshot(self):
        response = self.client.get(reverse("bookings:ops-deposits-api"))
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_matching_authorizations_and_missing_references_have_consistent_labels_and_filters(self):
        _, stay = self.hold(ReservationPaymentHold, stripe_payment_intent_id="pi_synthetic_stay")
        _, damage = self.hold(
            DamageDeposit, payment_provider=DepositProvider.PAYPAL, paypal_authorization_id="synthetic-auth",
        )
        _, no_ref = self.hold(ReservationPaymentHold, stripe_checkout_session_id="cs_synthetic")
        _, no_damage_ref = self.hold(DamageDeposit, stripe_payment_intent_id="  ")
        payload = self.snapshot()
        rows = {row["id"]: row for row in payload["rows"]}
        options = {option["value"]: option for option in payload["status_options"]}
        self.assertEqual(options[DepositStatus.REQUIRES_CAPTURE]["count"], 2)
        self.assertEqual(options["authorization_unverified"]["count"], 2)
        for ids, label, tone in (
            ((stay, damage), "Authorization recorded", "on-hold"),
            ((no_ref, no_damage_ref), "Authorization unverified", "review"),
        ):
            for key in ids:
                row = rows[key]
                self.assertEqual(row["status"], DepositStatus.REQUIRES_CAPTURE)
                self.assertEqual(row["status_label"], label)
                self.assertEqual(row["status_tone"], tone)
                self.assertEqual(options[row["status_key"]]["label"], label)
                self.assertEqual(row["payment_attempts"][0]["status"], label)
                self.assertEqual(row["payment_attempts"][0]["status_tone"], tone)
                self.assertEqual(row["timeline"][2]["title"], label)
                self.assertEqual(row["timeline"][2]["timestamp"], "")

    def test_references_are_typed_and_never_borrowed_from_another_provider(self):
        _, stripe = self.hold(
            DamageDeposit, stripe_payment_intent_id="pi_synthetic", stripe_checkout_session_id="cs_synthetic",
            paypal_authorization_id="unrelated-auth",
        )
        _, paypal = self.hold(
            DamageDeposit, payment_provider=DepositProvider.PAYPAL, paypal_order_id="synthetic-order",
            paypal_authorization_id="synthetic-auth", stripe_payment_intent_id="unrelated-intent",
        )
        _, wrong = self.hold(DamageDeposit, paypal_authorization_id="unrelated-auth")
        _, missing = self.hold(ReservationPaymentHold, payment_provider=DepositProvider.PAYPAL,
                               stripe_payment_intent_id="unrelated-intent")
        _, order_only = self.hold(DamageDeposit, payment_provider=DepositProvider.PAYPAL,
                                  paypal_order_id="synthetic-order-only")
        rows = {row["id"]: row for row in self.snapshot()["rows"]}
        for key, expected in (
            (stripe, [("Stripe PaymentIntent ID", "pi_synthetic"), ("Stripe checkout session ID", "cs_synthetic")]),
            (paypal, [("PayPal authorization ID", "synthetic-auth"), ("PayPal order ID", "synthetic-order")]),
            (wrong, []), (missing, []), (order_only, [("PayPal order ID", "synthetic-order-only")]),
        ):
            attempt = rows[key]["payment_attempts"][0]
            self.assertEqual([(ref["label"], ref["value"]) for ref in attempt["references"]], expected)
            self.assertTrue({"brand", "method", "auth_id", "timestamp"}.isdisjoint(attempt))
        for key in (wrong, missing, order_only):
            self.assertEqual(rows[key]["status_key"], "authorization_unverified")

    def test_captured_and_canceled_records_claim_no_provider_outcome_or_event_time(self):
        created = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        updated = datetime(2026, 1, 20, 19, tzinfo=timezone.utc)
        cases = {}
        for model in (DamageDeposit, ReservationPaymentHold):
            for state in (DepositStatus.CAPTURED, DepositStatus.CANCELED, DepositStatus.FAILED):
                record, key = self.hold(model, status=state, stripe_payment_intent_id="pi_historical")
                model.objects.filter(pk=record.pk).update(created_at=created, updated_at=updated)
                cases[key] = (model, record.pk, state)
        before = {key: model.objects.values().get(pk=pk) for key, (model, pk, _) in cases.items()}

        rows = {row["id"]: row for row in self.snapshot()["rows"]}
        labels = {DepositStatus.CAPTURED: "Marked captured", DepositStatus.CANCELED: "Canceled",
                  DepositStatus.FAILED: "Marked failed"}
        for key, (model, pk, state) in cases.items():
            row = rows[key]
            timeline = row["timeline"]
            self.assertEqual(row["status_label"], labels[state])
            self.assertEqual([event["title"] for event in timeline],
                             ["Hold record created", "Hold record updated", labels[state]])
            self.assertTrue(timeline[0]["timestamp"])
            self.assertNotEqual(timeline[0]["timestamp"], timeline[1]["timestamp"])
            self.assertIn("not a provider event time", timeline[1]["note"])
            self.assertEqual(timeline[2]["timestamp"], "")
            self.assertNotIn("documented review", str(timeline))
            self.assertEqual(model.objects.values().get(pk=pk), before[key])
