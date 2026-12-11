"""Verify configured-secret behavior through the isolated Django Stripe route."""

import hashlib
import hmac
import json
import time
from unittest.mock import patch

from django.conf import settings
from django.core import mail
from django.test import Client
from django.urls import reverse

from bookings.models import DamageDeposit, DepositProvider, DepositStatus, Donation, ReservationPaymentHold


def sign(raw, secret):
    timestamp = str(int(time.time()))
    digest = hmac.new(secret.encode(), timestamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def run():
    secret = settings.STRIPE_WEBHOOK_SECRET
    assert secret == "whsec_fixture_signature_only"
    assert settings.STRIPE_SECRET_KEY == "sk_test_fixture_only"
    deposit = DamageDeposit.objects.create(
        guest_name="Synthetic webhook guest",
        email="guest@example.invalid",
        payment_provider=DepositProvider.STRIPE,
        stripe_payment_intent_id="pi_fixture_webhook_only",
        status=DepositStatus.CHECKOUT_CREATED,
        amount_cents=20000,
    )
    event = {
        "id": "evt_fixture_webhook_only",
        "object": "event",
        "type": "payment_intent.amount_capturable_updated",
        "livemode": False,
        "data": {"object": {
            "id": deposit.stripe_payment_intent_id,
            "object": "payment_intent",
            "status": "requires_capture",
        }},
    }
    raw = json.dumps(event, separators=(",", ":")).encode()
    header = sign(raw, secret)
    client = Client(enforce_csrf_checks=True)

    def snapshot():
        return (
            list(DamageDeposit.objects.order_by("pk").values()),
            list(ReservationPaymentHold.objects.order_by("pk").values()),
            list(Donation.objects.order_by("pk").values()),
        )

    def deliver(body, signature=None):
        headers = {"HTTP_STRIPE_SIGNATURE": signature} if signature is not None else {}
        return client.post(
            reverse("bookings:stripe-webhook"), data=body, content_type="application/json", **headers
        ).status_code

    failed_json = b"{"
    before = snapshot()
    baseline_mail = len(getattr(mail, "outbox", []))
    results = {}
    with patch("stripe._api_requestor._APIRequestor.request", side_effect=AssertionError("Provider calls forbidden")) as remote:
        for name, body, signature in (
            ("invalid_signature", raw, header.split(",")[0] + ",v1=" + "0" * 64),
            ("wrong_secret", raw, sign(raw, "whsec_other_fixture")),
            ("unsigned", raw, None),
            ("modified_payload", raw + b" ", header),
            ("malformed_json", failed_json, sign(failed_json, secret)),
        ):
            status = deliver(body, signature)
            assert status == 400, (name, status)
            assert snapshot() == before and len(getattr(mail, "outbox", [])) == baseline_mail
            results[name] = {"http": status, "financial_rows_changed": False, "additional_mail": 0}

        status = deliver(raw, header)
        deposit.refresh_from_db()
        assert status == 200 and deposit.status == DepositStatus.REQUIRES_CAPTURE
        authorized = snapshot()
        notice_count = len(mail.outbox) - baseline_mail
        assert notice_count == 2
        assert authorized[1:] == before[1:]
        assert len(authorized[0]) == len(before[0]) == 1
        assert (deposit.amount_cents, deposit.currency) == (20000, "usd")
        results["valid"] = {"http": status, "status": str(deposit.status), "captured_mail": notice_count}

        status = deliver(raw, header)
        repeated = snapshot()
        assert status == 200 and repeated[1:] == authorized[1:]
        assert len(repeated[0]) == 1
        assert {k: v for k, v in repeated[0][0].items() if k != "updated_at"} == {
            k: v for k, v in authorized[0][0].items() if k != "updated_at"
        }
        assert len(mail.outbox) == baseline_mail + notice_count
        results["duplicate"] = {"http": status, "new_financial_records": 0, "additional_mail": 0}
        assert remote.call_count == 0
    print(json.dumps({"cases": results, "provider_calls": 0}, indent=2))


run()
