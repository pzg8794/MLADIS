"""Loopback-only Stripe SDK double for the approved synthetic browser journey."""
import hashlib
import hmac
import json
import os
import time
from html import escape
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

import django
import stripe

assert Path.cwd().name == "airbnb_agent" and not Path(".env").exists()
assert os.environ["SECRET_KEY"] == "mladis-isolated-site-assessment"
assert os.environ["STRIPE_SECRET_KEY"] == "sk_test_fixture_only"
django.setup()

from django.core.management import call_command
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.conf import settings
from bookings.models import AvailabilityBlock, BookingInquiry, BookableItem

ORIGIN = "http://127.0.0.1:8173"
sessions, setups, intents, by_key = {}, {}, {}, {}
calls = []
plans = {}


def customer_create(**kwargs):
    return {"id": "cus_fixture_" + kwargs["metadata"]["booking_inquiry_id"]}


def session_create(**kwargs):
    key = kwargs["idempotency_key"]
    if key in by_key:
        return sessions[by_key[key]]
    sid = f"cs_test_fixture_{len(sessions) + 1}"
    setup = f"seti_fixture_{len(sessions) + 1}"
    data = dict(id=sid, object="checkout.session", mode="setup", status="open", setup_intent=setup,
                url=ORIGIN + "/__fixture/provider/" + sid + "/", metadata=kwargs["metadata"],
                success_url=kwargs["success_url"], cancel_url=kwargs["cancel_url"])
    assert data["success_url"].startswith(ORIGIN + "/")
    assert data["cancel_url"].startswith(ORIGIN + "/")
    sessions[sid] = data
    setups[setup] = dict(id=setup, status="requires_payment_method", metadata=data["metadata"],
                         customer=kwargs["customer"], payment_method="pm_fixture")
    by_key[key] = sid
    calls.append(["session", sid])
    return data


def intent_create(**kwargs):
    m = kwargs["metadata"]
    iid = m["booking_inquiry_id"]
    kind = m["transaction_type"]
    assert kwargs["capture_method"] == "manual" and kwargs["confirm"] is True
    key = kwargs["idempotency_key"]
    if key in by_key:
        return intents[by_key[key]]
    plan = plans.get(iid)
    if plan == "decline-once" and kind == "security_deposit_hold" or plan == "partial-once" and kind == "reservation_payment_hold":
        plans.pop(iid)
        calls.append(["decline", kind, kwargs["amount"]])
        raise stripe.CardError("Synthetic card decline", "payment_method", "card_declined")
    pid = f"pi_fixture_{len(intents) + 1}"
    record = dict(id=pid, status="requires_capture", amount=kwargs["amount"], currency=kwargs["currency"],
                  metadata=m)
    intents[pid] = record
    by_key[key] = pid
    calls.append(["authorize", kind, kwargs["amount"]])
    return record


def cancel(pid, **kwargs):
    assert intents[pid]["status"] == "requires_capture"
    intents[pid]["status"] = "canceled"
    calls.append(["release", intents[pid]["metadata"]["transaction_type"], intents[pid]["amount"]])
    return intents[pid]


def capture(pid, **kwargs):
    assert intents[pid]["status"] == "requires_capture"
    intents[pid]["status"] = "succeeded"
    calls.append(["capture", intents[pid]["metadata"]["transaction_type"], intents[pid]["amount"]])
    return intents[pid]


stripe.Customer.create = customer_create
stripe.checkout.Session.create = session_create
stripe.checkout.Session.retrieve = sessions.__getitem__
stripe.SetupIntent.retrieve = setups.__getitem__
stripe.PaymentIntent.create = intent_create
stripe.PaymentIntent.retrieve = intents.__getitem__
stripe.PaymentIntent.cancel = cancel
stripe.PaymentIntent.capture = capture


def _snapshot(inquiry):
    def transaction(row):
        return dict(status=row.status, cents=row.amount_cents, currency=row.currency,
                    intent=row.stripe_payment_intent_id[:10] == "pi_fixture",
                    session=bool(row.stripe_checkout_session_id))

    q = inquiry.reviewed_quote
    return dict(reservation=inquiry.status, reference=inquiry.request_key,
                stay=q.get("stay_cents"), deposit=q.get("deposit_cents"),
                accepted=bool(q.get("checkout_started_at") and inquiry.required_documents_accepted), revision=q.get("revision"),
                holds=[transaction(row) for row in inquiry.payment_holds.all()],
                deposits=[transaction(row) for row in inquiry.damage_deposits.all()],
                canceled=bool(inquiry.canceled_at), calls=calls)


class FixtureProvider:
    def __init__(self, handler):
        self.handler = handler

    def __call__(self, request):
        if not request.path.startswith("/__fixture/"):
            return self.handler(request)
        assert request.get_host() == "127.0.0.1:8173"
        assert request.META.get("REMOTE_ADDR") == "127.0.0.1"
        parts = request.path.strip("/").split("/")
        if parts[1] == "provider":
            session = sessions[parts[2]]
            if request.method == "POST":
                outcome = request.POST.get("outcome")
                assert outcome in {"interrupt", "complete", "decline-once", "partial-once"}
                if outcome == "interrupt":
                    return redirect(session["cancel_url"])
                setup = setups[session["setup_intent"]]
                session["status"] = "complete"
                setup["status"] = "succeeded"
                plans[session["metadata"]["booking_inquiry_id"]] = outcome
                return redirect(session["success_url"].replace("{CHECKOUT_SESSION_ID}", session["id"]))
            return HttpResponse(
                "<!doctype html><title>Synthetic payment sandbox</title><h1>Synthetic payment sandbox</h1>"
                '<form method="post"><input type="hidden" name="csrfmiddlewaretoken" value="' + escape(get_token(request)) + '">'
                + "".join(f'<button name="outcome" value="{key}">{label}</button>' for key, label in [
                    ("interrupt", "Interrupt checkout"), ("complete", "Complete sandbox checkout"),
                    ("decline-once", "Decline first authorization"), ("partial-once", "Decline stay after deposit"),
                ]) + "</form>"
            )
        if parts[1] == "mail":
            files = Path(settings.EMAIL_FILE_PATH)
            return JsonResponse({"messages": [p.read_text() for p in sorted(files.iterdir())] if files.exists() else []})
        if parts[1] == "state":
            return JsonResponse(_snapshot(BookingInquiry.objects.get(pk=int(parts[2]))))
        if parts[1] in {"event", "capture"}:
            row = BookingInquiry.objects.get(pk=int(parts[2]))
            sid = row.payment_holds.first().stripe_checkout_session_id
            kind, record = "checkout.session.completed", sessions[sid]
            if parts[1] == "capture":
                assert request.method == "POST"
                record = capture(row.payment_holds.first().stripe_payment_intent_id)
                kind = "payment_intent.succeeded"
            payload = json.dumps({"id":"evt_fixture_" + sid, "object":"event", "type":kind,
                                  "data":{"object":record}})
            stamp = int(time.time())
            digest = hmac.new(settings.STRIPE_WEBHOOK_SECRET.encode(), f"{stamp}.{payload}".encode(), hashlib.sha256).hexdigest()
            return JsonResponse(dict(payload=payload, signature=f"t={stamp},v1={digest}"))
        if parts[1] == "block":
            assert request.method == "POST"
            row = BookingInquiry.objects.get(pk=int(parts[2]))
            AvailabilityBlock.objects.create(item=row.item, start_date=row.check_in, end_date=row.check_out, reason="Synthetic collision")
            return JsonResponse({"fixture": True})
        return HttpResponse(status=404)


settings.MIDDLEWARE = [*settings.MIDDLEWARE, "__main__.FixtureProvider"]
call_command("runserver", "127.0.0.1:8173", use_reloader=False)
