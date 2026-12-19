"""Customer references only. Django owns private message text and reservation state."""
import fcntl
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AirbnbGuestRecord, BookingInquiry, BookingStatus
from .property_sync import Drive, GitHub, PropertyExport, PropertyQueue, REGISTRY, digest, encode, persist, require


PARENT = "pzg8794/MLADIS-Customers"
NAMES = REGISTRY.parent / "feature-names.json"
LEGACY = False


def feature_name(listing, feature):
    catalog = json.loads(NAMES.read_bytes())
    require(feature in catalog["features"], "Unregistered feature")
    return catalog["scopes"][listing] + feature


def reference(*fields):
    return salted_hmac("ops.guests.workspace.v1", encode(fields), algorithm="sha256").hexdigest()


def customer(profile):
    return str(UUID(reference("customer", profile.pk, profile.created_at)[:32], version=4))


def release(uid, version):
    if not version:
        return None
    return f"release-{uid}" + (f"-v{version:03}" if version > 1 else "")


@transaction.atomic
def collect():
    bindings = PropertyExport.records(REGISTRY / "bindings.json")
    listings = {row["collected"]["slug"]: key for key, row in bindings.items()}
    result = {key: {} for key in bindings}
    today = timezone.localdate()

    def add(stay, closed, events):
        listing = listings.get(stay.item.slug)
        require(listing and stay.check_out and stay.check_in and stay.check_out > stay.check_in,
                "Review unbound reservation")
        profile = stay.customer_profile
        group = result[listing].setdefault(customer(profile), {"closed": True, "events": []})
        group["closed"] &= closed
        key = reference(stay._meta.label, stay.pk, stay.created_at)
        for when, kind, value in events:
            group["events"].append((when, reference(key, kind, value), key))

    messaging = () if LEGACY else ("confirmation_notices", "service_messages")
    rows = BookingInquiry.objects.filter(is_admin_test=False, customer_profile__isnull=False,
        item__isnull=False).select_related("customer_profile", "item").prefetch_related(
            *messaging, "invoices", "payment_holds", "damage_deposits")
    for stay in rows:
        if any(
                email.lower().endswith((".test", ".invalid", "@example.com", "@example.org", "@example.net"))
                for email in (stay.email, stay.customer_profile.email)):
            continue
        closed = stay.status in (BookingStatus.CANCELED, BookingStatus.DECLINED) or (
            stay.status == BookingStatus.CONFIRMED and stay.check_out < today)
        events = [(stay.created_at, "stay", [stay.status, stay.updated_at, stay.customer_profile.updated_at])]
        if stay.message:
            events.append((stay.created_at, "inquiry", stay.message))
        for notice in (() if LEGACY else stay.confirmation_notices.all()):
            closed &= notice.status in ("accepted", "skipped", "rejected")
            events.append((notice.updated_at, "confirmation", [notice.pk, notice.channel, notice.status]))
        for message in (() if LEGACY else stay.service_messages.all()):
            require(message.customer_id == stay.customer_profile_id, "Review reassigned thread")
            if not message.notice_id:
                closed &= message.outcome in ("accepted", "rejected")
            events.append((message.created_at, "reply", [message.pk, message.channel, message.body, message.outcome]))
        closed &= all(row.status in ("paid", "canceled") for row in stay.invoices.all())
        for holds in (stay.damage_deposits, stay.payment_holds):
            closed &= all(row.status in ("captured", "canceled") for row in holds.all())
        add(stay, closed, events)

    for stay in AirbnbGuestRecord.objects.filter(customer_profile__isnull=False, item__isnull=False
            ).select_related("item", "customer_profile"):
        listing = listings.get(stay.item.slug)
        require(listing and stay.airbnb_listing_id == bindings[listing]["collected"]["airbnb_listing_id"],
                "Review imported listing")
        events = [(stay.created_at, "import", [stay.updated_at, stay.customer_profile.updated_at])]
        if stay.message_excerpt:
            events.append((stay.source_email_timestamp or stay.created_at, "excerpt", stay.message_excerpt))
        add(stay, bool(stay.check_out and stay.check_out < today), events)
    return result


class CustomerDrive(Drive):
    def backup(self, name, data):
        # Reuse Properties ACL verification, including duplicate-name rejection.
        self.check()
        folder = Drive(dict(self.config, folder=self.config["folders"]["versions"]))
        row = folder.scan(name=name).get(name)
        if not row:
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / name
                path.write_bytes(data)
                folder.run("copyto", str(path), folder.root + name, "--immutable", "--checksum")
            row = folder.scan(name=name).get(name)
        require(row and row["Hashes"]["sha256"] == digest(data) and row["Size"] == len(data),
                "Unverified Drive copy")


class LinuxBackup:
    def __init__(self):
        self.receipts = {}

    def backup(self, name, data):
        require(digest(data) in self.pending, "Missing Linux backup")

    def stage(self, listing, data):
        import re
        from .calendar_paid import private_bytes
        host = json.loads(private_bytes(Path.home()/".mladis-calendar/collected/notice-worker.json"))["host"]
        require(re.fullmatch("[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", host), "Invalid worker")
        self.pending = {digest(raw): json.loads(raw) for raw in data}
        if not self.pending:
            return
        batch = encode(dict(listing=listing, objects=self.pending))
        receipt = json.loads(subprocess.check_output([
            "/usr/bin/ssh", "-T", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=7",
            "-i", str(Path.home()/".ssh/google_compute_engine"), host,
            "/usr/bin/python3 -EsB ~/.mladis-jobs/customers/customer_linux.py",
        ], input=batch, stderr=subprocess.PIPE, timeout=360))
        require(receipt["listing"] == listing and receipt["sha256"] == digest(batch)
                and receipt["bytes"] == len(batch) and receipt["objects"] == len(self.pending),
                "Linux backup mismatch")
        self.receipts[listing] = receipt


class CustomerGit(GitHub):
    def current(self, repo, base, changes):
        before = self.tree(repo, base)
        expected = dict(before)
        edits = []
        for uid, data in changes.items():
            path = f"current/{UUID(uid)}.json"
            entry = dict(path=path, mode="100644", type="blob")
            if data is None:
                if path not in before:
                    continue
                expected.pop(path)
                entry["sha"] = None
            else:
                blob = self.api(repo, "/git/blobs", content=data.decode(), encoding="utf-8")
                expected[path] = ("100644", blob["sha"])
                entry["sha"] = blob["sha"]
            edits.append(entry)
        head = self.head(repo)
        if before != expected and head == base:
            previous = self.api(repo, "/git/commits/" + base)
            tree = self.api(repo, "/git/trees", base_tree=previous["tree"]["sha"], tree=edits)
            commit = self.api(repo, "/git/commits", message="Customers: synchronize active references",
                              tree=tree["sha"], parents=[base])
            self.api(repo, "/git/refs/heads/main", sha=commit["sha"], force=False)
            head = self.head(repo)
        if head != base:
            require([item["sha"] for item in self.api(repo, "/git/commits/" + head)["parents"]] == [base],
                    "Unexpected child history")
        # Recursive trees also include the directory hash, derived from the verified leaves.
        after = self.tree(repo, head)
        for tree in (expected, after):
            if "current" in tree:
                require(tree.pop("current")[0] == "040000", "Invalid customer directory")
        require(after == expected, "Unexpected child tree")
        return head

    def archive(self, repo, target, tag, data):
        def gh(*args):
            return subprocess.run(["gh", "release", *args, "--repo", repo],
                                  capture_output=True, check=True, timeout=90).stdout

        # Releases target the original empty listing scaffold, never a multi-guest tree.
        self.head(repo)
        assets = {"customer.json": data, "SHA256SUMS": (digest(data) + "  customer.json\n").encode()}
        with TemporaryDirectory() as tmp:
            files = [Path(tmp) / filename for filename in assets]
            for path in files:
                path.write_bytes(assets[path.name])
            try:
                info = json.loads(gh("view", tag, "--json", "isDraft,assets"))
            except subprocess.CalledProcessError as error:
                if b"release not found" not in error.stderr.lower():
                    raise
                gh("create", tag, "--target", target, "--title", tag, "--notes",
                   "Customer reference snapshot", "--draft")
                info = json.loads(gh("view", tag, "--json", "isDraft,assets"))
            existing = {asset["name"] for asset in info["assets"]}
            require(existing <= assets.keys(), "Unexpected release assets")
            if info["isDraft"]:
                for path in files:
                    if path.name not in existing:
                        gh("upload", tag, str(path))
            for name, content in assets.items():
                require(gh("download", tag, "--pattern", name, "--output", "-") == content,
                        "Release asset mismatch")
            if info["isDraft"]:
                require(gh("view", tag, "--json", "targetCommitish", "--jq", ".targetCommitish").decode().strip()
                        == target, "Draft target drift")
                gh("edit", tag, "--draft=false", "--latest=false")
            require(not json.loads(gh("view", tag, "--json", "isDraft"))["isDraft"]
                    and self.api(repo, "/git/ref/tags/" + tag)["object"]["sha"] == target, "Tag drift")


class CustomerPublisher:
    def __init__(self, git, drive, config):
        self.git, self.drive, self.config = git, drive, config

    def apply(self, state, snapshot):
        parent = state["parent"]
        registry = json.loads(self.git.read(PARENT, parent))
        parent_tree = self.git.tree(PARENT, parent)
        snapshot_hash = digest(encode(snapshot))
        links = {}
        require(len(registry["properties"]) == 3, "Unexpected listing count")
        require({p["id"] for p in registry["properties"]} == snapshot.keys() == self.config["initial"].keys(),
                "Incomplete registry")
        for child in registry["properties"]:
            listing, repo, base = child["id"], child["repo"], child["rev"]
            require(repo == PARENT + "-" + listing, "Unknown child")
            require(parent_tree.get("properties/" + listing) == ("160000", base), "Parent pin drift")
            child["name"] = feature_name(listing, "Customers")
            records = state["customers"].setdefault(listing, {})
            changes = {}
            require(records.keys() <= snapshot[listing].keys(), "Customer disappeared; review before retiring")
            planned = []
            backup_set = []
            remaining = self.config.get("release_batch", 100000)
            for uid, group in sorted(snapshot[listing].items()):
                thread = [dict(event_ref=ref, reservation_ref=stay) for _, ref, stay in sorted(group["events"])]
                fingerprint = digest(encode([group["closed"], thread]))
                prior = records.get(uid, {})
                previous = prior.get("released", 0)
                unchanged = prior.get("hash") == fingerprint
                version = previous if unchanged and group["closed"] else previous + 1
                data = encode(dict(customer_id=uid, thread=thread, ready_to_archive=group["closed"],
                                   version=version, previous=release(uid, version - 1)))
                backup_set.append(data)
                if unchanged:
                    continue
                planned.append((uid, group, fingerprint, previous, version, data))
            if isinstance(self.drive, LinuxBackup):
                self.drive.stage(child["name"], backup_set if planned else [])
                state.setdefault("backups", {}).update(self.drive.receipts)
            for uid, group, fingerprint, previous, version, data in planned:
                if group["closed"]:
                    if remaining <= 0:
                        state["more"] = True
                        continue
                    remaining -= 1
                self.drive.backup(f"{child['name']}-{digest(data)}.json", data)
                if group["closed"]:
                    require(digest(encode(collect())) == snapshot_hash, "Changed booking before archive")
                    self.git.archive(repo, self.config["initial"][listing], release(uid, version), data)
                    changes[uid] = None
                else:
                    changes[uid] = data
                records[uid] = {"hash": fingerprint, "released": version if group["closed"] else previous}
            if changes:
                require(digest(encode(collect())) == snapshot_hash, "Changed booking before publication")
            child["rev"] = self.git.current(repo, base, changes)
            links["properties/" + listing] = child["rev"]
        registry["sync"] = "references-v1"
        state["parent"] = self.git.publish(PARENT, parent, encode(registry), links)
        return state


class CustomerQueue(PropertyQueue):
    root = Path.home() / ".mladis-customers"

    @classmethod
    def config(cls):
        config = super().config()
        require(not config.get("linux_backup"), "Use the read-only companion and its stable identity key")
        return config

    @classmethod
    def run(cls):
        config = cls.config()
        with (cls.root / "worker.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            state, job = cls.root / "state.json", cls.root / "pending" / "snapshot.json"
            require(state.exists(), "Missing approved checkpoint")
            drive = LinuxBackup() if config.get("linux_backup") else CustomerDrive(config)
            publisher = CustomerPublisher(CustomerGit(), drive, config)
            previous = json.loads(state.read_bytes())
            if not job.exists():
                snapshot = collect()
                if previous.get("snapshot_hash") == digest(encode(snapshot)):
                    return previous["parent"]
                persist(job, {"start": digest(encode(previous)), "snapshot": snapshot})
            pending = json.loads(job.read_bytes())
            fingerprint = digest(encode(pending["snapshot"]))
            if previous.get("snapshot_hash") == fingerprint or previous.get("completed_job") == digest(encode(pending)):
                job.unlink()
                return previous["parent"]
            require(digest(encode(previous)) == pending["start"], "Review interrupted checkpoint")
            require(digest(encode(collect())) == fingerprint, "Pending snapshot stale; reconcile remote refs")
            previous.pop("more", None)
            result = publisher.apply(previous, pending["snapshot"])
            result["snapshot_hash"] = "" if result.get("more") else fingerprint
            result["completed_job"] = digest(encode(pending))
            persist(state, result)
            job.unlink()
            return result["parent"]
