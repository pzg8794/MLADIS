"""Admission for the protected, disposable Linux split fixture only."""

from contextlib import closing
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time

HERE = Path("/fixture/airbnb_agent/scripts")
if __name__ == "__main__":
    if (sys.platform != "linux" or os.geteuid() != 0 or not sys.flags.isolated
            or Path(__file__) != HERE / "code_only_writer_admission.py"
            or Path("/proc/1/comm").read_text().strip() != "systemd"
            or set(os.listdir("/sys/class/net")) != {"lo"}):
        raise SystemExit("refusing non-fixture writer admission")
    sys.path.insert(0, str(HERE))

from code_only_maintenance_recovery import (
    ACTION as RECOVERY, MaintenanceRecovery, boot_id, control, release_lock, require, show,
    stable_binding, stable_context, stable_fact,
)
from code_only_transaction import AGENT_PROMPT_BASE, FenceLost, digest, file_state, json_bytes, replace
from code_only_writer_supervisor import CLOSED, WRITER, read, trust_path, writer_holders

ACTION = "admit-disposable-writers"


def present(path):
    return os.path.lexists(path)


def set_access(path, group, mode, inode):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    try:
        require(os.fstat(fd).st_ino == inode, "data path changed before mode adjustment")
        os.fchown(fd, 0, group)
        os.fchmod(fd, mode)
        os.fsync(fd)
    finally:
        os.close(fd)


class WriterAdmission:
    def __init__(self):
        self.r = MaintenanceRecovery()
        self.s, self.tx, self.paths = self.r.s, self.r.tx, self.r.paths
        self.root = self.paths.root / "writer-admission"
        self.key = self.root / "owner.key"
        self.permit = self.root / "authorize.json"
        self.initial = self.root / "initial.json"
        self.epoch = self.root / "epoch.json"
        self.revoked = self.root / "revoked.json"
        self.drained = self.root / "drained.json"
        self.paths.directory(self.root, 0o755)

    def key_bytes(self):
        key = read(self.key, 0o600)[1]
        require(len(key) == 32 and key not in (
            read(self.r.authority, 0o600)[1], read(self.s.state / "authority.key", 0o600)[1],
        ), "owner authority is not independent")
        return key

    def packet(self, path, mode=0o600):
        fact, raw = read(path, mode)
        doc = json.loads(raw)
        require(set(doc) == {"payload", "mac"} and hmac.compare_digest(
            doc["mac"], hmac.digest(self.key_bytes(), json_bytes(doc["payload"]), "sha256").hex()),
            "writer admission evidence authentication failed")
        return fact, doc["payload"]

    def publish(self, path, data, mode=0o600):
        require(not present(path), "admission evidence already exists")
        mac = hmac.digest(self.key_bytes(), json_bytes(data), "sha256").hex()
        replace(path, json_bytes({"payload": data, "mac": mac}), mode)

    def history(self, *, same_boot=True):
        r, tx = self.r, self.tx
        require(not present(tx.journal), "maintenance still has a pending journal")
        r.historical()
        require(r.original == "base" and tx.plan["base_sha"] == AGENT_PROMPT_BASE,
                "only recovered forward baseline qualifies")
        self.disposition_fact, doc = r.packet(r.disposition)
        auth_fact, auth = r.packet(r.authorization)
        journal = digest(r.journal_bytes)
        require(set(doc) == {"boot", "journal", "action", "plan", "restored", "data", "backup", "authorization"}
                and (not same_boot or doc["boot"] == boot_id()) and doc["action"] == RECOVERY
                and doc["plan"] == tx.plan_sha and doc["journal"] == journal
                and doc["restored"] == r.record["identity"] and doc["data"] == digest(json_bytes(r.sealed))
                and doc["authorization"][1:] == auth_fact[1:]
                and (auth["boot"], auth["old_boot"], auth["journal"], auth["plan"], auth["action"])
                == (doc["boot"], r.old_boot, journal, tx.plan_sha, RECOVERY)
                and auth["issued"] < auth["expires"],
                "completed recovery disposition does not authorize this admission boot")
        backup = doc["backup"]
        require(stable_fact(self.paths.file_fact(r.archive, 0o600)) == stable_fact(backup["archive_fact"])
                and backup["sha256"] == backup["archive_fact"][-1]
                and backup["bytes"] == r.archive.stat().st_size
                and (backup["starting_sha"], backup["starting_tag"])
                == (tx.plan["base_sha"], tx.plan["base_tag"]), "retained recovery backup differs")
        closed = r.packet(r.closed)[1]
        require((closed["boot"], closed["journal"]) == (doc["boot"], journal), "recovery closure evidence differs")
        self.app_identity()
        self.completed = doc

    def app_identity(self):
        require(self.tx.identity_state() == self.r.identities[0], "restored starting identity differs")
        self.r.source(exact=True)

    def quiet(self):
        states = self.s.stopped()
        for unit in self.s.writer_units:
            events = Path("/sys/fs/cgroup/system.slice") / unit / "cgroup.events"
            require(not events.exists() or "populated 0" in events.read_text().splitlines(),
                    "writer cgroup remains populated")
        return states

    def dataset(self, *, changed=False):
        p = self.paths
        p.context()
        require(not any(present(str(p.db) + suffix) for suffix in ("-wal", "-shm", "-journal")),
                "unexpected SQLite sidecar under closed admission")
        paths = {p.db: False, p.db.parent: True, p.media: True,
                 **{path: path.is_dir() for path in p.media.rglob("*")}}
        facts, identities = {}, set()
        for path, directory in paths.items():
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            require(path.resolve(strict=True) == path and info.st_uid in ({0, WRITER} if changed and path.is_relative_to(p.media) else {0})
                    and info.st_dev == p.root.stat().st_dev
                    and not any("posix_acl" in attr for attr in os.listxattr(path, follow_symlinks=False))
                    and (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
                    "untrusted admission data path")
            # Only the directory/file group and write bits of the data tree may change.
            require((info.st_gid == p.uid and mode == (0o750 if directory else 0o440))
                    or (info.st_gid == WRITER and mode in ((0o750, 0o2750, 0o2770) if directory else (0o440, 0o660)))
                    or (changed and path.is_relative_to(p.media) and info.st_gid == WRITER
                        and mode in ((0o700, 0o2700) if directory else (0o600,))),
                    "unexpected data mode during admission")
            if not directory:
                identities.add((os.major(info.st_dev), os.minor(info.st_dev), info.st_ino))
            facts[str(path)] = [info.st_ino, info.st_uid, info.st_gid, mode, info.st_ctime_ns,
                                None if directory else digest(path.read_bytes())]
        writer_holders(identities)
        return facts

    def prepared_data(self, *, pristine=False):
        past = self.r.sealed
        initial = {fact[0]: fact for fact in (past["db"], past["dbdir"], past["media_root"], *past["media"].values())}
        actual = self.dataset()
        require(initial.keys() == actual.keys(), "authoritative dataset inventory changed")
        for path, (ino, owner, group, mode, ctime, content) in actual.items():
            original = initial[path]
            require([ino, owner, content] == [original[1], 0, original[-1] if len(original) == 6 else None],
                    "authoritative data differs from recovery seal")
            if pristine:
                require((group, mode, ctime) == (original[3], original[2], original[4]),
                        "initial frozen data mode or timestamp differs")
        return actual

    def bind(self):
        require(self.s._locked and all(os.readlink("/proc/self/ns/" + k) == os.readlink("/proc/1/ns/" + k)
                    for k in ("mnt", "pid")), "not in the protected guest namespace")
        self.history()
        context = self.s.context(full=True)
        require(stable_context(context) == self.r.original_context
                and stable_binding(context["split_binding"]) == self.r.old_binding,
                "protected service or storage binding changed")
        self.gate = self.r.gate()
        self.writers = self.quiet()
        self.binding = {"boot": boot_id(), "host": os.uname().nodename,
                        "disposition": self.disposition_fact[-1], "identity": self.r.identities[0],
                        "storage": digest(json_bytes(self.r.sealed)), "gate": digest(json_bytes(self.gate))}

    def authorize(self):
        self.fact, self.owner = self.packet(self.permit)
        now = int(time.time())
        token = self.owner["nonce"]
        require(set(self.owner) == {*self.binding, "issued", "expires", "nonce", "action"}
                and all(self.owner[key] == value for key, value in self.binding.items())
                and self.owner["action"] == ACTION and isinstance(token, str) and re.fullmatch("[a-f0-9]{32}", token)
                and type(self.owner["issued"]) is int and type(self.owner["expires"]) is int
                and self.owner["issued"] <= now < self.owner["expires"] <= self.owner["issued"] + 900,
                "missing, stale or foreign simulated owner authorization")
        self.spent = self.root / f"{token}.spent"
        self.ready = self.root / f"{token}.ready"
        require(not present(self.spent) and not present(self.ready), "owner permit already consumed")

    def check_closed(self):
        require(not present(self.epoch) and not present(self.revoked)
                and self.quiet() == self.writers and self.r.gate() == self.gate
                and read(self.s.grant, 0o644)[1] == CLOSED, "writer admission is no longer closed")
        require(not present(self.tx.journal) and self.r.packet(self.r.disposition)[0] == self.disposition_fact,
                "recovery evidence changed before admission")
        require(read(self.r.history, 0o600)[0] == self.r.journal_fact
                and all(read(path, 0o600)[0] == fact for path, fact in self.r.old_facts.items())
                and all(stable_fact(self.paths.file_fact(path, 0o600)) == stable_fact(fact)
                        for path, fact in (*self.r.backup_files,
                                          (self.r.archive, self.completed["backup"]["archive_fact"]))),
                "retained journal, lease or backup changed")
        require(self.packet(self.permit) == (self.fact, self.owner) and int(time.time()) < self.owner["expires"],
                "current owner authorization lost")
        self.app_identity()

    def open(self):
        with release_lock(self.tx), self.s.hold():
            require(not present(self.epoch) and not present(self.revoked),
                    "epoch may have admitted writers; close and drain, never retry")
            self.bind()
            self.authorize()
            self.check_closed()
            if not present(self.initial):
                self.prepared_data(pristine=True)
                self.s.private_identity(active=False)
                control("start", self.s.private_unit)
                self.s.private_identity(wait=True)
                self.s.adapter.preflight(self.tx, "base")
                self.check_closed()
                self.publish(self.initial, self.binding)
            require(self.packet(self.initial)[1] == self.binding, "initial readiness proof is not for this exact epoch")
            control("stop", self.s.private_unit)
            self.check_closed()
            self.publish(self.spent, self.owner)
            for filename, fact in sorted(self.prepared_data().items(), key=lambda pair: -len(Path(pair[0]).parts)):
                self.check_closed()
                current = self.prepared_data()[filename]
                require(current == fact, "data changed before permission restoration")
                path = Path(filename)
                set_access(path, WRITER, 0o2770 if path.is_dir() else 0o660, fact[0])
            self.check_closed()
            permissions = self.prepared_data()
            require(all(f[2] == WRITER and f[3] == (0o2770 if f[-1] is None else 0o660)
                        for f in permissions.values()), "approved writer modes were not fully restored")
            ready = {"binding": self.binding, "nonce": self.owner["nonce"], "expires": self.owner["expires"],
                     "spent": self.packet(self.spent)[0][-1], "permissions": digest(json_bytes(permissions))}
            self.publish(self.ready, ready)
            self.check_closed()
            require(self.prepared_data() == permissions, "permissions or contents changed before epoch publication")
            self.publish(self.epoch, ready, 0o644)
        print("Simulated writer epoch published; no service started by the admission command", flush=True)

    def authorized_epoch(self, *, current=True):
        fact, epoch = self.packet(self.epoch, 0o644)
        token = epoch["nonce"]
        require(isinstance(token, str) and re.fullmatch("[a-f0-9]{32}", token), "epoch token differs")
        binding = epoch["binding"]
        require(not current or (binding["boot"] == boot_id() and int(time.time()) < epoch["expires"]),
                "previous boot or expired admission epoch")
        ready = self.packet(self.root / f"{token}.ready")[1]
        spent_fact, spent = self.packet(self.root / f"{token}.spent")
        require(ready == epoch and epoch["spent"] == spent_fact[-1] and spent["nonce"] == token
                and spent["action"] == ACTION and spent["expires"] == epoch["expires"]
                and all(spent[k] == v for k, v in binding.items()), "epoch does not match consumed permit")
        self.history(same_boot=current)
        require(binding["host"] == os.uname().nodename and binding["disposition"] == self.disposition_fact[-1]
                and binding["identity"] == self.r.identities[0]
                and binding["storage"] == digest(json_bytes(self.r.sealed))
                and (not current or binding["gate"] == digest(json_bytes(self.r.gate())))
                and read(self.s.grant, 0o644)[1] == CLOSED, "epoch service or recovered identity changed")
        return fact, epoch

    def check_start(self):
        with self.s.hold():
            require(self.packet(self.epoch, 0o644)[1]["binding"]["boot"] == boot_id(),
                    "previous boot or expired admission epoch")
            require(not present(self.revoked), "epoch is closed")
            self.authorized_epoch()
            self.paths.context()
            for path, original, mode in ((self.paths.db, "db", 0o660), (self.paths.db.parent, "dbdir", 0o2770),
                                         (self.paths.media, "media_root", 0o2770)):
                info = path.lstat()
                require(path.resolve(strict=True) == path and info.st_dev == self.paths.root.stat().st_dev
                        and (info.st_ino, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode))
                        == (self.r.sealed[original][1], 0, WRITER, mode)
                        and (original != "db" or stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
                        "admitted storage identity or mode differs")

    def close(self):
        with release_lock(self.tx), self.s.hold():
            fact, _ = self.authorized_epoch(current=False)
            marker = {"epoch": fact[-1]}
            if not present(self.revoked):
                self.publish(self.revoked, marker, 0o644)
            require(self.packet(self.revoked, 0o644)[1] == marker, "closure record differs")
        # Close admission before drain. Already admitted synthetic work may finish.
        control("stop", self.s.timer)
        deadline = time.monotonic() + 30
        while show(self.s.payment, "ActiveState")["ActiveState"] not in {"inactive", "failed"}:
            require(time.monotonic() < deadline, "synthetic payment writer did not drain")
            time.sleep(0.1)
        control("stop", self.s.web, self.s.payment)
        for unit in (self.s.web, self.s.payment):
            if show(unit, "ActiveState")["ActiveState"] == "failed":
                control("reset-failed", unit)
        with release_lock(self.tx), self.s.hold():
            self.quiet()
            require(self.packet(self.revoked, 0o644)[1] == marker, "closure proof changed while draining")
            self.app_identity()
            before = self.dataset(changed=True)
            old = self.r.sealed
            require(before[str(self.paths.db)][0] == old["db"][1]
                    and before[str(self.paths.db.parent)][0] == old["dbdir"][1]
                    and before[str(self.paths.media)][0] == old["media_root"][1], "authoritative storage was replaced")
            # Freeze the current data; never restore a prior copy of any file.
            if not present(self.drained):
                for filename, fact in sorted(before.items(), key=lambda pair: -len(Path(pair[0]).parts)):
                    path = Path(filename)
                    require(self.quiet() and read(self.s.grant, 0o644)[1] == CLOSED
                            and self.packet(self.revoked, 0o644)[1] == marker
                            and path.lstat().st_ino == fact[0], "drained dataset or closure changed")
                    set_access(path, self.paths.uid, 0o750 if path.is_dir() else 0o440, fact[0])
            with closing(sqlite3.connect(self.paths.db.as_uri() + "?mode=ro", uri=True)) as conn:
                require(conn.execute("PRAGMA quick_check").fetchall() == [("ok",)], "current SQLite integrity failed")
            after = self.dataset(changed=True)
            content = lambda inventory: {p: [f[0], f[-1]] for p, f in inventory.items()}
            require(content(before) == content(after), "current bytes changed during writer drain")
            proof = {**marker, "data": content(after)}
            if not present(self.drained):
                self.publish(self.drained, proof)
            require(self.packet(self.drained)[1] == proof, "drain does not match newer dataset")
        print("Writer epoch closed and drained; current data retained", flush=True)


def main():
    for name in ("code_only_writer_admission.py", "code_only_maintenance_recovery.py",
                 "code_only_writer_supervisor.py", "code_only_runtime.py", "code_only_transaction.py"):
        trust_path(HERE / name)
    require(len(sys.argv) == 2 and sys.argv[1] in {"open", "check-start", "close"}, "unknown fixture admission action")
    admission = WriterAdmission()
    if sys.argv[1] == "check-start":
        try:
            admission.check_start()
        except (FenceLost, RuntimeError, OSError, KeyError, ValueError, TypeError) as error:
            print(f"fixture writer admission denied: {error}", flush=True)
            raise SystemExit(1) from error
    else:
        getattr(admission, sys.argv[1])()


if __name__ == "__main__":
    main()
