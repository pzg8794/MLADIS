from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import DamageDeposit, DepositStatus, ReservationPaymentHold
from .ops_finance import DEPOSIT_FINANCIAL_ACTIONS_UNAVAILABLE, DepositHoldOperationsService


class DepositActionIntegrityTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("deposit-integrity-staff", is_staff=True)
        self.client.force_login(self.staff)

    def test_stale_requests_fail_for_both_record_types_and_preserve_entire_row(self):
        for prefix, model in (("damage", DamageDeposit), ("stay", ReservationPaymentHold)):
            for state in (DepositStatus.CHECKOUT_CREATED, DepositStatus.REQUIRES_CAPTURE, DepositStatus.CANCELED):
                record = model.objects.create(
                    guest_name="Fixture guest", email="deposit-qa@example.invalid",
                    status=state, amount_cents=12000, notes="Preserve fixture note.",
                )
                before = model.objects.values().get(pk=record.pk)
                for action in ("approve", "release"):
                    with self.subTest(prefix=prefix, state=state, action=action):
                        url = reverse("bookings:ops-deposit-hold-action-api", args=[f"{prefix}-{record.pk}", action])
                        with (
                            patch("bookings.services.DamageDepositService") as stripe_damage,
                            patch("bookings.services.ReservationPaymentHoldService") as stripe_stay,
                            patch("bookings.services.PayPalDamageDepositService") as paypal_damage,
                            patch("bookings.services.BookingEmailService") as mail,
                        ):
                            for _ in range(2):
                                response = self.client.post(url)
                                self.assertEqual(response.status_code, 400)
                                self.assertFalse(response.json()["ok"])
                                self.assertContains(response, DEPOSIT_FINANCIAL_ACTIONS_UNAVAILABLE, status_code=400)
                                self.assertEqual(model.objects.values().get(pk=record.pk), before)
                            for boundary in (stripe_damage, stripe_stay, paypal_damage, mail):
                                boundary.assert_not_called()

    def test_service_rejects_financial_actions_before_loading_the_hold(self):
        service = DepositHoldOperationsService()
        with patch.object(service, "get_projection") as load:
            for action in ("approve", "release"):
                with self.assertRaisesMessage(ValidationError, DEPOSIT_FINANCIAL_ACTIONS_UNAVAILABLE):
                    service.apply_action("damage-1", action, actor=self.staff)
            load.assert_not_called()

    def test_staff_and_csrf_boundaries_remain(self):
        url = reverse("bookings:ops-deposit-hold-action-api", args=["damage-1", "approve"])
        enforced = Client(enforce_csrf_checks=True)
        enforced.force_login(self.staff)
        self.assertEqual(enforced.post(url).status_code, 403)
        guest = get_user_model().objects.create_user("deposit-integrity-guest")
        self.client.force_login(guest)
        self.assertEqual(self.client.post(url).status_code, 302)
