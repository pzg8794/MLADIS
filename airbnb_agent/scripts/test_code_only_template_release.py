"""Exact login-template delivery using disposable Git, Django and loopback HTTP."""

from contextlib import closing
from copy import deepcopy
from http.cookiejar import CookieJar
import io
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request

import code_only_release as controller
import code_only_transaction as transaction
from code_only_runtime import Runtime
from code_only_transaction import (
    FRONTEND_CSS, FRONTEND_JS, LOGIN_PROFILE, LOGIN_PROFILES, LOGIN_TEMPLATE, LOGIN_TEST,
    RECOVERY_PROFILE,
    ReleaseError, Transaction, encoded, file_state, json_bytes,
)
from test_code_only_frontend_release import FixtureRuntime, HEALTH
from test_code_only_release import backup_fixture

BASE_TAG = "release/fixture-login-base"
TARGET_TAG = "release/fixture-login-template"
ERROR = "Sign-in failed. Check your email or username and password, then try again."
HELP_TARGET = 'id="password-help"'


class TemplateRuntime(FixtureRuntime):
    def health(self):
        super().health()
        if (self.fault == "health-failure"
                and file_state(self.app / LOGIN_TEMPLATE) == self.candidate_template):
            self.fault = ""
            raise ReleaseError("injected template activation health failure")

    def preflight_failure(self, probe):
        # All configuration and records in this fixture are synthetic.
        raise AssertionError(probe.stderr.decode())


def worker(app, master, action, receipt, fault):
    plan = json.load(sys.stdin)
    if fault == "kill-after-identity":
        original_remove = transaction.remove

        def interrupt(path):
            if path.name == "pending.json":
                os.kill(os.getpid(), signal.SIGKILL)
            original_remove(path)

        transaction.remove = interrupt
    try:
        runtime = TemplateRuntime(app, int(master), receipt, fault)
        runtime.candidate_template = plan["target"][LOGIN_TEMPLATE]
        Transaction(app, plan, runtime).run(action)
    except ReleaseError as exc:
        sys.exit(str(exc))


class TemplateRehearsal(unittest.TestCase):
    profile = LOGIN_PROFILE

    def git(self, root, *args):
        return controller.git(root, *args).decode().strip()

    def setUp(self):
        self.base, self.reviewed, _, _ = LOGIN_PROFILES[self.profile]
        storage = tempfile.TemporaryDirectory(prefix="login-release-test-")
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        for directory in ("home", "tmp"):
            (self.root / directory).mkdir()
        self.environment = {
            "PATH": os.environ["PATH"], "HOME": str(self.root / "home"),
            "TMPDIR": str(self.root / "tmp"), "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1",
        }
        self.repo = self.root / "source"
        self.git(self.root, "clone", "-q", "--shared", "--no-checkout", str(controller.ROOT), str(self.repo))
        self.git(self.repo, "config", "user.email", "fixture@example.invalid")
        self.git(self.repo, "config", "user.name", "Fixture")
        self.git(self.repo, "init", "-q", "--bare", str(self.root / "remote"))
        self.git(self.repo, "remote", "set-url", "origin", str(self.root / "remote"))
        self.git(self.repo, "tag", BASE_TAG, self.base)
        self.git(self.repo, "checkout", "-q", "--detach", self.reviewed)
        manifest = self.repo / "docs/releases/fixture-login.md"
        manifest.write_text(
            f"Release tag: `{TARGET_TAG}`\nDeployment commit: `{TARGET_TAG}^{{commit}}`\n"
            f"Rollback tag: `{BASE_TAG}`\nRelease mode: `code-only`\nReviewed app commit: `{self.reviewed}`\n"
        )
        self.git(self.repo, "add", str(manifest))
        self.git(self.repo, "commit", "-qm", "Fixture release metadata only")
        self.git(self.repo, "tag", TARGET_TAG)
        self.git(self.repo, "push", "-q", "origin", f"refs/tags/{BASE_TAG}", f"refs/tags/{TARGET_TAG}")
        self.plan = controller.build_plan(self.repo, BASE_TAG, TARGET_TAG)
        self.assertEqual(self.plan["profile"], self.profile)
        self.assertEqual(set(self.plan["delta"]), {LOGIN_TEMPLATE, LOGIN_TEST})
        self.app = self.root / "airbnb_agent"
        self.app.mkdir()

    def test_other_template_or_auth_edits_are_not_release_metadata(self):
        original = self.plan["target_sha"]
        for name in (LOGIN_TEMPLATE, "bookings/templates/registration/signup.html", "bookings/social_auth.py"):
            with self.subTest(path=name):
                self.git(self.repo, "reset", "--hard", original)
                path = self.repo / "airbnb_agent" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("ab") as output:
                    output.write(b"\nunreviewed change\n")
                self.git(self.repo, "add", str(path))
                self.git(self.repo, "commit", "-qm", "Unreviewed application change")
                self.git(self.repo, "tag", "-f", TARGET_TAG)
                self.git(self.repo, "push", "-q", "origin", f"+refs/tags/{TARGET_TAG}")
                with self.assertRaisesRegex(ReleaseError, "incompatible release input"):
                    controller.build_plan(self.repo, BASE_TAG, TARGET_TAG)

    def test_payload_drift_is_rejected_before_runtime_access(self):
        mutations = {
            "wrong baseline": lambda p: p.update(base_sha="0" * 40),
            "wrong candidate": lambda p: p.update(reviewed_sha="0" * 40),
            "unknown profile": lambda p: p.update(profile="arbitrary-template"),
            "other pinned profile": lambda p: p.update(
                profile=LOGIN_PROFILE if self.profile == RECOVERY_PROFILE else RECOVERY_PROFILE
            ),
            "missing template": lambda p: p["delta"].pop(LOGIN_TEMPLATE),
            "missing contract": lambda p: p["delta"].pop(LOGIN_TEST),
            "wrong template mode": lambda p: p["target"][LOGIN_TEMPLATE].__setitem__(1, 0o755),
            "wrong contract mode": lambda p: p["base"][LOGIN_TEST].__setitem__(1, 0o755),
            "changed template bytes": lambda p: p["delta"][LOGIN_TEMPLATE].__setitem__(1, encoded(b"unreviewed")),
            "changed contract bytes": lambda p: p["delta"][LOGIN_TEST].__setitem__(1, encoded(b"unreviewed")),
            "changed rollback bytes": lambda p: p["delta"][LOGIN_TEMPLATE].__setitem__(0, encoded(b"wrong rollback")),
            "changed contract rollback": lambda p: p["delta"][LOGIN_TEST].__setitem__(0, encoded(b"wrong rollback")),
            "changed unchanged JS": lambda p: p["base"][FRONTEND_JS].__setitem__(0, "0" * 64),
            "changed unchanged CSS": lambda p: p["target"][FRONTEND_CSS].__setitem__(0, "0" * 64),
        }
        for name, mutate in mutations.items():
            with self.subTest(case=name):
                plan = deepcopy(self.plan)
                mutate(plan)
                with self.assertRaises(ReleaseError):
                    Transaction(self.app, plan, None)
                self.assertFalse((self.app / ".mladis-code-only").exists())
        self.assertFalse(Transaction(self.app, self.plan, None).frontend)

    def work(self, action, receipt="", fault="", code=0):
        result = subprocess.run(
            [sys.executable, "-B", __file__, "worker", str(self.app), str(self.service.pid),
             action, str(receipt), fault],
            input=json.dumps(self.plan), text=True, capture_output=True, timeout=90,
            env=self.environment,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def stop_service(self):
        try:
            os.killpg(self.service.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        try:
            self.service.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(self.service.pid, signal.SIGKILL)
            self.service.wait(timeout=5)

    def rejected_login(self):
        jar = CookieJar()
        opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(jar))
        url = HEALTH.removesuffix("/healthz") + "/accounts/login/"
        headers = {"DNT": "1", "Sec-GPC": "1"}
        with opener.open(Request(url, headers=headers), timeout=5) as response:
            html = response.read().decode()
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
        self.assertIsNotNone(token)
        headers["Cookie"] = "; ".join(f"{c.name}={c.value}" for c in jar) + "; mladis_analytics_consent=denied"
        body = urlencode({"csrfmiddlewaretoken": token[1], "username": "absent@example.test",
                          "password": "fixture-invalid-password"}).encode()
        with opener.open(Request(url, data=body, headers=headers), timeout=5) as response:
            self.assertEqual(response.status, 200)
            html = response.read().decode()
        self.assertNotIn('value="fixture-invalid-password"', html)
        return html

    def test_real_template_forward_rollback_and_interrupted_recovery(self):
        data = controller.git(self.repo, "archive", self.base, "airbnb_agent")
        with tarfile.open(fileobj=io.BytesIO(data)) as baseline:
            baseline.extractall(self.root, filter="data")
        env = {**self.environment, "DEBUG": "False", "ALLOWED_HOSTS": "127.0.0.1",
               "SECRET_KEY": "isolated-template-test", "SITE_DOMAIN": "127.0.0.1:8179",
               "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "http", "STRIPE_MODE": "test"}
        dotenv = self.app / ".env"
        dotenv.write_text("DEBUG=False\nALLOWED_HOSTS=127.0.0.1\nSECRET_KEY=isolated-template-test\n")
        for args in (("migrate", "--noinput"), ("collectstatic", "--noinput")):
            subprocess.run([sys.executable, "-B", "manage.py", *args, "--verbosity=0"],
                           cwd=self.app, env=env, check=True, timeout=90)
        subprocess.run(
            [sys.executable, "-B", "manage.py", "shell", "-c",
             "from bookings.models import SiteSettings; from bookings.social_auth import sync_social_apps_from_env; "
             "SiteSettings.current(); sync_social_apps_from_env()"],
            cwd=self.app, env=env, check=True, capture_output=True, timeout=15,
        )
        (self.app / "media").mkdir(exist_ok=True)
        (self.app / "media/fixture.txt").write_text("preserve fixture media")
        (self.app / ".venv/bin").mkdir(parents=True)
        (self.app / ".venv/bin/python").symlink_to(sys.executable)
        with closing(sqlite3.connect(self.app / "db.sqlite3")) as db, db:
            db.execute("CREATE TABLE fixture_guard (value TEXT)")
            db.execute("INSERT INTO fixture_guard VALUES ('preserve')")
        identity = self.app / Transaction.IDENTITY
        identity.write_bytes(json_bytes({"release": BASE_TAG, "commit_sha": self.base}))
        self.service = subprocess.Popen(
            [sys.executable, "-Bm", "gunicorn", "config.wsgi:application", "--bind", "127.0.0.1:8179"],
            cwd=self.app, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.addCleanup(self.stop_service)
        runtime = Runtime(self.app, HEALTH)
        tx = Transaction(self.app, self.plan, runtime)
        runtime.expect_bundle(tx, "base")
        runtime.health()
        guarded = {dotenv, self.app / "db.sqlite3", self.app / "media/fixture.txt"}
        static_files = {p for p in (self.app / "staticfiles").rglob("*") if p.is_file()}
        guarded.update(static_files)
        before = {p: file_state(p) for p in guarded}

        def served(side):
            runtime.expect_bundle(tx, side)
            runtime.health()
            tx.verify(side)
            html = self.rejected_login()
            self.assertEqual(html.count(ERROR), int(self.profile == RECOVERY_PROFILE or side == "target"))
            self.assertEqual(html.count(HELP_TARGET), int(self.profile == RECOVERY_PROFILE and side == "target"))
            self.assertEqual(tx.read_identity()[2], side)
            self.assertFalse(tx.journal.exists())
            self.assertEqual({p: file_state(p) for p in guarded}, before)
            self.assertEqual({p for p in (self.app / "staticfiles").rglob("*") if p.is_file()}, static_files)

        served("base")
        receipt = backup_fixture(self.app, self.base, BASE_TAG)
        with self.subTest("real HTTP forward and rollback refresh cached templates"):
            self.work("forward", receipt)
            served("target")
            next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
            self.work("rollback", next_receipt)
            served("base")
        receipt = backup_fixture(self.app, self.base, BASE_TAG)
        with self.subTest("failed health restores original template and identity"):
            saved_identity = identity.read_bytes()
            result = self.work("forward", receipt, "health-failure", code=1)
            self.assertIn("injected template activation health failure", result.stderr)
            self.assertEqual(identity.read_bytes(), saved_identity)
            served("base")
        for fault in ("kill-write-1", "kill-write-2", "kill-after-identity"):
            with self.subTest(fault):
                saved_identity = identity.read_bytes()
                self.work("forward", receipt, fault, code=-signal.SIGKILL)
                self.assertTrue(tx.journal.exists())
                self.assertIn("unfinished release", self.work("forward", receipt, code=1).stderr)
                self.work("recover")
                self.assertEqual(identity.read_bytes(), saved_identity)
                served("base")
        with self.subTest("interrupted rollback recovers target before explicit retry"):
            self.work("forward", receipt)
            saved_identity = identity.read_bytes()
            next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
            self.work("rollback", next_receipt, "kill-write-1", code=-signal.SIGKILL)
            self.work("recover")
            self.assertEqual(identity.read_bytes(), saved_identity)
            served("target")
            self.work("rollback", next_receipt)
            served("base")
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture_guard").fetchall(), [("preserve",)])


class RecoveryTemplateRehearsal(TemplateRehearsal):
    profile = RECOVERY_PROFILE


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        worker(*sys.argv[2:])
    else:
        unittest.main()
