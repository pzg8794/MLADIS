"""Version MaintenanceEvent projections after commit, outside the web request."""
import base64
from datetime import timedelta
import hashlib
import json
import re
from pathlib import Path
import time
import tempfile
import subprocess
from uuid import UUID

from django.conf import settings
from django.core.files.storage import default_storage
from django.db import transaction

from .calendar_paid import private_bytes
from .maintenance_history import WebsiteHistory
from .models import MaintenanceEvent, MaintenanceWorkType
from .property_sync import Drive, GitHub, PropertyQueue, digest, encode, persist, require
from .maintenance_version import FEATURE, REPO, version
from .services import MaintenanceOperationsService


class MaintenanceQueue(PropertyQueue):
    root = Path.home() / ".mladis-maintenance"

    @classmethod
    def status(cls, event):
        if settings.RUNNING_TESTS or not (cls.root / "config.json").exists():
            return "Not configured"
        try:
            cls.config()
            if (cls.root / f"sent-{event.pk}.json").exists():
                return "Queued on Linux"
            if (cls.root / f"rescan-{event.pk}").exists() or any((cls.root / "pending").glob(f"*-{event.pk}.json")):
                return "Retry pending" if (cls.root / "failure.json").exists() else "Queued"
            path = cls.root / f"{event.pk}.json"
            if not path.exists():
                return "Not archived"
            state = json.loads(path.read_bytes())
            if state["id"] != str(event.pk) or state.get("updated_at") != event.updated_at.isoformat():
                return "Not current"
            label = f"Verified revision {state['revision']}"
            if state["completion"]:
                label += f" · Latest release v{state['completion']:03d}"
            return label
        except (OSError, ValueError, KeyError, TypeError):
            return "Verification unavailable"

    @classmethod
    def changed(cls, event_id, using):
        if using in (None, "default") and not settings.RUNNING_TESTS and (cls.root / "config.json").is_file():
            transaction.on_commit(lambda: cls.enqueue(event_id), using=using, robust=True)

    @classmethod
    def feature_archive(cls, data):
        key = data["maintenance_event_id"]
        if settings.RUNNING_TESTS or not (cls.root / "config.json").exists():
            return None
        try:
            cls.config()
            state = json.loads((cls.root / (key + ".json")).read_bytes())
            if state["id"] == key and state["snapshot"] == digest(encode(data)):
                return dict(revision=state["revision"], completion=state["completion"],
                            url=f"https://github.com/{REPO}/commits/work-orders/{key}")
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

    @classmethod
    def feature_changed(cls, pk, using):
        if using in (None, "default") and not settings.RUNNING_TESTS and (cls.root / "config.json").is_file():
            transaction.on_commit(lambda: cls.capture_features(pk), using=using, robust=True)

    @classmethod
    def capture_features(cls, pk=None):
        """Replay the catalogue on the existing timer; capture Workboard changes after commit."""
        import fcntl
        cls.config()
        history = WebsiteHistory()
        if pk is None:
            history.register(apply=True)
        with (cls.root / "capture.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for item in history.items().values():
                if pk is None or pk == item.pk:
                    cls.stage(history.snapshot(item))

    @classmethod
    def stage(cls, data):
        key = str(UUID(data["maintenance_event_id"]))
        pending = sorted((cls.root / "pending").glob(f"*-{key}.json"))
        state = cls.root / (key + ".json")
        if pending:
            if pending[-1].read_bytes() == encode(data):
                return
        else:
            sent = cls.root / ("sent-" + key + ".json")
            last = sent if sent.exists() else state
            if last.exists() and json.loads(last.read_bytes())["snapshot"] == digest(encode(data)):
                return
        serial = max(time.time_ns(), int(pending[-1].name.split("-")[0]) + 1 if pending else 0)
        persist(cls.root / "pending" / f"{serial:020d}-{key}.json", data)

    @classmethod
    def enqueue(cls, event_id):
        import fcntl
        cls.config()
        key = str(UUID(str(event_id)))
        with (cls.root / "capture.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            marker = cls.root / ("rescan-" + key)
            marker.touch(mode=0o600)
            service = MaintenanceOperationsService()
            with transaction.atomic():
                event = service.orders().prefetch_related("photos").filter(pk=key).first()
                if event:
                    data = event.to_agent_payload()
                    # Preserve the FK, not a second copy of guest and reservation information.
                    del data["reservation"]
                    data["priority"] = service.priorities([event]).get(key, "")
                    for picture, photo in zip(data["pictures"], event.photos.all()):
                        del picture["url"]
                        picture["source"] = photo.image.name
                    cls.stage(data)
            marker.unlink()

    @classmethod
    def run(cls):
        import fcntl
        config = cls.config()
        with (cls.root / "publisher.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for path in cls.root.glob("rescan-*"):
                cls.enqueue(path.name.removeprefix("rescan-"))
            scan = cls.root / "last-scan.json"
            if not scan.exists() or time.time() - scan.stat().st_mtime > timedelta(hours=6).total_seconds():
                for pk in MaintenanceEvent.objects.values_list("pk", flat=True):
                    cls.enqueue(pk)
                persist(scan, {"time": int(time.time())})
            if config.get("publisher") == "linux":
                return LinuxRelay(cls.root).transfer()
            require("publisher" not in config, "Invalid publisher")
            publisher = WorkOrderPublisher(GitHub(), WorkOrderArchive(config), config)
            count = 0
            for path in sorted((cls.root / "pending").glob("*.json")):
                data = json.loads(path.read_bytes())
                key = str(UUID(data["maintenance_event_id"]))
                require(path.name.endswith(f"-{key}.json"), "Invalid queue identity")
                state = cls.root / (key + ".json")
                previous = json.loads(state.read_bytes()) if state.exists() else {}
                if previous.get("snapshot") != digest(encode(data)):
                    result = publisher.publish(data, previous)
                    persist(state, result)
                    count += 1
                with (cls.root / "capture.lock").open("a") as capture:
                    fcntl.flock(capture, fcntl.LOCK_EX)
                    path.unlink()
            return count


class LinuxRelay:
    """Deliver committed edits, never publish from the local website."""

    def __init__(self, root):
        self.root = root

    @staticmethod
    def remote(action, request=None):
        require(action in ("receive", "receipts"), "Invalid relay request")
        binding = Path.home() / ".mladis-calendar/collected/notice-worker.json"
        host = json.loads(private_bytes(binding))["host"]
        require(re.fullmatch("[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", host), "Invalid host")
        return subprocess.check_output([
            "/usr/bin/ssh", "-T", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=7",
            "-i", str(Path.home()/".ssh/google_compute_engine"), host,
            "env -C ~/.mladis-jobs/maintenance/bin /usr/bin/python3 -EsB -m scripts.maintenance_linux " + action,
        ], input=encode(request) if request else b"", stderr=subprocess.PIPE, timeout=120)

    def transfer(self):
        import fcntl
        receipts = json.loads(self.remote("receipts"))
        with (self.root / "capture.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for key, item in receipts.items():
                require(key == str(UUID(key)) == item["id"] and item["feature"] == FEATURE,
                        "Invalid Maintenance receipt")
                state = self.root / (key + ".json")
                prior = json.loads(state.read_bytes()) if state.exists() else {}
                require(not prior or item == prior or item["revision"] > prior["revision"], "Receipt regression")
                if prior != item:
                    persist(state, item)
                sent = self.root / ("sent-" + key + ".json")
                if sent.exists() and json.loads(sent.read_bytes())["snapshot"] == item["snapshot"]:
                    sent.unlink()
        count = 0
        for path in sorted((self.root / "pending").glob("*.json")):
            data = json.loads(path.read_bytes())
            key = str(UUID(data["maintenance_event_id"]))
            require(path.name.endswith("-" + key + ".json"), "Order identity mismatch")
            photos = {}
            for photo in data["pictures"]:
                source = Path(default_storage.path(photo["source"]))
                expected = Path(default_storage.path("maintenance/events")) / key
                require(source.resolve().parent == expected and not source.is_symlink(), "Unexpected photo")
                content = source.read_bytes()
                sha = digest(content)
                require(sha == photo["checksum_sha256"], "Photo mismatch")
                photos[sha] = base64.b64encode(content).decode()
            sha = digest(encode(data))
            result = self.remote("receive", dict(data=data, serial=path.name, sha=sha, photos=photos))
            require(result.decode().strip() == sha, "Missing Linux receipt")
            with (self.root / "capture.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                persist(self.root / ("sent-" + key + ".json"), {"snapshot": sha})
                path.unlink()
            count += 1
        return count


class WorkOrderArchive(Drive):
    """Immutable objects; require owner-only ACLs before and after each copy."""

    def put_file(self, source, name, sha):
        # Resolve the parent once per attempt, then address only its pinned
        # child ID. Nested name resolution can fail even after a successful copy.
        versions = Drive(dict(self.config, folder=self.config["versions"]))

        def lookup(drive, filename):
            rows = json.loads(drive.run("lsjson", drive.root, "--include", filename, "--hash",
                                        "--metadata", "--drive-metadata-permissions", "read"))
            matches = [row for row in rows if row["Name"] == filename]
            require(len(matches) <= 1, "Ambiguous archive object")
            if not matches:
                return None
            row = matches[0]
            grants = json.loads(row["Metadata"]["permissions"])
            require(len(grants) == 1 and grants[0]["role"] == "owner" and grants[0]["type"] == "user"
                    and not grants[0].get("deleted"), "Owner-only access required")
            return row

        for attempt in range(3):
            folder = lookup(self, "versions")
            require(folder and folder["ID"] == self.config["versions"], "Archive folder drift")
            row = lookup(versions, name)
            if row:
                break
            try:
                versions.run("copyto", source, versions.root + name, "--checksum", "--immutable")
            except subprocess.CalledProcessError as exc:
                if b"rateLimitExceeded" not in (exc.stderr or b"") or attempt == 2:
                    raise
                # A failed response can follow a successful upload. Recheck before retrying.
                time.sleep(35 * (attempt + 1))
                continue
            row = lookup(versions, name)
            break
        require(row and row["Hashes"]["sha256"] == sha, "Archive hash mismatch")
        return {"id": row["ID"], "sha256": sha, "bytes": row["Size"]}

    def store(self, order):
        order = {**order, "pictures": [dict(photo) for photo in order["pictures"]]}
        for photo in order["pictures"]:
            path = Path(default_storage.path(photo.pop("source")))
            expected = Path(default_storage.path("maintenance/events")) / order["maintenance_event_id"]
            require(path.resolve().parent == expected and not path.is_symlink(), "Unexpected evidence location")
            with path.open("rb") as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
            require(sha == photo["checksum_sha256"], "Evidence changed")
            photo["archive"] = self.put_file(str(path), f"photo-{sha}.bin", sha)
        body = encode(order)
        sha = digest(body)
        with tempfile.NamedTemporaryFile() as tmp:
            tmp.write(body)
            tmp.flush()
            return self.put_file(tmp.name, f"version-{sha}.json", sha)


class WorkOrderPublisher:
    """One branch per immutable UUID. Never rewind refs or overwrite releases."""

    def __init__(self, git, archive, config):
        self.git, self.archive, self.config = git, archive, config

    def ref(self, name):
        rows = self.git.api(REPO, "/git/matching-refs/" + name)
        return next((row["object"]["sha"] for row in rows if row["ref"] == "refs/" + name), None)

    def publish(self, data, previous):
        key = str(UUID(data["maintenance_event_id"]))
        branch = "work-orders/" + key
        require(self.git.head(REPO) == self.config["base"], "Unexpected main branch")
        base = previous.get("head", self.config["base"])
        prior = self.ref("heads/" + branch)
        require(prior or not previous, "Lost order branch")
        label = None if data["work_type"] == "website" else MaintenanceWorkType(data["work_type"]).label
        manifest, title = version(data, previous, closed=MaintenanceOperationsService.CLOSED, label=label)
        tag = manifest["release"]
        manifest["archive"] = self.archive.store(data)
        body = encode(manifest)
        if not prior or prior == base:
            parent = self.git.api(REPO, "/git/commits/" + base)
            tree = self.git.api(REPO, "/git/trees", base_tree=parent["tree"]["sha"],
                                tree=[dict(path="index.json", type="blob", mode="100644", content=body.decode())])
            head = self.git.api(REPO, "/git/commits", parents=[base], tree=tree["sha"],
                                message=f"WO-{key[:8].upper()}: revision {manifest['revision']}")["sha"]
            if prior:
                self.git.api(REPO, "/git/refs/heads/" + branch, sha=head, force=False)
            else:
                self.git.api(REPO, "/git/refs", ref="refs/heads/" + branch, sha=head)
        else:
            head = prior  # Interrupted after publication: accept only the exact intended child.
        parents = self.git.api(REPO, "/git/commits/" + head)["parents"]
        require([p["sha"] for p in parents] == [base] and self.ref("heads/" + branch) == head
                and self.git.read(REPO, head) == body, "Order branch drift")
        expected = self.git.tree(REPO, base)
        expected["index.json"] = ("100644", hashlib.sha1(b"blob %d\0" % len(body) + body, usedforsecurity=False).hexdigest())
        require(self.git.tree(REPO, head) == expected, "Unexpected order files")
        if tag:
            ref = "tags/" + tag
            if not self.ref(ref):
                self.git.api(REPO, "/git/refs", ref="refs/" + ref, sha=head)
            require(self.ref(ref) == head, "Conflicting completion tag")
            try:
                self.git.api(REPO, "/releases/tags/" + tag)
            except subprocess.CalledProcessError as error:
                if b"HTTP 404" not in (error.stderr or b""):
                    raise
                self.git.api(REPO, "/releases", tag_name=tag, name=title, make_latest="false")
            release = self.git.api(REPO, "/releases/tags/" + tag)
            require(release["name"] == title and not release["draft"] and release["tag_name"] == tag,
                    "Completion readback failed")
        return dict(manifest, head=head, updated_at=data["updated_at"])
