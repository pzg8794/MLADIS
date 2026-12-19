"""Manual trial-only qualification. Never reads booking records or drains the outbox."""
import getpass
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from bookings.operator_alerts import PHONE


class Trial:
    def __init__(self, sid, token, office):
        if not (re.fullmatch("AC[a-fA-F0-9]{32}", sid) and re.fullmatch("[a-fA-F0-9]{32}", token)
                and PHONE.fullmatch(office)):
            raise CommandError("Invalid trial binding")
        self.account = f"https://api.twilio.com/2010-04-01/Accounts/{sid}"
        self.auth = (sid, token)
        self.office = office

    def request(self, path, data=None):
        try:
            response = requests.request("GET" if data is None else "POST", self.account + path,
                                        data=data, auth=self.auth, timeout=12, allow_redirects=False)
            obj = response.json()
            if response.status_code not in (200, 201):
                code = str(obj.get("code"))
                raise CommandError(f"HTTP {response.status_code}, Twilio code {code if code.isdigit() else 'unknown'}")
            return obj
        except (requests.RequestException, ValueError):
            raise CommandError("Unknown outcome. Inspect logs before retrying.") from None

    def send(self, channel, sender="", template=""):
        account = self.request(".json")
        if (account.get("type") != "Trial" or account.get("status") != "active"
                or account.get("sid") != self.auth[0]):
            raise CommandError("Active Trial required")
        if channel == "sms" and PHONE.fullmatch(sender):
            payload = {"From": sender, "To": self.office, "Body": "sms_customer_support"}
        elif channel == "whatsapp" and PHONE.fullmatch(sender) and re.fullmatch("HX[a-fA-F0-9]{32}",template):
            payload = {"From":"whatsapp:"+sender, "To":"whatsapp:"+self.office, "ContentSid":template}
        else:
            raise CommandError("Use the trial sender and, for WhatsApp, the trial template SID")
        row = self.request("/Messages.json", payload)
        return self.check_delivery(row.get("sid"), payload["From"])

    def check_delivery(self, sid, sender):
        if not isinstance(sid, str) or not re.fullmatch(r"(?:SM|MM)[a-fA-F0-9]{32}", sid):
            raise CommandError("No message ID. Inspect logs before retrying.")
        destination = ("whatsapp:" if sender.startswith("whatsapp:") else "") + self.office
        for _ in range(15):
            row = self.request(f"/Messages/{sid}.json")
            if (row.get("sid") != sid or row.get("account_sid") != self.auth[0]
                    or row.get("to") != destination or not row.get("direction","").startswith("outbound")
                    or row.get("from") != sender):
                raise CommandError("Message identity mismatch")
            if row.get("status") in ("read","delivered"):
                return row["status"]
            if row.get("status") in ("failed","undelivered","canceled"):
                raise CommandError("Not delivered: "+str(row.get("error_code")))
            time.sleep(2)
        raise CommandError("Delivery pending. Check logs, do not resend.")


class Command(BaseCommand):
    help = "Send one trial template to the private office contact and check delivery."

    def add_arguments(self, parser):
        parser.add_argument("channel", choices=("sms","whatsapp"))
        parser.add_argument("--sender", default="")
        parser.add_argument("--template", default="")

    def handle(self, channel, sender, template, **kwargs):
        if not settings.DEBUG or os.getenv("MLADIS_ALLOW_PAID_NOTICES") != "no":
            raise CommandError("Local trial mode only")
        path = Path.home()/".mladis-notifications"/"contact.json"
        if path.is_symlink() or path.stat().st_mode & 0o077:
            raise CommandError("Private contact file required")
        office = json.loads(path.read_text())["phone"]
        token = getpass.getpass("Trial token: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
        trial = Trial(os.environ.get("TWILIO_ACCOUNT_SID",""),token,office)
        self.stdout.write(channel+": "+trial.send(channel,sender,template))
