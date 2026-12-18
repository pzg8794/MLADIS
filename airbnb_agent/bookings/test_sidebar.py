import os
import subprocess
from pathlib import Path
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings

from .test_signin_contracts import TEST_STORAGES


@override_settings(STORAGES=TEST_STORAGES)
class OpsSidebarContractTests(TestCase):
    def setUp(self):
        self.manager = get_user_model().objects.create_user("sidebar-manager", is_staff=True)
        self.manager.user_permissions.add(Permission.objects.get(codename="add_bookinginquiry"))
        self.client.force_login(self.manager)

    def test_both_console_renderers_expose_controlled_navigation(self):
        self.assertContains(self.client.get("/ops/properties/"), 'data-sidebar-controlled="true"')
        self.assertContains(self.client.get("/ops/properties/"), 'aria-controls="main-sidebar"')
        self.assertEqual(self.client.get("/ops/reservations/new/").status_code, 200)


@skipUnless(os.environ.get("MLADIS_SIDEBAR_BROWSER") == "1", "Explicit isolated sidebar browser run")
@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OpsSidebarBrowserTests(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_workspace_navigation(self):
        get_user_model().objects.create_superuser("nav-manager", "nav@example.invalid", "Synthetic-Nav-Only-492!")
        root = Path(__file__).resolve().parents[2]
        subprocess.run([os.environ["QA_NODE"], str(root / "frontend/tests/ops-navigation.test.cjs"), os.environ["QA_OUTPUT"]],
                       env={**os.environ, "QA_ORIGIN": self.live_server_url}, check=True, timeout=180)

    def test_actual_shared_sidebar(self):
        manager = get_user_model().objects.create_user("sidebar-manager", password="Synthetic-Sidebar-Only-492!", is_staff=True)
        manager.user_permissions.add(Permission.objects.get(codename="add_bookinginquiry"))
        root = Path(__file__).resolve().parents[2]
        subprocess.run([os.environ.get("QA_NODE", "/opt/homebrew/bin/node"), str(root / "frontend/tests/sidebar.test.cjs"), os.environ["QA_OUTPUT"]],
                       env={**os.environ, "QA_ORIGIN": self.live_server_url}, check=True, timeout=180)
