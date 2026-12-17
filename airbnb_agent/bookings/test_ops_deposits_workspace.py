"""Private holding records only; use an isolated database, mail outbox and provider doubles."""
from datetime import timedelta
import os
from pathlib import Path
import subprocess
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import CustomerProfile, DamageDeposit, DepositStatus, ReservationPaymentHold
from .test_calendar_workspace import calendar_reservation, calendar_stay
from .test_ops_guest_workspace import manager
from .test_signin_contracts import TEST_STORAGES


def operator():
    user = manager()
    user.user_permissions.add(*Permission.objects.filter(
        codename__in=["change_damagedeposit", "change_reservationpaymenthold"],
    ))
    EmailAddress.objects.create(user=user, email=user.email, verified=True)
    return user


def seed(label):
    item = calendar_stay(f"deposits-{label}")
    profile = CustomerProfile.objects.create(name=f"Guest {label}", email=f"guest{label}@example.test")
    inquiry = calendar_reservation(item, status="new", customer_profile=profile)
    inquiry.email = profile.email
    inquiry.save(update_fields=["email"])
    return dict(item=item, inquiry=inquiry, guest_name=profile.name, email=profile.email)


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class DepositWorkspaceTests(TestCase):
    def setUp(self):
        self.user = operator()
        self.client.force_login(self.user)
        self.data = seed("sample")
        self.record = DamageDeposit.objects.create(**self.data)
        self.key = f"damage-{self.record.pk}"

    def snapshot(self):
        return self.client.get(reverse("bookings:ops-deposits-api")).json()

    def act(self, action, version=None, key=None):
        key = key or self.key
        if version is None:
            version = next(x for x in self.snapshot()["rows"] if x["id"] == key)["version"]
        return self.client.post(reverse("bookings:ops-deposit-hold-action-api", args=[key, action]),
                                {"version": version, "confirm": action}, content_type="application/json")

    def test_projection_splits_currencies_and_never_invents_authority_expiry_or_brand(self):
        for code in ("eur", "usd"):
            DamageDeposit.objects.create(**self.data, currency=code, status="requires_capture",
                                         stripe_payment_intent_id="private_" + code)
        DamageDeposit.objects.create(**self.data, status="requires_capture")
        DamageDeposit.objects.create(**self.data, status="checkout_created", checkout_url="https://example.test/private")
        snapshot = self.snapshot()
        self.assertEqual(snapshot["summary_cards"][0]["value"], "2")
        self.assertEqual(snapshot["summary_cards"][0]["trend"], "200.00 EUR, 200.00 USD")
        self.assertEqual(snapshot["expiring_holds"], [])
        self.assertEqual(sum(r["status_key"] == "authorization_unverified" for r in snapshot["rows"]), 1)
        for row in snapshot["rows"]:
            self.assertEqual(row["expires_at"], "")
            self.assertNotIn("VISA", str(row))
            self.assertNotIn("private", str(row))
            self.assertNotIn("Authorization approved", str(row))

    def test_only_authorized_due_stays_show_in_queue_even_beyond_seven(self):
        for hours in (*range(8), 60):
            ReservationPaymentHold.objects.create(**self.data, capture_after=timezone.now()+timedelta(hours=hours),
                status="requires_capture", stripe_payment_intent_id=f"pi_test_{hours}")
        payload = self.snapshot()
        self.assertEqual(len(payload["scheduled_captures"]), 8)
        self.assertEqual(payload["summary_cards"][1]["value"], "8")
        self.assertEqual(payload["scheduled_captures"][0]["time_left"], "Past due")

    def test_cancellation_does_not_assert_provider_release(self):
        self.record.status = DepositStatus.CANCELED
        self.record.save()
        snapshot = self.snapshot()
        self.assertEqual(snapshot["rows"][0]["status_label"], "Canceled")
        self.assertFalse(snapshot["rows"][0]["actions"]["can_release"])
        self.assertEqual(snapshot["summary_cards"][0]["value"], "0")
        self.assertEqual(snapshot["summary_cards"][2]["value"], "1")

    @override_settings(OPS_HOLD_RELEASE_ENABLED=True)
    def test_shared_sandbox_intent_is_history_not_two_financial_authorizations(self):
        from .ops_finance import PaymentsTransactionsService

        details = dict(status="requires_capture", stripe_checkout_session_id="cs_test_same",
                       stripe_payment_intent_id="pi_same")
        DamageDeposit.objects.filter(pk=self.record.pk).update(**details)
        hold = ReservationPaymentHold.objects.create(
            **self.data, **details, capture_after=timezone.now()-timedelta(days=3),
        )
        result = self.snapshot()
        self.assertEqual(len(result["rows"]), 2)
        self.assertEqual(result["summary_cards"][0]["value"], "0")
        self.assertEqual(result["scheduled_captures"], [])
        for row in result["rows"]:
            self.assertEqual(row["status_key"], "test_requires_capture")
            self.assertFalse(row["actions"]["can_release"])
            self.assertFalse(row["receipt"]["can_generate"])
            self.assertNotIn("cs_test_same", str(row))
        payments = PaymentsTransactionsService().page_payload()
        self.assertEqual(payments["rows"][0]["status"], "Test: Authorized")
        self.assertEqual(payments["summary_cards"][3]["value"], "No records")
        hold.status = DepositStatus.CAPTURED
        hold.save()
        self.assertEqual(PaymentsTransactionsService().summary_cards()[0]["value"], "0.00 USD")

    def test_checkout_only_and_old_stays_never_imply_authority_or_trigger_followup(self):
        DamageDeposit.objects.filter(pk=self.record.pk).update(
            status="checkout_created", stripe_checkout_session_id="cs_test_checkout")
        self.assertEqual(self.act("request-guest-action").status_code, 400)
        inquiry = self.record.inquiry
        inquiry.check_in = timezone.localdate() - timedelta(days=4)
        inquiry.check_out = timezone.localdate() - timedelta(days=1)
        inquiry.save(update_fields=["check_in", "check_out"])
        DamageDeposit.objects.filter(pk=self.record.pk).update(stripe_checkout_session_id="cs_live_example")
        snapshot = self.snapshot()
        self.assertEqual(snapshot["summary_cards"][0]["value"], "0")
        self.assertEqual(snapshot["rows"][0]["status_key"], "checkout_created")
        self.assertEqual(self.act("request-guest-action").status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

    def test_test_inquiries_and_anonymous_access(self):
        inquiry = self.record.inquiry
        inquiry.is_admin_test = True
        inquiry.save(update_fields=["is_admin_test"])
        self.assertEqual(self.snapshot()["rows"], [])
        self.assertEqual(self.act("review", "stale").status_code, 404)
        self.assertEqual(Client().get(reverse("bookings:ops-deposits-api")).status_code, 302)

    def test_review_has_no_financial_effect_and_rejects_replay(self):
        version = self.snapshot()["rows"][0]["version"]
        self.assertEqual(self.act("approve").status_code, 400)
        self.assertEqual(self.act("review", version).status_code, 200)
        self.assertEqual(self.act("review", version).status_code, 400)
        self.assertEqual(self.act("review").status_code, 400)
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, DepositStatus.NEW)
        self.assertIn("[ops:reviewed]", self.record.notes)
        self.assertEqual(len(mail.outbox), 0)

    def test_no_unconfirmed_or_csrf_free_action(self):
        uri = reverse("bookings:ops-deposit-hold-action-api", args=[self.key, "review"])
        self.assertEqual(self.client.post(uri, {}, content_type="application/json").status_code, 400)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(uri).status_code, 403)

    def test_provider_gate_closed_by_default(self):
        DamageDeposit.objects.filter(pk=self.record.pk).update(status="requires_capture", stripe_payment_intent_id="pi_test")
        self.assertEqual(self.act("release").status_code, 400)
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, "requires_capture")

    @override_settings(OPS_HOLD_RELEASE_ENABLED=True)
    @patch("bookings.services.DamageDepositService.release_deposit", side_effect=OSError("private"))
    def test_unconfirmed_release_cannot_cancel_or_repeat(self, provider):
        self.assertEqual(self.act("release").status_code, 400)
        DamageDeposit.objects.filter(pk=self.record.pk).update(status="requires_capture", stripe_payment_intent_id="pi_test")
        response = self.act("release")
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("private", response.json()["error"])
        self.assertEqual(self.act("release").status_code, 400)
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, "requires_capture")
        provider.assert_called_once()

    def test_guest_identity_and_duplicate_guards(self):
        version = self.snapshot()["rows"][0]["version"]
        self.assertEqual(self.act("request-guest-action", version).status_code, 200)
        self.assertEqual(self.act("request-guest-action", version).status_code, 400)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.record.email])
        self.record.refresh_from_db()
        self.assertEqual(self.record.status, "new")
        for field, value in [("segment", "blacklisted"), ("source", "airbnb"), ("email", "other@example.test")]:
            profile = self.record.inquiry.customer_profile
            setattr(profile, field, value)
            profile.save()
            other = DamageDeposit.objects.create(**self.data)
            self.assertEqual(self.act("request-guest-action", key=f"damage-{other.pk}").status_code, 400)
            setattr(profile, field, {"segment": "average", "source": "direct", "email": self.record.email}[field])
            profile.save()
        self.assertEqual(len(mail.outbox), 1)


@skipUnless(os.environ.get("MLADIS_DEPOSIT_BROWSER") == "1", "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   OPS_HOLD_RELEASE_ENABLED=True, STRIPE_TEST_SECRET_KEY="sk_test_offline")
class DepositBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_controls(self):
        operator()
        for width in (1440, 834, 390):
            data = seed(width)
            DamageDeposit.objects.create(**data, status="failed")
            data = seed(f"stay{width}")
            ReservationPaymentHold.objects.create(**data, amount_cents=12600, status="requires_capture",
                stripe_payment_intent_id=f"pi_test_{width}", capture_after=timezone.now()+timedelta(hours=4))
        for n in range(26):
            DamageDeposit.objects.create(guest_name=f"=Synthetic {n}", email="offline@example.test", status="new")
        for n in range(12):
            ReservationPaymentHold.objects.create(guest_name=f"Test {n}", email="offline@example.test", status="new")
        root = Path(__file__).resolve().parents[2]
        with patch("bookings.services.stripe.PaymentIntent.cancel", return_value={"status": "canceled"}) as cancel, \
                patch("bookings.services.BookingEmailService.send_transaction_lifecycle_update"), \
                patch("bookings.services.ReservationPaymentHoldService._log_payment_event"), \
                patch("bookings.guest_services.GuestDataLakeService.emit_event"):
            subprocess.run([os.environ["QA_NODE"], str(root / "frontend/tests/deposits-workspace.test.cjs"),
                            os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url},
                           check=True, timeout=180)
            self.assertEqual(cancel.call_count, 3)
        self.assertEqual(ReservationPaymentHold.objects.filter(status="canceled").count(), 3)
        self.assertEqual(len(mail.outbox), 3)
        self.assertEqual(DamageDeposit.objects.filter(notes__contains="[ops:reviewed]").count(), 3)
