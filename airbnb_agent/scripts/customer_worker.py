"""Private Customers relay. No website import, access to production SQLite or personal GitHub token."""
from datetime import date, datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import UUID

from customer_linux import ROOT, worker, validate, digest, encode, require

sys.path.extend([str(ROOT.parent / "notice-reader"), "/usr/lib/google-cloud-sdk/lib/third_party"])
from dulwich.client import SSHGitClient, SubprocessWrapper
from dulwich.objects import Blob
from dulwich.repo import MemoryRepo
from cryptography.fernet import Fernet

STATE = ROOT / "state"
MAIN = b"refs/heads/main"
QUEUE = b"refs/heads/customer-queue"
PARENT = "pzg8794/MLADIS-Customers"
LISTINGS = {"G101Customers":"G-101", "G102Customers":"G-102", "G0Customers":"G-101-G-102"}
read, write = worker.read, worker.write


def tag(row):
    version = row["version"]
    return "release-" + row["customer_id"] + (f"-v{version:03}" if version > 1 else "")


class Registry:
    def __init__(self, name, repo):
        require(name in ("Customers", "G101Customers", "G102Customers", "G0Customers"))
        require(repo == PARENT or repo in {PARENT + s for s in ("-G-101", "-G-102", "-G-101-G-102")})
        self.name = name
        self.path = (repo + ".git").encode()
        self.repo = MemoryRepo()
        self.client = SSHGitClient("github.com", vendor=self)
        self.refs = self.client.fetch(self.path, self.repo).refs

    def run_command(self, host, command, **kwargs):
        require(host == "github.com" and command in {
            f"git-{action}-pack '{self.path.decode()}'" for action in ("upload", "receive")})
        return SubprocessWrapper(subprocess.Popen([
            "/usr/bin/ssh", "-F", "/dev/null", "-xT", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
            "-i", str(ROOT / "keys" / self.name), "-o", "UserKnownHostsFile="+str(worker.BIN/"known_hosts"),
            "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=10",
            "-o", "ServerAliveCountMax=2", "git@github.com", command], bufsize=0, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE))

    def tree(self, ref):
        return self.repo[self.repo[ref].tree].copy()

    def blob(self, obj):
        blob = Blob.from_string(encode(obj))
        self.repo.object_store.add_object(blob)
        return blob.id

    def get(self, ref, filename):
        return json.loads(self.repo[self.tree(ref)[filename][1]].data)

    def push(self, ref, base, tree):
        current = self.refs[ref]
        if current != base:
            require(self.repo[current].parents == [base] and self.repo[current].tree == tree.id, "History drift")
            return current
        if tree.id == self.repo[base].tree:
            return base
        self.repo.object_store.add_object(tree)
        head = self.repo.do_commit(tree=tree.id, merge_heads=[base], ref=None, no_verify=True,
                    message=b"Customers: synchronize verified listing references\n",
                    committer=b"MLADIS Customers <customers@localhost>")

        def update(refs):
            require(refs.get(ref) == base)
            return {ref:head}
        result = self.client.send_pack(self.path, update, self.repo.generate_pack_data)
        require(not any((result.ref_status or {}).values()))
        self.refs = self.client.get_refs(self.path)
        require(self.refs[ref] == head)
        return head

    def request(self, selected, target):
        head = self.refs[QUEUE]
        tree = self.tree(head)
        require(digest(self.repo[self.repo[self.repo[tree[b".github"][1]][b"workflows"][1]]
                       [b"customer-releases.yml"][1]].data) == read(ROOT/"config.json")["workflow"])
        tree[b"request.json"] = (0o100644, self.blob(dict(target=target, objects=selected)))
        return self.push(QUEUE, head, tree).decode()

    def verified(self, head, selected, target):
        receipt = self.refs.get(b"refs/heads/receipts/" + head.encode())
        if not receipt:
            return False
        require(self.repo[receipt].parents == [head.encode()])
        expected = {k:tag(row) for k,row in selected.items()}
        require(self.get(receipt, b"receipt.json") == dict(head=head, verified=expected))
        require(all(self.refs[b"refs/tags/"+name.encode()] == target.encode() for name in expected.values()))
        return True

    def active(self, base, objects, waiting):
        tree = self.tree(base)
        metadata = self.get(base, b"index.json")
        require(metadata["feature"] == "ops.guests.workspace")
        require(self.path == (PARENT + "-" + metadata["listing"] + ".git").encode())
        require(metadata["sync"] in ("not_connected", "linux-references-v1"))
        metadata.update(sync="linux-references-v1", name=self.name)
        tree[b"index.json"] = (0o100644, self.blob(metadata))
        current = self.repo[tree[b"current"][1]].copy()
        known = set()
        for row in objects.values():
            key = (str(UUID(row["customer_id"]))+".json").encode()
            require(key not in known)
            known.add(key)
            if not row["ready_to_archive"]:
                current[key] = (0o100644, self.blob(row))
            elif key in current and tag(row) not in waiting:
                del current[key]
        require(set(current) <= known | {b".gitkeep"})
        self.repo.object_store.add_object(current)
        tree[b"current"] = (0o040000, current.id)
        return self.push(MAIN, base, tree)


def verified_register():
    notices = ROOT.parent/"notices"
    cursor = read(notices/"cursor.json")
    register = json.loads(Fernet((notices/"pipeline.key").read_bytes()).decrypt(cursor["guest_register"].encode()))
    receipt = cursor["receipt"]
    published = read(notices/"published.json")
    require(register["through"] == cursor["through"] and 0 <= time.time()-cursor["through"] < 7200)
    require(register["invocation"] == receipt["invocation"] and register["calendar"] == receipt["calendar_invocation"])
    require(published["refs"] == receipt["publication"]["refs"] and register["guests"] == receipt["guests"])
    require(not register["guests"]["unscoped_hold"] and not receipt["calendar_unresolved"])
    require(register["through"] >= read(STATE/"seed.json")["through"])
    return register


def reconcile(data, register, today):
    links, batches = data["links"], data["batches"]
    counts = dict(matched=0, added=0, held=register["guests"]["review"])
    for key, span in register["spans"].items():
        require(re.fullmatch("host-[0-9a-f]{64}", key))
        listing, start, end = span
        require(date.fromisoformat(start) < date.fromisoformat(end))
        name = data["aliases"][listing]
        if key in links:
            require(links[key][1:] == span, "Changed stay requires review")
            counts["matched"] += 1
            continue
        if span in [v[1:] for v in links.values()] or counts["held"]:
            counts["held"] += 1
            continue
        # New Airbnb reference, never infer a repeat guest from dates or name.
        uid = str(UUID(digest(encode(["Customers",key]))[:32], version=4))
        links[key] = [uid,*span]
        row = dict(customer_id=uid,version=1,previous=None,ready_to_archive=False,
                   thread=[dict(event_ref=digest(encode(["gmail",key,span])),
                                reservation_ref=digest(encode(["airbnb",key])))])
        batches[name]["objects"][digest(encode(row))] = row
        counts["added"] += 1
    for name,batch in batches.items():
        validate(batch)
        for sha,row in list(batch["objects"].items()):
            if row["ready_to_archive"] or counts["held"]:
                continue
            ends = [date.fromisoformat(s[3]) for s in links.values()
                    if s[0] == row["customer_id"] and data["aliases"][s[1]] == name]
            if ends and max(ends) < today and row["customer_id"] not in data["direct"]:
                row["ready_to_archive"] = True
                del batch["objects"][sha]
                batch["objects"][digest(encode(row))] = row
    return counts


def local_rows(snapshot):
    require(set(snapshot) == {"batches", "links"})
    result = {}
    for name, batch in snapshot["batches"].items():
        validate(batch)
        require(batch["listing"] == name)
        rows = batch["objects"]
        result[name] = {r["customer_id"]:r for r in rows.values()}
        require(len(rows) == len(result[name]) and all(r["version"] == 1 for r in rows.values()))
    return result


def merge_local(data, previous, snapshot):
    # A Mac snapshot owns only its own rows. Never replace the independent Linux register.
    before, after = local_rows(previous), local_rows(snapshot)
    require(before.keys() == after.keys() == data["batches"].keys())
    require(previous["links"].items() <= snapshot["links"].items(), "Removed or reassigned stay")
    aliases = data.setdefault("local_aliases", {})
    for key, link in snapshot["links"].items():
        uid, listing, start, end = link
        name = data["aliases"][listing]
        require(re.fullmatch("host-[0-9a-f]{64}", key) and uid in after[name])
        require(date.fromisoformat(start) < date.fromisoformat(end))
        if key in data["links"]:
            original = data["links"][key]
            require(original[1:] == link[1:])
            if original[0] != uid:
                require((uid not in before[name] or aliases.get(uid) == original[0])
                        and aliases.setdefault(uid, original[0]) == original[0],
                        "Ambiguous customer mapping")
        else:
            require(not any(v[1:] == link[1:] for v in data["links"].values()))
            data["links"][key] = [aliases.get(uid, uid), *link[1:]]
    for name, rows in after.items():
        require(before[name].keys() <= rows.keys(), "Missing local customer")
        require(len({aliases.get(k,k) for k in rows}) == len(rows))
        batch = data["batches"][name]
        objects = batch["objects"]
        existing = {r["customer_id"]:sha for sha,r in objects.items()}
        for uid, row in rows.items():
            if before[name].get(uid) == row:
                continue
            identity = aliases.get(uid, uid)
            new = dict(row, customer_id=identity)
            if identity in existing:
                old = objects.pop(existing[identity])
                records = data["state"]["customers"][LISTINGS[name]]
                released = records.get(identity, {}).get("released", 0)
                if released == old["version"]:
                    new.update(version=old["version"]+1, previous=tag(old))
                else:
                    new.update(version=old["version"], previous=old["previous"])
            if not any(v[0] == identity for v in data["links"].values()) and identity not in data["direct"]:
                data["direct"].append(identity)
            objects[digest(encode(new))] = new
        validate(batch)


def receive(payload):
    inbox = STATE/"local.json"
    seed = read(STATE/"seed.json")
    previous = {k:seed[k] for k in ("batches","links")}
    current = None
    snapshot = payload["snapshot"]
    sha = digest(encode(snapshot))
    if inbox.exists():
        previous = read(inbox)
        current = digest(encode(previous))
        if sha == current:
            return sha
    data = read(STATE/"checkpoint.json")
    require(payload["previous"] == current == data.get("local_digest"), "Stale or unprocessed snapshot")
    merge_local(data, previous, snapshot)
    write(inbox, encode(snapshot))
    return sha


def run(check=False):
    worker.STATE = STATE
    seed = read(STATE/"seed.json")
    checkpoint = STATE/"checkpoint.json"
    data = read(checkpoint) if checkpoint.exists() else seed
    state = data["state"]
    inbox = STATE/"local.json"
    if inbox.exists():
        snapshot = read(inbox)
        sha = digest(encode(snapshot))
        if data.get("local_digest") != sha:
            previous = data.get("local_snapshot", {k:seed[k] for k in ("batches","links")})
            # Finish any in-flight historical releases before changing the source payload.
            if not data.get("pending") or snapshot == previous:
                merge_local(data, previous, snapshot)
                data.update(local_digest=sha, local_snapshot=snapshot)
    parent = Registry("Customers",PARENT)
    base = state["parent"].encode()
    registry = parent.get(base,b"index.json")
    require(registry["sync"] in ("references-v1", "linux-references-v1"))
    registry["sync"] = "linux-references-v1"
    tree = parent.tree(base)
    pins = parent.repo[tree[b"properties"][1]].copy()
    register = verified_register()
    require(register["through"] >= data["through"])
    changes = reconcile(data, register, datetime.now(timezone.utc).date())
    data["through"] = register["through"]
    data.setdefault("pending",{})
    report = dict(source=changes, through=data["through"], listings={},
                  local_applied=inbox.exists() and data.get("local_digest") == sha)
    require(len(registry["properties"]) == 3)
    for child in registry["properties"]:
        listing,name = child["id"],child["name"]
        start = child["rev"].encode()
        require(child["repo"] == PARENT+"-"+listing and pins[listing.encode()] == (0o160000,start))
        git = Registry(name,child["repo"])
        batch = data["batches"][name]
        require(batch["listing"] == name and LISTINGS[name] == listing)
        target = seed["initial"][listing]
        objects = batch["objects"]
        if check:
            require(git.refs[MAIN] == start and parent.refs[MAIN] == base)
        backup = state["backups"][name]
        if digest(encode(batch)) != backup["sha256"]:
            require(not check)
            archive = worker.Archive(read(ROOT/"binding.json")[name])
            receipt = dict(archive.put(encode(batch)),listing=name,objects=len(objects))
            write(STATE/(receipt["sha256"]+".json"),encode(receipt))
            state["backups"][name] = receipt
        else:
            require(read(STATE/(backup["sha256"]+".json")) == backup)
        records = state["customers"][listing]
        pending = data["pending"].get(name)
        if pending and git.verified(pending["head"], pending["objects"],target):
            for row in pending["objects"].values():
                records[row["customer_id"]] = dict(released=row["version"])
            del data["pending"][name]
        todo = {}
        for sha,row in objects.items():
            if not row["ready_to_archive"]:
                continue
            if records.get(row["customer_id"],{}).get("released",0) == row["version"]:
                require(git.refs[b"refs/tags/"+tag(row).encode()] == target.encode())
            else:
                todo[sha] = row
        if not check and todo and name not in data["pending"] and (not inbox.exists() or report["local_applied"]):
            selected = dict(sorted(todo.items())[:read(ROOT/"config.json")["batch"]])
            head = git.request(selected,target)
            data["pending"][name] = dict(head=head, objects=selected)
        if not check:
            rev = git.active(start,objects,{tag(row) for row in todo.values()})
            child["rev"] = rev.decode()
            pins[listing.encode()] = (0o160000,rev)
        report["listings"][name] = dict(total=len(objects),waiting=len(todo),
            verified=sum(r["ready_to_archive"] for r in objects.values())-len(todo),
            pending=len(data["pending"].get(name,{}).get("objects",{})))
    if not check:
        parent.repo.object_store.add_object(pins)
        tree[b"properties"] = (0o040000,pins.id)
        tree[b"index.json"] = (0o100644,parent.blob(registry))
        state["parent"] = parent.push(MAIN,base,tree).decode()
        write(checkpoint,encode(data))
    report.update(parent=state["parent"], invocation=os.getenv("INVOCATION_ID"),time=int(time.time()))
    return report


if __name__ == "__main__":
    os.umask(0o077)
    for path in (ROOT, STATE, ROOT/"config.json", ROOT/"binding.json", ROOT/"keys"):
        require(path.resolve() == path and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077)
    with (STATE/"backup.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        if sys.argv[1:] == ["receive"]:
            print(receive(json.loads(sys.stdin.buffer.read(16*1024*1024))))
        elif sys.argv[1:] == ["check"]:
            print(json.dumps(run(True)))
        else:
            require(not sys.argv[1:] and os.getenv("INVOCATION_ID"))
            try:
                report = run()
                write(STATE/"last.json",encode(report))
                (STATE/"failure.json").unlink(missing_ok=True)
            except Exception as exc:
                import traceback
                write(STATE/"failure.json",encode(dict(error=type(exc).__name__,
                    lines=[x.lineno for x in traceback.extract_tb(exc.__traceback__)],time=int(time.time()))))
                sys.exit(1)
