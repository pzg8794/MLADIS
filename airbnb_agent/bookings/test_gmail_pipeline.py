import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from unittest import skipUnless
from unittest.mock import patch

from allauth.account.models import EmailAddress
from cryptography.fernet import Fernet
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from scripts import airbnb_notices as job
from scripts import pull_gmail_pipeline as sync
from . import gmail_pipeline, test_airbnb_notices
from .guest_gmail import GuestMailbox
from .test_ops_guest_workspace import manager
from .test_signin_contracts import TEST_STORAGES


def fixture(case):
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    root = Path(tmp.name).resolve()
    cfg = case.settings(MLADIS_GUEST_ROOT=str(root), MLADIS_CALENDAR_ROOT=str(root),
                        MLADIS_CALENDAR_DRIVE_FOLDER_ID="test")
    cfg.enable()
    case.addCleanup(cfg.disable)
    box = GuestMailbox()
    key = box.folder / "pipeline.key"
    key.touch(mode=0o600)
    key.write_bytes(Fernet.generate_key())
    box._save(box.folder / "pipeline-folders.json", {s: s for s in ("raw", "prepared", "mined")})
    return box


class PipelineTests(SimpleTestCase):
    def setUp(self):
        self.box = fixture(self)
        self.case = test_airbnb_notices.NoticeTests()
        self.case.setUp()

    def scan(self, state=None):
        c = self.case
        return job.collect(c.readers, c.accounts, state or c.state, {c.key: c.span}, set(), c.now,
                           cipher=sync.Publisher(self.box).cipher)

    def test_linux_register_authenticates_each_snapshot(self):
        from types import SimpleNamespace
        from scripts import guest_pipeline
        c, pub = self.case, sync.Publisher(self.box)
        result = self.scan()
        result["receipt"]["invocation"] = "1"*32
        history = SimpleNamespace(rows={}, upstream="2"*32)
        guest_pipeline.register(result, history, {c.key: c.span}, pub.cipher)
        self.assertEqual(result["receipt"]["guests"]["additional"], 1)
        self.assertNotIn("Example Guest", str(result))
        data = dict(through=c.now, records=result["payout_details"])
        args = (data, result["envelopes"], {c.key: "calendar_match"})
        token = result["guest_register"]
        pub(*args, register=token, invocation="1"*32)
        self.assertEqual(pub.verified["spans"], {c.key: c.span})
        for invocation, source in (("2"*32, args), ("1"*32, (data, {}, {})),
                                   ("1"*32, (dict(data, through=c.now+1), *args[1:]))):
            with self.assertRaises(ValueError):
                pub(*source, register=token, invocation=invocation)
        history.rows[tuple(c.span)] = "other"
        guest_pipeline.register(result, history, {c.key: c.span}, pub.cipher)
        self.assertEqual(result["receipt"]["guests"]["matched"], 0)

    @patch("bookings.gmail_pipeline.subprocess.run")
    def test_stale_receipt_while_launching(self, run):
        self.box._save(self.box.folder / "pull.json", {"ok": False, "at": 10})
        run.return_value.returncode = 0
        run.return_value.stdout = b"\n  state = running\n"
        self.assertTrue(gmail_pipeline.refresh()["pending"])
        run.return_value.stdout = b"state = not running"
        with self.assertRaises(ValueError):
            gmail_pipeline.refresh()

    def test_incremental_replay_and_hold(self):
        c = self.case
        old = c.scan()
        result = self.scan(old)
        self.assertEqual(len(result["envelopes"]), 6)
        self.assertNotIn("Example Guest", str(result))
        for reader in c.readers.values():
            reader.notice.side_effect = AssertionError("repeat")
        self.assertEqual(self.scan(result)["envelopes"], result["envelopes"])
        events = [json.loads(sync.Publisher(self.box).cipher.decrypt(v.encode()))
                  for v in result["envelopes"].values()]
        matches = {c.key: "calendar_match"}
        self.assertEqual(len(sync.project(events, matches, {})["rows"]), 1)
        self.assertFalse(sync.project(events, {}, {})["rows"])
        events.append({"kind": "review", "holds": [c.key]})
        self.assertFalse(sync.project(events, matches, {})["rows"])

    @patch("scripts.pull_gmail_pipeline.transfer")
    def test_verified_publication_replay_and_failure(self, send):
        events = self.scan()["envelopes"]
        data = dict(through=int(time.time()), records={})
        first = sync.Publisher(self.box)
        first(data, events, {})
        first.commit()
        send.side_effect = OSError
        with self.assertRaises(OSError):
            first.mirror()
        self.assertFalse(gmail_pipeline.snapshot()[1]["settled"])
        self.assertEqual(len(gmail_pipeline.snapshot()[0]["queue"]), 8)
        send.side_effect = None
        retry = sync.Publisher(self.box)
        retry(data, events, {})
        retry.commit()
        retry.mirror()
        self.assertEqual(send.call_args_list[0], send.call_args_list[1])
        self.assertEqual(gmail_pipeline.snapshot()[0]["queue"], [])
        self.assertNotIn("Example Guest", str(send.call_args_list))
        send.reset_mock()
        sync.Publisher(self.box)(data, events, {})
        send.assert_not_called()
        with self.assertRaises(ValueError):
            sync.Publisher(self.box)(data, {}, {})
        with self.assertRaises(ValueError):
            sync.Publisher(self.box)(dict(data, through=0), events, {})

    @patch("bookings.gmail_pipeline.subprocess.run")
    def test_kickstart_and_staleness(self, run):
        self.assertTrue(gmail_pipeline.refresh(True)["pending"])
        self.assertEqual(run.call_args.args[0][1], "kickstart")
        self.box._save(self.box.folder / "pipeline.json", {"through": 0})
        with self.assertRaises(ValueError):
            gmail_pipeline.snapshot()


def prime(case):
    box = fixture(case)
    now = int(time.time())
    pub = sync.Publisher(box)
    with patch("scripts.pull_gmail_pipeline.transfer"):
        pub(dict(through=now, records={}), {}, {})
    pub.commit()
    box._save(box.folder / "pull.json", dict(through=now, at=time.time(), ok=True))
    box._save(box.folder / "payout-notices.json", dict(through=now, records={}))


@override_settings(STORAGES=TEST_STORAGES)
class AccessTests(TestCase):
    def test_manager_cannot_trigger_owner_worker(self):
        prime(self)
        self.client.force_login(manager())
        with patch("bookings.gmail_pipeline.subprocess.run") as run:
            for route in (reverse("bookings:ops-guests")+"?editor=airbnb", "/ops/payments/?source=notices"):
                self.assertEqual(self.client.post(route, {"action": "pipeline"}).status_code, 403)
            run.assert_not_called()

    @patch("bookings.calendar_mirror.CalendarAnalytics.can_view_payouts", return_value=True)
    def test_approved_preview_and_rejection_on_new_snapshot(self, owner):
        prime(self)
        self.client.force_login(manager())
        url = reverse("bookings:ops-guests")+"?editor=airbnb"
        rows = [dict(confirmation_code="HM12345678", guest_name="Fixture Guest",
                     listing_id="123", check_in="2030-05-02", check_out="2030-05-04")]
        from .test_calendar_workspace import calendar_stay
        item = calendar_stay("mail", bedrooms=3, airbnb_listing_id="123")
        matches = ({"123": [item]}, {(item.pk, "2030-05-02", "2030-05-04"): "ical"}, "")
        with patch("bookings.guest_intake.ReviewedGuestImport.calendar_matches", return_value=matches), \
                patch("bookings.gmail_pipeline.snapshot", return_value=({"mined": "a"}, {"rows": rows})) as snap:
            preview = self.client.post(url, {"action": "pipeline-preview"})
            self.assertContains(preview, "Load 1 matched records")
            data = dict(action="apply", records=json.dumps(rows), review=preview.context["review"])
            snap.return_value = ({"mined": "b"}, {"rows": rows})
            self.assertEqual(self.client.post(url, data).status_code, 422)
            snap.return_value = ({"mined": "a"}, {"rows": rows})
            self.assertEqual(self.client.post(url, data).status_code, 302)
            self.assertEqual(self.client.post(url, data).status_code, 422)


@skipUnless(os.environ.get("QA_CHROME"), "Isolated browser")
@override_settings(STORAGES=TEST_STORAGES, MLADIS_WORKBOARD_OWNER_USERNAMES=["guest-manager"],
                   MLADIS_WORKBOARD_OWNER_EMAILS=["staff@example.test"])
class PipelineBrowser(StaticLiveServerTestCase):
    host = '127.0.0.1'

    def test_refresh(self):
        user = manager()
        user.is_superuser = True
        user.save()
        EmailAddress.objects.create(user=user, email=user.email, verified=True)
        prime(self)
        path = Path(__file__).resolve().parents[2] / "frontend/tests/gmail-pipeline.test.cjs"
        with patch("bookings.gmail_pipeline.subprocess.run") as launch, \
                patch("bookings.gmail_pipeline.time.time", return_value=time.time()):
            # Use a real browser but never start a real launch agent in tests.
            process = subprocess.Popen([os.environ["QA_NODE"], str(path)], env={
                **os.environ, "QA_ORIGIN": self.live_server_url, "QA_GUEST": reverse("bookings:ops-guests")})
            self.assertEqual(process.wait(timeout=80), 0)
            launch.assert_not_called()
