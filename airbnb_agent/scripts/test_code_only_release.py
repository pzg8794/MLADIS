"""Offline tests for the release controller, durable transaction and service adapters."""

import fcntl
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import signal
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from unittest.mock import patch

import code_only_release as controller
from code_only_runtime import (
    LocalCheckout, LocalGunicorn, Runtime, Systemd, STATIC_MANIFEST, RATINGS_KEYS, collected_bundle,
    inspect_backup_archive, verify_backup_receipt,
)
from code_only_transaction import (
    AGENT_PROMPT_BASE, AGENT_PROMPT_BASE_TAG, RATINGS_AUTHORING_PATHS, RATINGS_INPUTS, RATINGS_PROFILE,
    RATINGS_PROFILES, RATINGS_REVIEWED, RATINGS_RESTORATION_PROFILE, RATINGS_RESTORATION_REVIEWED,
    RATINGS_ROTATION_TEST, RATINGS_RUNTIME_PATHS, ReleaseError, Transaction, digest, encoded, file_state,
    json_bytes, ratings_inputs,
)

BASE = "1" * 40
TARGET = "2" * 40
FIRST = "bookings/agent_faq.py"
SECOND = "bookings/agent_inquiry_guidance.py"
ENV = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}


def backup_fixture(app, sha, tag, *, stamp=None, manifest_sha=None):
    parent = app / "runtime_backups"
    parent.mkdir(exist_ok=True)
    archive = parent / "mladis-runtime-fixture.tar.gz"
    with tarfile.open(archive, "w:gz") as output:
        output.add(app / "db.sqlite3", arcname="fixture/db.sqlite3")
        output.add(app / "media", arcname="fixture/media")
        now = stamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        content = (
            f"created_at_utc={now}\napp_dir={app}\ndb_path={app}/db.sqlite3\n"
            f"media_dir={app}/media\ngit_commit={manifest_sha or sha}\n"
        ).encode()
        member = tarfile.TarInfo("fixture/manifest.txt")
        member.size = len(content)
        output.addfile(member, io.BytesIO(content))
    archive.chmod(0o600)
    receipt = parent / "fixture-receipt.json"
    receipt.write_bytes(json_bytes({
        "archive": archive.name, "sha256": digest(archive.read_bytes()),
        "bytes": archive.stat().st_size, "starting_sha": sha, "starting_tag": tag,
    }))
    receipt.chmod(0o600)
    return receipt


class RatingsFixtureActivation:
    """Prove worker rollover against the actual isolated HTTP application."""

    def validate(self, recovery):
        os.kill(self.fixture_pid, 0)

    def activate(self):
        if self.fault == "stale":
            self.fault = ""
            if isinstance(self, LocalGunicorn):
                raise ReleaseError("fixture Gunicorn did not replace the previous worker generation")
            return
        previous = self.fixture_workers()
        os.kill(self.fixture_pid, signal.SIGHUP)
        for _ in range(120):
            workers = self.fixture_workers()
            if workers and not (workers & previous):
                return
            time.sleep(0.05)
        raise ReleaseError("isolated Gunicorn failed to reload")

    def fixture_workers(self):
        return set(subprocess.run(["pgrep", "-P", str(self.fixture_pid)],
                                  capture_output=True, text=True, timeout=2).stdout.split())

    def after_file(self):
        self.writes += 1
        if self.fault == f"kill-{self.writes}":
            os.kill(os.getpid(), signal.SIGKILL)

    def preflight_failure(self, probe):
        raise AssertionError(probe.stderr.decode())


def ratings_worker(app, port, pid, layout, action, receipt, fault):
    import code_only_transaction as engine

    class LocalFixture(RatingsFixtureActivation, LocalGunicorn):
        pass

    class CollectedFixture(RatingsFixtureActivation, Systemd):
        pass

    plan = json.load(sys.stdin)
    health = f"http://127.0.0.1:{port}/healthz"
    if layout == "local":
        adapter = LocalFixture(app, health, int(pid), receipt, ratings_plan=plan)
    else:
        adapter = CollectedFixture(app, "fixture", health, receipt)
    adapter.fixture_pid, adapter.fault, adapter.writes = int(pid), fault, 0
    adapter.python = Path(sys.executable)
    if fault == "kill-identity":
        original = engine.remove

        def interrupt(path):
            if path.name == "pending.json":
                os.kill(os.getpid(), signal.SIGKILL)
            original(path)

        engine.remove = interrupt
    try:
        Transaction(app, plan, adapter).run(action)
    except ReleaseError as error:
        sys.exit(str(error))


@unittest.skipUnless(os.environ.get("MLADIS_TEST_EXACT_PAYLOAD") == "1", "requires existing Django dependencies")
class GuestRatingsReleaseTests(unittest.TestCase):
    target_tag = "release/isolated-ratings-fixture"
    profile = RATINGS_PROFILE
    reviewed = RATINGS_REVIEWED

    def setUp(self):
        storage = tempfile.TemporaryDirectory(prefix="ratings-release-")
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        self.repo = self.root / "source"
        self.git_at(self.root, "clone", "-q", "--shared", "--no-checkout", str(controller.ROOT), str(self.repo))
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        self.git_at(self.root, "init", "-q", "--bare", str(self.root / "remote"))
        self.git("remote", "set-url", "origin", str(self.root / "remote"))
        self.git("tag", "-f", AGENT_PROMPT_BASE_TAG, AGENT_PROMPT_BASE)
        self.git("checkout", "-q", "--detach", self.reviewed)
        self.manifest = self.repo / "docs/releases/isolated-ratings-fixture.md"
        self.manifest.write_text(
            f"Release tag: `{self.target_tag}`\nRollback tag: `{AGENT_PROMPT_BASE_TAG}`\n"
            f"Deployment commit: `{self.target_tag}^{{commit}}`\n"
            f"Release mode: `code-only`\nReviewed app commit: `{self.reviewed}`\n"
        )
        self.git("add", str(self.manifest))
        self.git("commit", "-qm", "Isolated manifest")
        self.tag_fixture()
        self.plan = controller.build_plan(self.repo, AGENT_PROMPT_BASE_TAG, self.target_tag)
        self.app = self.repo / "airbnb_agent"

    @staticmethod
    def git_at(root, *args):
        return controller.git(root, *args)

    def git(self, *args):
        return self.git_at(self.repo, *args)

    def tag_fixture(self):
        # The only ref destination is the local disposable bare repository.
        self.git("tag", "-f", self.target_tag)
        self.git("push", "-q", "origin", f"+refs/tags/{self.target_tag}",
                 f"+refs/tags/{AGENT_PROMPT_BASE_TAG}")

    def test_exact_plan_and_tampered_inputs(self):
        self.assertEqual(self.plan["profile"], self.profile)
        self.assertEqual(set(self.plan["delta"]), RATINGS_RUNTIME_PATHS)
        self.assertEqual([len(self.plan[k]) for k in ("base", "target")], [210, 210])
        for key, wrong in (("profile", None), ("base_tag", "release/wrong"), ("reviewed_sha", "0" * 40)):
            with self.subTest(key=key), self.assertRaises(ReleaseError):
                Transaction(self.app, {**self.plan, key: wrong}, None)
        corrupt = deepcopy(self.plan)
        corrupt["target"]["config/settings.py"][0] = "0" * 64
        with self.assertRaisesRegex(ReleaseError, "exact reviewed source"):
            Transaction(self.app, corrupt, None)
        for name in RATINGS_RUNTIME_PATHS:
            forged = deepcopy(self.plan)
            forged["delta"][name][1] = encoded(b"not reviewed")
            with self.subTest(name=name), self.assertRaisesRegex(ReleaseError, "invalid target content"):
                Transaction(self.app, forged, None)
        self.git("commit", "--allow-empty", "-qm", "Not a direct reviewed child")
        self.tag_fixture()
        with self.assertRaisesRegex(ReleaseError, "manifest-only child"):
            controller.build_plan(self.repo, AGENT_PROMPT_BASE_TAG, self.target_tag)
        self.git("checkout", "-q", "--detach", self.plan["target_sha"])
        self.git("tag", "-f", AGENT_PROMPT_BASE_TAG, AGENT_PROMPT_BASE + "^")
        self.tag_fixture()
        with self.assertRaisesRegex(ReleaseError, "exact reviewed change|rollback"):
            controller.build_plan(self.repo, AGENT_PROMPT_BASE_TAG, self.target_tag)

    def isolated_env(self, debug, port):
        return {**ENV, "TMPDIR": str(self.root), "DEBUG": str(debug), "ALLOWED_HOSTS": "127.0.0.1",
                "SECRET_KEY": "disposable-ratings-release-test", "SITE_DOMAIN": f"127.0.0.1:{port}",
                "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "http"}

    def manage(self, app, env, *args):
        subprocess.run([sys.executable, "-B", "manage.py", *args, "--verbosity=0"],
                       cwd=app, env=env, check=True, timeout=75, capture_output=True)

    def fixture(self, layout):
        import socket

        local = layout == "local"
        if local:
            self.git("checkout", "-q", "-b", "owner", AGENT_PROMPT_BASE)
        else:
            self.git("checkout", "-q", "--detach", AGENT_PROMPT_BASE)
        with closing(socket.socket()) as listener:
            listener.bind(("127.0.0.1", 0))
            self.port = listener.getsockname()[1]
        env = self.isolated_env(local, self.port)
        cfg = self.app / ".env"
        cfg.write_text(f"DEBUG={local}\nALLOWED_HOSTS=127.0.0.1\nSECRET_KEY=disposable-ratings-release-test\n")
        cfg.chmod(0o600)
        self.manage(self.app, env, "migrate", "--noinput")
        if not local:
            self.manage(self.app, env, "collectstatic", "--noinput")
            oracle = self.root / "oracle"
            oracle.mkdir()
            with tarfile.open(fileobj=io.BytesIO(self.git("archive", self.reviewed, "airbnb_agent"))) as archive:
                archive.extractall(oracle, filter="data")
            self.manage(oracle / "airbnb_agent", env, "collectstatic", "--noinput")
            for side, app in (("base", self.app), ("target", oracle / "airbnb_agent")):
                manifest = json.loads((app / STATIC_MANIFEST).read_bytes())["paths"]
                for key in RATINGS_KEYS:
                    fingerprint, expected = collected_bundle(self.plan, side, key)
                    self.assertEqual(manifest[key], fingerprint)
                    self.assertEqual((app / "staticfiles" / fingerprint).read_bytes(), expected)
        (self.app / "media").mkdir()
        (self.app / "media" / "fixture.txt").write_bytes(b"preserve ratings fixture media\n")
        with closing(sqlite3.connect(self.app / "db.sqlite3")) as db, db:
            db.execute("CREATE TABLE fixture_guard (value TEXT)")
            db.execute("INSERT INTO fixture_guard VALUES ('preserved')")
        self.manage(self.app, env, "shell", "-c", "from bookings.models import SiteSettings; SiteSettings.current()")
        self.identity = self.app / Transaction.IDENTITY
        self.identity.write_bytes(json_bytes({"release": AGENT_PROMPT_BASE_TAG, "commit_sha": AGENT_PROMPT_BASE}))
        self.identity.chmod(0o600 if local else 0o644)
        if local:
            for name, (_, mode) in self.plan["base"].items():
                (self.app / name).chmod({0o644: 0o600, 0o755: 0o700}[mode])
            for name in RATINGS_AUTHORING_PATHS:
                (self.repo / name).chmod(0o600)
            self.owner_paths = self.git("ls-files", "docs").decode().splitlines()[:6]
            for name in self.owner_paths:
                with (self.repo / name).open("ab") as output:
                    output.write(b"unrelated fixture owner edit\n")
            self.original_changes = self.git("diff", "--binary", "HEAD", "--", *self.owner_paths)
            self.original_refs = self.git("for-each-ref", "refs/heads/")
        self.layout = layout
        self.url = f"http://127.0.0.1:{self.port}"
        settings_dir = self.root / "fixture-settings"
        settings_dir.mkdir()
        (settings_dir / "ratings_fixture_settings.py").write_text(
            "from config.settings import *\n"
            "SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'\n"
            "DATABASES['default'].update(NAME=(BASE_DIR / 'db.sqlite3').as_uri() + '?mode=ro', OPTIONS={'uri': True})\n"
        )
        serve_env = {**env, "PYTHONPATH": str(settings_dir), "DJANGO_SETTINGS_MODULE": "ratings_fixture_settings"}
        self.runner = subprocess.Popen(
            [sys.executable, "-Bm", "gunicorn", "config.wsgi:application", "--bind", self.url.removeprefix("http://")],
            cwd=self.app, env=serve_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.stop_fixture)
        from urllib.request import Request, ProxyHandler, build_opener
        opener = build_opener(ProxyHandler({}))
        for _ in range(100):
            try:
                with opener.open(Request(self.url + "/healthz"), timeout=1) as response:
                    if response.read() == b"ok":
                        break
            except OSError:
                time.sleep(0.05)
        else:
            self.fail("isolated Gunicorn not ready")
        return env

    def stop_fixture(self):
        self.runner.terminate()
        try:
            self.runner.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.runner.kill()
            self.runner.wait(timeout=5)

    def run_worker(self, action, receipt="", *, fault="", code=0, message=""):
        result = subprocess.run(
            [sys.executable, "-B", __file__, "ratings-worker", str(self.app), str(self.port), str(self.runner.pid),
             self.layout, action, str(receipt), fault], input=json.dumps(self.plan), text=True, env=ENV,
            capture_output=True, timeout=85,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def verify_side(self, side):
        from urllib.request import ProxyHandler, Request, build_opener

        adapter = Runtime(self.app, self.url + "/healthz")
        adapter.expect_bundle(Transaction(self.app, self.plan, adapter), side)
        adapter.health()
        sha = self.plan[f"{side}_sha"]
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], sha)
        self.assertEqual(self.identity.stat().st_mode & 0o777, 0o600 if self.layout == "local" else 0o644)
        with build_opener(ProxyHandler({})).open(Request(self.url + "/api/site/summary/", headers={
            "DNT": "1", "Cookie": "mladis_analytics_consent=denied",
        }), timeout=5) as response:
            self.assertEqual(sorted(stay["rating"] for stay in json.load(response)["stays"]),
                             ["4.69", "4.88", "4.93"] if side == "target" else ["", "", ""])
        for name in self.plan[side]:
            sha256, mode = self.plan[side][name]
            if self.layout == "local":
                mode = {0o644: 0o600, 0o755: 0o700}[mode]
            self.assertEqual(file_state(self.app / name), [sha256, mode], name)
        if self.layout == "local":
            self.assertEqual(self.git("rev-parse", "HEAD").decode().strip(), sha)
            self.assertEqual(self.git("diff", "--binary", "HEAD", "--", *self.owner_paths), self.original_changes)
            self.assertEqual(self.git("for-each-ref", "refs/heads/"), self.original_refs)
            self.assertEqual(self.git("diff", "--name-only", "HEAD", "--", *ratings_inputs(self.profile)), b"")
            for name in RATINGS_PROFILES[self.profile][2]:
                path = self.repo / name
                if name == RATINGS_ROTATION_TEST and side == "base":
                    self.assertFalse(os.path.lexists(path))
                else:
                    self.assertEqual(file_state(path), [digest(self.git("show", f"{sha}:{name}")), 0o600])
        self.assertFalse((self.app / ".mladis-code-only/pending.json").exists())

    def exercise(self, layout, faults):
        self.fixture(layout)
        protected = (self.app / "db.sqlite3", self.app / ".env", self.app / "media/fixture.txt")
        initial = {path: file_state(path) for path in protected}
        manifest = self.app / STATIC_MANIFEST
        baseline_static = {str(path.relative_to(self.app)): file_state(path)
                           for path in manifest.parent.rglob("*") if path.is_file()}
        self.verify_side("base")
        base_receipt = backup_fixture(self.app, AGENT_PROMPT_BASE, AGENT_PROMPT_BASE_TAG)
        if layout == "collected":
            _, css = RATINGS_KEYS
            candidate_asset = self.app / "staticfiles" / collected_bundle(self.plan, "target", css)[0]
            candidate_asset.write_bytes(b"unreviewed collision")
            try:
                self.run_worker("forward", base_receipt, code=1, message="unexpected bytes, mode or presence")
                self.assertEqual(candidate_asset.read_bytes(), b"unreviewed collision")
            finally:
                candidate_asset.unlink()
            bundle = self.app / "staticfiles" / collected_bundle(self.plan, "base", css)[0]
            before = bundle.read_bytes()
            try:
                bundle.chmod(0o600)
                self.run_worker("forward", base_receipt, code=1, message="unexpected bytes, mode or presence")
                bundle.chmod(0o644)
                bundle.write_bytes(before + b"\n")
                self.run_worker("forward", base_receipt, code=1, message="unexpected bytes, mode or presence")
            finally:
                bundle.write_bytes(before)
                bundle.chmod(0o644)
        else:
            authoring = self.repo / sorted(RATINGS_AUTHORING_PATHS)[0]
            before = authoring.read_bytes()
            try:
                authoring.write_bytes(before + b"\n")
                self.run_worker("forward", base_receipt, code=1, message="unexpected local authoring bytes")
            finally:
                authoring.write_bytes(before)
            if self.profile == RATINGS_RESTORATION_PROFILE:
                added = self.repo / RATINGS_ROTATION_TEST
                added.write_bytes(b"owner-authored untracked test")
                added.chmod(0o600)
                try:
                    self.run_worker("forward", base_receipt, code=1, message="unexpected local authoring bytes")
                    self.assertEqual(added.read_bytes(), b"owner-authored untracked test")
                finally:
                    added.unlink()
            shadow = self.app / "staticfiles" / RATINGS_KEYS[0]
            shadow.parent.mkdir(parents=True)
            shadow.write_bytes(b"unreviewed shadow")
            try:
                self.run_worker("forward", base_receipt, code=1, message="collected shadow")
            finally:
                shadow.unlink()
                shutil.rmtree(manifest.parent)
        self.verify_side("base")
        base_receipt.chmod(0o644)
        self.run_worker("forward", base_receipt, code=1, message="independent private")
        base_receipt.chmod(0o600)
        self.run_worker("forward", base_receipt)
        self.verify_side("target")
        if script := os.environ.get("MLADIS_RATINGS_BROWSER_SCRIPT"):
            subprocess.run(["node", script, self.url, layout], env=ENV, check=True, timeout=80)
        target_receipt = backup_fixture(self.app, self.plan["target_sha"], self.target_tag)
        self.run_worker("rollback", target_receipt, fault=faults[0], code=-signal.SIGKILL)
        self.run_worker("recover")
        self.verify_side("target")
        self.run_worker("rollback", target_receipt)
        self.verify_side("base")
        base_receipt = backup_fixture(self.app, AGENT_PROMPT_BASE, AGENT_PROMPT_BASE_TAG)
        self.run_worker("forward", base_receipt, fault="stale", code=1,
                        message="previous worker generation" if layout == "local" else "served")
        self.verify_side("base")
        for fault in faults:
            with self.subTest(layout=layout, boundary=fault):
                before = self.identity.read_bytes()
                self.run_worker("forward", base_receipt, fault=fault, code=-signal.SIGKILL)
                self.run_worker("forward", base_receipt, code=1, message="unfinished release")
                if fault == faults[0]:
                    journal = self.app / ".mladis-code-only/pending.json"
                    original = journal.read_bytes()
                    data = json.loads(original)
                    if layout == "local":
                        data["checkout"]["authoring_modes"][sorted(RATINGS_AUTHORING_PATHS)[0]] = 0o644
                        message = "checkout journal differs"
                    else:
                        data["static"]["target"] = data["static"]["base"]
                        message = "unexpected guest ratings manifest delta"
                    try:
                        journal.write_bytes(json_bytes(data))
                        self.run_worker("recover", code=1, message=message)
                        self.assertTrue(journal.is_file())
                    finally:
                        journal.write_bytes(original)
                self.run_worker("recover")
                self.assertEqual(self.identity.read_bytes(), before)
                self.verify_side("base")
        for path in protected:
            self.assertEqual(file_state(path), initial[path], f"changed protected fixture file: {path.name}")
        self.assertEqual({str(path.relative_to(self.app)): file_state(path)
                          for path in manifest.parent.rglob("*") if path.is_file()}, baseline_static)
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture_guard").fetchall(), [("preserved",)])

    def test_collected_pair_forward_rollback_and_recovery(self):
        self.exercise("collected", ("kill-5", "kill-6", "kill-7", "kill-identity"))

    def test_local_source_forward_rollback_and_recovery(self):
        self.exercise("local", ("kill-2", "kill-identity"))


class GuestRatingsRestorationReleaseTests(GuestRatingsReleaseTests):
    profile = RATINGS_RESTORATION_PROFILE
    reviewed = RATINGS_RESTORATION_REVIEWED

    def test_exact_plan_and_tampered_inputs(self):
        prior = RATINGS_PROFILES[RATINGS_PROFILE]
        self.assertEqual(prior[0], RATINGS_REVIEWED)
        self.assertEqual(ratings_inputs(RATINGS_PROFILE), RATINGS_INPUTS)
        self.assertEqual(ratings_inputs(self.profile), RATINGS_INPUTS | {RATINGS_ROTATION_TEST})
        with self.assertRaisesRegex(ReleaseError, "exact reviewed source"):
            Transaction(self.app, {**self.plan, "profile": RATINGS_PROFILE}, None)
        super().test_exact_plan_and_tampered_inputs()


class MockService:
    def __init__(self, app, failure=None):
        self.app = app
        self.failure = failure

    def baseline_identity(self):
        return BASE

    def validate(self, recovery):
        del recovery

    def preflight(self, tx, side):
        del tx, side
        if self.failure == "preflight":
            raise ReleaseError("injected preflight rejection")

    def after_file(self):
        if self.failure == "kill-mid-delta":
            os.kill(os.getpid(), signal.SIGKILL)

    def capture_checkout(self, plan, identity):
        return None

    def verify_checkout(self, state, side, partial=False):
        pass

    def set_checkout(self, state, side, restoring=False):
        pass

    def expect_bundle(self, tx, side):
        self.expected_side = side

    def verify_backup(self, tx, side):
        return {"starting_sha": tx.plan[f"{side}_sha"]}

    def activate(self):
        with (self.app.parent / "service.log").open("a") as out:
            out.write((self.app / FIRST).read_text().strip() + "\n")

    def health(self):
        if self.failure == "health" and (self.app / SECOND).exists():
            raise ReleaseError("injected health failure")


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.app = self.root / "airbnb_agent"
        (self.app / "bookings").mkdir(parents=True)
        (self.app / FIRST).write_bytes(b"old code\n")
        (self.app / FIRST).chmod(0o751)
        self.data = {}
        for name, content in ((".env", b"fixture credential"), ("media/private", b"fixture media"),
                              ("staticfiles/app.js", b"fixture static"), ("runtime_backups/prior", b"fixture backup"),
                              (".venv/marker", b"fixture venv"), ("bookings/owner_file.py", b"kept")):
            file = self.app / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
            file.chmod(0o600)
            self.data[file] = file_state(file)
        with closing(sqlite3.connect(self.app / "db.sqlite3")) as db, db:
            db.execute("CREATE TABLE owner_records (value TEXT)")
            db.execute("INSERT INTO owner_records VALUES ('keep')")
        self.data[self.app / "db.sqlite3"] = file_state(self.app / "db.sqlite3")
        self.plan = {
            "base_sha": BASE, "target_sha": TARGET, "reviewed_sha": TARGET,
            "base_tag": "release/fixture-base", "target_tag": "release/fixture-target",
            "base": {FIRST: file_state(self.app / FIRST)},
            "target": {FIRST: [digest(b"new code\n"), 0o644], SECOND: [digest(b"added code\n"), 0o644]},
            "delta": {FIRST: [encoded(b"old code\n"), encoded(b"new code\n")],
                      SECOND: [None, encoded(b"added code\n")]},
        }
        self.identity = self.app / Transaction.IDENTITY
        self.before = json_bytes({"release": self.plan["base_tag"], "commit_sha": BASE, "extra": "preserve"})
        self.identity.write_bytes(self.before)
        self.identity.chmod(0o600)

    def tearDown(self):
        self.assertEqual({p: file_state(p) for p in self.data}, self.data)
        with closing(sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM owner_records").fetchall(), [("keep",)])

    def tx(self, failure=None):
        return Transaction(self.app, self.plan, MockService(self.app, failure))

    def test_generic_python_plan_cannot_enable_local_mode_preservation(self):
        plan = {**self.plan, "preserve_modes": True}
        self.assertFalse(Transaction(
            self.app, plan, LocalGunicorn(self.app, "http://127.0.0.1:8000/healthz", 2),
        ).preserve_modes)

    def test_forward_and_explicit_rollback(self):
        tx = self.tx()
        tx.run("forward")
        tx.verify("target")
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], TARGET)
        tx.run("rollback")
        tx.verify("base")
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], BASE)

    def test_health_failure_recovers_bytes_modes_and_identity(self):
        tx = self.tx("health")
        with self.assertRaisesRegex(ReleaseError, "health failure"):
            tx.run("forward")
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertEqual(self.identity.stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.root / "service.log").read_text(), "new code\nold code\n")
        self.assertFalse(tx.journal.exists())

    def test_real_sigkill_then_recover_in_fresh_process(self):
        module_dir = str(Path(__file__).parent)
        entry = (
            "import json, os, signal, sys; from pathlib import Path;"
            f"sys.path.insert(0, {module_dir!r});"
            "from code_only_transaction import Transaction;"
            "import code_only_transaction as transaction;"
            "from test_code_only_release import MockService;"
            "app = Path(sys.argv[1]);"
            "exec('if sys.argv[3] == \"kill-after-identity\":\\n"
            " original_remove = transaction.remove\\n"
            " def bound_remove(path):\\n"
            "  if path.name == \"pending.json\": os.kill(os.getpid(), signal.SIGKILL)\\n"
            "  original_remove(path)\\n transaction.remove = bound_remove',"
            " globals());"
            "Transaction(app, json.loads(sys.argv[2]), MockService(app, sys.argv[3])).run(sys.argv[4])"
        )
        cmd = [sys.executable, "-B", "-c", entry, str(self.app), json.dumps(self.plan)]
        killed = subprocess.run([*cmd, "kill-mid-delta", "forward"], timeout=10)
        self.assertEqual(killed.returncode, -signal.SIGKILL)
        tx = self.tx()
        self.assertTrue(tx.journal.is_file())
        self.assertEqual((self.app / FIRST).read_bytes(), b"new code\n")
        self.assertFalse((self.app / SECOND).exists())
        with self.assertRaisesRegex(ReleaseError, "unfinished release"):
            tx.run("forward")
        subprocess.run([*cmd, "normal", "recover"], check=True, timeout=10)
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())
        killed = subprocess.run([*cmd, "kill-after-identity", "forward"], timeout=10)
        self.assertEqual(killed.returncode, -signal.SIGKILL)
        self.assertTrue(tx.journal.is_file())
        self.assertEqual(json.loads(self.identity.read_bytes())["commit_sha"], TARGET)
        subprocess.run([*cmd, "normal", "recover"], check=True, timeout=10)
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())

    def test_local_first_release_can_restore_absent_identity(self):
        self.identity.unlink()
        with self.assertRaisesRegex(ReleaseError, "health failure"):
            self.tx("health").run("forward")
        self.assertFalse(self.identity.exists())
        self.tx().verify("base")

    def test_busy_lock_fails_closed(self):
        tx = self.tx()
        tx.state.mkdir(mode=0o700)
        with (tx.state / "lock").open("w") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            with self.assertRaisesRegex(ReleaseError, "holds the runtime lock"):
                tx.run("forward")
        tx.verify("base")

    def test_failed_preflight_cannot_replace_source(self):
        tx = self.tx("preflight")
        with self.assertRaisesRegex(ReleaseError, "preflight rejection"):
            tx.run("forward")
        self.assertFalse(tx.journal.exists())
        self.assertFalse((self.root / "service.log").exists())
        tx.verify("base")

    def test_owner_collision_and_symlink_are_rejected(self):
        path = self.app / SECOND
        path.write_bytes(b"owner override")
        with self.assertRaisesRegex(ReleaseError, "owner file"):
            self.tx().run("forward")
        self.assertEqual(path.read_bytes(), b"owner override")
        path.unlink()
        path.symlink_to(self.app / ".env")
        with self.assertRaisesRegex(ReleaseError, "not an independent regular file"):
            self.tx().run("forward")

    def test_stale_identity_is_rejected(self):
        self.identity.write_bytes(json_bytes({"commit_sha": "outside plan"}))
        with self.assertRaisesRegex(ReleaseError, "does not match"):
            self.tx().run("forward")

    def test_recovery_rechecks_bundle_and_leaves_journal_on_failure(self):
        first = self.tx("health")
        with patch.object(first, "restore", side_effect=RuntimeError("process interrupted before recovery")):
            with self.assertRaisesRegex(RuntimeError, "before recovery"):
                first.run("forward")
        fresh = self.tx()

        def bad_bundle():
            self.assertEqual(fresh.adapter.expected_side, "base")
            raise ReleaseError("restored bundle does not match")

        with patch.object(fresh.adapter, "health", side_effect=bad_bundle):
            with self.assertRaisesRegex(ReleaseError, "restored bundle"):
                fresh.run("recover")
        self.assertTrue(fresh.journal.is_file())
        with patch.object(fresh.adapter, "health") as healthy:
            fresh.run("recover")
            healthy.assert_called_once()
        self.assertFalse(fresh.journal.exists())

    def test_backup_gate_refuses_before_any_promotion_write(self):
        tx = self.tx()
        with patch.object(tx.adapter, "verify_backup", side_effect=ReleaseError("missing receipt")):
            with self.assertRaisesRegex(ReleaseError, "missing receipt"):
                tx.run("forward")
        tx.verify("base")
        self.assertEqual(self.identity.read_bytes(), self.before)
        self.assertFalse(tx.journal.exists())
        self.assertFalse((self.root / "service.log").exists())

    def test_backup_receipt_requires_fresh_valid_archive_from_starting_release(self):
        receipt = backup_fixture(self.app, BASE, self.plan["base_tag"])
        valid = verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        self.assertEqual(valid["starting_sha"], BASE)
        with self.assertRaisesRegex(ReleaseError, "starting release"):
            verify_backup_receipt(self.app, receipt, TARGET, self.plan["target_tag"], self.root)
        with (receipt.parent / "mladis-runtime-fixture.tar.gz").open("ab") as archive:
            archive.write(b"corruption")
        with self.assertRaisesRegex(ReleaseError, "digest"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        backup_fixture(self.app, BASE, self.plan["base_tag"], stamp="20260101T000000Z")
        with self.assertRaisesRegex(ReleaseError, "preceding hour"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)
        backup_fixture(self.app, BASE, self.plan["base_tag"], manifest_sha=TARGET)
        with self.assertRaisesRegex(ReleaseError, "payload does not match"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["base_tag"], self.root)

    def test_existing_backup_script_to_verified_receipt_in_disposable_checkout(self):
        scripts = self.app / "scripts"
        scripts.mkdir()
        script = scripts / "backup_runtime_state.sh"
        shutil.copyfile(controller.HERE / script.name, script)
        scratch = self.root / "scratch"
        scratch.mkdir(mode=0o700)
        parent = self.app / "runtime_backups"
        parent.chmod(0o700)
        before = self.identity.read_bytes()
        checked_sha, checked_tag = BASE, self.plan["base_tag"]
        subprocess.run(
            ["/bin/bash", str(script)], check=True, capture_output=True, umask=0o077, timeout=45,
            env={**ENV, "PYTHON_BIN": sys.executable, "TMPDIR": str(scratch)},
        )
        self.assertEqual(self.identity.read_bytes(), before)
        archive, = parent.glob("mladis-runtime-*.tar.gz")
        receipt = parent / "checked.json"
        receipt.write_bytes(json_bytes(inspect_backup_archive(self.app, archive, checked_sha, checked_tag, scratch)))
        receipt.chmod(0o600)
        self.assertEqual(verify_backup_receipt(self.app, receipt, checked_sha, checked_tag, scratch)["starting_sha"], BASE)
        archive.chmod(0o644)
        with self.assertRaisesRegex(ReleaseError, "independent private"):
            verify_backup_receipt(self.app, receipt, checked_sha, checked_tag, scratch)

    def local_checkout_fixture(self):
        # The fixture delta is committed, then the checkout returns to its base.
        checkout = LocalCheckout(self.app)
        run = checkout.git
        run("init", "-q", "-b", "owner")
        run("config", "user.name", "Fixture")
        run("config", "user.email", "fixture@example.invalid")
        notes = self.root / "notes.md"
        notes.write_text("starting note\n")
        run("add", "notes.md", "airbnb_agent/" + FIRST)
        run("commit", "-qm", "base")
        base = checkout.head()[0]
        run("switch", "-qc", "reviewed")
        (self.app / FIRST).write_bytes(b"new code\n")
        (self.app / FIRST).chmod(0o644)
        (self.app / SECOND).write_bytes(b"added code\n")
        run("add", "airbnb_agent/" + FIRST, "airbnb_agent/" + SECOND)
        run("commit", "-qm", "candidate")
        target = checkout.head()[0]
        run("switch", "-q", "owner")
        self.plan.update(base_sha=base, target_sha=target)
        self.identity.write_bytes(json_bytes({"release": self.plan["base_tag"], "commit_sha": base}))
        self.plan["base"][FIRST] = file_state(self.app / FIRST)
        notes.write_text("staged owner note\n")
        run("add", "notes.md")
        notes.write_text("unstaged owner note\n")
        fresh = self.root / "untracked.txt"
        fresh.write_text("untracked owner file\n")
        adapter = self.tx().adapter
        adapter.capture_checkout = checkout.capture
        adapter.verify_checkout = checkout.verify
        adapter.set_checkout = checkout.set
        return checkout, Transaction(self.app, self.plan, adapter)

    def test_local_forward_and_rollback_preserve_owner_changes_and_refs(self):
        checkout, tx = self.local_checkout_fixture()
        run = checkout.git
        orig = checkout.head()
        index = run("show", ":notes.md")
        branches = run("for-each-ref", "refs/heads/")
        tx.run("forward")
        self.assertEqual(checkout.head(), [self.plan["target_sha"], None])
        self.assertEqual(run("diff", "--name-only", "HEAD", "--", "airbnb_agent/" + FIRST,
                             "airbnb_agent/" + SECOND), b"")
        tx.run("rollback")
        self.assertEqual(checkout.head(), orig)
        self.assertEqual(run("for-each-ref", "refs/heads/"), branches)
        self.assertEqual(run("show", ":notes.md"), index)
        self.assertEqual((self.root / "notes.md").read_text(), "unstaged owner note\n")
        self.assertEqual((self.root / "untracked.txt").read_text(), "untracked owner file\n")

    def test_local_recovery_restores_original_git_and_index(self):
        checkout, tx = self.local_checkout_fixture()
        original = checkout.head()
        with patch.object(tx.adapter, "activate", side_effect=RuntimeError("interrupted")), patch.object(
            tx, "restore", side_effect=RuntimeError("worker lost")
        ):
            with self.assertRaisesRegex(RuntimeError, "worker lost"):
                tx.run("forward")
        self.assertEqual(checkout.head(), [self.plan["target_sha"], None])
        tx.run("recover")
        self.assertEqual(checkout.head(), original)
        self.assertEqual(checkout.git("diff", "--cached", "--name-only"), b"notes.md\n")


class IntegrationTests(unittest.TestCase):
    def test_pinned_ssh_checks_real_existing_key_without_cloud_lookup(self):
        with tempfile.TemporaryDirectory() as directory:
            key = Path(directory) / "fixture-host"
            subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
            fingerprint = subprocess.check_output(
                ["/usr/bin/ssh-keygen", "-l", "-E", "sha256", "-f", str(key) + ".pub"], text=True,
            ).split()[1]
            known = Path(directory) / "known_hosts"
            known.write_text("192.0.2.123 " + Path(str(key) + ".pub").read_text())
            with patch.dict(os.environ, {
                "MLADIS_CODE_ONLY_VM_DESTINATION": "pinned-ssh",
                "MLADIS_CODE_ONLY_VM_IPV4": "192.0.2.123",
                "MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT": fingerprint,
                "MLADIS_CODE_ONLY_SSH_USER": "fixture",
                "MLADIS_CODE_ONLY_SSH_KEY": str(key),
                "MLADIS_CODE_ONLY_KNOWN_HOSTS": str(known),
            }, clear=True):
                self.assertEqual(controller.vm_destination(known), "192.0.2.123")
                real_run = subprocess.run
                used = []

                def capture_ssh(argv, *args, **kwargs):
                    if argv[0] != "/usr/bin/ssh":
                        return real_run(argv, *args, **kwargs)
                    host_file = Path(next(x.split("=", 1)[1] for x in argv if x.startswith("UserKnownHostsFile=")))
                    self.assertNotEqual(host_file, known)
                    self.assertEqual(host_file.read_text(), known.read_text())
                    self.assertIn("StrictHostKeyChecking=yes", argv)
                    self.assertIn("ClearAllForwardings=yes", argv)
                    self.assertIn("fixture@192.0.2.123", argv)
                    used.append(host_file)
                    return subprocess.CompletedProcess(argv, 0)

                with patch("code_only_release.subprocess.run", side_effect=capture_ssh):
                    controller.invoke_vm("forward", {"fixture": True})
                    self.assertEqual(len(used), 1)
                    self.assertFalse(used[0].exists())
                with patch.dict(os.environ, {"MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT": "SHA256:" + "A" * 43}):
                    with self.assertRaisesRegex(ReleaseError, "reviewed fingerprint"):
                        controller.vm_destination(known)
                with patch.dict(os.environ, {"MLADIS_CODE_ONLY_VM_DESTINATION": "gcloud"}):
                    with self.assertRaisesRegex(ReleaseError, "no implicit fallback"):
                        controller.vm_destination(known)

    def test_restored_http_bundle_must_match_before_health_passes(self):
        adapter = Runtime("/fixture/airbnb_agent", "http://127.0.0.1:8000/healthz")
        tx = type("Plan", (), {"plan": {"base": {
            "bookings/static/frontend/modern-dashboard/assets/app.js": [digest(b"js"), 0o644],
            "bookings/static/frontend/modern-dashboard/assets/app.css": [digest(b"css"), 0o644],
        }}})()
        adapter.expect_bundle(tx, "base")

        class Response(io.BytesIO):
            status = 200

        class FixtureHTTP:
            def open(self, request, timeout):
                del timeout
                return Response({
                    "/healthz": b"ok", "/": (
                        b'<script src="/static/frontend/modern-dashboard/assets/app.js"></script>'
                        b'<link href="/static/frontend/modern-dashboard/assets/app.css">'
                    ),
                    "/static/frontend/modern-dashboard/assets/app.js": b"js",
                    "/static/frontend/modern-dashboard/assets/app.css": b"wrong-css",
                }[request.selector])

        with patch("code_only_runtime.build_opener", return_value=FixtureHTTP()):
            with self.assertRaisesRegex(ReleaseError, "served css bundle differs"):
                adapter.health()

    @unittest.skipUnless(os.environ.get("MLADIS_TEST_EXACT_PAYLOAD") == "1", "requires the existing Django venv")
    def test_exact_candidate_with_real_django_preflight(self):
        from code_only_runtime import Runtime
        from rehearse_code_only_release import BASE as baseline, CANDIDATE, MockRuntime, Release, django_probe

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            base, candidate = (Release.from_git(controller.ROOT, sha) for sha in (baseline, CANDIDATE))
            base.stage(root / "graph")
            migrations = json.loads(django_probe(root / "graph", "graph"))
            mock = MockRuntime(root / "runtime", base, migrations, "integration")
            mock.identity.write_bytes(json_bytes({"release": "release/exact-base", "commit_sha": baseline}))
            names = candidate.changes_from(base)
            plan = {
                "base_sha": baseline, "target_sha": CANDIDATE,
                "base_tag": "release/exact-base", "target_tag": "release/exact-candidate",
                "base": {name: [digest(file.content), file.mode] for name, file in base.files.items()},
                "target": {name: [digest(file.content), file.mode] for name, file in candidate.files.items()},
                "delta": {name: [encoded(base.files[name].content) if name in base.files else None,
                                 encoded(candidate.files[name].content)] for name in names},
            }

            class DisposableAdapter(Runtime):
                def __init__(self, app, health):
                    super().__init__(app, health)
                    self.python = Path(sys.executable)

                def validate(self, recovery):
                    pass

                def activate(self):
                    pass

                def health(self):
                    django_probe(self.app, "health")

                def preflight_failure(self, probe):
                    raise AssertionError(probe.stderr.decode())

            adapter = DisposableAdapter(mock.app, "http://127.0.0.1:8000/healthz")
            adapter.backup_receipt = str(backup_fixture(mock.app, baseline, "release/exact-base"))
            tx = Transaction(mock.app, plan, adapter)
            tx.run("forward")
            candidate.verify(mock.app)
            mock.verify_protected()
            adapter.backup_receipt = str(backup_fixture(mock.app, CANDIDATE, "release/exact-candidate"))
            tx.run("rollback")
            base.verify(mock.app)
            mock.verify_protected()

    def test_real_git_plan_requires_tags_manifest_and_reviewed_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            repo = parent / "source"
            repo.mkdir()

            def git(*args):
                return controller.git(repo, *args).decode().strip()

            git("init", "-q", "-b", "fixture")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("init", "--bare", "-q", str(parent / "origin.git"))
            git("remote", "add", "origin", str(parent / "origin.git"))
            first = repo / "airbnb_agent" / FIRST
            first.parent.mkdir(parents=True)
            first.write_text("before\n")
            git("add", ".")
            git("commit", "-qm", "baseline")
            git("tag", "-am", "fixture", "release/fixture-base")
            base = git("rev-parse", "HEAD")
            first.write_text("after\n")
            git("commit", "-qam", "reviewed")
            reviewed = git("rev-parse", "HEAD")
            manifest = repo / "docs/releases/fixture.md"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                "Release tag: `release/fixture-target`\n"
                "Deployment commit: `release/fixture-target^{commit}`\n"
                "Rollback tag: `release/fixture-base`\nRelease mode: `code-only`\n"
                f"Reviewed app commit: `{reviewed}`\n"
            )
            git("add", ".")
            git("commit", "-qm", "tag metadata")
            target = git("rev-parse", "HEAD")
            git("tag", "release/fixture-target")
            git("push", "--quiet", "origin", "--tags")
            plan = controller.build_plan(repo, "release/fixture-base", "release/fixture-target")
            self.assertEqual((plan["base_sha"], plan["target_sha"], plan["reviewed_sha"]),
                             (base, target, reviewed))
            self.assertEqual(list(plan["delta"]), [FIRST])
            real_git = controller.git
            first.write_text("not reviewed\n")
            git("commit", "-qam", "unreviewed source")
            with self.assertRaisesRegex(ReleaseError, "does not match the local tag"):
                with patch.object(controller, "git", side_effect=lambda root, *args:
                                  b"0" * 40 + b"\trefs/tags/release/fixture-target\n"
                                  if args[0] == "ls-remote" else real_git(root, *args)):
                    controller.build_plan(repo, "release/fixture-base", "release/fixture-target")
            manifest.write_text(manifest.read_text().replace("fixture-target", "fixture-unreviewed"))
            git("commit", "-qam", "unreviewed fixture manifest")
            git("tag", "release/fixture-unreviewed")
            git("push", "--quiet", "origin", "--tags")
            with self.assertRaisesRegex(ReleaseError, "incompatible release input"):
                controller.build_plan(repo, "release/fixture-base", "release/fixture-unreviewed")

    def test_controller_requires_explicit_authorization(self):
        for script in ("run_mladis_live.command", "deploy_mladis_vm.command"):
            result = subprocess.run(
                ["/bin/bash", str(controller.ROOT / script), "forward"],
                env={**ENV, "MLADIS_RELEASE_MODE": "code-only", "PYTHONDONTWRITEBYTECODE": "1"},
                capture_output=True, text=True, timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("explicit authorization is required", result.stderr)

    def test_controller_dispatches_both_adapters_only_after_plan(self):
        plan = {"target_sha": TARGET, "base_sha": BASE}
        for role, fn in (("vm", "code_only_release.invoke_vm"), ("local", "code_only_runtime.local_request")):
            with (patch.dict(os.environ, {"MLADIS_CODE_ONLY_AUTHORIZED": "1"}, clear=True),
                  patch.object(sys, "argv", ["entrypoint", role, "forward"]),
                  patch.object(controller, "build_plan", return_value=plan),
                  patch.object(controller, "require_checkout") as checkout, patch(fn) as adapter):
                controller.main()
                checkout.assert_called_once_with(TARGET)
                adapter.assert_called_once_with("forward", plan)

    def test_systemd_uses_existing_unit_without_provisioning(self):
        adapter = Systemd("/fixture/airbnb_agent", "mladis", "http://127.0.0.1:8000/healthz")
        unit = {"WorkingDirectory": "/fixture/airbnb_agent", "ActiveState": "active",
                "ExecStart": "{ path=/fixture/airbnb_agent/.venv/bin/gunicorn ; config.wsgi:application }",
                "MainPID": "100"}
        with (patch.object(adapter, "inspect", side_effect=[unit, unit, {**unit, "MainPID": "101"}]),
              patch("code_only_runtime.subprocess.run") as command):
            adapter.validate(False)
            adapter.activate()
            self.assertEqual([call.args[0] for call in command.call_args_list], [
                ["sudo", "-n", "-l", "systemctl", "restart", "mladis"],
                ["sudo", "-n", "systemctl", "restart", "mladis"],
            ])
        with patch.object(adapter, "inspect", return_value={**unit, "ExecStartPre": "provision"}):
            with self.assertRaisesRegex(ReleaseError, "not a verified direct Gunicorn"):
                adapter.validate(False)
        with (patch.object(adapter, "inspect", return_value={**unit, "Environment": "PYTHONUNBUFFERED=1"}),
              patch("code_only_runtime.subprocess.run") as command):
            adapter.validate(False)
            command.assert_called_once()
        for inline in ("PYTHONUNBUFFERED=0", "PYTHONUNBUFFERED=1 DATABASE_URL=unexpected", "PYTHONPATH=/fixture"):
            with patch.object(adapter, "inspect", return_value={**unit, "Environment": inline}):
                with self.assertRaisesRegex(ReleaseError, "not a verified direct Gunicorn"):
                    adapter.validate(False)

    def test_local_reloads_only_verified_master(self):
        adapter = LocalGunicorn("/fixture/airbnb_agent", "http://127.0.0.1:8000/healthz", 100)
        with (patch.object(adapter, "process_identity", return_value=["same"]),
              patch.object(adapter, "workers", side_effect=[{"1"}, {"1"}, {"2"}]),
              patch("code_only_runtime.os.kill") as send):
            adapter.validate(False)
            adapter.activate()
            send.assert_called_once_with(100, signal.SIGHUP)

    def test_default_standard_vm_dispatch_is_unchanged(self):
        # A source guard that stops before Git, archive or gcloud operations.
        original = (controller.ROOT / "deploy_mladis_vm.command").read_text()
        dispatch_end = original.index("PROJECT_ROOT=")
        self.assertIn("standard) ;;", original[:dispatch_end])
        self.assertIn("python manage.py sync_socialapps", original[dispatch_end:])
        self.assertIn("sudo systemctl enable --now mladis-payment-lifecycle.timer", original[dispatch_end:])
        local = (controller.ROOT / "run_mladis_live.command").read_text()
        self.assertIn("standard) ;;", local.split("APP_DIR=", 1)[0])
        self.assertIn("bash scripts/ensure_agent_admin_credentials.sh", local.split("APP_DIR=", 1)[1])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ratings-worker":
        ratings_worker(*sys.argv[2:])
    else:
        unittest.main(verbosity=2)
