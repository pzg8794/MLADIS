from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class BusinessProfileTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("profile-editor", is_staff=True)
        self.staff.user_permissions.add(Permission.objects.get(codename="change_sitesettings"))
        self.client.force_login(self.staff)
        self.url = reverse("bookings:ops-settings-api")
        self.site = SiteSettings.current()
        self.data = dict(revision=self.site.updated_at.isoformat(), site_name="Synthetic",
                         public_address_label="Test area", contact_email="test@example.com")

    def post(self, **changes):
        return self.client.post(self.url, {**self.data, **changes}, content_type="application/json")

    def test_save_and_public_readback(self):
        result = self.post()
        self.assertEqual(result.status_code, 200)
        self.assertNotEqual(result.json()["profile"]["revision"], self.data["revision"])
        public = self.client.get(reverse("bookings:site-summary-api")).json()
        for key in ("site_name", "public_address_label", "contact_email"):
            self.assertEqual(public[key], self.data[key])
        self.assertEqual(LogEntry.objects.get(user=self.staff).object_id, str(self.site.pk))
        self.assertEqual(self.post(site_name="Stale").status_code, 409)
        self.assertEqual(SiteSettings.current().site_name, "Synthetic")

    def test_invalid_and_out_of_scope(self):
        for change in ({"contact_email": "invalid"}, {"site_name": "  "}, {"public_address_label": "x"*221},
                       {"agent_question_limit": 0}, {"site_name": None}):
            self.assertEqual(self.post(**change).status_code, 400)
        self.assertEqual(SiteSettings.current().updated_at, self.site.updated_at)

    def test_staff_read_only(self):
        self.staff.user_permissions.clear()
        self.assertFalse(self.client.get(self.url).json()["profile"]["editable"])
        self.assertEqual(self.post().status_code, 403)

    @override_settings(STRIPE_SECRET_KEY="", STRIPE_TEST_SECRET_KEY="", STRIPE_LIVE_SECRET_KEY="",
                       PAYPAL_CLIENT_ID="private-fixture", PAYPAL_CLIENT_SECRET="", OPENAI_API_KEY=" ",
                       EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend", EMAIL_HOST="localhost")
    def test_provider_summary_distinguishes_configuration_from_delivery(self):
        def check(expected):
            response = self.client.get(self.url)
            self.assertNotContains(response, "private-fixture")
            data = response.json()
            panel = next(s for s in data["sections"] if s["id"] == "providers")
            self.assertEqual(panel["status"], "Configuration")
            self.assertEqual([f["value"] for f in panel["fields"]], [expected]*4)
            self.assertIn("4/4" if expected == "Present" else "0/4", str(data["summary_cards"]))

        check("Missing")
        with self.settings(PAYPAL_CLIENT_SECRET="private-fixture", STRIPE_LIVE_SECRET_KEY="private-fixture",
                           OPENAI_API_KEY="private-fixture", EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend"):
            check("Present")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        self.assertEqual(client.post(self.url, self.data, content_type="application/json").status_code, 403)
