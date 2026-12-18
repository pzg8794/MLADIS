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

    def register_state(self):
        from types import SimpleNamespace
        from scripts import guest_pipeline
        state = self.scan()
        state["receipt"]["invocation"] = "e"*32
        history = SimpleNamespace(rows={}, upstream="c"*32)
        guest_pipeline.register(state, history, {self.case.key: self.case.span},
                                sync.Publisher(self.box).cipher)
        return state

    def test_linux_objects_survive_interruption_and_mac_reads_without_mirroring(self):
        from scripts.guest_versions import VersionStore, STAGES
        state = self.register_state()
        root = self.box.folder
        (root / "objects").mkdir(mode=0o700)
        first = VersionStore(root, self.box._save)
        stages = first.prepare(state)
        self.assertEqual(len(stages["raw"]), 6)
        self.assertFalse(first.head.exists())
        retry = VersionStore(root, self.box._save)
        self.assertEqual(stages, retry.prepare(state))
        retry.finish(state, dict.fromkeys(STAGES, "a"*40))
        self.assertEqual(len(list((root / "objects").iterdir())), 8)
        self.assertFalse(list(root.glob("pending-*")))
        local = fixture(self)
        key = local.folder / "pipeline.key"
        key.write_bytes((root / "pipeline.key").read_bytes())
        data = dict(through=state["through"], records=state["payout_details"])
        matches = {k: v["match"] for k, v in state["reservations"].items()}
        consumer = sync.Publisher(local)
        args = data, state["envelopes"], matches
        kw = dict(register=state["guest_register"], invocation="e"*32, publication=state["publication"])
        consumer(*args, **kw)
        consumer.commit()
        self.assertEqual(consumer.next["mined"], stages["mined"][0])
        self.assertEqual(consumer.next["publisher"], "linux")
        self.assertFalse(consumer.queue)
        self.assertFalse(list(local.folder.glob("pending-*")))
        with self.assertRaises(ValueError):
            sync.Publisher(local)(*args, **dict(kw, publication=None))
        changed = json.loads(consumer.cipher.decrypt(state["publication"].encode()))
        changed["through"] -= 1
        kw["publication"] = consumer.cipher.encrypt(json.dumps(changed).encode()).decode()
        with self.assertRaises(ValueError):
            consumer(*args, **kw)
        (root / "objects" / stages["mined"][0]).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            VersionStore(root, self.box._save).prepare(state)

    def test_interrupted_receipt_reuses_the_published_generation(self):
        from scripts.guest_versions import VersionStore, STAGES
        state = self.register_state()
        root = self.box.folder
        (root / "objects").mkdir(mode=0o700)
        publisher = VersionStore(root, self.box._save)
        stages = publisher.prepare(state)
        refs = dict.fromkeys(STAGES, "c"*40)
        real_commit = publisher.commit
        def interrupt():
            real_commit()
            raise OSError
        with patch.object(publisher, "commit", side_effect=interrupt), self.assertRaises(OSError):
            publisher.finish(state, refs)
        self.assertNotIn("publication", state)
        recovered = VersionStore(root, self.box._save)
        self.assertEqual(stages, recovered.prepare(state))
        recovered.finish(state, refs)
        self.assertFalse(list(root.glob("pending-*")))
        self.assertEqual(state["receipt"]["publication"]["refs"], refs)

    @skipUnless(Path("/usr/lib/google-cloud-sdk/lib/third_party/dulwich").is_dir(), "Linux Git library")
    def test_git_stage_changes_replay_interruption_and_remote_conflict(self):
        import sys
        from scripts.guest_versions import release, publish_refs, branch, STAGES
        with patch.object(sys, "path", sys.path + ["/usr/lib/google-cloud-sdk/lib/third_party"]):
            from dulwich.client import LocalGitClient
            from dulwich.repo import Repo
            from dulwich.objects import Blob, Tree
        folder = self.box.folder
        path = str(folder / "remote")
        client = LocalGitClient()
        folders = dict(zip(STAGES, ("r", "p", "m")))
        with Repo.init_bare(path, mkdir=True) as remote, Repo.init_bare(str(folder / "work"), mkdir=True) as repo:
            heads = {}
            for stage in STAGES:
                tree = Tree()
                blob = Blob.from_string(json.dumps(dict(id="ops.guests.workspace.gmail",
                                             stage=stage, drive_folder=folders[stage], batch_limit=100)).encode())
                repo.object_store.add_object(blob)
                tree[b"stage.json"] = (0o100644, blob.id)
                repo.object_store.add_object(tree)
                commit = repo.do_commit(message=b"init", tree=tree.id, committer=b"Test <test@example.test>",
                                        ref=None, no_verify=True)
                for obj in (blob, tree, repo[commit]):
                    remote.object_store.add_object(obj)
                remote.refs[branch(stage)] = commit
                heads[stage] = commit.decode()
            from hashlib import sha256
            from bookings.calendar_paid import encoded
            archive = folder / "archive"
            archive.mkdir(mode=0o700)
            def sealed(i):
                payload = encoded({"sealed": Fernet(Fernet.generate_key()).encrypt(str(i).encode()).decode()})
                name = sha256(payload).hexdigest()+".json"
                (archive / name).touch(mode=0o600)
                (archive / name).write_bytes(payload)
                return name
            names = [sealed(i) for i in range(101)]
            stages = dict(raw=names[:99], prepared=[sealed(102)], mined=[sealed(103)])
            refs = release(repo, heads, stages, folders, 1111, archive)
            self.assertEqual(release(repo, refs, stages, folders, 2222, archive), refs)
            original = client.send_pack
            def interrupt(path, callback, generate):
                if remote.refs[branch("raw")].decode() != heads["raw"]:
                    raise OSError
                return original(path, callback, generate)
            with patch.object(client, "send_pack", side_effect=interrupt), self.assertRaises(OSError):
                publish_refs(repo, client, path, refs)
            self.assertEqual(remote.refs[branch("mined")].decode(), heads["mined"])
            publish_refs(repo, client, path, refs)
            stages["mined"] = [sealed(104)]
            more = release(repo, refs, stages, folders, 3333, archive)
            self.assertEqual([s for s in STAGES if refs[s] != more[s]], ["mined"])
            publish_refs(repo, client, path, more)
            with self.assertRaises(ValueError):
                publish_refs(repo, client, path, refs)
            self.assertEqual(remote.refs[branch("mined")].decode(), more["mined"])
            def inspect(revisions):
                tree = repo[repo[revisions["raw"].encode()].tree]
                return json.loads(repo[tree[b"release.json"][1]].data), repo[tree[b"batches"][1]]
            self.assertEqual(inspect(refs)[0]["active_count"], 99)
            stages["raw"] = names[:100]
            full = release(repo, more, stages, folders, 3500, archive)
            manifest, dirs = inspect(full)
            self.assertEqual((manifest["active_count"], manifest["closed_through"]), (0, 100))
            self.assertEqual(release(repo, full, stages, folders, 3600, archive), full)
            stages["raw"] = names
            extra = release(repo, full, stages, folders, 3700, archive)
            current, new_dirs = inspect(extra)
            self.assertEqual((current["active_count"], current["active_end"]), (1, 200))
            self.assertEqual(new_dirs[b"0000000100"], dirs[b"0000000100"])
            self.assertEqual(current["closed"], {"0000000100": dirs[b"0000000100"][1].decode()})
            self.assertEqual(len(repo[new_dirs[b"0000000200"][1]]), 1)
            stages["raw"] = ["not a ciphertext name"]
            with self.assertRaises(ValueError):
                release(repo, more, stages, folders, 4444, archive)

    def test_drive_sanitizes_quota_failures(self):
        from scripts.guest_versions import DriveBackup
        backup = DriveBackup(self.box.folder)
        result = subprocess.CompletedProcess([], 1, stderr=b"quota exceeded / private details")
        with patch("subprocess.run", return_value=result), self.assertRaisesRegex(OSError, "^Drive operation incomplete$"):
            backup.run("test-folder-only", "lsjson")
        self.assertEqual(backup.failure, "quota")

    def test_drive_immutable_readback_and_missing_grant(self):
        from scripts.guest_versions import DriveBackup
        backup = DriveBackup(self.box.folder)
        self.assertEqual(backup.daily(job.save), "consent_required")
        with patch.object(backup, "run", return_value=b"wrong") as remote, self.assertRaises(ValueError):
            backup.put("folder", "existing", b"expected", {"existing": {}})
        self.assertEqual(remote.call_count, 1)
        self.assertEqual(remote.call_args.args[1], "cat")

    @skipUnless(Path("/usr/lib/google-cloud-sdk/lib/third_party/dulwich").is_dir(), "Linux Git library")
    def test_daily_archive_resume_and_restore(self):
        import sys
        from hashlib import md5, sha256
        from scripts.guest_versions import DriveBackup, release, STAGES
        with patch.object(sys, "path", sys.path + ["/usr/lib/google-cloud-sdk/lib/third_party"]):
            from dulwich.repo import Repo
            from dulwich.objects import Blob, Tree
        root = self.box.folder
        archive = root / "objects"
        archive.mkdir(mode=0o700)
        backup = DriveBackup(root)
        backup.config.parent.mkdir(mode=0o700)
        backup.config.touch(mode=0o600)
        backup.config.write_bytes(b"fixture")
        remote = {s: {} for s in STAGES}
        def add(stage):
            data = json.dumps({"sealed": Fernet(Fernet.generate_key()).encrypt(stage.encode()).decode()}).encode()
            name = sha256(data).hexdigest() + ".json"
            (archive / name).touch(mode=0o600)
            (archive / name).write_bytes(data)
            return name
        heads, names = {}, {}
        with Repo.init_bare(str(root / "registry.git"), mkdir=True) as repo:
            for stage in STAGES:
                name = add(stage)
                remote[stage][name] = (archive / name).read_bytes()
                names[stage] = [name]
                cfg = dict(id="ops.guests.workspace.gmail", stage=stage, drive_folder=stage,
                           batch_limit=100, receipt=dict(name=name, sha=name[:-5], id=stage))
                blob = Blob.from_string(json.dumps(cfg).encode())
                repo.object_store.add_object(blob)
                tree = Tree()
                tree[b"stage.json"] = (0o100644, blob.id)
                repo.object_store.add_object(tree)
                heads[stage] = repo.do_commit(message=b"init", tree=tree.id, committer=b"Test <test@example.test>",
                                               ref=None, no_verify=True).decode()
            new = add("raw")
            names["raw"].append(new)
            refs = release(repo, heads, names, dict(zip(STAGES, STAGES)), 1111, archive)
        job.save(root / "pipeline.json", dict(refs=refs))
        job.save(root / "published.json", dict(refs={}))
        with self.assertRaises(ValueError):
            backup.daily(job.save)
        job.save(root / "published.json", dict(refs=refs))
        uploads = []
        def api(folder, op, *args):
            objects = remote[folder]
            if op == "lsjson":
                return json.dumps([dict(Name=n, ID=folder, Hashes={"md5": md5(v, usedforsecurity=False).hexdigest()})
                                   for n, v in objects.items()]).encode()
            if op == "cat":
                return objects[args[0].split(":")[1]]
            self.assertEqual(op, "copyto")
            name = args[1].split(":")[1]
            self.assertNotIn(name, objects)
            self.assertIn("--immutable", args)
            uploads.append(name)
            objects[name] = Path(args[0]).read_bytes()
            if len(uploads) == 1:
                raise TimeoutError
        with patch.object(backup, "run", side_effect=api) as run:
            old = remote["mined"].copy()
            remote["mined"][names["mined"][0]] = b"corrupt"
            with self.assertRaises(ValueError):
                backup.daily(job.save)
            self.assertFalse(uploads)
            remote["mined"] = old
            with self.assertRaises(TimeoutError):
                backup.daily(job.save)
            self.assertFalse((root / "backup.json").exists())
            self.assertEqual(backup.daily(job.save), "verified")
            self.assertEqual(len(uploads), 4)
            self.assertEqual(job.read(root / "backup.json")["objects"], 4)
            run.reset_mock()
            self.assertEqual(backup.daily(job.save), "complete")
            run.assert_not_called()
            job.save(root / "backup.json", {"day": "2000-01-01"})
            del remote["raw"][new]
            self.assertEqual(backup.daily(job.save), "verified")
            self.assertEqual(uploads[4:], [new])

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
