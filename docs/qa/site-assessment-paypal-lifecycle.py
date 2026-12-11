"""Evidence-only replay check for the accepted PayPal deposit lifecycle."""

import json
from unittest.mock import patch

from django.contrib.messages import get_messages
from django.core import mail
from django.test import Client
from django.urls import reverse

from bookings.models import DamageDeposit, DepositProvider, DepositStatus
from bookings.services import BookingEmailService, PayPalDamageDepositService


def check_terminal_state(target, already_notified, service, client, provider):
    fixture_id = f"{target}-{int(already_notified)}"
    deposit = DamageDeposit.objects.create(
        guest_name="Synthetic PayPal guest",
        email="guest@example.invalid",
        amount_cents=20000,
        payment_provider=DepositProvider.PAYPAL,
        status=DepositStatus.REQUIRES_CAPTURE,
        paypal_order_id=f"fixture-order-{fixture_id}",
        paypal_authorization_id=f"fixture-authorization-{fixture_id}",
        notes=BookingEmailService.DAMAGE_DEPOSIT_EMAIL_MARKER if already_notified else "",
    )
    if target == DepositStatus.CANCELED:
        service.void_authorization(deposit)
        assert provider.call_args.args[1].endswith("/void")
    else:
        service.capture_authorization(deposit)
        assert provider.call_args.args[1].endswith("/capture")
    deposit.refresh_from_db()
    assert deposit.status == target
    assert provider.call_count == 1
    provider.reset_mock()
    mail_start = len(getattr(mail, "outbox", []))
    before_count = DamageDeposit.objects.count()

    response = client.get(
        reverse("bookings:deposit-paypal-success"), {"token": deposit.paypal_order_id}
    )
    deposit.refresh_from_db()
    messages = [str(m) for m in get_messages(response.wsgi_request)]
    new_mail = getattr(mail, "outbox", [])[mail_start:]
    outcome = {
        "already_notified": already_notified,
        "expected_status": str(target),
        "actual_status": str(deposit.status),
        "browser_http": response.status_code,
        "guest_claims_authorization_recorded": any("authorization is recorded" in m for m in messages),
        "captured_confirmation_email_count": len(new_mail),
        "captured_guest_confirmation": any(
            deposit.email in message.to and "hold is recorded" in message.subject
            for message in new_mail
        ),
        "provider_calls_on_return": provider.call_count,
        "deposit_count_unchanged": DamageDeposit.objects.count() == before_count,
    }
    assert response.status_code == 302
    assert outcome["deposit_count_unchanged"]
    outcome["result"] = "FAIL" if deposit.status != target else "PASS"
    return outcome


def run():
    with (
        patch.object(PayPalDamageDepositService, "_create_access_token", return_value="fixture-only") as token,
        patch.object(PayPalDamageDepositService, "_paypal_api_request", return_value={"id": "fixture-only"}) as provider,
    ):
        results = []
        for state in (DepositStatus.CANCELED, DepositStatus.CAPTURED):
            for already_notified in (False, True):
                provider.reset_mock()
                token.reset_mock()
                results.append(
                    check_terminal_state(state, already_notified, PayPalDamageDepositService(), Client(), provider)
                )
                assert token.call_count == 1
                results[-1]["oauth_calls_on_return"] = token.call_count - 1
    print(json.dumps({"payPal": results}, indent=2))


run()
