"""Private, local-only publication of the existing reviewed STAYS export."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction

from .management.commands.export_property_registry import Command as PropertyExport


REGISTRY = settings.BASE_DIR.parent / "docs/architecture/booking-neuron/ops.properties"
STAGES = ("collected", "prepared", "mined")


def encode(value):
    return (json.dumps(value, cls=DjangoJSONEncoder, indent=2, sort_keys=True) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def persist(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(encode(data))
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


class PropertyQueue:
    root = Path.home() / ".mladis-properties"

    @classmethod
    def changed(cls, using):
        if using in (None, "default") and not settings.RUNNING_TESTS and (cls.root / "config.json").is_file():
            transaction.on_commit(cls.enqueue, using=using, robust=True)

    @classmethod
    def config(cls):
        path = cls.root / "config.json"
        for target in (cls.root, path, cls.root / "pending"):
            stat = target.stat()
            require(target.resolve() == target and stat.st_uid == os.getuid() and
                    not stat.st_mode & 0o077, "Unsafe queue permissions")
        config = json.loads(path.read_bytes())
        require(not settings.RUNNING_TESTS and str(settings.BASE_DIR) == config["checkout"]
                and str(settings.DATABASES["default"]["NAME"]) == config["database"],
                "Not the bound local checkout and database")
        return config

    @classmethod
    def enqueue(cls):
        import fcntl
        cls.config()
        queue = cls.root / "pending"
        with (cls.root / "capture.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            # Leave a reconciliation request even when extraction fails.
            marker = cls.root / "rescan"
            marker.touch(mode=0o600)
            records = PropertyExport.records(REGISTRY / "bindings.json")
            payload = encode(records)
            pending = sorted(queue.glob("*.json"))
            if not pending or pending[-1].read_bytes() != payload:
                serial = max(time.time_ns(), int(pending[-1].stem) + 1 if pending else 0)
                persist(queue / f"{serial:020d}.json", records)
            marker.unlink(missing_ok=True)

    @classmethod
    def run(cls):
        import fcntl
        config = cls.config()
        state = cls.root / "verified.json"
        with (cls.root / "publisher.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            verified = json.loads(state.read_bytes()) if state.exists() else config
            queue = cls.root / "pending"
            if (cls.root / "rescan").exists() or (
                not any(queue.glob("*.json")) and time.time() - verified.get("time", 0) > 21600
            ):
                cls.enqueue()
            for event in sorted(queue.glob("*.json")):
                data = event.read_bytes()
                if digest(data) != verified.get("snapshot") or time.time() - verified.get("time", 0) > 21600:
                    publisher = PropertyPublisher(GitHub(), Drive(config), config, verified)
                    result = publisher.publish(json.loads(data))
                    verified = dict(result, snapshot=digest(data), time=int(time.time()))
                verified["time"] = int(time.time())
                persist(state, verified)
                with (cls.root / "capture.lock").open("a") as capture:
                    fcntl.flock(capture, fcntl.LOCK_EX)
                    event.unlink()
            return verified["parent"]


class GitHub:
    """Only fast-forward private repositories. Read at immutable revisions."""

    @staticmethod
    def api(repo, route="", **body):
        args = ["gh", "api", f"repos/{repo}{route}"]
        if body:
            args += ["--method", "PATCH" if "/git/refs/" in route else "POST", "--input", "-"]
        result = subprocess.run(args, input=encode(body) if body else b"", capture_output=True,
                                timeout=40, check=True)
        return json.loads(result.stdout)

    def head(self, repo):
        meta = self.api(repo)
        require(meta["private"] and meta["full_name"] == repo and meta["default_branch"] == "main",
                "Unexpected repository or visibility")
        return self.api(repo, "/git/ref/heads/main")["object"]["sha"]

    def tree(self, repo, sha):
        result = self.api(repo, f"/git/trees/{sha}?recursive=1")
        require(not result["truncated"], "Incomplete tree")
        return {item["path"]: (item["mode"], item["sha"]) for item in result["tree"]}

    def read(self, repo, sha):
        from base64 import b64decode
        return b64decode(self.api(repo, f"/contents/index.json?ref={sha}")["content"])

    def publish(self, repo, base, data, links=None):
        head = self.head(repo)
        before = self.tree(repo, base)
        desired = dict(before)
        git_blob = b"blob %d\0" % len(data) + data
        desired["index.json"] = ("100644", hashlib.sha1(git_blob, usedforsecurity=False).hexdigest())
        entries = [dict(path="index.json", type="blob", mode="100644", content=data.decode())]
        if links:
            desired.pop("properties")
            for path, sha in links.items():
                desired[path] = ("160000", sha)
                entries.append(dict(path=path, mode="160000", type="commit", sha=sha))
        if head == base and any(before.get(key) != val for key, val in desired.items()):
            parent = self.api(repo, "/git/commits/" + base)
            tree = self.api(repo, "/git/trees", base_tree=parent["tree"]["sha"], tree=entries)
            commit = self.api(repo, "/git/commits", message="Properties: sync verified STAYS snapshot",
                              parents=[base], tree=tree["sha"])
            self.api(repo, "/git/refs/heads/main", sha=commit["sha"], force=False)
            head = self.head(repo)
        if head != base:
            parents = self.api(repo, "/git/commits/" + head)["parents"]
            require([item["sha"] for item in parents] == [base], "Unexpected history")
        after = self.tree(repo, head)
        if links:
            after.pop("properties")
        require(after == desired, "Unreviewed Git drift")
        return head


class Drive:
    def __init__(self, config):
        self.config = config
        self.root = config["remote"] + ":"
        self.flags = ["--drive-root-folder-id", config["folder"], "--drive-pacer-min-sleep", "500ms",
                      "--drive-pacer-burst", "1", "--tpslimit", "2", "--retries", "1",
                      "--low-level-retries", "3"]

    def run(self, *args):
        # A shared Drive quota window can outlast rclone's transport retries.
        # Retry reads only; an ambiguous copy must be inspected before retry.
        for attempt in range(3):
            try:
                return subprocess.run(["rclone", *args, *self.flags], capture_output=True,
                                      check=True, timeout=90).stdout
            except subprocess.CalledProcessError as exc:
                if args[0] != "lsjson" or b"rateLimitExceeded" not in exc.stderr or attempt == 2:
                    raise
                time.sleep(35 * (attempt + 1))

    def scan(self, folder="", *, name=None):
        extra = ["--include", name] if name else []
        rows = json.loads(self.run("lsjson", self.root + folder, "--hash", "--metadata",
                                   "--drive-metadata-permissions", "read", *extra))
        result = {}
        for row in rows:
            name = row["Name"]
            if folder and name != "index.json" and not name.startswith("version-"):
                continue
            grants = json.loads(row["Metadata"]["permissions"])
            ids = sorted([p["id"], p["role"]] for p in grants if p["type"] == "user" and not p.get("deleted"))
            acl = digest(json.dumps(ids, separators=(",", ":")).encode())
            require(acl == self.config["acl"] and len(ids) == len(grants), "Unexpected Drive access")
            require(name not in result, "Ambiguous Drive path")
            result[name] = row
        return result

    def check(self):
        rows = self.scan()
        for name, folder in self.config["folders"].items():
            require(rows[name]["IsDir"] and rows[name]["ID"] == folder, "Drive binding changed")

    def put(self, scope, data, old_hash=None):
        folder = "" if scope == "parent" else scope
        sha = digest(data)
        name = "index.json" if old_hash else f"version-{sha}.json"
        row = self.scan(folder, name=name).get(name)
        if old_hash:
            require(row and row["ID"] == self.config["indexes"][scope]
                    and row["Hashes"]["sha256"] in (old_hash, sha), "Drive index drift")
        if not row or (old_hash and row["Hashes"]["sha256"] != sha):
            with tempfile.NamedTemporaryFile() as tmp:
                tmp.write(data)
                tmp.flush()
                dest = self.root + (folder + "/" if folder else "") + name
                for attempt in range(3):
                    try:
                        self.run("copyto", tmp.name, dest, "--checksum", *([] if old_hash else ["--immutable"]))
                        break
                    except subprocess.CalledProcessError as exc:
                        if b"rateLimitExceeded" not in exc.stderr or attempt == 2:
                            raise
                        time.sleep(35 * (attempt + 1))
                        current = self.scan(folder, name=name).get(name)
                        if current and current["Hashes"]["sha256"] == sha:
                            break
                        require(current == row, "Drive changed during retry")
            row = self.scan(folder, name=name)[name]
        require(row["Hashes"]["sha256"] == sha and row["Size"] == len(data)
                and (not old_hash or self.config["indexes"][scope] == row["ID"]), "Drive readback failed")
        return dict(name=name, id=row["ID"], sha=sha, size=len(data), users=5)


class PropertyPublisher:
    def __init__(self, git, drive, config, verified):
        self.git = git
        self.drive = drive
        self.config = config
        self.verified = verified

    def publish(self, records):
        registry = json.loads((REGISTRY / "index.json").read_bytes())
        bindings = json.loads((REGISTRY / registry["bindings"]).read_bytes())
        repo = registry["registry"]
        base = self.verified["parent"]
        self.git.head(repo)
        original = self.git.read(repo, base)
        require(digest(original) == self.verified["hashes"]["parent"], "Unexpected parent")
        index = json.loads(original)
        rows = index["properties"]
        ids = [item["id"] for item in bindings]
        require(sorted(records) == sorted(ids) and [row["id"] for row in rows] == ids,
                "Listing set changed")
        tree = self.git.tree(repo, base)
        for item, row in zip(bindings, rows):
            key = item["id"]
            facts = records[key]
            require(facts["id"] == key and facts["collected"]["slug"] == item["slug"]
                    and facts["collected"]["airbnb_listing_id"] == item["airbnb_listing_id"]
                    and row["repository"] == item["repo"] and row["path"] == "properties/" + key
                    and tree[row["path"]] == ("160000", row["revision"])
                    and facts["mined"]["inventory"] == row["inventory"] == (item["components"] or [key])
                    and row["drive"]["folder"] == self.config["folders"][key], "Listing identity drift")

        self.drive.check()
        hashes = {}
        for row in rows:
            key, child = row["id"], row["repository"]
            data = encode(records[key])
            previous = row["drive"]
            # Preserve the initial mutable index before the first automated update.
            if previous["name"] == "index.json":
                self.git.head(child)
                old = self.git.read(child, row["revision"])
                require(digest(old) == previous["sha"], "Child baseline mismatch")
                self.drive.put(key, old)
            version = self.drive.put(key, data)
            row["revision"] = self.git.publish(child, row["revision"], data)
            row["drive"] = dict(folder=previous["folder"], **version)

        links = {row["path"]: row["revision"] for row in rows}
        parent = encode(index)
        revision = self.git.publish(repo, base, parent, links)
        # Refresh stable Drive pointers last. Retain the old verified state until
        # all readbacks succeed, so retries finish the same deterministic batch.
        for row in rows:
            key = row["id"]
            self.drive.put(key, encode(records[key]), self.verified["hashes"][key])
            hashes[key] = row["drive"]["sha"]
        for stage in STAGES:
            projection = dict(schema=1, feature=index["feature"], registry=repo, revision=revision,
                              path="index.json", stage=stage, source="bookings.BookableItem / STAYS",
                              objects=[dict(id=r["id"], repo=r["repository"], revision=r["revision"],
                                            ref="index.json#/" + stage, sha256=r["drive"]["sha"],
                                            bytes=r["drive"]["size"]) for r in rows])
            hashes[stage] = self.drive.put(stage, encode(projection), self.verified["hashes"][stage])["sha"]
        hashes["parent"] = self.drive.put("parent", parent, self.verified["hashes"]["parent"])["sha"]
        return dict(parent=revision, hashes=hashes)
