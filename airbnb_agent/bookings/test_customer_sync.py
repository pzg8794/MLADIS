import json
import subprocess
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .customer_sync import (CustomerGit, CustomerQueue, PARENT, collect, customer, encode, feature_name,
                            persist, release)
from .guest_delivery import ConfirmationNotices
from .models import AirbnbGuestRecord, BookingInquiry, CustomerProfile, ReservationMessage
from .test_ops_properties_workspace import fixtures
from .test_signin_contracts import TEST_STORAGES


class LocalGit(CustomerGit):
    """Exercise the publisher with real Git objects and refs; substitute only remote transports."""
    def __init__(self, root):
        self.root = root

    def git(self, repo, *args, data=b""):
        return subprocess.run(["git", *args], cwd=self.root / repo, input=data,
                              capture_output=True, check=True).stdout.decode().strip()

    def init(self, repo, index):
        (self.root / repo).mkdir(parents=True)
        self.git(repo, "init", "-b", "main")
        self.git(repo, "config", "user.name", "Fixture")
        self.git(repo, "config", "user.email", "test@example.invalid")
        (self.root / repo / "index.json").write_bytes(encode(index))
        self.git(repo, "add", "index.json")
        if repo != PARENT:
            (self.root / repo / "current").mkdir()
            (self.root / repo / "current/.gitkeep").touch()
            self.git(repo, "add", "current/.gitkeep")
        for child in index.get("properties", []):
            self.git(repo, "update-index", "--add", "--cacheinfo", "160000", child["rev"],
                     "properties/" + child["id"])
        self.git(repo, "commit", "-m", "Fixture")
        return self.head(repo)

    def head(self, repo):
        return self.git(repo, "rev-parse", "main")

    def tree(self, repo, sha):
        result = {}
        for line in self.git(repo, "ls-tree", "-rt", sha).splitlines():
            mode, kind, oid, path = line.split()
            result[path] = (mode, oid)
        return result

    def read(self, repo, sha):
        return self.git(repo, "show", sha + ":index.json").encode()

    def api(self, repo, route="", **body):
        git = lambda *args, **kw: self.git(repo, *args, **kw)
        if route == "/git/blobs":
            return {"sha": git("hash-object", "-w", "--stdin", data=body["content"].encode())}
        if route == "/git/trees":
            git("read-tree", body["base_tree"])
            for entry in body["tree"]:
                sha = entry.get("sha")
                if "content" in entry:
                    sha = self.api(repo, "/git/blobs", content=entry["content"])["sha"]
                if sha:
                    git("update-index", "--add", "--cacheinfo", entry["mode"], sha, entry["path"])
                else:
                    git("update-index", "--force-remove", entry["path"])
            return {"sha": git("write-tree")}
        if route == "/git/commits":
            return {"sha": git("commit-tree", body["tree"], "-m", body["message"], "-p", body["parents"][0])}
        if route == "/git/refs/heads/main":
            assert not body["force"]
            git("update-ref", "refs/heads/main", body["sha"], git("rev-parse", body["sha"]+"^"))
            return
        if route.startswith("/git/commits/"):
            sha = route.split("/")[-1]
            return {"tree":{"sha":git("rev-parse",sha+"^{tree}")},
                    "parents":[{"sha":p} for p in git("show","-s","--format=%P",sha).split()]}
        raise AssertionError(route)

    def archive(self, repo, target, tag, data):
        path = self.root / repo / tag
        if not path.exists():
            self.git(repo, "tag", tag, target)
            path.write_bytes(data)
        assert path.read_bytes() == data and self.git(repo, "rev-parse", tag) == target


@override_settings(STORAGES=TEST_STORAGES, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class CustomerSyncTests(TestCase):
    def setUp(self):
        self.user, self.units = fixtures()
        self.client.force_login(self.user)
        self.profile = CustomerProfile.objects.create(name="Sample Visitor", email="visitor@fixture.local")
        self.stays = [self.book(unit) for unit in self.units]

    def book(self, unit):
        return BookingInquiry.objects.create(
            guest_name=self.profile.name, email=self.profile.email, customer_profile=self.profile,
            item=unit, check_in=date(2037, 1, 1), check_out=date(2037, 1, 3), message="Private inquiry")

    def test_thread_isolation(self):
        stay = self.stays[0]
        url = reverse("bookings:ops-guest-messages-api", args=[self.profile.pk])
        data = dict(body="Private reply", confirmed=True, version=self.profile.updated_at.isoformat(),
                    thread=ConfirmationNotices.identity(stay, stay.phone))
        self.assertEqual(self.client.post(url, data, content_type="application/json").status_code, 200)
        self.assertEqual(ReservationMessage.objects.get().reservation_id, stay.pk)
        self.assertEqual(self.client.post(url, data | {"thread":"invalid"}, content_type="application/json").status_code, 400)
        self.assertEqual(len(mail.outbox), 1)
        page = self.client.get(reverse("bookings:ops-customers"), {"customer": self.profile.pk})
        self.assertContains(page, "Private reply")
        self.assertNotIn(b"Private", encode(collect()))

    def test_import_and_scope(self):
        AirbnbGuestRecord.objects.create(customer_profile=self.profile, item=self.units[2],
            airbnb_listing_id=self.units[2].airbnb_listing_id, guest_name="Private",
            check_in=date(2038,1,1), check_out=date(2038,1,3), message_excerpt="Private excerpt")
        result = collect()
        self.assertEqual([len(group[customer(self.profile)]["events"]) for group in result.values()], [2,2,4])
        self.assertNotIn(b"Private", encode(result))
        self.assertEqual([feature_name(i,"Reservations") for i in result],
                         ["G101Reservations","G102Reservations","G0Reservations"])
        with self.assertRaises(KeyError):
            feature_name("", "Customers")

    def test_legacy_readback_and_example_exclusion(self):
        expected = collect()
        with patch("bookings.customer_sync.LEGACY", True):
            self.assertEqual(collect(), expected)
            BookingInquiry.objects.filter(pk=self.stays[0].pk).update(email="visitor@example.test")
            self.assertEqual(collect()["G-101"], {})
            self.assertEqual(collect()["G-102"], expected["G-102"])

    def test_release_asset_replay(self):
        git = CustomerGit()
        tag = release(customer(self.profile), 1)
        assets = {}
        draft = True

        def cli(args, **kwargs):
            nonlocal draft
            command = args[2]
            if command == "upload":
                path = Path(args[4])
                assets[path.name] = path.read_bytes()
            if command == "edit":
                draft = False
            result = encode({"isDraft":draft, "assets":[{"name":key} for key in assets]})
            if command == "download":
                result = assets[args[5]]
            if "--jq" in args:
                result = b"seed"
            return subprocess.CompletedProcess(args, 0, result)

        with patch.object(git, "head", return_value="main"), patch.object(git, "api",
                return_value={"object":{"sha":"seed"}}), patch("subprocess.run", side_effect=cli):
            git.archive("fixture", "seed", tag, b"data")
            self.assertFalse(draft)
            git.archive("fixture", "seed", tag, b"data")
            assets["customer.json"] = b"changed"
            with self.assertRaises(ValueError):
                git.archive("fixture", "seed", tag, b"data")

    def test_lifecycle(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pending").mkdir()
            git = LocalGit(root)
            config = {"initial":{}, "release_batch":1}
            children = []
            for listing in collect():
                repo = PARENT + "-" + listing
                rev = git.init(repo, {})
                config["initial"][listing] = rev
                children.append(dict(id=listing, repo=repo, rev=rev))
            start = git.init(PARENT, {"properties":children})
            persist(root / "state.json", {"parent":start, "customers":{}})
            with patch.object(CustomerQueue, "root", root), patch.object(CustomerQueue, "config", return_value=config), \
                    patch("bookings.customer_sync.CustomerGit", return_value=git), \
                    patch("bookings.customer_sync.CustomerDrive") as drive:
                def run():
                    return call_command("sync_customer_registry")
                def backup(name, data):
                    self.assertNotIn(b"Private", data)
                    (root / name).write_bytes(data)
                drive.return_value.backup.side_effect = backup
                uid = customer(self.profile)
                first = CustomerQueue.run()
                self.assertEqual(run(), first)
                path = f"current/{uid}.json"
                for child in children:
                    self.assertIn(path, git.tree(child["repo"], git.head(child["repo"])))
                extra = self.book(self.units[0])
                for stay in self.stays:
                    stay.status = "declined"
                    stay.save()
                drive.return_value.backup.side_effect = OSError()
                with self.assertRaises(CommandError):
                    run()
                self.assertEqual(first, git.head(PARENT))
                drive.return_value.backup.side_effect = backup
                BookingInquiry.objects.filter(pk=extra.pk).update(status="reviewing")
                with self.assertRaises(CommandError):
                    run()
                BookingInquiry.objects.filter(pk=extra.pk).update(status="new")
                with patch.object(git, "publish", side_effect=TimeoutError()), self.assertRaises(CommandError):
                    run()
                run()
                for n, child in enumerate(children):
                    repo = child["repo"]
                    self.assertEqual(path in git.tree(repo, git.head(repo)), n == 0)
                extra.status = "declined"
                extra.save()
                run()
                for unit in self.units:
                    self.book(unit)
                run()
                BookingInquiry.objects.filter(customer_profile=self.profile).update(status="declined")
                last = run()
                self.assertEqual(last, run())
                for child in children:
                    repo = child["repo"]
                    self.assertNotIn(path, git.tree(repo, git.head(repo)))
                    self.assertEqual(git.tree(PARENT,last)["properties/"+child["id"]], ("160000",git.head(repo)))
                    self.assertEqual(git.git(repo,"tag").splitlines(), [release(uid,1), release(uid,2)])
                    self.assertEqual(json.loads((root/repo/release(uid,2)).read_bytes())["previous"], release(uid,1))
                for i in range(2):
                    profile = CustomerProfile.objects.create(name="Fixture", email=f"unit{i}@fixture.local")
                    BookingInquiry.objects.create(guest_name=profile.name, email=profile.email, customer_profile=profile,
                        item=self.units[0], check_in=date(2037,4,1), check_out=date(2037,4,3), status="declined")
                run()
                self.assertTrue(json.loads((root/"state.json").read_bytes())["more"])
                run()
                self.assertNotIn("more", json.loads((root/"state.json").read_bytes()))
                self.assertEqual(len(git.git(children[0]["repo"], "tag").splitlines()), 4)
