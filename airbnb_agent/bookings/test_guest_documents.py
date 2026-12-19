import os
from pathlib import Path
import subprocess
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings
from .models import SiteSettings
from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class DocumentTests(TestCase):
    def test_publication_contract(self):
        from .forms import GuestDocumentsForm
        user = get_user_model().objects.create_user(username="editor", is_staff=True)
        self.client.force_login(user)
        site = SiteSettings.current()
        data = {field:getattr(site, field) for field in GuestDocumentsForm.Meta.fields}
        data.update(section="documents", revision=site.updated_at.isoformat(),
                    property_rules_body="New rules", property_rules_version="edition-2")

        def save(**changes):
            return self.client.post("/api/ops/settings/", {**data, **changes}, content_type="application/json")

        self.assertEqual(save().status_code, 403)
        user.is_superuser = True
        user.save()
        self.assertEqual(save(damage_terms_body=" ").status_code, 400)
        self.assertEqual(save(site_name="Other").status_code, 400)
        self.assertEqual(save().status_code, 200)
        self.assertEqual(save().status_code, 409)
        self.assertEqual(SiteSettings.current().property_rules_body, "New rules")


@skipUnless(os.environ.get("QA_DOCUMENTS"), "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class DocumentsBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_publish(self):
        user = get_user_model().objects.create_superuser(username="settings-test", email="test@example.test")
        self.client.force_login(user)
        subprocess.run(["node", str(Path(__file__).resolve().parents[2]/"frontend/tests/documents.cjs")],
                       env={**os.environ, "QA_ORIGIN":self.live_server_url,
                            "QA_SESSION":self.client.cookies["sessionid"].value}, check=True, timeout=110)
        self.assertEqual(SiteSettings.current().damage_terms_body, "Synthetic terms 390")
