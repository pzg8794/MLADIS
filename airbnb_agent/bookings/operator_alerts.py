"""Staff-only notification inbox and durable, opt-in delivery queue."""
import base64
import hashlib
import json
import os
import re
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests
from django.contrib.auth import get_user_model
from django.db import transaction
from django.core import signing
from .operator_routing import Routing
from .operator_whatsapp import ServiceReplies
from django.utils import timezone

from .models import (BookingInquiry, DamageDeposit, MaintenanceEvent, OperatorDelivery,
                     OperatorDevice, OperatorNotice, OperatorPreferences, OperatorManualChannels)

ROUTES = {"reservations": "/ops/reservations/", "maintenance": "/ops/maintenance/",
          "deposits": "/ops/deposits/", "system": "/ops/settings/"}
PUSH_HOSTS = {"fcm.googleapis.com", "updates.push.services.mozilla.com",
              "push.services.mozilla.com", "web.push.apple.com"}
PHONE = re.compile(r"\+[1-9][0-9]{7,14}")


def fingerprint(value):
    return hashlib.sha256(value.encode()).hexdigest()


def push_key():
    return Path(os.getenv("MLADIS_PUSH_KEY", str(Path.home() / ".mladis-notifications" / "push.pem")))


def public_key():
    from cryptography.hazmat.primitives import serialization
    path = push_key()
    if not path.is_file() or path.is_symlink() or path.stat().st_mode & 0o077:
        return ""
    key = serialization.load_pem_private_key(path.read_bytes(), password=None)
    raw = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def validate_subscription(data):
    from cryptography.hazmat.primitives.asymmetric import ec
    endpoint = data["endpoint"]
    url = urlsplit(endpoint)
    if (url.scheme != "https" or (url.netloc not in PUSH_HOSTS and not re.fullmatch(r"[a-z0-9-]+\.push\.apple\.com", url.netloc)) or not url.path.strip("/")
            or url.fragment or len(endpoint) > 2048):
        raise ValueError
    keys = {k: data["keys"][k] for k in ("p256dh", "auth")}
    decoded = {}
    for key, value in keys.items():
        value = value.rstrip("=") if isinstance(value, str) else ""
        keys[key] = value
        if not re.fullmatch(r"[A-Za-z0-9_-]{20,90}", value):
            raise ValueError
        decoded[key] = base64.urlsafe_b64decode(value + "===")
    if len(decoded["auth"]) != 16 or len(decoded["p256dh"]) != 65:
        raise ValueError
    ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), decoded["p256dh"])
    return {"endpoint": endpoint, "keys": keys}


def phone_binding(user_id, channel):
    # Destinations are operator-specific, never taken from an inquiry or an HTTP request.
    if channel not in ("sms", "whatsapp") or os.getenv("MLADIS_ALLOW_PAID_NOTICES") != "yes":
        return None
    env = os.environ.get
    sid = env("TWILIO_ACCOUNT_SID", "")
    token = env("TWILIO_AUTH_TOKEN")
    sender = env("TWILIO_" + channel.upper() + "_FROM", "")
    phone = env(f"MLADIS_ALERT_PHONE_{user_id}", "")
    if not (re.fullmatch("AC[a-fA-F0-9]{32}", sid) and token and PHONE.fullmatch(sender) and PHONE.fullmatch(phone)):
        return None
    template = env("TWILIO_WHATSAPP_CONTENT_SID", "")
    if channel == "whatsapp" and not re.fullmatch("HX[a-fA-F0-9]{32}", template):
        return None
    return sid, token, sender, phone, template


class PushSession(requests.Session):
    def post(self, url, **kwargs):
        return super().post(url, allow_redirects=False, **kwargs)


class OperatorAlerts:
    @staticmethod
    def preferences(user):
        return OperatorPreferences.objects.select_related("manual").filter(user=user).first() or OperatorPreferences(user=user, topics=list(ROUTES))

    @classmethod
    def schedule(cls, obj, created):
        if isinstance(obj, BookingInquiry):
            if obj.is_admin_test:
                return
            if obj.email_delivery_status == "failed":
                topic, label = "system", "Request email failed"
            elif created or obj.status in {"confirmed", "canceled", "quoted", "declined"}:
                topic, label = "reservations", "Reservation: " + obj.get_status_display()
            else:
                return
        elif isinstance(obj, DamageDeposit):
            from .ops_finance import _test_checkout
            if _test_checkout(obj) or (obj.inquiry_id and obj.inquiry.is_admin_test):
                return
            topic, label = "deposits", "Deposit: " + obj.get_status_display()
        elif isinstance(obj, MaintenanceEvent):
            if obj.booking_id and obj.booking.is_admin_test:
                return
            topic, label = "maintenance", "Work order: " + obj.get_status_display()
        else:
            return
        event = f"{topic}:{obj.pk}:{label}"
        transaction.on_commit(lambda: cls.publish(event, topic, label), robust=True)

    @classmethod
    def publish(cls, event, topic, label, recipient=None, group=None, policy=None):
        users = get_user_model().objects.filter(is_active=True, is_staff=True)
        if recipient:
            users = users.filter(pk=recipient.pk)
        policy = policy or Routing.current()[1]
        destination = group or policy["routes"][topic]
        if destination and not recipient:
            users = users.filter(pk__in=policy["groups"][destination])
        if not recipient:
            label = Routing.render(policy, "inbox", topic, label)
        for user in users:
            pref = cls.preferences(user)
            if topic not in pref.topics and not recipient:
                continue
            targets = [("push", token) for token in OperatorDevice.objects.filter(user=user)
                       .values_list("fingerprint", flat=True)]
            if not recipient:
                for channel in ("sms", "whatsapp"):
                    binding = phone_binding(user.pk, channel)
                    if getattr(pref, channel) and binding:
                        targets.append((channel, fingerprint(binding[3])))
            manual = OperatorManualChannels.selected(pref)
            if not pref.inbox and not targets and not any(manual.values()):
                continue
            prefix = pref.titles.get(topic, "").strip() if not recipient else ""
            with transaction.atomic():
                notice, created = OperatorNotice.objects.get_or_create(
                    user=user, event=event, defaults={"title": f"{prefix}: {label}"[:140] if prefix else label, "topic": topic, "visible": pref.inbox})
                if created:
                    OperatorDelivery.objects.bulk_create([
                        OperatorDelivery(notice=notice, channel=channel, target=target) for channel, target in targets
                    ] + [
                        OperatorDelivery(notice=notice, channel="manual_"+channel, target="office", status="draft")
                        for channel, enabled in manual.items() if enabled
                    ])

    @classmethod
    def remind(cls):
        now = timezone.now()
        for pref in OperatorPreferences.objects.filter(inbox=True, reminder__gt=0, user__is_staff=True,
                                                        user__is_active=True):
            unread = OperatorNotice.objects.filter(
                user_id=pref.user_id, read_at=None, visible=True, topic__in=pref.topics,
                created_at__gte=now-timedelta(days=1), created_at__lte=now-timedelta(minutes=pref.reminder),
            ).exclude(event__startswith="reminder:").exclude(event__startswith="test:")
            for notice in unread:
                OperatorNotice.objects.get_or_create(user_id=pref.user_id, event=f"reminder:{notice.pk}",
                    defaults={"topic":notice.topic, "title": "Unread: " + notice.title[:130]})

    @staticmethod
    def quiet(pref, now):
        if not pref.quiet:
            return False
        clock = now.astimezone(ZoneInfo(pref.zone)).time()
        if pref.start < pref.end:
            return pref.start <= clock < pref.end
        return clock >= pref.start or clock < pref.end

    @classmethod
    def dispatch(cls, row):
        if row.channel.startswith("manual_"):
            return 0
        now = timezone.now()
        notice = row.notice
        user = notice.user
        pref = cls.preferences(user)
        queued = OperatorDelivery.objects.filter(pk=row.pk, status="queued")
        if (not user.is_active or not user.is_staff or notice.created_at < now - timedelta(days=1)
                or (row.channel != ServiceReplies.channel and notice.topic not in pref.topics and not notice.event.startswith("test:"))):
            return queued.update(status="skipped", updated_at=now)
        if cls.quiet(pref, now):
            return 0
        if not queued.update(status="sending", updated_at=now):
            return 0
        # Ambiguous sends are never automatically replayed.
        try:
            status = cls.deliver(row, pref)
        except Exception:
            status = "uncertain"
        OperatorDelivery.objects.filter(pk=row.pk, status="sending").update(status=status, updated_at=timezone.now())
        return 1

    @staticmethod
    def external_title(notice, channel):
        # Never forward free-form personal prefixes to external devices.
        policy = Routing.current(notice.created_at)[1]
        event = notice.event.split(":", 2)[-1] if not notice.event.startswith(("test:", "escalate:")) else notice.topic
        title = Routing.render(policy, channel, notice.topic, event)
        if notice.event.startswith("test:"):
            title = "MLADIS test notification"
        return title

    @staticmethod
    def deliver(row, pref):
        notice = row.notice
        if row.channel == ServiceReplies.channel:
            return ServiceReplies.send(row, pref)
        title = OperatorAlerts.external_title(notice, row.channel)
        if row.channel == "push":
            from pywebpush import webpush, WebPushException
            device = OperatorDevice.objects.filter(user_id=notice.user_id, fingerprint=row.target).first()
            if not device or not public_key():
                return "skipped"
            try:
                with PushSession() as session:
                    response = webpush(subscription_info=validate_subscription(device.subscription),
                                       data=json.dumps({"title": title, "path": ROUTES[notice.topic],
                                                        "receipt": signing.dumps(row.pk, salt="mladis.display")}),
                                       vapid_private_key=str(push_key()), vapid_claims={"sub": "https://mladis.com"},
                                       ttl=1800, timeout=8, requests_session=session)
            except WebPushException as exc:
                if exc.response is None:
                    return "uncertain"
                if exc.response.status_code in (404, 410):
                    device.delete()
                return "failed"
        else:
            binding = phone_binding(notice.user_id, row.channel)
            if not binding or not getattr(pref, row.channel) or fingerprint(binding[3]) != row.target:
                return "skipped"
            sid, token, sender, phone, template = binding
            data = {"From": sender, "To": phone, "Body": title}
            if row.channel == "whatsapp":
                data = {"From": "whatsapp:" + sender, "To": "whatsapp:" + phone, "ContentSid": template,
                        "ContentVariables": json.dumps({"1": title})}
            response = requests.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                                     data=data, auth=(sid, token), timeout=8, allow_redirects=False)
        return "accepted" if 200 <= response.status_code < 300 else "failed"
