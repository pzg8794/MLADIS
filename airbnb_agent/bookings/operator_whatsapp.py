"""Opt-in WhatsApp service replies only. Never initiate a conversation or use templates."""
import hashlib
import hmac
import json
import os
import re
from datetime import timedelta

import requests
from django.core import signing
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import OperatorDelivery, OperatorNotice, OperatorPreferences


class ServiceReplies:
    salt = "ops.whatsapp.status"
    channel = "wa_reply"

    @staticmethod
    def config():
        config = {k: os.getenv("MLADIS_WA_" + k, "") for k in
                  ("PHONE_ID", "BUSINESS_ID", "VERSION", "TOKEN", "VERIFY", "SECRET", "FROM")}
        if (not all(config.values()) or os.getenv("MLADIS_ALLOW_PAID_NOTICES") == "yes"
                or not re.fullmatch(r"v[0-9]+\.0", config["VERSION"])
                or not all(re.fullmatch("[0-9]+", config[k]) for k in ("PHONE_ID", "BUSINESS_ID"))
                or not re.fullmatch(r"\+[1-9][0-9]{7,14}", config["FROM"])):
            return None
        return config

    @staticmethod
    def recipient(pk, config):
        phone = os.getenv(f"MLADIS_ALERT_PHONE_{pk}", "")
        if (config and re.fullmatch(r"\+[1-9][0-9]{7,14}", phone) and phone != config["FROM"]
                and sum(v == phone for k,v in os.environ.items() if k.startswith("MLADIS_ALERT_PHONE_")) == 1):
            return phone
        return None

    @staticmethod
    def digest(value):
        return hashlib.sha256(value.encode()).hexdigest()

    @classmethod
    def target(cls, config, phone):
        return cls.digest(":".join([config["BUSINESS_ID"], config["PHONE_ID"], config["FROM"], phone]))

    @classmethod
    def queue(cls, config, message):
        if (message.get("type") != "text" or message["text"]["body"].strip().upper() != "STATUS"
                or not message.get("id") or not 0 <= timezone.now().timestamp()-int(message["timestamp"]) <= 300):
            return
        phone = "+" + message["from"]
        for pref in OperatorPreferences.objects.filter(whatsapp=True, user__is_staff=True, user__is_active=True):
            if cls.recipient(pref.user_id, config) != phone:
                continue
            with transaction.atomic():
                notice, created = OperatorNotice.objects.get_or_create(
                    event="wa_status:"+cls.digest(message["id"]), user_id=pref.user_id,
                    defaults={"visible":False,"topic":"system","title":"WhatsApp status request"})
                if created:
                    OperatorDelivery.objects.create(notice=notice,channel=cls.channel,target=cls.target(config,phone))
            return

    @classmethod
    def send(cls, row, pref):
        config = cls.config()
        phone = cls.recipient(pref.user_id,config)
        if (not phone or not pref.whatsapp or not row.notice.event.startswith("wa_status:")
                or row.target != cls.target(config, phone)
                or row.notice.created_at < timezone.now()-timedelta(minutes=10)):
            return "skipped"
        unread = OperatorNotice.objects.filter(user_id=pref.user_id,visible=True,read_at=None).count()
        response = requests.post(
            f"https://graph.facebook.com/{config['VERSION']}/{config['PHONE_ID']}/messages",
            headers={"Authorization":"Bearer "+config["TOKEN"]},
            json={"messaging_product":"whatsapp","to":phone[1:],"type":"text",
                  "text":{"body":f"MLADIS: {unread} unread staff alerts."},
                  "biz_opaque_callback_data":signing.dumps(row.pk,salt=cls.salt)},
            timeout=8,allow_redirects=False)
        if not 200 <= response.status_code < 300:
            return "failed" if 400 <= response.status_code < 500 else "uncertain"
        return "accepted" if response.json()["messages"][0]["id"] else "uncertain"

    @classmethod
    def receipt(cls, config, item):
        status = item.get("status")
        allowed = ["sending","accepted","uncertain"]
        if status not in ("read","delivered","failed") or not item.get("biz_opaque_callback_data"):
            return
        if status == "read":
            allowed.append("delivered")
        try:
            pk = signing.loads(item["biz_opaque_callback_data"], salt=cls.salt,max_age=7*86400)
        except signing.BadSignature:
            return
        OperatorDelivery.objects.filter(pk=pk,channel=cls.channel,status__in=allowed,
            target=cls.target(config,"+"+item["recipient_id"])).update(status=status,updated_at=timezone.now())


@csrf_exempt
@require_http_methods(["GET","POST"])
def whatsapp_callback(request):
    # Provider callback only. No browser session can authorize a message.
    config = ServiceReplies.config()
    if not config:
        return HttpResponse(status=404)
    if request.method == "GET":
        if (request.GET.get("hub.mode") == "subscribe"
                and hmac.compare_digest(request.GET.get("hub.verify_token","").encode(),config["VERIFY"].encode())
                and request.GET.get("hub.challenge","").isdigit()):
            return HttpResponse(request.GET["hub.challenge"],content_type="text/plain")
        return HttpResponse(status=403)
    if len(request.body)>262144:
        return HttpResponse(status=413)
    signature = "sha256="+hmac.new(config["SECRET"].encode(),request.body,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature.encode(),request.headers.get("X-Hub-Signature-256","").encode()):
        return HttpResponse(status=403)
    try:
        payload = json.loads(request.body)
        if payload["object"] != "whatsapp_business_account":
            return HttpResponse(status=400)
        for entry in payload["entry"]:
            if entry["id"] != config["BUSINESS_ID"]:
                continue
            for change in entry["changes"]:
                if change["field"] != "messages":
                    continue
                value = change["value"]
                if value["metadata"]["phone_number_id"] != config["PHONE_ID"]:
                    continue
                for message in value.get("messages",[]):
                    ServiceReplies.queue(config,message)
                for item in value.get("statuses",[]):
                    ServiceReplies.receipt(config,item)
    except (KeyError,TypeError,AttributeError,ValueError,OverflowError):
        return HttpResponse(status=400)
    return HttpResponse(status=200)
