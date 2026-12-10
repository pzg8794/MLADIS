"""Offline tests for the release controller, durable transaction and service adapters."""

import fcntl
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import code_only_release as controller
from code_only_runtime import LocalGunicorn, Systemd
from code_only_transaction import ReleaseError, Transaction, digest, encoded, file_state, json_bytes

BASE = "1" * 40
TARGET = "2" * 40
FIRST = "bookings/agent_faq.py"
SECOND = "bookings/agent_inquiry_guidance.py"
ENV = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}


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
        with sqlite3.connect(self.app / "db.sqlite3") as db:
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
        with sqlite3.connect((self.app / "db.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
            self.assertEqual(db.execute("SELECT value FROM owner_records").fetchall(), [("keep",)])

    def tx(self, failure=None):
        return Transaction(self.app, self.plan, MockService(self.app, failure))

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


class IntegrationTests(unittest.TestCase):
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

            tx = Transaction(mock.app, plan, DisposableAdapter(mock.app, "http://127.0.0.1:8000/healthz"))
            tx.run("forward")
            candidate.verify(mock.app)
            mock.verify_protected()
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
    unittest.main(verbosity=2)
