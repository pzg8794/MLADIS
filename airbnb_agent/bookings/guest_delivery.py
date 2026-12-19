"""Guest-only, explicitly enabled Twilio transport. Never use the operator destination."""
import json
import os
import re
from hashlib import sha256

import requests
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from datetime import timedelta

from .operator_alerts import PHONE
from .models import BookingInquiry, BookingStatus, ReservationMessage, ReservationNotice


class GuestDelivery:
    @staticmethod
    def binding(channel):
        env = os.environ.get
        if (channel not in ("sms", "whatsapp") or env("MLADIS_ALLOW_PAID_NOTICES") != "yes"
                or env("MLADIS_GUEST_" + channel.upper() + "_ENABLED") != "yes"):
            return None
        account = env("TWILIO_ACCOUNT_SID", "")
        secret = env("TWILIO_AUTH_TOKEN", "")
        sender = env("TWILIO_" + channel.upper() + "_FROM", "")
        template = env("MLADIS_GUEST_WHATSAPP_CONTENT_SID", "") if channel == "whatsapp" else ""
        if not (re.fullmatch(r"AC[0-9a-fA-F]{32}", account) and secret and PHONE.fullmatch(sender)):
            return None
        if channel == "whatsapp" and not re.fullmatch(r"HX[0-9a-fA-F]{32}", template):
            return None
        return account, secret, sender, template

    @classmethod
    def validate_body(cls, channel, body):
        if len(body) > 1600:
            raise ValidationError("Use at most 1,600 characters for phone messages.")
        if channel == "whatsapp" and (len(body) > 1024 or re.search(r"[\r\n\t]| {5}", body)):
            raise ValidationError("Use a single line of up to 1,024 characters for WhatsApp.")

    @classmethod
    def submit(cls, channel, phone, body, *, reservation_id=None):
        cls.validate_body(channel, body)
        binding = cls.binding(channel)
        if not binding:
            raise ValidationError("Not sent. Customer delivery is disabled for this channel.")
        account, secret, sender, template = binding
        if not PHONE.fullmatch(phone) or phone == sender:
            raise ValidationError("Review the guest number.")
        payload = {"From": sender, "To": phone, "Body": body}
        if channel == "whatsapp":
            payload = {"From": "whatsapp:" + sender, "To": "whatsapp:" + phone,
                       "ContentSid": template, "ContentVariables": json.dumps({"1": body})}
        key = sha256(json.dumps([reservation_id, payload], sort_keys=True).encode()).hexdigest()
        if not cache.add("guest-phone:" + key, True, timeout=600):
            raise ValidationError("Matching submission detected. Check delivery before retrying.")
        try:
            response = requests.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{account}/Messages.json",
                data=payload, auth=(account, secret), timeout=10, allow_redirects=False,
            )
            if 400 <= response.status_code < 500:
                return "rejected"
            if response.status_code != 201:
                return "unknown"
            row = response.json()
        except (requests.RequestException, ValueError):
            return "unknown"
        if (not isinstance(row, dict) or row.get("account_sid") != account
                or not re.fullmatch(r"(SM|MM)[a-fA-F0-9]{32}", str(row.get("sid")))
                or row.get("to") != payload["To"] or row.get("from") != payload["From"]
                or row.get("direction") != "outbound-api"):
            return "unknown"
        if row.get("status") in ("failed", "undelivered", "canceled"):
            return "rejected"
        if row.get("status") in ("accepted", "queued", "sending", "sent", "delivered", "read"):
            return "accepted"
        return "unknown"


class ConfirmationNotices:
    pending = (BookingStatus.NEW, BookingStatus.REVIEWING, BookingStatus.QUOTED)

    @staticmethod
    def history(profile_id):
        if not profile_id:
            return
        labels = {"waiting": "Waiting for confirmation", "sending": "Submitting",
                  "accepted": "Provider accepted; delivery unconfirmed",
                  "unknown": "Outcome unknown; check before retrying",
                  "skipped": "Skipped", "rejected": "Provider rejected"}
        rows = ReservationNotice.objects.filter(reservation__customer_profile_id=profile_id).defer("body")
        for row in rows:
            yield (row.updated_at, f"notice-{row.pk}", row.reservation_id,
                   f"Reservation #{row.reservation_id} · {row.get_channel_display()} · "
                   f"{labels.get(row.status, 'Unknown')}")

    @staticmethod
    def identity(stay, phone):
        fields = (stay.pk, stay.customer_profile_id, stay.item_id, stay.check_in.isoformat(),
                  stay.check_out.isoformat(), stay.guests, stay.email, stay.guest_name, phone)
        return salted_hmac("guest-confirmation", json.dumps(fields), algorithm="sha256").hexdigest()

    @staticmethod
    def eligible(stay, phone):
        return (phone and stay.item_id and not stay.is_admin_test and not stay.is_blacklist_flagged
                and not stay.canceled_at and stay.check_in >= timezone.localdate()
                and re.sub(r"[ ().-]", "", stay.phone) == phone)

    @classmethod
    def options(cls, profile, phone):
        if not phone:
            return []
        return [{"id": stay.pk, "label": f"#{stay.pk} · {stay.item.business_display_name} · {stay.check_in}",
                 "binding": cls.identity(stay, phone)}
                for stay in profile.booking_inquiries.filter(status__in=cls.pending).select_related("item")
                if cls.eligible(stay, phone)]

    @classmethod
    @transaction.atomic
    def schedule(cls, profile, phone, payload, actor):
        channel, body = payload["channel"], payload["body"]
        if not GuestDelivery.binding(channel):
            raise ValidationError("Customer delivery is disabled. Nothing scheduled.")
        GuestDelivery.validate_body(channel, body)
        selected = next((s for s in cls.options(profile, phone)
                         if s["binding"] == payload.get("reservation_binding")), None)
        if not selected:
            raise ValidationError("Reservation changed or ineligible. Review it again.")
        notice, created = ReservationNotice.objects.get_or_create(
            reservation_id=selected["id"], channel=channel,
            defaults={"binding": selected["binding"], "approved_by": actor, "body": body})
        if not created:
            raise ValidationError("This channel already has a confirmation notice for this reservation.")
        ReservationMessage.objects.create(reservation_id=selected["id"], customer=profile,
                                          notice=notice, channel=channel, body=body, outcome="waiting")

    @classmethod
    def drain(cls):
        from .guest_services import GuestMessageService, GuestService

        notices = ReservationNotice.objects
        now = timezone.now()
        notices.filter(status="sending", updated_at__lt=now-timedelta(minutes=5)).update(
            status="unknown", body="", updated_at=now)
        waiting = notices.filter(status="waiting")
        waiting.filter(reservation__status__in=(BookingStatus.CANCELED, BookingStatus.DECLINED)).update(
            status="skipped", body="", updated_at=now)
        waiting.filter(reservation__check_in__lt=timezone.localdate()).update(status="skipped", body="", updated_at=now)
        candidates = waiting.filter(reservation__status=BookingStatus.CONFIRMED).order_by("pk")
        for pk in list(candidates.values_list("pk", flat=True)[:100]):
            if not waiting.filter(pk=pk).update(status="sending", updated_at=timezone.now()):
                continue
            row = notices.select_related("reservation", "approved_by").filter(pk=pk).first()
            if not row:
                continue
            stay = row.reservation
            outcome = "skipped"
            if stay.customer_profile_id and stay.status == BookingStatus.CONFIRMED:
                guest = GuestService().get_guest(stay.customer_profile_id)
                phone = GuestMessageService.mobile_target(guest, row.approved_by)
                if (guest.profile.pk == stay.customer_profile_id and cls.eligible(stay, phone)
                        and cls.identity(stay, phone) == row.binding
                        and GuestDelivery.binding(row.channel)):
                    try:
                        outcome = GuestDelivery.submit(row.channel, phone, row.body, reservation_id=stay.pk)
                    except ValidationError:
                        outcome = "skipped"
            notices.filter(pk=pk, status="sending").update(status=outcome, body="", updated_at=timezone.now())
