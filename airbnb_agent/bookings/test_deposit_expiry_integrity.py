from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import DamageDeposit, DepositStatus, ReservationPaymentHold


class DepositExpiryIntegrityTests(TestCase):
    now = datetime(2026, 12, 10, 16, tzinfo=timezone.utc)

    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("deposit-schedule-staff", is_staff=True))

    def hold(self, model, *, state=DepositStatus.REQUIRES_CAPTURE, **fields):
        return model.objects.create(
            guest_name="Synthetic fixture", email="schedule@example.invalid", amount_cents=12000,
            status=state, **fields,
        )

    def snapshot(self):
        with patch("bookings.ops_finance.timezone.now", return_value=self.now):
            return self.client.get(reverse("bookings:ops-deposits-api")).json()

    def test_both_hold_types_leave_unrecorded_provider_expiry_unknown(self):
        self.hold(DamageDeposit, stripe_payment_intent_id="fixture-damage-intent")
        self.hold(ReservationPaymentHold, stripe_payment_intent_id="fixture-stay-intent")

        payload = self.snapshot()
        cards = {card["label"]: card for card in payload["summary_cards"]}
        self.assertEqual(cards["Expiry Attention"]["value"], "Unknown")
        self.assertEqual(payload["expiring_holds"], [])
        self.assertEqual(payload["scheduled_captures"], [])
        for row in payload["rows"]:
            self.assertIsNone(row["expires_at"])
            self.assertIsNone(row["scheduled_capture"])
            self.assertEqual(row["expiration"]["time_left"], "")
            self.assertNotIn("Hold expires", {entry["title"] for entry in row["timeline"]})
            self.assertFalse(row["actions"]["can_approve"])
            self.assertFalse(row["actions"]["can_release"])

    def test_scheduled_capture_does_not_claim_expiry_and_respects_48_hour_boundary(self):
        started = [
            self.hold(
                ReservationPaymentHold, stripe_payment_intent_id=f"fixture-intent-{i}",
                capture_after=self.now + delta,
            )
            for i, delta in enumerate([
                timedelta(minutes=-1), timedelta(0), timedelta(hours=48), timedelta(hours=48, seconds=1),
            ])
        ]
        self.hold(ReservationPaymentHold, state=DepositStatus.CHECKOUT_CREATED, capture_after=self.now)
        self.hold(ReservationPaymentHold, capture_after=self.now, stripe_checkout_session_id="fixture-only-checkout")
        self.hold(ReservationPaymentHold, state=DepositStatus.CAPTURED, capture_after=self.now,
                  stripe_payment_intent_id="fixture-already-captured")
        payload = self.snapshot()
        schedule = payload["scheduled_captures"]
        self.assertEqual([item["id"] for item in schedule], [f"stay-{hold.pk}" for hold in started[:3]])
        self.assertEqual([item["time_left"] for item in schedule], ["Due for capture", "Due for capture", "2d 0h"])
        self.assertEqual(payload["expiring_holds"], [])
        cards = {card["label"]: card for card in payload["summary_cards"]}
        self.assertEqual(cards["Capture Schedule"]["value"], "3")
        rows = {row["id"]: row for row in payload["rows"]}
        self.assertIsNone(rows[f"stay-{started[3].pk}"]["expires_at"])
        self.assertEqual(rows[f"stay-{started[3].pk}"]["scheduled_capture"]["at"], started[3].capture_after.isoformat())
        self.assertIn("Scheduled capture", {entry["title"] for entry in rows[f"stay-{started[3].pk}"]["timeline"]})
