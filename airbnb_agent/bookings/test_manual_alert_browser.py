import os
import subprocess
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from .models import OperatorDelivery
from .test_signin_contracts import TEST_STORAGES


@skipUnless(os.environ.get("QA_MANUAL"), "Isolated browser only")
@override_settings(STORAGES=TEST_STORAGES)
class ManualAlertBrowser(StaticLiveServerTestCase):
    host = "127.0.0.1"

    @patch("bookings.operator_alerts.requests.post")
    @patch("bookings.operator_alert_views.OperatorInbox.office_contact",
           return_value={"phone": "+12125550123", "email": "desk@example.invalid"})
    def test_manual_alerts(self, contact, send):
        self.client.force_login(get_user_model().objects.create_superuser("manual-qa", "qa@example.invalid"))
        script = Path(__file__).resolve().parents[2]/"frontend/tests/manual-alerts.cjs"
        subprocess.run(["node", str(script)], check=True, timeout=120,
                       env={**os.environ, "QA_ORIGIN":self.live_server_url,
                            "QA_SESSION":self.client.cookies["sessionid"].value})
        self.assertEqual(OperatorDelivery.objects.filter(status="self_reported").count(), 3)
        self.assertEqual(OperatorDelivery.objects.filter(status="dismissed").count(), 3)
        self.assertFalse(OperatorDelivery.objects.filter(status="queued").exists())
        send.assert_not_called()
