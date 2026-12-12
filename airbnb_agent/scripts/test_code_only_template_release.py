"""Exact source release rehearsals using disposable Git, Django and loopback HTTP."""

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
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request

import code_only_release as controller
import code_only_transaction as transaction
from code_only_runtime import LocalCheckout, LocalGunicorn, Runtime, Systemd
from code_only_transaction import (
    AGENT_GUIDANCE_BASE_TAG, AGENT_GUIDANCE_PROFILE,
    AGENT_GUIDANCE_PROFILES, AGENT_PROMPT_BASE_TAG, AGENT_PROMPT_PROFILE,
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
RESTRICTED = {
    LOGIN_TEMPLATE: 0o600,
    LOGIN_TEST: 0o600,
    "bookings/forms.py": 0o600,
    "scripts/resume_airbnb_data_lake.sh": 0o700,
}
GUIDANCE_SOURCE = "bookings/services.py"
GUIDANCE_TEST = "bookings/tests.py"


def agent_wsgi(prompts=False):
    from config.wsgi import application
    from bookings.services import BookingAgentService

    def fixture(environ, start_response):
        if environ["PATH_INFO"] != "/fixture-agent-replies":
            return application(environ, start_response)
        agent = BookingAgentService(api_key="")
        text = (
            [agent._instructions(), agent._booking_workflow_context(), agent._response_template_context()]
            if prompts else [agent._setup_reply(None), agent._fallback_reply(None)]
        )
        body = json_bytes(text)
        start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
        return [body]

    return fixture


class TemplateRuntime(FixtureRuntime):
    def health(self):
        super().health()
        if (self.fault == "health-failure"
                and file_state(self.app / self.observed_path)[0] == self.candidate_fact[0]):
            self.fault = ""
            raise ReleaseError("injected template activation health failure")

    def preflight_failure(self, probe):
        # All configuration and records in this fixture are synthetic.
        raise AssertionError(probe.stderr.decode())


class LocalTemplateRuntime(LocalGunicorn, TemplateRuntime):
    def __init__(self, app, master, receipt, fault):
        TemplateRuntime.__init__(self, app, master, receipt, fault)
        # Reuse the real Git updates and the disposable Gunicorn activation.
        self.checkout = LocalCheckout(self.app)

    validate = FixtureRuntime.validate
    activate = FixtureRuntime.activate


def worker(app, master, action, receipt, fault, lane):
    plan = json.load(sys.stdin)
    if fault == "kill-after-identity":
        original_remove = transaction.remove

        def interrupt(path):
            if path.name == "pending.json":
                os.kill(os.getpid(), signal.SIGKILL)
            original_remove(path)

        transaction.remove = interrupt
    try:
        runtime_type = LocalTemplateRuntime if lane == "local" else TemplateRuntime
        runtime = runtime_type(app, int(master), receipt, fault)
        runtime.observed_path = GUIDANCE_SOURCE if plan["profile"] in AGENT_GUIDANCE_PROFILES else LOGIN_TEMPLATE
        runtime.candidate_fact = plan["target"][runtime.observed_path]
        Transaction(app, plan, runtime).run(action)
    except ReleaseError as exc:
        sys.exit(str(exc))


class TemplateRehearsal(unittest.TestCase):
    profile = LOGIN_PROFILE
    lane = "strict"
    base_tag = BASE_TAG
    observed_path = LOGIN_TEMPLATE
    companion_path = LOGIN_TEST
    restricted = RESTRICTED
    wsgi = "config.wsgi:application"

    def revisions(self):
        return LOGIN_PROFILES[self.profile][:2]

    def git(self, root, *args):
        return controller.git(root, *args).decode().strip()

    def setUp(self):
        self.base, self.reviewed = self.revisions()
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
        if self.base_tag == BASE_TAG:
            self.git(self.repo, "tag", self.base_tag, self.base)
        self.assertEqual(self.git(self.repo, "rev-parse", self.base_tag + "^{commit}"), self.base)
        self.git(self.repo, "checkout", "-q", "--detach", self.reviewed)
        manifest = self.repo / "docs/releases/fixture-login.md"
        manifest.write_text(
            f"Release tag: `{TARGET_TAG}`\nDeployment commit: `{TARGET_TAG}^{{commit}}`\n"
            f"Rollback tag: `{self.base_tag}`\nRelease mode: `code-only`\nReviewed app commit: `{self.reviewed}`\n"
        )
        self.git(self.repo, "add", str(manifest))
        self.git(self.repo, "commit", "-qm", "Fixture release metadata only")
        self.git(self.repo, "tag", TARGET_TAG)
        self.git(self.repo, "push", "-q", "origin", f"refs/tags/{self.base_tag}", f"refs/tags/{TARGET_TAG}")
        self.plan = controller.build_plan(self.repo, self.base_tag, TARGET_TAG)
        self.assertEqual(self.plan["profile"], self.profile)
        self.assertEqual(set(self.plan["delta"]), {self.observed_path, self.companion_path})
        self.app = self.root / "airbnb_agent"
        self.app.mkdir()

    def test_unreviewed_app_edits_are_not_release_metadata(self):
        original = self.plan["target_sha"]
        for name in (self.observed_path, "bookings/templates/registration/signup.html",
                     "bookings/social_auth.py", FRONTEND_CSS):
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
                    controller.build_plan(self.repo, self.base_tag, TARGET_TAG)

    def test_payload_drift_is_rejected_before_runtime_access(self):
        mutations = {
            "wrong baseline": lambda p: p.update(base_sha="0" * 40),
            "wrong candidate": lambda p: p.update(reviewed_sha="0" * 40),
            "unknown profile": lambda p: p.update(profile="arbitrary-template"),
            "other pinned profile": lambda p: p.update(
                profile=LOGIN_PROFILE if self.profile == RECOVERY_PROFILE else RECOVERY_PROFILE
            ),
            "missing primary": lambda p: p["delta"].pop(self.observed_path),
            "missing companion": lambda p: p["delta"].pop(self.companion_path),
            "wrong primary mode": lambda p: p["target"][self.observed_path].__setitem__(1, 0o755),
            "wrong companion mode": lambda p: p["base"][self.companion_path].__setitem__(1, 0o755),
            "changed primary bytes": lambda p: p["delta"][self.observed_path].__setitem__(1, encoded(b"unreviewed")),
            "changed companion bytes": lambda p: p["delta"][self.companion_path].__setitem__(1, encoded(b"unreviewed")),
            "changed rollback bytes": lambda p: p["delta"][self.observed_path].__setitem__(0, encoded(b"wrong rollback")),
            "changed companion rollback": lambda p: p["delta"][self.companion_path].__setitem__(0, encoded(b"wrong rollback")),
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
        if self.profile == LOGIN_PROFILE:
            self.assertFalse(Transaction(self.app, self.plan, LocalGunicorn(self.app, HEALTH, 2)).preserve_modes)

    def work(self, action, receipt="", fault="", code=0):
        result = subprocess.run(
            [sys.executable, "-B", __file__, "worker", str(self.app), str(self.service.pid),
             action, str(receipt), fault, self.lane],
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

    def prepare_runtime(self):
        if self.lane == "local":
            self.app.rmdir()
            self.git(self.root, "clone", "-q", "--shared", "--no-checkout", str(self.repo), str(self.root / "checkout"))
            checkout = self.root / "checkout"
            self.git(checkout, "config", "user.email", "fixture@example.invalid")
            self.git(checkout, "config", "user.name", "Fixture")
            self.git(checkout, "checkout", "-qb", "fixture-owner", self.base)
            self.app = checkout / "airbnb_agent"
            note = checkout / "fixture-owner.md"
            note.write_text("staged owner note\n")
            self.git(checkout, "add", note.name)
            note.write_text("unstaged owner note\n")
            (checkout / "fixture-untracked.md").write_text("untracked owner note\n")
            for name, mode in self.restricted.items():
                (self.app / name).chmod(mode)
        else:
            data = controller.git(self.repo, "archive", self.base, "airbnb_agent")
            with tarfile.open(fileobj=io.BytesIO(data)) as baseline:
                baseline.extractall(self.root, filter="data")

    def assert_served(self, side):
        html = self.rejected_login()
        self.assertEqual(html.count(ERROR), int(self.profile == RECOVERY_PROFILE or side == "target"))
        self.assertEqual(html.count(HELP_TARGET), int(self.profile == RECOVERY_PROFILE and side == "target"))

    def test_forward_rollback_and_interrupted_recovery_with_real_http(self):
        self.prepare_runtime()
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
        identity.write_bytes(json_bytes({"release": self.base_tag, "commit_sha": self.base}))
        if self.lane == "local":
            identity.chmod(0o600)
        self.service = subprocess.Popen(
            [sys.executable, "-Bm", "gunicorn", self.wsgi, "--bind", "127.0.0.1:8179"],
            cwd=self.app, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.addCleanup(self.stop_service)
        runtime = LocalGunicorn(self.app, HEALTH, self.service.pid) if self.lane == "local" else Runtime(self.app, HEALTH)
        tx = Transaction(self.app, self.plan, runtime)
        runtime.expect_bundle(tx, "base")
        runtime.health()
        guarded = {dotenv, self.app / "db.sqlite3", self.app / "media/fixture.txt"}
        static_files = {p for p in (self.app / "staticfiles").rglob("*") if p.is_file()}
        guarded.update(static_files)
        before = {p: file_state(p) for p in guarded}
        starting_modes = {name: file_state(self.app / name)[1] for name in self.plan["base"]}
        owner_ref = "refs/heads/fixture-owner"
        if self.lane == "local":
            for name, mode in self.restricted.items():
                self.assertEqual(starting_modes[name], mode)
            strict = Transaction(self.app, self.plan, Runtime(self.app, HEALTH))
            with self.assertRaisesRegex(ReleaseError, "unexpected source or owner file"):
                strict.verify("base")
            self.assertFalse(strict.journal.exists())
            self.assertEqual(self.git(self.app.parent, "rev-parse", "HEAD"), self.base)
            tx.bind_local_modes(starting_modes)

        def served(side):
            runtime.expect_bundle(tx, side)
            runtime.health()
            tx.verify(side)
            self.assert_served(side)
            self.assertEqual(tx.read_identity()[2], side)
            if self.lane == "local":
                if identity.exists():
                    self.assertEqual(file_state(identity)[1], 0o600)
                self.assertEqual({name: file_state(self.app / name)[1] for name in starting_modes}, starting_modes)
                checkout = runtime.checkout
                sha = self.plan[f"{side}_sha"]
                self.assertEqual(checkout.head(), [sha, owner_ref if side == "base" else None])
                self.assertEqual(checkout.git("rev-parse", owner_ref).decode().strip(), self.base)
                paths = ["airbnb_agent/" + name for name in self.plan["delta"]]
                self.assertEqual(checkout.index(paths), checkout.tree(sha, paths))
                self.assertEqual(self.git(self.app.parent, "show", ":fixture-owner.md"), "staged owner note")
                self.assertEqual((self.app.parent / "fixture-owner.md").read_text(), "unstaged owner note\n")
                self.assertEqual((self.app.parent / "fixture-untracked.md").read_text(), "untracked owner note\n")
            self.assertFalse(tx.journal.exists())
            self.assertEqual({p: file_state(p) for p in guarded}, before)
            self.assertEqual({p for p in (self.app / "staticfiles").rglob("*") if p.is_file()}, static_files)

        served("base")
        receipt = backup_fixture(self.app, self.base, self.base_tag)
        with self.subTest("real HTTP forward and rollback refresh warmed workers"):
            self.work("forward", receipt)
            served("target")
            next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
            self.work("rollback", next_receipt)
            served("base")
        receipt = backup_fixture(self.app, self.base, self.base_tag)
        with self.subTest("failed health restores original source and identity"):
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
                if self.profile == AGENT_PROMPT_PROFILE and fault == "kill-after-identity":
                    record = json.loads(tx.journal.read_bytes())
                    advanced = identity.read_bytes()
                    self.assertEqual(json.loads(advanced)["commit_sha"], self.plan["target_sha"])
                    tx.journal.write_bytes(json_bytes({**record, "plan_sha256": "0" * 64}))
                    self.assertIn("exact original release plan", self.work("recover", code=1).stderr)
                    self.assertEqual(identity.read_bytes(), advanced)
                    tx.journal.write_bytes(json_bytes(record))
                    identity.write_bytes(json_bytes({"release": self.base_tag, "commit_sha": "0" * 40}))
                    self.assertIn("identity does not match", self.work("recover", code=1).stderr)
                    self.assertTrue(tx.journal.exists())
                    identity.write_bytes(advanced)
                if self.lane == "local" and fault == "kill-after-identity":
                    record = json.loads(tx.journal.read_bytes())
                    self.assertEqual(record["local_modes"], starting_modes)
                    for fields in ({"local_modes": {}}, {"local_modes_sha256": "0" * 64}):
                        tx.journal.write_bytes(json_bytes({**record, **fields}))
                        self.assertIn("mode snapshot", self.work("recover", code=1).stderr)
                    invalid = {**record, "local_modes": {**starting_modes, self.observed_path: "0600"}}
                    invalid["local_modes_sha256"] = tx.mode_record_hash(invalid)
                    tx.journal.write_bytes(json_bytes(invalid))
                    self.assertIn("invalid local release mode snapshot", self.work("recover", code=1).stderr)
                    legacy = {k: v for k, v in record.items() if not k.startswith("local_modes")}
                    tx.journal.write_bytes(json_bytes(legacy))
                    self.assertIn("unexpected source", self.work("recover", code=1).stderr)
                    tx.journal.write_bytes(json_bytes(record))
                    unchanged = self.app / "bookings/forms.py"
                    unchanged.chmod(0o644)
                    self.assertIn("unexpected source", self.work("recover", code=1).stderr)
                    unchanged.chmod(0o600)
                    identity.chmod(0o644)
                    self.assertIn("identity mode differs", self.work("recover", code=1).stderr)
                    identity.chmod(0o600)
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
        if self.lane == "local":
            with self.subTest("first local release uses private identity and preserves original absence on recovery"):
                identity.unlink()
                receipt = backup_fixture(self.app, self.base, self.base_tag)
                self.work("forward", receipt, "kill-after-identity", code=-signal.SIGKILL)
                self.assertEqual(file_state(identity)[1], 0o600)
                self.work("recover")
                self.assertFalse(identity.exists())
                served("base")
                self.work("forward", receipt)
                served("target")
                next_receipt = backup_fixture(self.app, self.plan["target_sha"], TARGET_TAG)
                self.work("rollback", next_receipt)
                served("base")
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture_guard").fetchall(), [("preserve",)])


class RecoveryTemplateRehearsal(TemplateRehearsal):
    profile = RECOVERY_PROFILE


class PrivateModeRehearsal(RecoveryTemplateRehearsal):
    lane = "local"

    def test_original_tooling_rejects_restricted_checkout_before_source_mutation(self):
        self.prepare_runtime()
        before = {name: file_state(self.app / name) for name in self.plan["base"]}
        self.assertEqual({n: state[0] for n, state in before.items()},
                         {n: state[0] for n, state in self.plan["base"].items()})
        original = controller.git(
            self.repo, "show", "6ec70a8:airbnb_agent/scripts/code_only_transaction.py"
        )
        scope = {}
        exec(compile(original, "<original-reviewed-transaction>", "exec"), scope)
        identity = self.app / Transaction.IDENTITY
        identity.write_bytes(json_bytes({"release": BASE_TAG, "commit_sha": self.base}))
        tx = scope["Transaction"](self.app, self.plan, LocalGunicorn(self.app, HEALTH, 2))
        with self.assertRaisesRegex(scope["ReleaseError"], "unexpected source or owner file"):
            tx.run("forward")
        self.assertFalse(tx.journal.exists())
        self.assertEqual(before, {name: file_state(self.app / name) for name in before})
        self.assertEqual(self.git(self.app.parent, "rev-parse", "HEAD"), self.base)

    def test_narrow_modes_and_unsafe_sources_fail_closed(self):
        self.prepare_runtime()
        local = LocalGunicorn(self.app, HEALTH, 2)
        tx = Transaction(self.app, self.plan, local)
        tx.capture_local_modes()
        tx.verify("base")
        for adapter in (Runtime(self.app, HEALTH), Systemd(self.app, "mladis", HEALTH)):
            strict = Transaction(self.app, {**self.plan, "preserve_modes": True}, adapter)
            self.assertFalse(strict.preserve_modes)
            with self.assertRaisesRegex(ReleaseError, "unexpected source"):
                strict.verify("base")
        self.assertFalse(Transaction(self.app, self.plan, LocalGunicorn(self.root, HEALTH, 2)).preserve_modes)
        for name, mode in ((LOGIN_TEMPLATE, 0o640), ("scripts/resume_airbnb_data_lake.sh", 0o600)):
            source = self.app / name
            with self.subTest(name=name, mode=oct(mode)):
                source.chmod(mode)
                with self.assertRaisesRegex(ReleaseError, "invalid local release mode snapshot"):
                    tx.capture_local_modes()
                source.chmod(RESTRICTED[name])
        # Some host filesystems strip set-ID bits; exercise the observed mode directly.
        with patch.object(tx, "source_state", side_effect=lambda path: (
            [file_state(path)[0], 0o4600] if path == self.app / LOGIN_TEMPLATE else file_state(path)
        )):
            with self.assertRaisesRegex(ReleaseError, "invalid local release mode snapshot"):
                tx.capture_local_modes()

        source = self.app / LOGIN_TEMPLATE
        contents = source.read_bytes()
        source.write_bytes(contents + b"\nunreviewed")
        with self.assertRaisesRegex(ReleaseError, "unexpected source"):
            tx.verify("base")
        source.write_bytes(contents)
        with patch.object(transaction.os, "getuid", return_value=source.stat().st_uid + 1):
            with self.assertRaisesRegex(ReleaseError, "unexpected release file owner"):
                tx.verify("base")
        hardlink = self.root / "hardlink"
        os.link(source, hardlink)
        with self.assertRaisesRegex(ReleaseError, "not an independent regular file"):
            tx.verify("base")
        hardlink.unlink()
        source.rename(hardlink)
        source.symlink_to(hardlink)
        with self.assertRaisesRegex(ReleaseError, "not an independent regular file"):
            tx.verify("base")
        source.unlink()
        hardlink.rename(source)
        templates = source.parent
        original = templates.with_name("held-registration")
        templates.rename(original)
        templates.symlink_to(original, target_is_directory=True)
        with self.assertRaisesRegex(ReleaseError, "symlink or missing release directory"):
            tx.verify("base")


class AgentGuidanceRehearsal(TemplateRehearsal):
    profile = AGENT_GUIDANCE_PROFILE
    base_tag = AGENT_GUIDANCE_BASE_TAG
    observed_path = GUIDANCE_SOURCE
    companion_path = GUIDANCE_TEST
    restricted = {
        **{name: mode for name, mode in RESTRICTED.items() if name not in {LOGIN_TEMPLATE, LOGIN_TEST}},
        GUIDANCE_SOURCE: 0o600,
        GUIDANCE_TEST: 0o600,
    }
    wsgi = "test_code_only_template_release:agent_wsgi()"

    def revisions(self):
        return AGENT_GUIDANCE_PROFILES[self.profile][:2]

    def setUp(self):
        super().setUp()
        self.environment["PYTHONPATH"] = str(Path(__file__).resolve().parent)

    def assert_served(self, side):
        opener = build_opener(ProxyHandler({}))
        with opener.open(HEALTH.removesuffix("/healthz") + "/fixture-agent-replies", timeout=5) as response:
            replies = json.load(response)
        self.assertEqual(len(replies), 2)
        for reply in replies:
            self.assertIn("Next step\n", reply)
            self.assertEqual("$200" in reply, side == "base")
            self.assertEqual("Submitting does not charge or authorize payment" in reply, side == "target")

    def test_same_rollback_sha_under_a_different_tag_is_rejected(self):
        alias = "release/fixture-wrong-agent-rollback"
        self.git(self.repo, "tag", alias, self.base)
        manifest = self.repo / "docs/releases/fixture-login.md"
        manifest.write_text(manifest.read_text().replace(self.base_tag, alias))
        self.git(self.repo, "commit", "-qam", "Fixture with wrong rollback tag")
        self.git(self.repo, "tag", "-f", TARGET_TAG)
        self.git(self.repo, "push", "-q", "origin", f"refs/tags/{alias}", f"+refs/tags/{TARGET_TAG}")
        with self.assertRaisesRegex(ReleaseError, "exact reviewed change and rollback"):
            controller.build_plan(self.repo, alias, TARGET_TAG)

    def test_profile_cannot_be_omitted_or_run_with_drifted_snapshot(self):
        for mutate in (
            lambda p: p.pop("profile"),
            lambda p: p.update(base_tag="release/fixture-wrong-agent-rollback"),
            lambda p: p["base"]["bookings/forms.py"].__setitem__(0, "0" * 64),
            lambda p: p["base"].pop("bookings/forms.py") and p["target"].pop("bookings/forms.py"),
        ):
            plan = deepcopy(self.plan)
            mutate(plan)
            with self.assertRaisesRegex(ReleaseError, "exact reviewed Python files and rollback"):
                Transaction(self.app, plan, LocalGunicorn(self.app, HEALTH, 2))
        self.assertFalse((self.app / ".mladis-code-only").exists())


class LocalAgentGuidanceRehearsal(AgentGuidanceRehearsal):
    lane = "local"

    def test_only_verified_local_adapter_preserves_allowed_owned_modes(self):
        self.prepare_runtime()
        tx = Transaction(self.app, self.plan, LocalGunicorn(self.app, HEALTH, 2))
        tx.capture_local_modes()
        tx.verify("base")
        for other in (Systemd(self.app, "mladis", HEALTH), LocalGunicorn(self.root, HEALTH, 2)):
            strict = Transaction(self.app, {**self.plan, "preserve_modes": True}, other)
            self.assertFalse(strict.preserve_modes)
            with self.assertRaisesRegex(ReleaseError, "unexpected source"):
                strict.verify("base")
        path = self.app / self.observed_path
        path.chmod(0o640)
        with self.assertRaisesRegex(ReleaseError, "invalid local release mode snapshot"):
            tx.capture_local_modes()
        path.chmod(0o600)
        identity = self.app / Transaction.IDENTITY
        identity.write_bytes(json_bytes({"release": self.base_tag, "commit_sha": "0" * 40}))
        identity.chmod(0o600)
        with self.assertRaisesRegex(ReleaseError, "identity does not match"):
            tx.read_identity()


class AgentPromptRehearsal(AgentGuidanceRehearsal):
    profile = AGENT_PROMPT_PROFILE
    base_tag = AGENT_PROMPT_BASE_TAG
    wsgi = "test_code_only_template_release:agent_wsgi(True)"

    def assert_served(self, side):
        opener = build_opener(ProxyHandler({}))
        with opener.open(HEALTH.removesuffix("/healthz") + "/fixture-agent-replies", timeout=5) as response:
            prompts = json.load(response)
        self.assertEqual(len(prompts), 3)
        for prompt, old_text in zip(prompts, (
            "the secure deposit-hold step appears", "Make secure deposit hold", "refundable $200 USD",
        ), strict=True):
            self.assertEqual(old_text in prompt, side == "base")
            self.assertEqual("does not charge or authorize payment" in prompt, side == "target")
            self.assertEqual("follows reviewed terms" in prompt, side == "target")

    def test_prior_agent_profile_cannot_substitute_for_the_exact_prompt_profile(self):
        with self.assertRaisesRegex(ReleaseError, "exact reviewed Python files and rollback"):
            Transaction(self.app, {**self.plan, "profile": AGENT_GUIDANCE_PROFILE}, None)


class LocalAgentPromptRehearsal(AgentPromptRehearsal, LocalAgentGuidanceRehearsal):
    pass


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        worker(*sys.argv[2:])
    else:
        unittest.main()
