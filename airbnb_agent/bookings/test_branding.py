from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .branding import SiteBrand
from .models import SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class BrandingTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser("brand-admin", "brand@example.invalid", "test-only")
        self.client.force_login(user)
        self.url = reverse("bookings:ops-settings-api")
        self.site = SiteSettings.current()
        self.payload = dict(SiteBrand.defaults, revision=self.site.updated_at.isoformat(),
                            block_revision=SiteBrand().revision)
        self.payload.update(primary="#003381", body="Georgia")

    def test_public_theme_and_revision(self):
        self.assertNotContains(self.client.get("/"), "#003381")
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["profile"]["branding"]["theme"]["primary"], "#003381")
        self.assertContains(self.client.get("/"), "#003381")
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 409)
        self.payload.update(revision=SiteSettings.current().updated_at.isoformat())
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 409)
        self.assertEqual(SiteSettings.current().site_name, self.site.site_name)

    def test_invalid_settings(self):
        for change in ({"body": "No such font"}, {"primary": "#aaaa"}, {"site_name": "wrong panel"},
                       {"logo": SimpleUploadedFile("test.png", b"not a png")},
                       {"dark": SimpleUploadedFile("test.svg", b"<svg/>")}):
            self.assertEqual(self.client.post(self.url, {**self.payload, **change}).status_code, 400)
        self.assertEqual(SiteSettings.current().updated_at, self.site.updated_at)

    def test_viewer(self):
        self.client.force_login(get_user_model().objects.create_user("viewer", is_staff=True))
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
        self.assertFalse(self.client.get(self.url).json()["profile"]["editable"])
