"""Private Maintenance worker. Runs without the website, its DB or a Mac session."""
import base64
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from uuid import UUID

from bookings.maintenance_version import (REPO, digest, encode, identity, projection,
                                          require, validate_catalogue, version)

ROOT = Path.home() / ".mladis-jobs/maintenance"
BIN = ROOT / "bin"
STATE = ROOT / "state"
INBOX = ROOT / "inbox"
PATH = (REPO + ".git").encode()
BRANCH = b"refs/heads/work-orders/"


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def read(path):
    return json.loads(path.read_bytes())


class Transport:
    def run_command(self, host, command, **kwargs):
        from dulwich.client import SubprocessWrapper
        require(host == "github.com" and command in {
            f"git-{action}-pack '{PATH.decode()}'" for action in ("upload", "receive")})
        return SubprocessWrapper(subprocess.Popen([
            "/usr/bin/ssh", "-F", "/dev/null", "-xT", "-o", "BatchMode=yes",
            "-o", "IdentitiesOnly=yes", "-i", str(BIN / "writer"),
            "-o", "UserKnownHostsFile=" + str(BIN / "known_hosts"),
            "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8",
            "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=2",
            "git@github.com", command], bufsize=0, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE))


class Registry:
    def __init__(self, config):
        from dulwich.client import SSHGitClient
        from dulwich.repo import MemoryRepo
        self.repo = MemoryRepo()
        self.client = SSHGitClient("github.com", vendor=Transport())
        self.refs = self.client.fetch(PATH, self.repo).refs
        self.main = config["main"].encode()
        self.base = config["base"].encode()
        require(self.refs[b"refs/heads/main"] == self.main)
        cursor = self.main
        for parent in [*config.get("workflow_parents", []), config["base"]]:
            require(self.repo[cursor].parents == [parent.encode()])
            cursor = parent.encode()

    def check(self, key, previous):
        head = previous["head"].encode()
        require(self.refs[BRANCH + key.encode()] == head)
        body = self.repo[self.repo[self.repo[head].tree][b"index.json"][1]].data
        require(json.loads(body) == {k: v for k, v in previous.items() if k not in ("head", "updated_at")})

    def publish(self, manifest, previous):
        from dulwich.objects import Blob
        key = manifest["id"].encode()
        ref = BRANCH + key
        parent = previous["head"].encode() if previous else self.base
        before = self.refs.get(ref)
        require(before or not previous)
        tree = self.repo[self.repo[parent].tree].copy()
        blob = Blob.from_string(encode(manifest))
        self.repo.object_store.add_object(blob)
        tree[b"index.json"] = (0o100644, blob.id)
        self.repo.object_store.add_object(tree)
        if before and before != parent:
            require(self.repo[before].parents == [parent] and self.repo[before].tree == tree.id,
                    "Unexpected branch change")
            head = before
        else:
            head = self.repo.do_commit(tree=tree.id, merge_heads=[parent], ref=None, no_verify=True,
                message=f"WO-{key[:8].decode().upper()}: revision {manifest['revision']}\n".encode(),
                committer=b"MLADIS Maintenance <maintenance@localhost>")
        updates = {ref: head}
        if manifest["release"]:
            tag = b"refs/tags/" + manifest["release"].encode()
            require(self.refs.get(tag, head) == head)
            updates[tag] = head

        def guarded(current):
            require(current[b"refs/heads/main"] == self.main)
            require(all(current.get(k) == self.refs.get(k) for k in updates))
            return {k: v for k, v in updates.items() if current.get(k) != v}

        if guarded(self.refs):
            result = self.client.send_pack(PATH, guarded, self.repo.generate_pack_data)
            require(not any((result.ref_status or {}).values()))
        self.refs = self.client.get_refs(PATH)
        require(all(self.refs[k] == v for k, v in updates.items()))
        return head.decode()


class Archive:
    def __init__(self, config):
        self.config = config
        self.folder = config["versions"]
        folders = self.listing(config["folder"], "--include", "versions")
        self.verify(folders["versions"])
        require(folders["versions"]["ID"] == self.folder and folders["versions"]["IsDir"])
        self.files = self.listing(self.folder, "--files-only", acl=False)

    def run(self, folder, *args):
        cmd = [
            str(BIN / "rclone"), "--config", str(ROOT.parent / "notices/drive/rclone.conf"),
            "--drive-scope", "drive.file,drive.readonly", "--drive-root-folder-id", folder,
            "--tpslimit", "2", "--drive-pacer-min-sleep", "500ms", "--drive-pacer-burst", "1",
            "--retries", "1", "--low-level-retries", "6", *args]
        for attempt in range(3):
            try:
                return subprocess.check_output(cmd, stderr=subprocess.PIPE, timeout=135)
            except subprocess.CalledProcessError as exc:
                if args[0] != "lsjson" or b"quota" not in exc.stderr.lower() or attempt == 2:
                    raise
                time.sleep(35 * (attempt + 1))

    def listing(self, folder, *filters, acl=True):
        flags = ["--metadata", "--drive-metadata-permissions", "read"] if acl else []
        rows = json.loads(self.run(folder, "lsjson", "archive:", "--hash", *flags, *filters))
        result = {r["Name"]: r for r in rows}
        require(len(rows) == len(result), "Duplicate Drive names")
        return result

    @staticmethod
    def verify(row):
        grants = json.loads(row["Metadata"]["permissions"])
        require(len(grants) == 1 and grants[0]["type"] == "user" and grants[0]["role"] == "owner"
                and not grants[0].get("deleted"), "Private owner required")

    def put(self, content, photo=False):
        sha = digest(content)
        name = f"photo-{sha}.bin" if photo else f"version-{sha}.json"
        for attempt in range(3):
            if name not in self.files:
                try:
                    with tempfile.NamedTemporaryFile(dir=STATE) as tmp:
                        tmp.write(content)
                        tmp.flush()
                        self.run(self.folder, "copyto", tmp.name, "archive:" + name, "--immutable", "--checksum")
                except subprocess.CalledProcessError as exc:
                    if b"quota" not in exc.stderr.lower() or attempt == 2:
                        raise
                    time.sleep(35 * (attempt + 1))
                    self.files.update(self.listing(self.folder, "--include", name))
                    continue
            self.files[name] = self.listing(self.folder, "--include", name)[name]
            break
        row = self.files[name]
        self.verify(row)
        require(row["Size"] == len(content) and row["Hashes"]["sha256"] == sha)
        return dict(id=row["ID"], sha256=sha, bytes=len(content))

    def store(self, data, photos):
        order = dict(data, pictures=[])
        for original in data["pictures"]:
            photo = original.copy()
            photo.pop("source")
            sha = photo["checksum_sha256"]
            raw = base64.b64decode(photos[sha], validate=True)
            require(digest(raw) == sha)
            order["pictures"].append(dict(photo, archive=self.put(raw, photo=True)))
        return self.put(encode(order))


def receive():
    # Durable receipt per source serial. A replay never recreates an older edit.
    request = json.load(sys.stdin)
    serial, body = request["serial"], request["data"]
    key = str(UUID(body["maintenance_event_id"]))
    require(re.fullmatch(r"\d{20}-" + key + r"\.json", serial))
    sha = digest(encode(body))
    require("reservation" not in body and sha == request["sha"])
    for photo in body["pictures"]:
        raw = base64.b64decode(request["photos"][photo["checksum_sha256"]], validate=True)
        require(digest(raw) == photo["checksum_sha256"])
    with (INBOX / "receive.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ack = STATE / ("ack-" + serial)
        path = INBOX / serial
        if ack.exists():
            require(read(ack)["sha"] == sha)
        elif path.exists():
            require(read(path)["sha"] == sha)
        else:
            write(path, encode(request))
    print(sha)


def apply(data, previous, photos, config, git, archive):
    key = str(UUID(data["maintenance_event_id"]))
    if previous and previous["snapshot"] == digest(encode(data)):
        git.check(key, previous)
        return previous
    manifest, name = version(data, previous, closed=config["closed"],
                             label=config["types"].get(data["work_type"]))
    if name:
        manifest["release_name"] = name
    manifest["archive"] = archive.store(data, photos)
    head = git.publish(manifest, previous)
    return dict(manifest, head=head, updated_at=data["updated_at"])


def run():
    config = read(BIN / "binding.json")
    git = Registry(config)
    revision = subprocess.check_output(["/usr/bin/curl", "-fsS", "--max-time", "30",
        "-H", "Accept: application/vnd.github.sha",
        "https://api.github.com/repos/pzg8794/MLADIS/commits/codex/calendar-operational-20261215"],
        stderr=subprocess.PIPE, text=True).strip()
    require(re.fullmatch("[a-f0-9]{40}", revision))
    catalog = json.loads(subprocess.check_output(["/usr/bin/curl", "-fsS", "--max-time", "30",
        f"https://raw.githubusercontent.com/pzg8794/MLADIS/{revision}/"
        "docs/architecture/booking-neuron/ops.maintenance/feature-orders.json"], stderr=subprocess.PIPE))
    validate_catalogue(catalog)
    rows = {identity(row["id"]): row for row in catalog["orders"]}
    archive = Archive(config)
    count = 0
    for path in sorted(INBOX.glob("*.json")):
        req = read(path)
        data = req["data"]
        key = str(UUID(data["maintenance_event_id"]))
        state = STATE / (key + ".json")
        old = read(state) if state.exists() else {}
        require(req["sha"] == digest(encode(data)))
        if data["work_type"] == "website":
            data = projection(data, rows[key], catalog["manual_rate_usd"])
            if old:
                require(old["data"]["updated_at"] <= data["updated_at"], "Stale order")
        else:
            require(data["work_type"] in config["types"])
        prior = old.get("receipt", {})
        receipt = apply(data, prior, req["photos"], config, git, archive)
        count += int(prior != receipt)
        write(state, encode(dict(data=data, receipt=receipt)))
        with (INBOX / "receive.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            write(STATE / ("ack-" + path.name), encode(dict(sha=req["sha"], head=receipt["head"])))
            path.unlink()
    receipts = {}
    for path in sorted(STATE.glob("????????-????-????-????-????????????.json")):
        key = path.stem
        old = read(path)
        data, prior = old["data"], old["receipt"]
        require(key == data["maintenance_event_id"])
        if data["work_type"] == "website":
            data = projection(data, rows[key], catalog["manual_rate_usd"])
            receipt = apply(data, prior, {}, config, git, archive)
            if receipt != prior:
                write(path, encode(dict(data=data, receipt=receipt)))
                count += 1
        else:
            receipt = prior
            git.check(key, receipt)
        row = archive.files["version-" + receipt["archive"]["sha256"] + ".json"]
        require(receipt["archive"] == dict(id=row["ID"], sha256=row["Hashes"]["sha256"], bytes=row["Size"]))
        receipts[key] = receipt
    require(set(rows) <= receipts.keys(), "Workboard binding missing")
    # Bound permissions traffic: all new files above; audit one unchanged
    # object on each run, plus a complete checksum pass over current objects.
    audit = STATE / "acl-cursor.json"
    keys = sorted(receipts)
    index = read(audit)["next"] % len(keys) if audit.exists() else 0
    target = receipts[keys[index]]["archive"]
    name = "version-" + target["sha256"] + ".json"
    audited = archive.listing(archive.folder, "--include", name)[name]
    archive.verify(audited)
    require(audited["ID"] == target["id"])
    write(audit, encode({"next": index + 1}))
    write(STATE / "published.json", encode(receipts))
    return dict(verified=len(receipts), published=count, revision=revision, catalog=digest(encode(catalog)))


if __name__ == "__main__":
    os.umask(0o077)
    for path in (ROOT, BIN, STATE, INBOX):
        require(path.resolve() == path and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077)
    if sys.argv[1:] == ["receive"]:
        receive()
    elif sys.argv[1:] == ["receipts"]:
        sys.stdout.buffer.write((STATE / "published.json").read_bytes())
    else:
        require(not sys.argv[1:])
        sys.path.append("/usr/lib/google-cloud-sdk/lib/third_party")
        with (STATE / "sync.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                result = run()
            except Exception as exc:
                import traceback
                trace = traceback.extract_tb(exc.__traceback__)[-1]
                result = {"error": type(exc).__name__, "step": trace.name, "line": trace.lineno}
                if isinstance(exc, subprocess.CalledProcessError):
                    result.update(step=Path(exc.cmd[0]).name, exit=exc.returncode,
                                  quota=b"quota" in (exc.stderr or b"").lower())
                write(STATE / "failure.json", encode(result))
                raise SystemExit(1)
            write(STATE / "last.json", encode(dict(result, invocation=os.environ.get("INVOCATION_ID"),
                                                    timestamp=int(time.time()))))
            (STATE / "failure.json").unlink(missing_ok=True)
