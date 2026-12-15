from contextlib import ExitStack
from unittest.mock import PropertyMock, patch

from django.conf import settings
from django.core import mail
from django.http import HttpRequest
from django.test import Client, TestCase
from django.urls import reverse

from .models import DamageDeposit, DepositStatus, Donation, ReservationPaymentHold


class StripeWebhookConfigurationTests(TestCase):
    def assert_closed(self):
        deposit = DamageDeposit.objects.create(
            guest_name="Synthetic guest",
            email="guest@example.invalid",
            status=DepositStatus.CHECKOUT_CREATED,
        )
        before = DamageDeposit.objects.values().get(pk=deposit.pk)
        with ExitStack() as stack:
            body = stack.enter_context(patch.object(HttpRequest, "body", new_callable=PropertyMock))
            guarded = [
                stack.enter_context(patch(path))
                for path in (
                    "bookings.views.stripe.Webhook.construct_event",
                    "bookings.services.DamageDepositService.handle_event",
                    "bookings.services.ReservationPaymentHoldService.handle_event",
                    "bookings.services.DonationService.handle_event",
                )
            ]
            response = Client(enforce_csrf_checks=True).post(
                reverse("bookings:stripe-webhook"), data=b"", content_type="application/json",
            )
            body.assert_not_called()
            for operation in guarded:
                operation.assert_not_called()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b"")
        self.assertEqual(DamageDeposit.objects.values().get(pk=deposit.pk), before)
        self.assertEqual(DamageDeposit.objects.count(), 1)
        self.assertFalse(ReservationPaymentHold.objects.exists())
        self.assertFalse(Donation.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_missing_secret(self):
        with self.settings():
            del settings.STRIPE_WEBHOOK_SECRET
            self.assert_closed()

    def test_empty_or_whitespace_only_secret(self):
        for secret in ("", " \t\n"):
            with self.subTest(secret=secret), self.settings(STRIPE_WEBHOOK_SECRET=secret):
                self.assert_closed()
                DamageDeposit.objects.all().delete()
