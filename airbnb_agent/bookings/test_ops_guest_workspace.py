import json
import os
import subprocess
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import AirbnbGuestRecord, BookingInquiry, CustomerProfile, DamageDeposit, Invoice
from .test_reservation_entry import entry_stay
from .test_signin_contracts import TEST_STORAGES
from .guest_delivery import ConfirmationNotices, ReservationNotice
from django.core.management import call_command
from django.core.cache import cache
import requests


def manager():
    staff = get_user_model().objects.create_user(
        "guest-manager", password="Synthetic-Guest-Only-749!", email="staff@example.test", is_staff=True,
    )
    staff.user_permissions.add(*Permission.objects.filter(codename__in=["add_customerprofile", "change_customerprofile", "add_airbnbguestrecord"]))
    return staff


def linked_guest():
    profile = CustomerProfile.objects.create(name="Sample Visitor", email="visitor@example.test")
    stay = entry_stay()
    inquiry = BookingInquiry.objects.create(
        guest_name=profile.name, email=profile.email, customer_profile=profile, item=stay,
        check_in=date(2037, 2, 1), check_out=date(2037, 2, 4), message="Arrival question",
    )
    DamageDeposit.objects.create(inquiry=inquiry, item=stay, email=profile.email, guest_name=profile.name)
    for status in ("draft", "paid"):
        Invoice.objects.create(customer_profile=profile, recipient_email=profile.email, recipient_name=profile.name,
                               status=status, total_cents=12345, invoice_number="QA-" + status)
    return profile


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class GuestWorkspaceTests(TestCase):
    @patch("bookings.guest_gmail.subprocess.run")
    def test_gmail_quota_coalesces_only_confirmed_timestamp_changes(self, copy):
        from .guest_gmail import GuestMailbox

        with TemporaryDirectory() as root, self.settings(MLADIS_GUEST_ROOT=str(Path(root).resolve()),
                                                         RUNNING_TESTS=False):
            box = GuestMailbox()

            def finish(start, ids):
                return box._finish(dict(user=1, mailbox="a"*64, started=start, through=start-1,
                                        queue=[], run="test", expires=start+180,
                                        total=0, seen=ids, pending={}, held=[]))

            first = finish(7201, ["private"])
            self.assertTrue(first["mirrored"])
            self.assertEqual(Path(copy.call_args.args[0][2]).name, "gmail-progress.json")
            self.assertNotIn("private", (box.folder / "gmail-progress.json").read_text())
            self.assertTrue(finish(7201, ["private"])["mirrored"])
            later = finish(7202, ["private"])
            self.assertFalse(later["mirrored"])
            self.assertTrue(later["deferred"])
            self.assertNotEqual(first["checkpoint"], later["checkpoint"])
            self.assertEqual(json.loads(box.file.read_bytes())["through"], 7202)
            self.assertEqual(copy.call_count, 1)
            copy.side_effect = subprocess.TimeoutExpired("rclone", 15)
            self.assertFalse(finish(7203, ["changed"])["mirrored"])
            copy.side_effect = None
            self.assertTrue(finish(7204, ["changed"])["mirrored"])
            self.assertTrue(finish(10800, ["changed"])["mirrored"])
            self.assertEqual(copy.call_count, 4)

    def test_gmail_resume_lock_binding_and_incremental_hold(self):
        def send(step, status=200, **fields):
            payload = {"step": step, "mailbox": "a" * 64, **fields}
            response = self.client.post(self.url + "?editor=airbnb", dict(action="gmail", scan=json.dumps(payload)))
            self.assertEqual(response.status_code, status)
            return response.context["gmail_result"] if step == "finish" else response.json()

        with TemporaryDirectory() as root, self.settings(MLADIS_GUEST_ROOT=str(Path(root).resolve())):
            first = send("start")
            self.assertEqual(first["after"], 0)
            send("start", 409)
            send("list", run=first["run"], ids=[str(n) for n in range(11)])
            batch = [dict(id=str(i), result=None) for i in range(10)]
            batch[0]["result"] = dict(code="HM12345678", row=dict(confirmation_code="HM12345678",
                guest_name="Only Local", listing_id="123", arrival_label="Mon, Oct 5",
                departure_label="Wed, Oct 7", received="2026-10-01"))
            send("batch", run=first["run"], batch=batch)
            send("batch", 409, run=first["run"], batch=batch)
            send("pause", run=first["run"])
            send("start", 409, mailbox="b"*64)
            resume = send("start")
            self.assertEqual(resume["ids"], ["10"])
            send("list", 409, run=resume["run"], ids=[])
            send("batch", run=resume["run"], batch=[dict(id="10", result=None)])
            complete = send("finish", run=resume["run"])
            self.assertEqual(len(complete["rows"]), 1)
            update = send("start")
            self.assertGreater(update["after"], 0)
            self.assertEqual(send("list", run=update["run"], ids=["0", "11", "11"])["ids"], ["11"])
            send("batch", run=update["run"], batch=[dict(id="11", result=dict(hold=["HM12345678"]))])
            self.assertEqual(send("finish", run=update["run"])["rows"], [])
            path = Path(root) / "prepared"
            summary = (path / "gmail-progress.json").read_text()
            self.assertEqual(json.loads(summary)["checked"], 12)
            self.assertNotIn("HM12345678", summary)
            self.assertNotIn("Only Local", summary)
            self.assertFalse(AirbnbGuestRecord.objects.exists())
            (path / "gmail-private.json").unlink()
            send("start", 409)

    @patch("bookings.calendar_mirror.CalendarAnalytics.project")
    def test_gmail_preview_bound_to_last_completed_scan(self, project):
        item = BookingInquiry.objects.get().item
        item.airbnb_listing_id = "123"
        item.save()
        project.return_value = dict(as_of="2026-12-16", stays=[
            dict(item_id=item.pk, start="2023-03-01", end="2023-03-03", source="paid")])
        url = self.url + "?editor=airbnb"

        def step(action, **kwargs):
            return self.client.post(url, dict(action="gmail", scan=json.dumps(dict(
                mailbox="a" * 64, step=action, **kwargs))))

        with TemporaryDirectory() as root, self.settings(MLADIS_GUEST_ROOT=str(Path(root).resolve())):
            run = step("start").json()["run"]
            step("list", run=run, ids=["a"])
            row = dict(subject="Reservation confirmed - Example One arrives",
                       body="airbnb.com/rooms/123 HM11111111 Check-in Wed March 1, 2023 Check-out Fri March 3, 2023")
            step("batch", run=run, batch=[dict(id="a", result=dict(code="HM11111111", row=row))])
            page = step("finish", run=run)
            fields = dict(action="apply", records=page.context["records"], review=page.context["review"])
            run = step("start").json()["run"]
            self.assertEqual(self.client.post(url, fields).status_code, 422)
            self.assertFalse(AirbnbGuestRecord.objects.exists())
            step("list", run=run, ids=["a"])
            page = step("finish", run=run)
            fields["review"] = page.context["review"]
            self.assertEqual(self.client.post(url, fields).status_code, 302)
            self.assertEqual(self.client.post(url, fields).status_code, 422)
            self.assertEqual(AirbnbGuestRecord.objects.count(), 1)

    def setUp(self):
        self.staff = manager()
        self.client.force_login(self.staff)
        self.url = reverse("bookings:ops-customers")
        self.profile = linked_guest()
        self.api = reverse("bookings:ops-guest-messages-api", args=[self.profile.pk])
        self.fields = dict(name="Sample Editor", email="edited@example.test", preferred_language="en",
                           segment="vip", source="manual", notes="Late arrival #return")
        self.edit = f"{self.url}?editor=edit&customer={self.profile.pk}"

    @patch("bookings.calendar_mirror.CalendarAnalytics.project")
    def test_review_import_no_implicit_merge_or_contact(self, project):
        item = BookingInquiry.objects.get().item
        item.airbnb_listing_id = "123"
        item.save()
        spans = [dict(item_id=item.pk, start=f"2026-03-0{n}", end=f"2026-03-0{n+1}", source="paid")
                 for n in (1, 3)]
        project.return_value = dict(as_of="2026-12-01", stays=spans)
        url = self.url + "?editor=airbnb"
        row = dict(confirmation_code="HM12345678", guest_name="Guest One", listing_id="123",
                   check_in="2026-03-01", check_out="2026-03-02", marketing_consent_status="opted_in")
        row2 = row | dict(confirmation_code="HM33333333", check_in="2026-03-03", check_out="2026-03-04")
        fields = {"records": json.dumps([row, row, row2, {}, row | {"status": "canceled"}])}
        preview = self.client.post(url, fields)
        self.assertEqual(preview.context["preview"]["ready"], 2)
        self.assertFalse(AirbnbGuestRecord.objects.exists())
        apply = fields | dict(review=preview.context["review"], action="apply")
        self.assertEqual(self.client.post(url, apply | {"review": "wrong"}).status_code, 422)
        project.return_value["stays"] = []
        self.assertEqual(self.client.post(url, apply).status_code, 422)
        project.return_value["stays"] = spans
        self.assertEqual(self.client.post(url, apply).status_code, 302)
        self.assertEqual(self.client.post(url, apply).status_code, 422)
        self.assertEqual(AirbnbGuestRecord.objects.count(), 2)
        self.assertEqual(CustomerProfile.objects.filter(source="airbnb", marketing_consent_status="unknown").count(), 2)
        self.assertEqual(BookingInquiry.objects.count(), 1)
        self.assertFalse(mail.outbox)
        profile = CustomerProfile.objects.filter(source="airbnb").first()
        self.assertContains(self.client.get(self.url, {"customer": profile.pk}), "Use Airbnb")
        self.client.force_login(get_user_model().objects.create_user("viewer", is_staff=True))
        self.assertEqual(self.client.post(url, apply).status_code, 403)

    @patch.dict(os.environ, GOOGLE_OAUTH_CLIENT_ID="fixture.apps.googleusercontent.com")
    def test_gmail_chooser_only_on_permitted_guest_views(self):
        for suffix in ("", "?editor=airbnb"):
            page = self.client.get(self.url + suffix)
            self.assertContains(page, "Load from Gmail")
            self.assertEqual(page["Cross-Origin-Opener-Policy"], "same-origin-allow-popups")
        self.assertEqual(self.client.get(self.edit)["Cross-Origin-Opener-Policy"], "same-origin")
        self.staff.user_permissions.clear()
        page = self.client.get(self.url)
        self.assertNotContains(page, "Load from Gmail")
        self.assertEqual(page["Cross-Origin-Opener-Policy"], "same-origin")
        self.assertEqual(self.client.get(self.url + "?editor=airbnb").status_code, 403)

    @patch("bookings.calendar_mirror.CalendarAnalytics.project")
    def test_confirmation_email_and_calendar_stay_panels(self, project):
        item = BookingInquiry.objects.get().item
        item.airbnb_listing_id = "123"
        item.save()
        spans = [dict(item_id=item.pk, start="2023-03-01", end="2023-03-03", source="paid"),
                 dict(item_id=item.pk, start="2037-04-01", end="2037-04-03", source="ical")]
        project.return_value = dict(as_of="2026-12-16", stays=spans)
        fields = {"records": json.dumps([
            dict(subject="Reservation confirmed - Example One arrives Wednesday",
                 body="airbnb.com/rooms/123 HM11111111 Check-in Wed March 1, 2023 Check-out Fri March 3, 2023"),
            dict(confirmation_code="HM22222222", guest="\u2068Example\u2069 Two", listing_id="123",
                 check_in="2037-04-01", check_out="2037-04-03"),
        ])}
        url = self.url + "?editor=airbnb"
        preview = self.client.post(url, fields)
        self.assertEqual(preview.context["preview"]["ready"], 2)
        self.client.post(url, fields | dict(action="apply", review=preview.context["review"]))
        past, future = CustomerProfile.objects.filter(source="airbnb").order_by("name")
        self.assertEqual((past.name, future.name), ("Example One", "Example Two"))
        project.reset_mock()
        page = self.client.get(self.url, {"customer": past.pk})
        self.assertEqual(len(page.context["detail"]["last_stays"]), 1)
        self.assertEqual(project.call_count, 1)
        self.assertTrue(self.client.get(self.url, {"customer": future.pk}).context["detail"]["upcoming_stay"])
        spans.clear()
        page = self.client.get(self.url, {"customer": future.pk})
        self.assertFalse(page.context["detail"]["upcoming_stay"])
        self.assertTrue(page.context["detail"]["linked_reservations"])
        self.assertFalse(self.client.get(self.url, {"customer": past.pk}).context["detail"]["last_stays"])

    @patch("bookings.calendar_mirror.CalendarAnalytics.project")
    def test_gmail_yearless_exact_calendar_match_and_stale_review(self, project):
        item = BookingInquiry.objects.get().item
        item.airbnb_listing_id = "123"
        item.save()
        spans = [dict(item_id=item.pk, start="2025-12-31", end="2026-01-02", source="paid")]
        project.return_value = dict(as_of="2026-12-01", stays=spans)
        url = self.url + "?editor=airbnb"
        row = dict(confirmation_code="HM22222222", guest_name="Test Visitor", listing_id="123",
                   arrival_label="Wed, Dec 31", departure_label="Fri, Jan 2", received="2025-12-20")
        for change in ({"arrival_label": "Mon, Dec 31"}, {"received": "2021-12-20"}, {"listing_id": "404"}):
            page = self.client.post(url, {"records": json.dumps([row | change])})
            self.assertEqual(page.context["preview"]["ready"], 0)
        fields = dict(records=json.dumps([row]), gmail_scanned=1)
        page = self.client.post(url, fields)
        self.assertContains(page, "2025-12-31 to 2026-01-02")
        self.assertEqual(page.context["preview"]["ready"], 1)
        fields.update(action="apply", review=page.context["review"])
        spans.clear()
        self.assertEqual(self.client.post(url, fields).status_code, 422)
        self.assertFalse(AirbnbGuestRecord.objects.exists())

    def test_conflicting_rows_are_held(self):
        raw = ("Confirmation code,Guest,Listing ID,Check-in,Check-out\n"
               "HM11111111,Guest A,111,2026-01-01,2026-01-03\n"
               "HM11111111,Guest B,111,2026-01-01,2026-01-03")
        page = self.client.post(self.url + "?editor=airbnb", {"records": raw})
        self.assertEqual(page.context["preview"]["counts"], {"Conflicting source rows": 2})

    def test_permissions_and_csrf(self):
        anonymous = Client()
        self.assertEqual(anonymous.get(self.url).status_code, 302)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.staff)
        self.assertEqual(csrf.post(self.edit, self.fields).status_code, 403)
        self.staff.user_permissions.clear()
        self.assertEqual(self.client.post(self.url + "?editor=add", self.fields).status_code, 403)
        self.assertEqual(self.client.post(self.edit, self.fields).status_code, 403)
        self.assertEqual(self.client.post(reverse("bookings:ops-guests-api"), self.fields).status_code, 403)

    def test_validation_and_identity(self):
        url = self.url + "?editor=add"
        for extra in ({"email": "VISITOR@example.test"}, {"email": ""}, {"phone": "12"}):
            response = self.client.post(url, self.fields | extra)
            self.assertContains(response, "Sample Editor", status_code=422)
        self.client.post(url, self.fields | {"marketing_consent_status": "opted_in", "user": self.staff.pk})
        guest = CustomerProfile.objects.get(email="edited@example.test")
        self.assertIsNone(guest.user)
        self.assertFalse(guest.can_receive_promotions)
        self.assertEqual(self.client.get(self.url, {"search": "#return", "tab": "vip"}).context["total_results"], 1)

    def test_version_guard(self):
        data = self.fields | {"version": self.profile.updated_at.isoformat()}
        self.assertEqual(self.client.post(self.edit, data).status_code, 302)
        self.assertEqual(self.client.post(self.edit, data | {"name": "Stale"}).status_code, 422)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.name, "Sample Editor")
        self.assertEqual(self.profile.source, "direct")

    def test_selected_export_and_formula_guard(self):
        other = CustomerProfile.objects.create(name="=1+2", phone="+15550001111")
        csv = self.client.get(self.url, {"export": "csv", "selected": other.pk}).content.decode()
        self.assertIn("'=1+2", csv)
        self.assertIn("'+15550001111", csv)
        self.assertNotIn("Sample Visitor", csv)

    def test_unconfirmed_is_not_a_stay_or_payment(self):
        page = self.client.get(self.url, {"customer": self.profile.pk})
        self.assertEqual(page.context["rows"][0]["past_stays"], 0)
        self.assertEqual(page.context["rows"][0]["total_spend"], "$123.45 USD")
        self.assertIsNone(page.context["detail"]["upcoming_stay"])
        self.assertContains(page, "Arrival question")
        self.assertContains(page, "selected=direct-")
        self.assertEqual(len(page.context["detail"]["deposits"]), 1)

    def message(self, **extra):
        return self.client.post(self.api, {"body": "Example reply", **extra}, content_type="application/json")

    def test_draft_send_and_repeat(self):
        self.assertEqual(self.message().json()["message"]["status"], "drafted")
        self.assertContains(self.client.get(self.url, {"customer": self.profile.pk}), "Example reply")
        self.assertFalse(mail.outbox)
        self.assertEqual(self.message(confirmed=True, to="ignored@example.test").status_code, 200)
        self.assertEqual(self.message(confirmed=True).status_code, 400)
        self.assertEqual([m.to for m in mail.outbox], [[self.profile.email]])
        self.assertContains(self.client.get(self.url, {"customer": self.profile.pk}), "Guest email accepted")

    def test_phone_only_custom_handoff_is_not_a_send(self):
        self.profile.email = ""
        self.profile.phone = "+1 (202) 555-0101"
        self.profile.save()
        self.assertContains(self.client.get(self.url, {"customer": self.profile.pk}), 'id="guest-channel"')
        for channel in ("sms", "whatsapp"):
            fields = dict(channel=channel, confirmed=True, consent=True, version=self.profile.updated_at.isoformat())
            for invalid in (dict(consent=False), dict(consent="true"), dict(confirmed=False),
                            dict(version="stale"), dict(body="  ")):
                self.assertEqual(self.message(**(fields | invalid)).status_code, 400)
            with patch("bookings_guest_services_impl.GuestDataLakeService.emit_event") as event:
                result = self.message(**fields, to="+12025550199").json()["message"]
                self.assertEqual(result["phone"], "+12025550101")
                self.assertEqual(result["status"], "prepared")
                self.assertNotIn("body", result)
                self.assertEqual(event.call_args.args[0], "guest_message_prepared")
                self.assertEqual(event.call_args.kwargs["metadata"], {"channel":channel, "consent_attested":True})
        self.assertFalse(mail.outbox)

    def test_mobile_rejects_ineligible_destinations_and_staff(self):
        def prepare():
            return self.message(channel="sms", confirmed=True, consent=True,
                                version=self.profile.updated_at.isoformat())
        for phone, source, segment in [("2025550101", "direct", "average"),
                                       ("+12025550101", "airbnb", "average"),
                                       ("+12025550101", "direct", "blacklisted")]:
            self.profile.phone, self.profile.source, self.profile.segment = phone, source, segment
            self.profile.save()
            self.assertEqual(prepare().status_code, 400)
        self.profile.source, self.profile.segment = "direct", "average"
        self.profile.save()
        self.assertEqual(prepare().status_code, 200)
        other = CustomerProfile.objects.create(phone="+1 202 555 0101")
        self.assertEqual(prepare().status_code, 400)
        other.delete()
        self.staff.user_permissions.clear()
        self.assertEqual(prepare().status_code, 400)

    def test_blocked_stale_or_ambiguous_recipient(self):
        self.assertEqual(self.message(confirmed="false").status_code, 400)
        self.assertEqual(self.message(confirmed=True, version="old").status_code, 400)
        self.profile.segment = "blacklisted"
        self.profile.save()
        self.assertEqual(self.message(confirmed=True).status_code, 400)
        self.profile.segment = "average"
        self.profile.save()
        CustomerProfile.objects.create(email=self.profile.email)
        self.assertEqual(self.message(confirmed=True).status_code, 400)
        self.assertFalse(mail.outbox)

    def test_backend_failure_is_not_sent(self):
        with patch("bookings_guest_services_impl.send_mail", return_value=0):
            self.assertEqual(self.message(confirmed=True, body="Refused").status_code, 400)
        self.assertNotContains(self.client.get(self.url, {"customer": self.profile.pk}), "Guest email accepted")


@patch.dict(os.environ, MLADIS_ALLOW_PAID_NOTICES="yes", MLADIS_GUEST_SMS_ENABLED="yes",
            MLADIS_GUEST_WHATSAPP_ENABLED="yes", TWILIO_ACCOUNT_SID="AC"+"a"*32, TWILIO_AUTH_TOKEN="fixture",
            TWILIO_SMS_FROM="+12025550199", TWILIO_WHATSAPP_FROM="+12025550199",
            MLADIS_GUEST_WHATSAPP_CONTENT_SID="HX"+"c"*32)
@patch("bookings.guest_delivery.requests.post")
@override_settings(STORAGES=TEST_STORAGES)
class ReservationNoticeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client.force_login(manager())
        self.profile = linked_guest()
        self.profile.phone = "+12025550100"
        self.profile.save()
        self.stay = BookingInquiry.objects.get()
        self.stay.phone = self.profile.phone
        self.stay.save()
        self.payload = dict(channel="sms", body="Your stay is confirmed.", action="schedule", confirmed=True,
                            consent=True, version=self.profile.updated_at.isoformat(),
                            reservation_binding=ConfirmationNotices.identity(self.stay, self.profile.phone))

    def submit(self, **fields):
        return self.client.post(reverse("bookings:ops-guest-messages-api", args=[self.profile.pk]),
                                self.payload | fields, content_type="application/json")

    @staticmethod
    def response(url, data, **kwargs):
        from unittest.mock import Mock
        response = Mock(status_code=201)
        response.json.return_value = {"sid":"MM"+"a"*32, "account_sid":"AC"+"a"*32, "from":data["From"],
                                      "to":data["To"], "status":"queued", "direction":"outbound-api"}
        return response

    def test_portal_and_worker_once_after_confirmation(self, post):
        post.side_effect = self.response
        page = self.client.get(reverse("bookings:ops-customers"), {"customer": self.profile.pk})
        self.assertContains(page, self.payload["reservation_binding"])
        for channel in ("sms", "whatsapp"):
            self.assertEqual(self.submit(channel=channel).json()["message"]["status"], "scheduled")
            self.assertEqual(self.submit(channel=channel).status_code, 400)
        call_command("dispatch_operator_alerts")
        post.assert_not_called()
        self.stay.status = "confirmed"
        self.stay.save()
        call_command("dispatch_operator_alerts")
        call_command("dispatch_operator_alerts")
        self.assertEqual(post.call_count, 2)
        sms, wa = [c.kwargs["data"] for c in post.call_args_list]
        self.assertEqual(sms["To"], self.profile.phone)
        self.assertEqual(sms["Body"], self.payload["body"])
        self.assertEqual(wa["To"], "whatsapp:"+self.profile.phone)
        self.assertEqual(json.loads(wa["ContentVariables"]), {"1":self.payload["body"]})
        self.assertEqual(ReservationNotice.objects.filter(status="accepted", body="").count(), 2)
        page = self.client.get(reverse("bookings:ops-customers"), {"customer": self.profile.pk})
        self.assertContains(page, "Provider accepted; delivery unconfirmed", count=2)
        self.assertContains(page, self.payload["body"], count=2)

    def test_same_message_for_distinct_stays(self, post):
        post.side_effect = self.response
        self.submit()
        other = BookingInquiry.objects.create(
            guest_name=self.profile.name, email=self.profile.email, phone=self.profile.phone,
            customer_profile=self.profile, item=self.stay.item,
            check_in=date(2037, 3, 1), check_out=date(2037, 3, 4),
        )
        binding = ConfirmationNotices.identity(other, self.profile.phone)
        self.assertEqual(self.submit(reservation_binding=binding).status_code, 200)
        for stay in (self.stay, other):
            stay.status = "confirmed"
            stay.save()
        ConfirmationNotices.drain()
        self.assertEqual(post.call_count, 2)

    def test_off_stale_consent_and_cancellation(self, post):
        with patch.dict(os.environ, MLADIS_ALLOW_PAID_NOTICES="no"):
            for action in ("send", "schedule"):
                self.assertEqual(self.submit(action=action).status_code, 400)
        self.assertEqual(self.submit(consent=False).status_code, 400)
        self.assertEqual(self.submit(reservation_binding="stale").status_code, 400)
        self.assertEqual(self.submit().status_code, 200)
        self.stay.status = "canceled"
        self.stay.save()
        ConfirmationNotices.drain()
        self.assertEqual(ReservationNotice.objects.get().status, "skipped")
        post.assert_not_called()

    def test_changed_booking_is_not_sent(self, post):
        self.submit()
        self.stay.check_out = date(2037, 2, 5)
        self.stay.status = "confirmed"
        self.stay.save()
        ConfirmationNotices.drain()
        self.assertEqual(ReservationNotice.objects.get().status, "skipped")
        post.assert_not_called()

    def test_uncertain_and_rejected_are_not_delivered(self, post):
        post.side_effect = requests.Timeout
        self.submit()
        self.stay.status = "confirmed"
        self.stay.save()
        ConfirmationNotices.drain()
        ConfirmationNotices.drain()
        self.assertEqual(post.call_count, 1)
        self.assertEqual(ReservationNotice.objects.get().status, "unknown")
        post.side_effect = None
        post.return_value.status_code = 403
        self.assertEqual(self.submit(action="send", body="Arrival reminder").json()["message"]["status"], "rejected")

    def test_send_now_destination_and_duplicate(self, post):
        post.side_effect = self.response
        self.assertEqual(self.submit(action="send", to="+12025550199").json()["message"]["status"], "accepted")
        self.assertEqual(post.call_args.kwargs["data"]["To"], self.profile.phone)
        self.assertEqual(self.submit(action="send").status_code, 400)
        post.assert_called_once()


@skipUnless(os.environ.get("MLADIS_GUEST_BROWSER") == "1", "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class GuestBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    @patch("bookings.guest_delivery.GuestDelivery.binding", return_value=("fixture", "fixture", "+12025550199", ""))
    @patch("bookings.guest_delivery.requests.post")
    def test_workspace(self, post, binding):
        # Migration seeds can include real names. Only synthetic rows belong in visual evidence.
        CustomerProfile.objects.all().delete()
        manager()
        CustomerProfile.objects.bulk_create([
            CustomerProfile(name=f"Test Person {i}", email=f"person{i}@example.test")
            for i in range(85)
        ])
        profile = linked_guest()
        profile.phone = "+12025550101"
        profile.save()
        profile.booking_inquiries.update(phone=profile.phone)
        root = Path(__file__).resolve().parents[2]
        with TemporaryDirectory() as tmp, self.settings(MLADIS_GUEST_ROOT=str(Path(tmp).resolve())):
            subprocess.run([os.environ.get("QA_NODE", "/opt/homebrew/bin/node"), str(root / "frontend/tests/guest-workspace.test.cjs"),
                            os.environ["QA_OUTPUT"]], env={**os.environ, "QA_ORIGIN": self.live_server_url}, check=True, timeout=150)
        post.assert_not_called()
        self.assertCountEqual(ReservationNotice.objects.filter(status="waiting").values_list("channel", flat=True),
                              ["sms", "whatsapp"])
        for width in (1440, 834, 390):
            guest = CustomerProfile.objects.get(email=f"guest{width}@example.test")
            self.assertEqual(guest.notes, "#return")
            self.assertEqual(guest.segment, "vip")
        self.assertEqual(len(mail.outbox), 3)
        self.assertEqual(BookingInquiry.objects.count(), 1)
        self.assertEqual(Invoice.objects.count(), 2)
        self.assertEqual(DamageDeposit.objects.count(), 1)
