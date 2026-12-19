from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES, DEPOSIT_AMOUNT_CENTS=20000)
class FinanceTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_superuser("finance", "test@example.invalid", "test"))
        self.url = reverse("bookings:ops-settings-api")
        self.payload = dict(section="finance", revision=SiteSettings.current().updated_at.isoformat(), amount="145.21")

    def post(self, **fields):
        return self.client.post(self.url, {**self.payload, **fields}, content_type="application/json")

    def test_default_and_revision(self):
        self.assertEqual(SiteSettings.current().default_deposit_cents, 20000)
        self.assertEqual(self.post().json()["profile"]["finance"]["amount"], "145.21")
        self.assertEqual(self.post(amount="250").status_code, 409)
        self.assertEqual(SiteSettings.current().default_deposit_cents, 14521)
        self.assertIn("145.21", str(self.client.get(reverse("bookings:site-summary-api")).json()))

    def test_deposit_default_is_not_editable_as_page_content(self):
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        from .models import SiteContentBlock

        editor = admin.site._registry[SiteContentBlock]
        with self.assertRaises(PermissionDenied):
            editor.save_model(None, SiteContentBlock(key=SiteSettings.DEPOSIT_KEY), None, False)
        self.assertEqual(self.post().status_code, 200)
        self.assertFalse(editor.get_queryset(None).filter(key=SiteSettings.DEPOSIT_KEY).exists())

    def test_invalid_input(self):
        for amount in ("0", "-45", "1.041", "NaN", "1000000"):
            self.assertEqual(self.post(amount=amount).status_code, 400)
        self.assertEqual(self.post(currency="USD").status_code, 400)

    def test_permission(self):
        from django.contrib.auth.models import Permission
        user = get_user_model().objects.create_user("staff", is_staff=True)
        user.user_permissions.add(Permission.objects.get(codename="change_sitesettings"))
        self.client.force_login(user)
        self.assertEqual(self.post().status_code, 403)

    def test_summary_export(self):
        self.assertEqual(self.client.get(self.url, {"finance": "bad"}).status_code, 400)
        for period in ("month", "quarter", "year"):
            data = self.client.get(self.url, {"finance": period}).json()
            self.assertEqual(data["count"], 0)
            export = self.client.get(self.url, {"finance": period, "download": "csv"})
            self.assertEqual(export.content.strip(), b"id,date_label,type,status,amount")
