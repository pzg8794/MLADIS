"""Offline tests for the release controller, durable transaction and service adapters."""

import fcntl
from contextlib import closing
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
import unittest
from unittest.mock import patch

import code_only_release as controller
from code_only_runtime import (
    PRIVATE_BACKUP_DIRECTORY, LocalCheckout, LocalGunicorn, Runtime, Systemd,
    inspect_backup_archive, verify_backup_receipt,
)
from code_only_transaction import ReleaseError, Transaction, digest, encoded, file_state, json_bytes

BASE = "1" * 40
TARGET = "2" * 40
FIRST = "bookings/agent_faq.py"
SECOND = "bookings/agent_inquiry_guidance.py"
ENV = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}


def backup_fixture(app, sha, tag, *, stamp=None, manifest_sha=None, private=False):
    parent = app.parent / PRIVATE_BACKUP_DIRECTORY if private else app / "runtime_backups"
    parent.mkdir(mode=0o700, exist_ok=True)
    now = stamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive = parent / f"mladis-runtime-{now if private else 'fixture'}.tar.gz"
    with tarfile.open(archive, "w:gz") as output:
        output.add(app / "db.sqlite3", arcname="fixture/db.sqlite3")
        output.add(app / "media", arcname="fixture/media")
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
        "bytes": archive.stat().st_size, "starting_sha": sha, "starting_tag": tag, "created_at_utc": now,
    }))
    receipt.chmod(0o600)
    return receipt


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

    def test_private_backup_directory_uses_original_integrity_and_freshness_gate(self):
        tag = self.plan["base_tag"]
        receipt = backup_fixture(self.app, BASE, tag, manifest_sha="unknown", private=True)
        verified = verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        archive = receipt.with_name(verified["archive"])
        self.assertEqual(verified["starting_tag"], tag)
        self.assertEqual(verified["sha256"], digest(archive.read_bytes()))
        with self.assertRaisesRegex(ReleaseError, "starting release"):
            verify_backup_receipt(self.app, receipt, BASE, self.plan["target_tag"], self.root)
        content = json.loads(receipt.read_bytes())
        receipt.write_bytes(json_bytes({**content, "created_at_utc": "20000101T000000Z"}))
        with self.assertRaisesRegex(ReleaseError, "capture time"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        raw = archive.read_bytes()[:-4]
        archive.write_bytes(raw)
        receipt.write_bytes(json_bytes({**content, "sha256": digest(raw), "bytes": len(raw)}))
        with self.assertRaisesRegex(ReleaseError, "gzip integrity"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        backup_fixture(self.app, BASE, tag, stamp="20000101T000000Z", private=True)
        with self.assertRaisesRegex(ReleaseError, "preceding hour"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)

    def test_private_backup_directory_rejects_unsafe_paths_modes_and_links(self):
        tag = self.plan["base_tag"]
        receipt = backup_fixture(self.app, BASE, tag, private=True)
        archive = receipt.with_name(json.loads(receipt.read_bytes())["archive"])
        with self.assertRaisesRegex(ReleaseError, "approved backup directory"):
            verify_backup_receipt(self.app, self.root / receipt.name, BASE, tag, self.root)
        with self.assertRaisesRegex(ReleaseError, "approved backup directory"):
            verify_backup_receipt(self.app, receipt.parent / ".." / receipt.parent.name / receipt.name, BASE, tag, self.root)
        receipt.parent.chmod(0o755)
        with self.assertRaisesRegex(ReleaseError, "mode 0700"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        receipt.parent.chmod(0o700)
        receipt.chmod(0o400)
        with self.assertRaisesRegex(ReleaseError, "independent private"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        receipt.chmod(0o600)
        alias = receipt.with_name("linked.json")
        os.link(receipt, alias)
        with self.assertRaisesRegex(ReleaseError, "independent private"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        alias.unlink()
        alias.symlink_to(receipt)
        with self.assertRaisesRegex(ReleaseError, "nonsymlink"):
            verify_backup_receipt(self.app, alias, BASE, tag, self.root)
        saved = archive.with_suffix(".saved")
        archive.rename(saved)
        archive.symlink_to(saved)
        with self.assertRaisesRegex(ReleaseError, "nonsymlink"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)
        actual = receipt.parent.with_name("moved-fixture")
        receipt.parent.rename(actual)
        receipt.parent.symlink_to(actual, target_is_directory=True)
        with self.assertRaisesRegex(ReleaseError, "nonsymlink"):
            verify_backup_receipt(self.app, receipt, BASE, tag, self.root)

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
    unittest.main(verbosity=2)
