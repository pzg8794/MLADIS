from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import BookableItem, SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class DefaultsTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_superuser("defaults", "test@example.invalid", "test"))
        self.url = reverse("bookings:ops-settings-api")
        self.site = SiteSettings.current()
        self.item = BookableItem.objects.create(name="Fixture Home", slug="fixture-home", is_featured=True)
        self.payload = dict(section="booking", revision=self.site.updated_at.isoformat(),
                            homepage_featured_stay=str(self.item.pk), request_notifications_email="false")

    def test_public_selection_and_notification(self):
        result = self.client.post(self.url, self.payload, content_type="application/json")
        self.assertEqual(result.status_code, 200)
        self.assertFalse(SiteSettings.current().request_notifications_email)
        public = self.client.get(reverse("bookings:site-summary-api")).json()
        self.assertEqual(public["homepage_featured_stay_id"], self.item.pk)
        self.assertEqual(self.client.post(self.url, self.payload, content_type="application/json").status_code, 409)

    def test_invalid_defaults(self):
        self.item.is_active = False
        self.item.save()
        for change in ({}, {"homepage_featured_stay": "", "request_notifications_email": "invalid"},
                       {"homepage_featured_stay": "", "site_name": "not allowed"}):
            self.assertEqual(self.client.post(self.url, {**self.payload, **change}, content_type="application/json").status_code, 400)
        self.assertEqual(SiteSettings.current().updated_at, self.site.updated_at)

    def test_links(self):
        booking = self.client.get(self.url).json()["profile"]["booking"]
        for url in [*booking["urls"].values(), booking["policyUrl"]]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
