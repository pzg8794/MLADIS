"""Exact frontend release rehearsals using disposable Git, SQLite and loopback HTTP."""

from contextlib import closing
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from urllib.request import ProxyHandler, Request, build_opener

import code_only_release as controller
import code_only_transaction as transaction
from code_only_runtime import Runtime, STATIC_MANIFEST, collected_bundle, frontend_names, local_request
from code_only_transaction import (
    CSS_ASSET, CSS_IMAGE, CSS_IMAGE_COLLECTED, CSS_PROFILE, FRONTEND_JS, FRONTEND_PROFILES,
    FRONTEND_PROFILE, LOGIN_CSS_PROFILE,
    ReleaseError, Transaction, file_state, json_bytes,
)
from test_code_only_release import backup_fixture


BASE_TAG = "release/fixture-11"
TARGET_TAG = "release/fixture-logout"
HEALTH = "http://127.0.0.1:8179/healthz"


class FixtureRuntime(Runtime):
    def __init__(self, app, master, receipt, fault=""):
        super().__init__(app, HEALTH, receipt)
        self.python = Path(sys.executable)
        self.master = master
        self.fault = fault
        self.writes = 0

    def validate(self, recovery):
        os.kill(self.master, 0)

    def activate(self):
        if self.fault == "stale-activation":
            self.fault = ""
            return

        def workers():
            return set(subprocess.run(["pgrep", "-P", str(self.master)], capture_output=True,
                                      text=True, timeout=2).stdout.split())

        previous = workers()
        os.kill(self.master, signal.SIGHUP)
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            fresh = workers()
            if fresh and not (fresh & previous):
                return
            time.sleep(0.05)
        raise ReleaseError("fixture Gunicorn worker did not reload")

    def after_file(self):
        self.writes += 1
        if self.fault == f"kill-write-{self.writes}":
            os.kill(os.getpid(), signal.SIGKILL)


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
        Transaction(app, plan, FixtureRuntime(app, int(master), receipt, fault)).run(action)
    except ReleaseError as exc:
        sys.exit(str(exc))


class FrontendRehearsal(unittest.TestCase):
    profile = FRONTEND_PROFILE
    css_fingerprints = ()

    def git(self, root, *args):
        return controller.git(root, *args).decode().strip()

    def setUp(self):
        storage = tempfile.TemporaryDirectory(prefix="frontend-release-test-")
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        self.repo = self.root / "source"
        self.git(self.root, "clone", "-q", "--shared", "--no-checkout", str(controller.ROOT), str(self.repo))
        self.git(self.repo, "config", "user.email", "fixture@example.invalid")
        self.git(self.repo, "config", "user.name", "Fixture")
        self.git(self.repo, "init", "-q", "--bare", str(self.root / "remote"))
        self.git(self.repo, "remote", "set-url", "origin", str(self.root / "remote"))
        self.base, self.reviewed, self.source, self.bundle, self.digests = FRONTEND_PROFILES[self.profile]
        self.git(self.repo, "tag", BASE_TAG, self.base)
        self.git(self.repo, "checkout", "-q", "--detach", self.reviewed)
        self.manifest = self.repo / "docs/releases/fixture-frontend.md"
        self.manifest.write_text(
            f"Release tag: `{TARGET_TAG}`\nDeployment commit: `{TARGET_TAG}^{{commit}}`\n"
            f"Rollback tag: `{BASE_TAG}`\nRelease mode: `code-only`\nReviewed app commit: `{self.reviewed}`\n"
        )
        self.git(self.repo, "add", str(self.manifest))
        self.git(self.repo, "commit", "-qm", "Fixture release metadata only")
        self.git(self.repo, "tag", TARGET_TAG)
        self.git(self.repo, "push", "-q", "origin", f"refs/tags/{BASE_TAG}", f"refs/tags/{TARGET_TAG}")
        self.plan = controller.build_plan(self.repo, BASE_TAG, TARGET_TAG)
        self.assertEqual(self.plan["profile"], self.profile)

    def test_plan_does_not_allow_other_frontend_inputs(self):
        source = self.repo / self.source
        source.write_bytes(source.read_bytes() + b"\n")
        self.git(self.repo, "commit", "-qam", "Unreviewed frontend variation")
        self.git(self.repo, "tag", "-f", TARGET_TAG)
        self.git(self.repo, "push", "-q", "origin", f"+refs/tags/{TARGET_TAG}")
        with self.assertRaisesRegex(ReleaseError, "incompatible release input"):
            controller.build_plan(self.repo, BASE_TAG, TARGET_TAG)
        tampered = {**self.plan, "reviewed_sha": "0" * 40}
        self.app = self.root / "airbnb_agent"
        self.app.mkdir()
        with self.assertRaisesRegex(ReleaseError, "exact reviewed bundle"):
            Transaction(self.app, tampered, None)
        with self.assertRaisesRegex(ReleaseError, "static-manifest VM lane"):
            local_request("forward", self.plan)

    def work(self, action, receipt="", fault=""):
        return subprocess.run(
            [sys.executable, "-B", __file__, "worker", str(self.app), str(self.service.pid), action, str(receipt), fault],
            input=json.dumps(self.plan), text=True, capture_output=True, timeout=75,
        )

    def require_result(self, action, receipt="", fault="", code=0, message=None):
        result = self.work(action, receipt, fault)
        self.assertEqual(result.returncode, code, result.stderr)
        if message:
            self.assertIn(message, result.stderr)

    def test_exact_static_activation_rollback_and_recovery(self):
        data = controller.git(self.repo, "archive", self.base, "airbnb_agent")
        with tarfile.open(fileobj=io.BytesIO(data)) as baseline:
            baseline.extractall(self.root, filter="data")
        self.app = (self.root / "airbnb_agent").resolve()
        env = {**os.environ, "DEBUG": "False", "ALLOWED_HOSTS": "127.0.0.1",
               "SECRET_KEY": "isolated-release-test", "SITE_DOMAIN": "127.0.0.1:8179",
               "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "http"}
        dotenv = self.app / ".env"
        dotenv.write_text("DEBUG=False\nALLOWED_HOSTS=127.0.0.1\nSECRET_KEY=isolated-release-test\n")
        for args in (("migrate", "--noinput"), ("collectstatic", "--noinput")):
            subprocess.run([sys.executable, "-B", "manage.py", *args, "--verbosity=0"],
                           cwd=self.app, env=env, check=True, timeout=70)
        subprocess.run(
            [sys.executable, "-B", "manage.py", "shell", "-c",
             "from bookings.models import SiteSettings; from bookings.social_auth import sync_social_apps_from_env; "
             "SiteSettings.current(); sync_social_apps_from_env()"],
            cwd=self.app, env=env, check=True, capture_output=True, timeout=15,
        )
        (self.app / "media").mkdir()
        (self.app / "media/fixture.txt").write_text("preserve fixture media")
        (self.app / ".venv/bin").mkdir(parents=True)
        (self.app / ".venv/bin/python").symlink_to(sys.executable)
        with closing(sqlite3.connect(self.app / "db.sqlite3")) as db, db:
            db.execute("CREATE TABLE fixture_guard (value TEXT)")
            db.execute("INSERT INTO fixture_guard VALUES ('preserve')")
        identity = self.app / Transaction.IDENTITY
        before = json_bytes({"release": BASE_TAG, "commit_sha": self.base, "extra": "preserve"})
        identity.write_bytes(before)
        names = frontend_names(self.plan)
        source = self.app / self.bundle
        static = self.app / STATIC_MANIFEST
        target_asset = self.app / "staticfiles" / names["target"]
        base_static = file_state(static)
        if self.css_fingerprints:
            self.check_collected_css(env, names)
        guarded = {dotenv, self.app / "db.sqlite3", self.app / "media/fixture.txt"}
        guarded.update(p for p in (self.app / "staticfiles").rglob("*") if p.is_file() and p != static)
        before_guarded = {p: file_state(p) for p in guarded}
        self.service = subprocess.Popen(
            [sys.executable, "-Bm", "gunicorn", "config.wsgi:application", "--bind", "127.0.0.1:8179"],
            cwd=self.app, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.stop_service)
        runtime = Runtime(self.app, HEALTH)
        tx = Transaction(self.app, self.plan, runtime)

        def served(side):
            runtime.expect_bundle(tx, side)
            runtime.health()
            if self.profile == LOGIN_CSS_PROFILE:
                opener = build_opener(ProxyHandler({}))
                origin = HEALTH.rsplit("/", 1)[0]
                with opener.open(Request(origin + "/accounts/login/", headers={"DNT": "1"}), timeout=5) as response:
                    html = response.read()
                asset = "/static/" + names[side]
                self.assertIn(f'href="{asset}?'.encode(), html)
                with opener.open(origin + asset, timeout=5) as response:
                    self.assertEqual(response.read(), collected_bundle(self.plan, side)[1])
            self.assertEqual(file_state(source)[0], self.digests[side])
            self.assertFalse(tx.journal.exists())
            altered = sorted(str(p.relative_to(self.app)) for p in guarded if file_state(p) != before_guarded[p])
            self.assertEqual(altered, [])

        served("base")
        receipt = backup_fixture(self.app, self.base, BASE_TAG)
        with self.subTest("unexpected collected file is not overwritten"):
            target_asset.write_bytes(b"fixture collision")
            self.require_result("forward", receipt, code=1, message="expected absence")
            self.assertEqual(target_asset.read_bytes(), b"fixture collision")
            self.assertFalse(tx.journal.exists())
            target_asset.unlink()
            served("base")
        if self.css_fingerprints:
            self.check_css_runtime_rejections(target_asset, tx, receipt)
        with self.subTest("real HTTP forward and explicit rollback"):
            self.require_result("forward", receipt)
            self.assertEqual(json.loads(identity.read_bytes())["commit_sha"], self.plan["target_sha"])
            self.assertTrue(target_asset.is_file())
            served("target")
            next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
            self.require_result("rollback", next_receipt)
            self.assertEqual(json.loads(identity.read_bytes())["commit_sha"], self.base)
            self.assertFalse(target_asset.exists())
            self.assertEqual(file_state(static), base_static)
            served("base")
        receipt = backup_fixture(self.app, self.base, BASE_TAG)
        with self.subTest("stale served asset rejects healthy activation and restores baseline"):
            self.require_result("forward", receipt, fault="stale-activation", code=1,
                                message="served HTML does not reference")
            self.assertFalse(target_asset.exists())
            self.assertEqual(file_state(static), base_static)
            served("base")
        for fault in ("kill-write-1", "kill-write-2", "kill-write-3", "kill-after-identity"):
            with self.subTest(fault):
                saved_identity = identity.read_bytes()
                self.require_result("forward", receipt, fault=fault, code=-signal.SIGKILL)
                self.assertTrue(tx.journal.is_file())
                self.require_result("forward", receipt, code=1, message="unfinished release")
                self.require_result("recover")
                self.assertEqual(identity.read_bytes(), saved_identity)
                self.assertFalse(target_asset.exists())
                self.assertEqual(file_state(static), base_static)
                served("base")
        with self.subTest("interrupted rollback restores the verified target before retry"):
            self.require_result("forward", receipt)
            saved_identity = identity.read_bytes()
            next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
            self.require_result("rollback", next_receipt, fault="kill-write-3", code=-signal.SIGKILL)
            self.assertTrue(tx.journal.is_file())
            self.assertFalse(target_asset.exists())
            self.require_result("recover")
            self.assertEqual(identity.read_bytes(), saved_identity)
            served("target")
            self.require_result("rollback", next_receipt)
            self.assertFalse(target_asset.exists())
            self.assertEqual(file_state(static), base_static)
            served("base")
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture_guard").fetchall(), [("preserve",)])

    def check_collected_css(self, env, names):
        oracle = self.root / "django-oracle"
        oracle.mkdir()
        data = controller.git(self.repo, "archive", self.reviewed, "airbnb_agent")
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(oracle, filter="data")
        subprocess.run([sys.executable, "-B", "manage.py", "collectstatic", "--noinput", "--verbosity=0"],
                       cwd=oracle / "airbnb_agent", env=env, check=True, timeout=70)
        self.assertEqual(tuple(Path(names[side]).name for side in ("base", "target")),
                         self.css_fingerprints)
        for side, root in (("base", self.app), ("target", oracle / "airbnb_agent")):
            self.assertEqual(json.loads((root / STATIC_MANIFEST).read_bytes())["paths"][CSS_ASSET], names[side])
            actual = (root / "staticfiles" / names[side]).read_bytes()
            self.assertEqual(actual, collected_bundle(self.plan, side)[1])
            self.assertIn(f'url("/static/{CSS_IMAGE_COLLECTED}")'.encode(), actual)

    def check_css_runtime_rejections(self, target_asset, tx, receipt):
        with self.subTest("modified collected image fails closed"):
            image = self.app / "staticfiles" / CSS_IMAGE_COLLECTED
            original = image.read_bytes()
            try:
                image.write_bytes(original + b"unexpected")
                self.require_result("forward", receipt, code=1, message="collected CSS dependency")
                self.assertFalse(tx.journal.exists())
            finally:
                image.write_bytes(original)
        with self.subTest("unreviewed compressed target fails closed"):
            variant = target_asset.with_suffix(".css.br")
            try:
                variant.write_bytes(b"unexpected")
                self.require_result("forward", receipt, code=1, message="unexpected encoded copy")
                self.assertFalse(tx.journal.exists())
            finally:
                variant.unlink()

    def stop_service(self):
        self.service.terminate()
        try:
            self.service.wait(timeout=6)
        except subprocess.TimeoutExpired:
            self.service.kill()
            self.service.wait(timeout=3)


class CSSRehearsal(FrontendRehearsal):
    profile = CSS_PROFILE
    css_fingerprints = ("app.9fa9a8f2d1d5.css", "app.c0c6550e48d5.css")


class LoginCSSRehearsal(FrontendRehearsal):
    profile = LOGIN_CSS_PROFILE
    css_fingerprints = ("app.c0c6550e48d5.css", "app.170bb6d94fc2.css")

    def test_profile_pins_rollback_css_and_unchanged_dependencies(self):
        self.app = self.root / "airbnb_agent"
        self.app.mkdir()
        for side, name in (("base", self.bundle), ("target", self.bundle),
                           ("target", FRONTEND_JS), ("base", "bookings/static/" + CSS_IMAGE)):
            with self.subTest(side=side, name=name):
                plan = deepcopy(self.plan)
                plan[side][name][1] = 0o600
                with self.assertRaisesRegex(ReleaseError, "exact reviewed bundle and rollback"):
                    Transaction(self.app, plan, None)
        for key in ("base_sha", "reviewed_sha"):
            plan = {**self.plan, key: "0" * 40}
            with self.assertRaisesRegex(ReleaseError, "exact reviewed bundle and rollback"):
                Transaction(self.app, plan, None)


if __name__ == "__main__":
    if sys.argv[1:2] == ["worker"]:
        worker(*sys.argv[2:])
    else:
        unittest.main()
