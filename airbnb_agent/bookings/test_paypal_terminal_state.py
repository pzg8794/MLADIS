from unittest.mock import patch

from django.contrib.messages import get_messages
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import DamageDeposit, DepositProvider, DepositStatus
from .services import BookingEmailService, PayPalDamageDepositService


@override_settings(
    PAYPAL_CLIENT_ID="fixture",
    PAYPAL_CLIENT_SECRET="fixture",
    PAYPAL_ENVIRONMENT="sandbox",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="site@example.invalid",
    BOOKING_INQUIRY_RECIPIENTS=["staff@example.invalid"],
)
class PayPalTerminalStateTests(TestCase):
    def setUp(self):
        self.url = reverse("bookings:deposit-paypal-success")
        self.provider = self.enterContext(patch.object(PayPalDamageDepositService, "_paypal_api_request"))
        self.oauth = self.enterContext(patch.object(
            PayPalDamageDepositService, "_create_access_token", return_value="fixture",
        ))

    def deposit(self, status=DepositStatus.CHECKOUT_CREATED, **extra):
        fields = {
            "guest_name": "Synthetic guest",
            "email": "guest@example.invalid",
            "payment_provider": DepositProvider.PAYPAL,
            "paypal_order_id": "fixture-order",
            "status": status,
        }
        fields.update(extra)
        return DamageDeposit.objects.create(**fields)

    def approve(self, order_id="fixture-order"):
        response = self.client.get(self.url, {"token": order_id})
        self.assertRedirects(response, reverse("bookings:home") + "#deposit", fetch_redirect_response=False)
        messages = [str(message) for message in get_messages(response.wsgi_request)]
        # Consume each response's flash before the next return.
        self.client.cookies.pop("messages", None)
        return messages

    @staticmethod
    def provider_order(order_id="fixture-order", authorization_id="fixture-auth"):
        return {
            "id": order_id,
            "purchase_units": [{"payments": {"authorizations": [{"id": authorization_id}]}}],
        }

    @staticmethod
    def snapshot(deposit):
        return DamageDeposit.objects.values().get(pk=deposit.pk)

    def test_terminal_replays_do_not_mutate_any_fields_contact_provider_or_send_mail(self):
        for state in (DepositStatus.CANCELED, DepositStatus.CAPTURED):
            for prior_mail in (False, True):
                with self.subTest(state=state, prior_mail=prior_mail):
                    suffix = f"{state}-{int(prior_mail)}"
                    marker = BookingEmailService.DAMAGE_DEPOSIT_EMAIL_MARKER if prior_mail else ""
                    deposit = self.deposit(
                        state, paypal_order_id=suffix, paypal_authorization_id="fixture-existing",
                        notes=f"audit history {marker}", currency="eur", amount_cents=13000,
                    )
                    before = self.snapshot(deposit)
                    messages = self.approve(suffix)
                    self.assertTrue(any(state in message for message in messages), messages)
                    self.assertFalse(any("authorization is recorded" in message for message in messages))
                    self.assertEqual(self.snapshot(deposit), before)
        self.assertEqual(len(mail.outbox), 0)
        self.oauth.assert_not_called()
        self.provider.assert_not_called()

    def test_first_approval_and_open_hold_replay_confirm_once(self):
        deposit = self.deposit(notes="preserve audit history")
        self.provider.return_value = self.provider_order()
        self.assertIn("Your $200.00 USD damage deposit authorization is recorded.", self.approve())
        recorded = self.snapshot(deposit)
        self.assertEqual(recorded["status"], DepositStatus.REQUIRES_CAPTURE)
        self.assertEqual(recorded["paypal_authorization_id"], "fixture-auth")
        self.assertIn("preserve audit history", recorded["notes"])
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("Your $200.00 USD damage deposit authorization is recorded.", self.approve())
        self.assertEqual(self.snapshot(deposit), recorded)
        self.assertEqual(len(mail.outbox), 2)
        self.oauth.assert_called_once()
        self.provider.assert_called_once()

    def test_terminal_update_between_authorization_read_and_write_wins(self):
        for state in (DepositStatus.CANCELED, DepositStatus.CAPTURED):
            with self.subTest(state=state):
                deposit = self.deposit(paypal_order_id=str(state))
                self.provider.reset_mock()
                self.oauth.reset_mock()

                def concurrent_write(*args, **kwargs):
                    DamageDeposit.objects.filter(pk=deposit.pk).update(
                        status=state, paypal_authorization_id="terminal-reference", notes="terminal audit",
                    )
                    return self.provider_order(str(state))

                self.provider.side_effect = concurrent_write
                self.assertTrue(any(state in message for message in self.approve(str(state))))
                after = self.snapshot(deposit)
                self.assertEqual(after["status"], state)
                self.assertEqual(after["paypal_authorization_id"], "terminal-reference")
                self.assertEqual(after["notes"], "terminal audit")
                self.assertEqual(after["updated_at"], deposit.updated_at)
                self.provider.assert_called_once()
                self.oauth.assert_called_once()
        self.assertEqual(len(mail.outbox), 0)

    def test_missing_unknown_wrong_provider_duplicate_or_inconsistent_local_reference(self):
        self.deposit(payment_provider=DepositProvider.STRIPE, paypal_order_id="wrong-provider")
        for _ in range(2):
            self.deposit(paypal_order_id="ambiguous")
        self.deposit(DepositStatus.REQUIRES_CAPTURE, paypal_order_id="missing-hold")
        self.deposit(DepositStatus.REQUIRES_CAPTURE, paypal_order_id="invalid-hold", paypal_authorization_id=" ")
        for order_id in ("", "unknown", "wrong-provider", "ambiguous", "missing-hold", "invalid-hold"):
            with self.subTest(order_id=order_id):
                self.assertTrue(any("could not confirm" in message for message in self.approve(order_id)))
        self.oauth.assert_not_called()
        self.provider.assert_not_called()
        self.assertEqual(len(mail.outbox), 0)

    def test_wrong_provider_response_order_or_missing_authorization_cannot_update_record(self):
        deposit = self.deposit()
        before = self.snapshot(deposit)
        for payload in (self.provider_order("wrong-order"), self.provider_order(authorization_id=" ")):
            with self.subTest(payload=payload):
                self.provider.return_value = payload
                self.assertTrue(any("could not confirm" in message for message in self.approve()))
                self.assertEqual(self.snapshot(deposit), before)
        self.assertEqual(len(mail.outbox), 0)
