"""Linux-only, private object storage and bounded Git releases for Guests."""
from datetime import datetime, timezone
from hashlib import md5, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

from bookings.calendar_paid import encoded, private_bytes, require
from scripts.pull_gmail_pipeline import Publisher

STAGES = ("raw", "prepared", "mined")


class VersionStore(Publisher):
    """Reuse sealed bytes, including across interrupted writes and Linux restarts."""

    def __init__(self, folder, save):
        super().__init__(SimpleNamespace(folder=folder, _save=save))
        self.archive = folder / "objects"
        require(self.archive.resolve() == self.archive and self.archive.is_dir()
                and not self.archive.stat().st_mode & 0o077)
        self.current = {}

    def publish(self, stage, value):
        name = super().publish(stage, value)
        digest = sha256(stage.encode() + encoded(value)).hexdigest()
        require(re.fullmatch(r"[0-9a-f]{64}\.json", name))
        pending = self.box.folder / ("pending-" + digest + ".json")
        target = self.archive / name
        if not target.exists():
            require(self.queue.get(digest) == stage)
            os.link(pending, target)
            directory = os.open(self.archive, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        payload = private_bytes(target)
        require(sha256(payload).hexdigest() + ".json" == name)
        require(json.loads(self.cipher.decrypt(json.loads(payload)["sealed"].encode()))
                == {"stage": stage, "data": value})
        self.current[digest] = name
        return name

    def prepare(self, state):
        invocation = state["receipt"]["invocation"]
        self(dict(through=state["through"], records=state["payout_details"]),
             state["envelopes"], {k: v["match"] for k, v in state["reservations"].items()},
             register=state["guest_register"], invocation=invocation)
        require(self.verified and state["payout_through"] == state["through"])
        names = list(self.next["sources"].values())
        stages = dict(raw=names, prepared=[self.next["prepared"]], mined=[self.next["mined"]])
        require(len(self.current) == len(names) + 2)
        return stages

    def finish(self, state, refs):
        require(set(refs) == set(STAGES) and all(re.fullmatch("[0-9a-f]{40}", ref) for ref in refs.values()))
        self.next.update(refs=refs, publisher="registry")
        pending = set(self.queue) | {k for k in self.current if (
            self.box.folder / ("pending-" + k + ".json")).exists()}
        self.queue.clear()
        self.commit()
        for digest in pending:
            require(re.fullmatch("[a-f0-9]{64}", digest))
            (self.box.folder / ("pending-" + digest + ".json")).unlink(missing_ok=True)
        state["publication"] = self.cipher.encrypt(encoded(dict(
            version=1, through=state["through"], invocation=state["receipt"]["invocation"],
            objects=self.current))).decode()
        state["receipt"]["publication"] = dict(objects=len(self.current), refs=refs)


def group_objects(repo, tree, stage, names, archive, limit):
    """Keep content-addressed batches immutable; the current batch may be empty."""
    from dulwich.objects import Blob, Tree
    require(type(limit) is int and 1 <= limit <= 1000 and len(names) == len(set(names)))
    existing = {}
    if b"release.json" in tree:
        existing = json.loads(repo[tree[b"release.json"][1]].data)
        require(existing["stage"] == stage and existing["batch_limit"] == limit)
    batches = repo[tree[b"batches"][1]].copy() if b"batches" in tree else Tree()
    recorded = set()
    closed = {}
    for number, dirname in enumerate(sorted(batches), 1):
        require(dirname == f"{number * limit:010d}".encode())
        batch = repo[batches[dirname][1]]
        require(len(batch) == min(limit, existing["total"] - (number-1)*limit))
        if len(batch) == limit:
            closed[dirname.decode()] = batch.id.decode()
        recorded.update(n.decode() for n in batch)
    size = len(recorded)
    require(size == existing.get("total", 0) and closed == existing.get("closed", {}))
    for name in names:
        if name in recorded:
            continue
        path = archive / name
        payload = private_bytes(path)
        require(sha256(payload).hexdigest() + ".json" == name)
        # Never accept a plaintext or arbitrary file into a private data release.
        sealed = json.loads(payload)
        require(set(sealed) == {"sealed"} and re.fullmatch(r"gAAAA[A-Za-z0-9_-]+={0,2}", sealed["sealed"]))
        require(len(payload) <= 2_000_000)
        dirname = f"{(size // limit + 1) * limit:010d}".encode()
        batch = repo[batches[dirname][1]].copy() if dirname in batches else Tree()
        require(len(batch) == size % limit)
        obj = Blob.from_string(payload)
        repo.object_store.add_object(obj)
        batch[name.encode()] = (0o100644, obj.id)
        repo.object_store.add_object(batch)
        batches[dirname] = (0o040000, batch.id)
        size += 1
        if size % limit == 0:
            closed[dirname.decode()] = batch.id.decode()
    repo.object_store.add_object(batches)
    tree[b"batches"] = (0o040000, batches.id)
    return dict(batch_limit=limit, total=size, closed=closed, closed_through=size // limit * limit,
                active_end=(size // limit + 1)*limit, active_count=size % limit)


def release(repo, heads, stages, folders, timestamp, archive):
    """Build only changed stages, pin upstream commits, never use a mutable 'latest' as input."""
    from dulwich.objects import Blob
    result = {}
    upstream = None
    for stage in STAGES:
        parent = heads[stage]
        tree = repo[repo[parent.encode()].tree].copy()
        config = json.loads(repo[tree[b"stage.json"][1]].data)
        require(config["id"] == "ops.guests.workspace.gmail" and config["stage"] == stage
                and config["drive_folder"] == folders[stage])
        names = stages[stage]
        require(all(re.fullmatch(r"[0-9a-f]{64}\.json", n) for n in names))
        info = group_objects(repo, tree, stage, names, archive, config["batch_limit"])
        manifest = dict(feature=config["id"], version=2, stage=stage,
                        upstream=upstream, **info)
        if stage != "raw":
            require(len(names) == 1)
            manifest["current"] = names[0]
        blob = Blob.from_string((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
        if b"release.json" not in tree or tree[b"release.json"][1] != blob.id:
            repo.object_store.add_object(blob)
            tree[b"release.json"] = (0o100644, blob.id)
            repo.object_store.add_object(tree)
            parent = repo.do_commit(
                message=f"ops/guests: record {stage} object references\n".encode(),
                committer=b"MLADIS Guests <guests@localhost>", commit_timestamp=timestamp,
                tree=tree.id, merge_heads=[parent.encode()], ref=None, no_verify=True).decode()
        result[stage] = parent
        upstream = dict(stage=stage, commit=parent)
    return result


REPOSITORY = b"pzg8794/MLADIS-Gmail.git"


class RegistrySSH:
    """Use only the feature repository key and pinned GitHub host key."""

    def run_command(self, host, command, **kwargs):
        from dulwich.client import SubprocessWrapper
        require(host == "github.com" and command in {
            "git-upload-pack 'pzg8794/MLADIS-Gmail.git'",
            "git-receive-pack 'pzg8794/MLADIS-Gmail.git'"})
        keys = Path(__file__).resolve().parents[1] / "guest-git"
        return SubprocessWrapper(subprocess.Popen([
            "/usr/bin/ssh", "-F", "/dev/null", "-x", "-T", "-o", "BatchMode=yes",
            "-o", "IdentitiesOnly=yes", "-i", str(keys / "writer"),
            "-o", "UserKnownHostsFile=" + str(keys / "known_hosts"),
            "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8",
            "-o", "ServerAliveInterval=8", "-o", "ServerAliveCountMax=2",
            "git@github.com", command], bufsize=0, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE))


def branch(stage):
    return b"refs/heads/" + stage.encode()


def publish_refs(repo, client, path, refs):
    """Push descendants only. Mined is the release pointer, published last."""
    remote = client.get_refs(path)
    # Validate every parent before publishing even the first changed stage.
    for stage in STAGES:
        ref = branch(stage)
        tip = refs[stage].encode()
        if remote[ref] == tip:
            continue
        ancestor = tip
        while ancestor != remote[ref]:
            parents = repo[ancestor].parents
            require(len(parents) == 1)
            ancestor = parents[0]

    for stage in STAGES:
        ref = branch(stage)
        tip = refs[stage].encode()
        if remote[ref] == tip:
            continue

        def update(current):
            require(all(current[branch(s)] == remote[branch(s)] for s in STAGES))
            return {ref: tip}

        result = client.send_pack(path, update, repo.generate_pack_data)
        require(not (result.ref_status or {}).get(ref))
        remote[ref] = tip
        actual = client.get_refs(path)
        require(all(actual[branch(s)] == remote[branch(s)] for s in STAGES))
    require(all(remote[branch(s)] == refs[s].encode() for s in STAGES))


def replicate(folder, save):
    from dulwich.client import SSHGitClient
    from dulwich.repo import Repo
    head = json.loads(private_bytes(folder / "pipeline.json"))
    receipt = folder / "published.json"
    if receipt.exists() and json.loads(private_bytes(receipt))["refs"] == head["refs"]:
        return
    client = SSHGitClient("github.com", vendor=RegistrySSH())
    with Repo(str(folder / "registry.git")) as repo:
        publish_refs(repo, client, REPOSITORY, head["refs"])
    save(receipt, dict(refs=head["refs"], through=head["through"]))


def publish(folder, state, save):
    # Use the existing Linux SDK Git library only in this worker process.
    sys.path.append("/usr/lib/google-cloud-sdk/lib/third_party")
    from dulwich.repo import Repo
    store = VersionStore(folder, save)
    stages = store.prepare(state)
    with Repo(str(folder / "registry.git")) as repo:
        heads = {s: repo.refs[branch(s)].decode() for s in STAGES}
        for s, previous in store.prev.get("refs", {}).items():
            # A crash can leave refs ahead of pipeline.json but never behind it.
            ancestor = heads[s].encode()
            while ancestor != previous.encode():
                parents = repo[ancestor].parents
                require(len(parents) == 1)
                ancestor = parents[0]
        refs = release(repo, heads, stages, store.folders, state["through"], store.archive)
        # Mined is the only commit point; a partial update resumes from the recorded parents.
        for stage in STAGES:
            key = branch(stage)
            require(repo.refs.set_if_equals(key, heads[stage].encode(), refs[stage].encode()))
            require(repo.refs[key].decode() == refs[stage])
        store.finish(state, refs)


class DriveBackup:
    """Copy sealed Git objects once; commit the recovery index only after all readbacks."""

    def __init__(self, folder):
        self.folder = folder
        self.config = folder / "drive" / "rclone.conf"
        self.binary = Path(__file__).resolve().parents[1] / "guest-git" / "rclone"
        self.deadline = time.monotonic() + 150
        self.failure = "validation"

    def run(self, folder_id, *args):
        remaining = self.deadline - time.monotonic()
        require(remaining > 1 and re.fullmatch(r"[A-Za-z0-9_-]{15,100}", folder_id))
        cmd = [str(self.binary), "--config", str(self.config), "--drive-root-folder-id", folder_id,
               "--drive-scope", "drive.file,drive.readonly", "--retries", "1", "--low-level-retries", "8",
               "--drive-pacer-min-sleep", "400ms", "--drive-pacer-burst", "1", "--tpslimit", "2", *args]
        self.failure = "transport"
        result = subprocess.run(cmd, timeout=min(remaining, 45),
                                env={"HOME": str(self.config.parent), "PATH": "/usr/bin:/bin"},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            error = result.stderr.lower()
            if b"quota" in error or b"ratelimit" in error:
                self.failure = "quota"
            elif b"invalid_grant" in error or b"permission" in error:
                self.failure = "access"
            elif b"not found" in error:
                self.failure = "not_found"
            raise OSError("Drive operation incomplete")
        self.failure = "validation"
        return result.stdout

    def put(self, folder_id, name, payload, existing):
        if name not in existing:
            with tempfile.NamedTemporaryFile(dir=self.folder) as source:
                source.write(payload)
                source.flush()
                self.run(folder_id, "copyto", source.name, "archive:" + name, "--immutable", "--checksum")
        require(self.run(folder_id, "cat", "archive:" + name) == payload)

    def copy(self, repo, refs, folder_ids, completed, save):
        # Verify all three pinned folders and bootstrap objects before any write.
        done = set()
        inventory = {}
        trees = {}
        for stage in STAGES:
            trees[stage] = tree = repo[repo[refs[stage].encode()].tree]
            cfg = json.loads(repo[tree[b"stage.json"][1]].data)
            receipt = cfg["receipt"]
            require(cfg["stage"] == stage and cfg["drive_folder"] == folder_ids[stage]
                    and re.fullmatch(r"[0-9a-f]{64}", receipt["sha"])
                    and receipt["name"] == receipt["sha"] + ".json")
            listing = json.loads(self.run(folder_ids[stage], "lsjson", "archive:", "--files-only", "--hash"))
            files = {item["Name"]: item for item in listing}
            require(len(files) == len(listing) and files[receipt["name"]]["ID"] == receipt["id"])
            digest = files[receipt["name"]].get("Hashes", {}).get("md5")
            if receipt["name"] not in completed or not digest:
                bootstrap = self.run(folder_ids[stage], "cat", "archive:" + receipt["name"])
                require(sha256(bootstrap).hexdigest() == receipt["sha"])
            else:
                bootstrap = private_bytes(self.folder / "objects" / receipt["name"])
                require(sha256(bootstrap).hexdigest() == receipt["sha"]
                        and md5(bootstrap, usedforsecurity=False).hexdigest() == digest)
            done.add(receipt["name"])
            inventory[stage] = files

        verified = set(completed)
        for stage in STAGES:
            batches = repo[trees[stage][b"batches"][1]]
            files = inventory[stage]
            for directory in batches:
                batch = repo[batches[directory][1]]
                for raw in batch:
                    name = raw.decode()
                    if name in done:
                        continue
                    payload = repo[batch[raw][1]].data
                    require(name == sha256(payload).hexdigest() + ".json")
                    # Only skip content previously read back byte-for-byte and still
                    # present with the same Drive transfer checksum.
                    checksum = files.get(name, {}).get("Hashes", {}).get("md5")
                    if name not in verified or checksum != md5(payload, usedforsecurity=False).hexdigest():
                        self.put(folder_ids[stage], name, payload, files)
                        verified.add(name)
                        save(self.folder / "backup-progress.json", sorted(verified))
                    done.add(name)
        for stage in STAGES:
            payload = repo[trees[stage][b"release.json"][1]].data
            self.put(folder_ids[stage], "release-" + refs[stage] + ".json", payload, inventory[stage])
        return sorted(done)

    def daily(self, save):
        today = datetime.now(timezone.utc).date().isoformat()
        receipt = self.folder / "backup.json"
        progress = self.folder / "backup-progress.json"
        previous = json.loads(private_bytes(receipt)) if receipt.exists() else {}
        if previous.get("day") == today:
            return "complete"
        if not self.config.exists():
            return "consent_required"
        require(private_bytes(self.config))
        from dulwich.repo import Repo
        head = json.loads(private_bytes(self.folder / "pipeline.json"))
        refs = head["refs"]
        require(set(refs) == set(STAGES) and all(re.fullmatch("[0-9a-f]{40}", r) for r in refs.values()))
        require(json.loads(private_bytes(self.folder / "published.json"))["refs"] == refs)
        folders = json.loads(private_bytes(self.folder / "pipeline-folders.json"))
        completed = json.loads(private_bytes(progress)) if progress.exists() else []
        with Repo(str(self.folder / "registry.git")) as repo:
            done = self.copy(repo, refs, folders, completed, save)
        save(progress, done)
        save(receipt, dict(day=today, refs=refs, objects=len(done)))
        return "verified"
