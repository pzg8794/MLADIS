import base64
import os
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.utils import timezone
from requests import Response

from .models import BookingInquiry, OperatorDelivery, OperatorNotice, OperatorDevice, OperatorPreferences
from .operator_alerts import OperatorAlerts, public_key


class OperatorAlertTests(TestCase):
    url = "/api/ops/inbox/?preferences=1"

    def setUp(self):
        self.user = get_user_model().objects.create_user("ops", is_staff=True)
        self.client.force_login(self.user)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        key = Path(tmp.name) / "test.pem"
        private = ec.generate_private_key(ec.SECP256R1())
        key.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                              serialization.NoEncryption()))
        key.chmod(0o600)
        env = patch.dict(os.environ, MLADIS_PUSH_KEY=str(key), MLADIS_ALLOW_PAID_NOTICES="no")
        env.start()
        self.addCleanup(env.stop)
        raw = private.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.subscription = {"endpoint": "https://fcm.googleapis.com/test-only",
                             "keys": {"p256dh": base64.urlsafe_b64encode(raw).decode().rstrip("="),
                                      "auth": base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip("=")}}

    def post(self, action, **payload):
        return self.client.post(self.url, dict(action=action, **payload), content_type="application/json")

    def test_reminder_once(self):
        OperatorPreferences.objects.create(user=self.user, reminder=15, topics=["system"], titles={"system":"Ops"})
        OperatorAlerts.publish("fixture", "system", "Email failed")
        self.assertEqual(OperatorNotice.objects.get().title, "Ops: Email failed")
        OperatorNotice.objects.update(created_at=timezone.now()-timedelta(minutes=16))
        OperatorAlerts.remind()
        OperatorAlerts.remind()
        self.assertEqual(OperatorNotice.objects.count(), 2)

    def test_isolation(self):
        self.assertEqual(Client().get(self.url).status_code, 403)
        self.assertEqual(self.post("test").json()["unread"], 1)
        other = get_user_model().objects.create_user("other", is_staff=True)
        self.client.force_login(other)
        self.assertEqual(self.post("read", id="all").json()["unread"], 0)
        self.assertIsNone(OperatorNotice.objects.get().read_at)
        other.is_staff = False
        other.save()
        self.assertEqual(self.post("test").status_code, 403)

    def test_commit_and_duplicate(self):
        today = timezone.localdate()
        with self.captureOnCommitCallbacks(execute=True):
            for test in (True, False):
                inquiry = BookingInquiry.objects.create(guest_name="Private", email="test@example.invalid",
                    check_in=today, check_out=today+timedelta(days=1), is_admin_test=test)
                OperatorAlerts.schedule(inquiry, True)
        self.assertEqual(OperatorNotice.objects.count(), 1)
        self.assertNotIn("Private", OperatorNotice.objects.get().title)

    def test_preferences(self):
        pref = self.client.get(self.url).json()["preferences"]
        self.assertEqual(self.post("preferences", preferences={**pref, "sms": True}).status_code, 400)
        self.assertEqual(self.post("preferences", preferences={**pref, "zone": "Bad"}).status_code, 400)
        self.assertEqual(self.post("preferences", preferences={**pref, "inbox": False}).status_code, 200)
        self.assertEqual(self.post("preferences", preferences=pref).status_code, 409)
        self.assertEqual(self.post("test").status_code, 400)

    def test_endpoint_restriction(self):
        self.subscription["endpoint"] = "https://example.invalid/example"
        self.assertEqual(self.post("subscribe", subscription=self.subscription, key=public_key()).status_code, 400)
        self.assertFalse(OperatorDevice.objects.exists())

    @patch("requests.Session.send")
    def test_push_encryption_and_expiry(self, send):
        self.assertEqual(self.post("subscribe", subscription=self.subscription, key=public_key()).status_code, 200)
        self.post("test")
        response = Response()
        send.return_value = response
        response.status_code = 201
        response._content = b""
        row = OperatorDelivery.objects.get()
        OperatorAlerts.dispatch(row)
        OperatorAlerts.dispatch(row)
        send.assert_called_once()
        request = send.call_args.args[0]
        self.assertNotIn(b"Test notification", request.body)
        self.assertIn("Authorization", request.headers)
        self.assertFalse(send.call_args.kwargs["allow_redirects"])
        self.assertEqual(OperatorDelivery.objects.get().status, "accepted")
        self.post("test")
        response.status_code = 410
        OperatorAlerts.dispatch(OperatorDelivery.objects.get(status="queued"))
        self.assertFalse(OperatorDevice.objects.exists())

    def test_quiet_hours_and_revocation(self):
        self.post("subscribe", subscription=self.subscription, key=public_key())
        self.post("test")
        row = OperatorDelivery.objects.get()
        pref = OperatorPreferences(user=self.user, quiet=True, zone="UTC")
        self.assertTrue(OperatorAlerts.quiet(pref, timezone.now().replace(hour=23)))
        self.assertFalse(OperatorAlerts.quiet(pref, timezone.now().replace(hour=7)))
        with patch.object(OperatorAlerts, "quiet", return_value=True):
            self.assertEqual(OperatorAlerts.dispatch(row), 0)
        self.post("disconnectAll")
        OperatorAlerts.dispatch(row)
        row.refresh_from_db()
        self.assertEqual(row.status, "skipped")

    @patch("bookings.operator_alerts.requests.post")
    def test_phone_approval_template_and_failure(self, send):
        env = {"MLADIS_ALLOW_PAID_NOTICES":"yes", "TWILIO_ACCOUNT_SID":"AC"+"a"*32,
               "TWILIO_AUTH_TOKEN":"fixture", "TWILIO_SMS_FROM":"+15550100001",
               "TWILIO_WHATSAPP_FROM":"+15550100002", "TWILIO_WHATSAPP_CONTENT_SID":"HX"+"b"*32,
               f"MLADIS_ALERT_PHONE_{self.user.pk}":"+15550100003"}
        with patch.dict(os.environ, env):
            OperatorPreferences.objects.create(user=self.user, sms=True, whatsapp=True, topics=["system"])
            self.post("test")
            self.assertFalse(OperatorDelivery.objects.exists())
            OperatorAlerts.publish("fixture", "system", "Email failed")
            send.return_value.status_code = 201
            OperatorAlerts.dispatch(OperatorDelivery.objects.get(channel="sms"))
            self.assertIn("Body", send.call_args.kwargs["data"])
            send.side_effect = TimeoutError()
            row = OperatorDelivery.objects.get(channel="whatsapp")
            OperatorAlerts.dispatch(row)
            OperatorAlerts.dispatch(row)
            self.assertIn("ContentSid", send.call_args.kwargs["data"])
            self.assertEqual(send.call_count, 2)
            row.refresh_from_db()
            self.assertEqual(row.status, "uncertain")

    def test_team_policy_and_escalation(self):
        from .operator_routing import Routing
        other = get_user_model().objects.create_user("desk", is_staff=True)
        version, policy = Routing.current()
        policy["groups"] = {"desk":[other.pk], "lead":[self.user.pk]}
        policy["routes"]["reservations"] = "desk"
        policy["levels"] = [{"minutes":10,"group":"lead"},{"minutes":20,"group":"lead"}]
        policy["templates"]["inbox"] = "Desk: {event}"
        save = lambda: self.post("routing", version=version, policy=policy)
        self.assertEqual(save().status_code,403)
        self.user.is_superuser = True
        self.user.save()
        policy["templates"]["push"] = "{private}"
        self.assertEqual(save().status_code,400)
        policy["templates"]["push"] = "{topic}"
        with patch("django.utils.timezone.now",return_value=timezone.now()-timedelta(minutes=16)):
            self.assertEqual(save().status_code,200)
            self.assertEqual(save().status_code,409)
            OperatorAlerts.publish("reservations:1:New","reservations","New")
        first = OperatorNotice.objects.get()
        self.assertEqual((first.user_id,first.title),(other.pk,"Desk: New"))
        Routing.escalate()
        Routing.escalate()
        self.assertEqual(OperatorNotice.objects.count(),2)
        alert = OperatorNotice.objects.get(user=self.user)
        self.assertEqual(self.post("read",id=alert.pk).status_code,200)
        with patch("django.utils.timezone.now",return_value=timezone.now()+timedelta(minutes=30)):
            Routing.escalate()
        self.assertEqual(OperatorNotice.objects.count(),2)
        summary = self.client.get(self.url+"&days=30").json()["analytics"]
        self.assertEqual((summary["escalations"],summary["read"],summary["days"]),(1,1,30))

    def test_receipt_bound_to_user_and_delivery(self):
        from django.core import signing
        self.subscription["keys"]["auth"] += "=="
        self.assertEqual(self.post("subscribe",subscription=self.subscription,key=public_key()).status_code,200)
        self.post("test")
        OperatorDelivery.objects.update(status="accepted")
        row = OperatorDelivery.objects.get()
        receipt = signing.dumps(row.pk,salt="mladis.display")
        self.assertEqual(self.post("displayed",receipt="invalid").status_code,400)
        self.client.force_login(get_user_model().objects.create_user("staff",is_staff=True))
        self.post("displayed",receipt=receipt)
        row.refresh_from_db()
        self.assertEqual(row.status,"accepted")
        self.client.force_login(self.user)
        for _ in range(2):
            self.assertEqual(self.post("displayed",receipt=receipt).status_code,200)
        self.assertEqual(OperatorDelivery.objects.get().status,"displayed")

    @patch("bookings.operator_whatsapp.requests.post")
    def test_staff_initiated_free_whatsapp_only(self, send):
        import hashlib
        import hmac
        import json
        from django.core.management import call_command
        url = "/api/ops/inbox/whatsapp/"
        env = {"MLADIS_WA_PHONE_ID":"123","MLADIS_WA_BUSINESS_ID":"456","MLADIS_WA_VERSION":"v23.0",
               "MLADIS_WA_FROM":"+15550100001","MLADIS_WA_TOKEN":"fixture","MLADIS_WA_VERIFY":"challenge",
               "MLADIS_WA_SECRET":"synthetic",f"MLADIS_ALERT_PHONE_{self.user.pk}":"+15550100002"}
        message = {"type":"text","text":{"body":"STATUS"},"from":"15550100002","id":"synthetic",
                   "timestamp":str(int(timezone.now().timestamp()))}
        def notify(values, secret=b"synthetic"):
            value = {"metadata":{"phone_number_id":"123"},**values}
            body = json.dumps({"object":"whatsapp_business_account","entry":[{"id":"456","changes":[
                {"field":"messages","value":value}]}]}).encode()
            return Client(enforce_csrf_checks=True).post(url,body,content_type="application/json",
                HTTP_X_HUB_SIGNATURE_256="sha256="+hmac.new(secret,body,hashlib.sha256).hexdigest())
        with patch.dict(os.environ,env):
            self.assertEqual(self.client.get(url,{"hub.mode":"subscribe","hub.verify_token":"challenge",
                                                  "hub.challenge":"1234"}).content,b"1234")
            self.assertEqual(notify({"messages":[message]},b"wrong").status_code,403)
            notify({"messages":[message]})
            self.assertFalse(OperatorDelivery.objects.exists())
            result = self.client.get(self.url).json()
            self.assertTrue(result["channels"]["serviceReplies"])
            pref = result["preferences"]
            pref["whatsapp"] = True
            self.assertEqual(self.post("preferences",preferences=pref).status_code,200)
            OperatorAlerts.publish("sample","reservations","Private title")
            notify({"metadata":{"phone_number_id":"124"},"messages":[message]})
            for change in ({"timestamp":"1"},{"from":"15550100003"},{"text":{"body":"ordinary message"}}):
                notify({"messages":[{**message,**change}]})
            self.assertFalse(OperatorDelivery.objects.exists())
            for _ in range(2):
                self.assertEqual(notify({"messages":[message]}).status_code,200)
            row = OperatorDelivery.objects.get()
            send.return_value.status_code = 200
            send.return_value.json.return_value = {"messages":[{"id":"test"}]}
            with patch.object(OperatorAlerts,"quiet",return_value=True):
                self.assertEqual(OperatorAlerts.dispatch(row),0)
            call_command("dispatch_operator_alerts")
            call_command("dispatch_operator_alerts")
            send.assert_called_once()
            payload = send.call_args.kwargs["json"]
            self.assertEqual(payload["type"],"text")
            self.assertEqual(payload["text"]["body"],"MLADIS: 1 unread staff alerts.")
            self.assertEqual(payload["to"],message["from"])
            for status,recipient,expected in (("delivered","15550100003","accepted"),
                    ("delivered",message["from"],"delivered"),("read",message["from"],"read"),
                    ("delivered",message["from"],"read")):
                notify({"statuses":[{"status":status,"recipient_id":recipient,
                        "biz_opaque_callback_data":payload["biz_opaque_callback_data"]}]})
                row.refresh_from_db()
                self.assertEqual(row.status,expected)
            notify({"messages":[{**message,"id":"another"}]})
            stale = OperatorDelivery.objects.get(status="queued")
            OperatorNotice.objects.filter(pk=stale.notice_id).update(created_at=timezone.now()-timedelta(minutes=15))
            call_command("dispatch_operator_alerts")
            stale.refresh_from_db()
            self.assertEqual(stale.status,"skipped")
            send.assert_called_once()


class TrialDeliveryTests(TestCase):
    @patch("bookings.management.commands.verify_trial_delivery.Trial.request")
    def test_only_trial_messages_for_office(self, request):
        from django.core.management.base import CommandError
        from .management.commands.verify_trial_delivery import Trial
        sid = "AC"+"a"*32
        office = "+15550100001"
        trial = Trial(sid, "b"*32, office)
        account = {"sid":sid, "type":"Trial", "status":"active"}
        request.return_value = {**account,"type":"Full"}
        with self.assertRaises(CommandError):
            trial.send("sms")
        request.assert_called_once_with(".json")
        request.return_value = account
        request.reset_mock()
        with self.assertRaises(CommandError):
            trial.send("sms")
        request.assert_called_once_with(".json")
        for channel in ("sms","whatsapp"):
            request.reset_mock()
            prefix = "whatsapp:" if channel == "whatsapp" else ""
            sender = "+15550100002"
            row = {"sid":("MM" if prefix else "SM")+"c"*32, "account_sid":sid, "to":prefix+office,
                   "from":prefix+sender,"direction":"outbound-api","status":"delivered"}
            request.side_effect = [account,row,{**row,"status":"queued"},row]
            with patch("time.sleep"):
                self.assertEqual(trial.send(channel,sender,"HX"+"a"*32),"delivered")
            self.assertEqual(request.call_count,4)
            payload = request.call_args_list[1].args[1]
            self.assertEqual(payload["To"],prefix+office)
            self.assertEqual(payload["From"],prefix+sender)
            self.assertEqual(set(payload),{"To","From","ContentSid" if prefix else "Body"})
            request.side_effect = [account,row,{**row,"from":"+15550100004"}]
            with self.assertRaises(CommandError):
                trial.send(channel,sender,"HX"+"a"*32)
            request.side_effect = [account,row,{**row,"to":"+15550100004"}]
            with self.assertRaises(CommandError):
                trial.send(channel,sender,"HX"+"a"*32)

    @patch("bookings.management.commands.verify_trial_delivery.Trial.request")
    def test_recheck_existing_whatsapp_receipt_without_resending(self, request):
        from django.core.management.base import CommandError
        from .management.commands.verify_trial_delivery import Trial
        trial = Trial("AC"+"a"*32, "b"*32, "+15550100001")
        sender = "whatsapp:+15550100002"
        for invalid in (None, "MM", "AC"+"a"*32, "../Messages"):
            with self.assertRaises(CommandError):
                trial.check_delivery(invalid, sender)
        request.assert_not_called()
        sid = "MM"+"a"*32
        request.return_value = {"sid": sid, "account_sid": trial.auth[0], "from": sender,
                                "to": "whatsapp:"+trial.office, "direction": "outbound-api", "status": "read"}
        self.assertEqual(trial.check_delivery(sid, sender), "read")
        request.assert_called_once_with(f"/Messages/{sid}.json")
