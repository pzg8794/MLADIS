import json
import re
from django.conf import settings
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from datetime import timedelta, time
from pathlib import Path
from uuid import uuid4
from zoneinfo import available_timezones

from django.core import signing
from django.db import transaction
from django.middleware.csrf import get_token
from .operator_routing import Routing
from .operator_whatsapp import ServiceReplies
from django.db.models import Count
from django.http import JsonResponse, FileResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache

from .models import OperatorPreferences, OperatorDevice, OperatorNotice, OperatorDelivery, OperatorManualChannels
from .operator_alerts import OperatorAlerts, ROUTES, public_key, validate_subscription, fingerprint, phone_binding


def worker_script(request):
    return FileResponse((Path(__file__).parent / "operator_push.js").open("rb"),
                        content_type="application/javascript", headers={"Cache-Control": "no-cache"})


@method_decorator(never_cache, name="dispatch")
class OperatorInbox(View):
    @staticmethod
    def office_contact():
        if not getattr(settings, "RUNNING_TESTS", False):
            try:
                contact = json.loads((Path.home()/".mladis-notifications"/"contact.json").read_text())
                validate_email(contact["email"])
                if re.fullmatch(r"\+[1-9][0-9]{7,14}", contact["phone"]):
                    return {"phone": contact["phone"], "email": contact["email"]}
            except (OSError, ValueError, KeyError, TypeError, ValidationError):
                pass
        return None

    @staticmethod
    def drafts(user):
        return OperatorDelivery.objects.filter(notice__user=user, target="office",
            channel__in=("manual_sms", "manual_whatsapp"), status="draft")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_active or not request.user.is_staff:
            return JsonResponse({"error": "Staff only."}, status=403)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        user = request.user
        notices = OperatorNotice.objects.filter(user=user, visible=True)
        result = {"unread": notices.filter(read_at=None).count(),
                  "items": [{"id": n.pk, "title": n.title, "created": n.created_at,
                             "read": bool(n.read_at), "href": ROUTES[n.topic]} for n in notices[:30]]}
        if request.GET.get("receipt") == "1":
            return JsonResponse({"csrf": get_token(request)})
        if request.GET.get("preferences") == "1":
            if contact := self.office_contact():
                result["contact"] = contact
            days = int(request.GET.get("days", "7")) if request.GET.get("days") in ("1", "7", "30") else 7
            if user.has_perm("bookings.change_sitesettings"):
                version, policy = Routing.current()
                result["routing"] = {"version": version, "policy": policy, "members": [
                    {"id": member.pk, "name": member.get_full_name() or member.get_username()}
                    for member in Routing.staff().order_by("pk")]}
            recent = notices.filter(created_at__gte=timezone.now()-timedelta(days=days))
            result["analytics"] = {"days":days, "inbox":recent.count(), "read":recent.exclude(read_at=None).count(),
                "escalations":recent.filter(event__startswith="escalate:").count(),
                "topics":list(recent.values("topic").annotate(count=Count("id")).order_by("topic"))}

            pref = OperatorAlerts.preferences(user)
            manual = OperatorManualChannels.selected(pref)
            queue = self.drafts(user)
            policy = Routing.current()[1]
            result["drafts"] = {
                "count": queue.count(),
                "items": [{"id": row.pk, "channel": row.channel[7:], "created": row.notice.created_at,
                           "topic": row.notice.topic,
                           "body": OperatorAlerts.external_title(row.notice, row.channel[7:])}
                          for row in queue.select_related("notice").order_by("pk")[:10]],
                "preview": {key: Routing.render(policy, key, "reservations", "Reservation: Confirmed")
                            for key in manual},
            }
            deliveries = OperatorDelivery.objects.filter(notice__user=user,
                                                          notice__created_at__gte=timezone.now()-timedelta(days=days))
            result["preferences"] = {
                "inbox": pref.inbox, "sms": pref.sms, "whatsapp": pref.whatsapp, "topics": pref.topics,
                "manual": manual,
                "quiet": pref.quiet, "start": pref.start.strftime("%H:%M"), "end": pref.end.strftime("%H:%M"),
                "titles": pref.titles, "reminder": pref.reminder, "zone": pref.zone, "revision": pref.revision,
            }
            result["channels"] = {
                "zones": sorted(available_timezones()), "key": public_key(), "devices": list(OperatorDevice.objects.filter(user=user)
                                                      .values_list("fingerprint", flat=True)),
                "serviceReplies": bool(ServiceReplies.recipient(user.pk,ServiceReplies.config())),
                "sms": bool(phone_binding(user.pk, "sms")), "whatsapp": bool(phone_binding(user.pk, "whatsapp")),
                "delivery": list(deliveries.values("status", "channel").annotate(count=Count("id"))),
            }
        return JsonResponse(result)

    @transaction.atomic
    def post(self, request):
        user = request.user
        if request.content_type != "application/json" or len(request.body) > 8192:
            return JsonResponse({"error": "Invalid request."}, status=400)
        try:
            data = json.loads(request.body)
            action = data["action"]
            if action == "routing":
                if not user.has_perm("bookings.change_sitesettings"):
                    return JsonResponse({"error": "Site settings permission required."}, status=403)
                if not Routing.save(user, data["version"], data["policy"]):
                    return JsonResponse({"error": "Routing changed. Reload before saving."}, status=409)
            elif action == "displayed":
                try:
                    identifier = signing.loads(data["receipt"], salt="mladis.display", max_age=3600)
                except signing.BadSignature:
                    return JsonResponse({"error": "Invalid display receipt."}, status=400)
                OperatorDelivery.objects.filter(pk=identifier, channel="push", notice__user=user,
                    status__in=["sending", "accepted", "uncertain"]).update(status="displayed", updated_at=timezone.now())
                return JsonResponse({"ok": True})
            elif action == "read":
                rows = OperatorNotice.objects.filter(user=user, visible=True, read_at=None)
                if data["id"] != "all":
                    rows = rows.filter(pk=int(data["id"]))
                rows.update(read_at=timezone.now())
            elif action in ("markManual", "dismissDraft"):
                if type(data.get("id")) is not int:
                    raise ValueError
                if not self.drafts(user).filter(pk=data["id"]).update(
                        status="self_reported" if action == "markManual" else "dismissed", updated_at=timezone.now()):
                    return JsonResponse({"error": "Draft unavailable. Refresh status."}, status=409)
            elif action == "preferences":
                pref = data["preferences"]
                if not isinstance(pref, dict):
                    raise ValueError
                manual = pref.pop("manual", None)
                if manual is not None and (not isinstance(manual, dict) or set(manual) != {"sms", "whatsapp"}
                                           or any(type(v) is not bool for v in manual.values())):
                    raise ValueError
                if (set(pref) != {"titles", "reminder", "inbox", "sms", "whatsapp", "revision", "quiet", "zone", "start", "end", "topics"}
                        or any(type(pref[k]) is not bool for k in ("inbox", "sms", "whatsapp", "quiet"))
                        or type(pref["revision"]) is not int or pref["zone"] not in available_timezones()
                        or not isinstance(pref["topics"], list) or not set(pref["topics"]) <= ROUTES.keys()
                        or len(pref["topics"]) != len(set(pref["topics"]))):
                    raise ValueError
                titles = pref["titles"]
                if (not isinstance(titles, dict) or not titles.keys() <= ROUTES.keys()
                        or any(not isinstance(t, str) or not t.isprintable() or len(t) > 40 for t in titles.values())
                        or type(pref["reminder"]) is not int or pref["reminder"] not in (0, 15, 30, 60)):
                    raise ValueError
                for field in ("start", "end"):
                    if len(pref[field]) != 5 or time.fromisoformat(pref[field]).isoformat(timespec="minutes") != pref[field]:
                        raise ValueError
                if pref["quiet"] and pref["start"] == pref["end"]:
                    return JsonResponse({"error": "Choose different start and end times."}, status=400)
                for channel in ("sms", "whatsapp"):
                    if channel == "whatsapp" and ServiceReplies.recipient(user.pk,ServiceReplies.config()):
                        continue
                    if pref[channel] and not phone_binding(user.pk, channel):
                        return JsonResponse({"error": "Channel not configured."}, status=400)
                revision = pref.pop("revision")
                preferences, _ = OperatorPreferences.objects.get_or_create(user=user, defaults={"topics": list(ROUTES)})
                if not OperatorPreferences.objects.filter(user=user, revision=revision).update(**pref, revision=revision+1):
                    return JsonResponse({"error": "Preferences changed. Reload before saving."}, status=409)
                if manual is not None:
                    OperatorManualChannels.objects.update_or_create(preferences=preferences, defaults=manual)
            elif action == "subscribe":
                try:
                    subscription = validate_subscription(data["subscription"])
                except (KeyError, ValueError, TypeError, AttributeError):
                    return JsonResponse({"error": "Browser push endpoint or subscription keys not supported."}, status=400)
                if not public_key() or data["key"] != public_key():
                    return JsonResponse({"error": "Server signing key changed."}, status=409)
                device, _ = OperatorDevice.objects.get_or_create(
                    fingerprint=fingerprint(subscription["endpoint"]),
                    defaults={"user": user, "subscription": subscription})
                if device.user_id != user.pk or device.subscription != subscription:
                    return JsonResponse({"error": "Use a separate browser profile for this device."}, status=409)
            elif action == "unsubscribe":
                OperatorDevice.objects.filter(user=user, fingerprint=data["device"]).delete()
            elif action == "disconnectAll":
                OperatorDevice.objects.filter(user=user).delete()
            elif action == "test":
                preferences = OperatorAlerts.preferences(user)
                if not (preferences.inbox or any(OperatorManualChannels.selected(preferences).values())
                        or OperatorDevice.objects.filter(user=user).exists()):
                    return JsonResponse({"error": "Enable a notification channel first."}, status=400)
                OperatorAlerts.publish("test:" + str(uuid4()), "system", "Test notification", recipient=user)
            else:
                raise ValueError
        except (KeyError, ValueError, TypeError, OverflowError):
            return JsonResponse({"error": "Invalid notification settings."}, status=400)
        return self.get(request)
