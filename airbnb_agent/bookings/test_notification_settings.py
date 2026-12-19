from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import BookingInquiry, SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES, BOOKING_INQUIRY_RECIPIENTS=["private@example.invalid"])
class NotificationSettingsTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_superuser("alerts", "test@example.invalid", "test"))
        self.url = reverse("bookings:ops-settings-api")
        self.payload = dict(section="notifications", revision=SiteSettings.current().updated_at.isoformat(),
                            request_notifications_email="false")

    def post(self, **changes):
        return self.client.post(self.url, {**self.payload, **changes}, content_type="application/json")

    def test_scope_and_stale_version(self):
        self.assertEqual(self.post(request_notifications_sms="true").status_code, 400)
        self.assertEqual(self.post(request_notifications_email="yes").status_code, 400)
        self.assertFalse(self.post().json()["profile"]["booking"]["notify"])
        self.assertEqual(self.post(request_notifications_email="true").status_code, 409)

    def test_staff_without_settings_permission(self):
        self.client.force_login(get_user_model().objects.create_user("observer", is_staff=True))
        self.assertEqual(self.post().status_code, 403)

    def test_activity_excludes_admin_and_old_and_redacts_addresses(self):
        dates = {"check_in": timezone.localdate(), "check_out": timezone.localdate() + timedelta(days=2)}
        BookingInquiry.objects.create(**dates, guest_name="Test", email="guest@example.invalid", is_admin_test=True)
        old = BookingInquiry.objects.create(**dates, guest_name="Old", email="old@example.invalid")
        BookingInquiry.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=8))
        BookingInquiry.objects.create(**dates, guest_name="Recent", email="recent@example.invalid",
                                      email_delivery_status="failed", email_error="sensitive error text")
        activity = self.client.get(self.url).json()["profile"]["notifications"]
        self.assertEqual(activity["staffCount"], 1)
        self.assertEqual(len(activity["recent"]), 1)
        self.assertEqual(activity["recent"][0]["status"], "Failed")
        self.assertEqual(sum(row["count"] for row in activity["outcomes"]), 1)
        self.assertNotIn("example.invalid", str(activity))
        self.assertNotIn("sensitive error", str(activity))
