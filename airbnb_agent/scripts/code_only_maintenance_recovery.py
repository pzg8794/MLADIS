"""Offline split-guest recovery. Never grants admission or resumes a release."""

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hmac
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

if __name__ == "__main__":
    if (sys.platform != "linux" or os.geteuid() != 0 or not sys.flags.isolated
            or Path(__file__) != Path("/fixture/airbnb_agent/scripts/code_only_maintenance_recovery.py")
            or set(os.listdir("/sys/class/net")) != {"lo"}
            or Path("/proc/1/comm").read_text().strip() != "systemd"):
        raise SystemExit("refusing non-fixture maintenance recovery")
    sys.path.insert(0, str(Path(__file__).parent))

from code_only_runtime import _inspect_backup_archive
from code_only_transaction import (
    AGENT_PROMPT_PROFILE, FenceLost, decoded, digest, file_state, json_bytes, remove, replace, safe_path, sync_dir,
)
from code_only_writer_supervisor import (
    CLOSED, INSTALL, OPEN, SplitGuestSupervisor, effective_exec, read, trust_path, writer_holders,
)

ACTION = "restore-interrupted-starting-code"
BOOT_UNIT = "fixture-writer-admission.service"
BOOT_MARKER = Path("/run/fixture-writer-admission.boot")
UNIT_STORE = Path("/rehearsal/boot-systemd")
MAX_AGE = 900


def require(ok, reason):
    if not ok:
        raise FenceLost(reason)


def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def stable_fact(fact):
    # Only device enumeration is volatile for an independently mounted ext4 volume.
    return fact[:1] + fact[2:]


def stable_binding(binding):
    result = deepcopy(binding)
    for key in ("app", "config", "dotenv", "settings", "backup_directory", "probe_staging"):
        result[key] = stable_fact(result[key])
    result["data_directories"] = [stable_fact(fact) for fact in result["data_directories"]]
    result["mount"] = result["mount"].split()[3:]
    # RAM root is newly unpacked: dependency content/modes are checked separately.
    result["python"] = [binding["python"][i] for i in (0, 3, 4, 6)]
    result["dependencies"] = [binding["dependencies"][i] for i in (0, 3, 4)]
    return result


def stable_data(data):
    return {**{key: stable_fact(data[key]) for key in ("db", "dbdir", "media_root")},
            "media": {name: stable_fact(fact) for name, fact in data["media"].items()},
            "binding": stable_binding(data["binding"])}


def stable_context(context):
    # Unit files are staged from protected disk into a new /run on each boot.
    return {**{k: context[k] for k in ("host", "app", "spool", "plan", "files", "dependencies")},
            "units": {name: [fact[0][-1], fact[1]] for name, fact in context["units"].items()}}


@contextmanager
def release_lock(tx):
    path = tx.state / "lock"
    before, _ = read(path, 0o600)
    with os.fdopen(os.open(path, os.O_RDWR | os.O_NOFOLLOW), "rb+") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(fd.fileno())
        require((info.st_dev, info.st_ino) == tuple(before[:2]) and read(path, 0o600)[0] == before,
                "release lock replaced")
        yield


class MaintenanceRecovery:
    def __init__(self):
        self.s = SplitGuestSupervisor()
        self.tx = self.s.tx
        self.paths = self.s.split_paths
        self.root = self.paths.root / "maintenance"
        self.authority = self.root / "authority.key"
        self.authorization = self.root / "authorize.json"
        self.history = self.root / "original-journal.json"
        self.disposition = self.root / "restored.json"
        self.closed = self.root / "closed-grant.json"
        self.archive = self.paths.backups / "mladis-runtime-maintenance.tar.gz"
        require(self.tx.plan.get("profile") == AGENT_PROMPT_PROFILE and not self.tx.preserve_modes,
                "maintenance requires the exact split release profile")

    def packet(self, path):
        key = read(self.authority, 0o600)[1]
        require(len(key) == 32 and key != read(self.s.state / "authority.key", 0o600)[1],
                "maintenance authority must be independent")
        fact, raw = read(path, 0o600)
        value = json.loads(raw)
        require(set(value) == {"payload", "mac"} and hmac.compare_digest(
            value["mac"], hmac.digest(key, json_bytes(value["payload"]), "sha256").hex()),
            "maintenance authentication failed")
        return fact, value["payload"]

    def publish(self, path, value):
        require(not os.path.lexists(path), "refusing to replace maintenance evidence")
        key = read(self.authority, 0o600)[1]
        require(read(self.authorization, 0o600)[0] == self.auth_fact, "maintenance authorization changed")
        replace(path, json_bytes({"payload": value, "mac": hmac.digest(key, json_bytes(value), "sha256").hex()}), 0o600)

    def historical(self):
        s, tx = self.s, self.tx
        self.journal_pending = os.path.lexists(tx.journal)
        source = tx.journal if self.journal_pending else self.history
        if not self.journal_pending:
            require(os.path.lexists(self.disposition), "original journal missing without authenticated disposition")
        self.journal_fact, self.journal_bytes = read(source, 0o600)
        self.record = record = json.loads(self.journal_bytes)
        require(json_bytes(record) == self.journal_bytes, "noncanonical original journal")
        lease, prior = s.adapter.read_lease()
        drain = s.authenticated(s.drain)
        intent = s.authenticated(s.intent)
        prepared = s.authenticated(s.state / "prepared.json")
        require(len(prepared) == 2 and prepared[0][1:] == list(lease[1:])
                and prepared[1][1:] == read(s.drain, 0o600)[0][1:]
                and drain["intent"][1:] == read(s.intent, 0o600)[0][1:],
                "original lease, prepared record or drain differs")
        require(prior["boot"] == intent["context"]["boot"] and prior["boot"] != boot_id()
                and prior["plan_sha256"] == tx.plan_sha == intent["context"]["plan"]
                and prior["host"] == os.uname().nodename and prior["app"] == str(tx.app)
                and prior["database"] == drain["database"]
                and prior["split_binding"] == digest(json_bytes(drain["database"]["binding"]))
                and intent["database_id"] == drain["database"]["db"][1:3],
                "original boot, plan or sealed runtime evidence differs")
        require(set(intent["admitted"]) == {s.web, s.payment}
                and set(drain["units"]) == set(s.writer_units) and all(
                    facts["ActiveState"] == "inactive"
                    and facts["MainPID"] in ({"", "0"} if unit == s.timer else {"0"})
                    for unit, facts in drain["units"].items()
                ), "original writer drain did not complete")
        require(set(record) == {"fence", "plan_sha256", "identity", "destination", "checkout", "backup"}
                and record["checkout"] is None and record["plan_sha256"] == tx.plan_sha
                and prior["action"] in {"forward", "rollback"}, "unexpected original journal or action")
        self.original, destination = ("base", "target") if prior["action"] == "forward" else ("target", "base")
        mac = hmac.digest(bytes.fromhex(prior["key"]),
                          json_bytes({k: v for k, v in record.items() if k != "fence"}), "sha256").hex()
        require(set(record["fence"]) == {"lease", "action", "mac"}
                and record["fence"]["lease"] == prepared[0]
                and record["fence"]["action"] == prior["action"]
                and hmac.compare_digest(record["fence"]["mac"], mac)
                and record["destination"] == destination and record["identity"][1:] == [0o644, self.original],
                "original journal authentication failed")
        content = decoded(record["identity"][0])
        before = json.loads(content)
        starting = (tx.plan[f"{self.original}_sha"], tx.plan[f"{self.original}_tag"])
        require((before["commit_sha"], before["release"]) == starting, "original release identity differs")
        advanced = json_bytes({
            "release": tx.plan[f"{destination}_tag"], "commit_sha": tx.plan[f"{destination}_sha"],
            "rollback_target": starting[1], "artifact_sha256": tx.plan_sha,
        })
        self.identities = ([digest(content), 0o644], [digest(advanced), 0o644])
        self.old_boot = prior["boot"]
        self.sealed = stable_data(drain["database"])
        historic = intent["context"]
        self.original_context = stable_context(historic)
        self.old_binding = stable_binding(historic["split_binding"])
        for name, f in (("directory", historic["directory"]), ("spool_identity", historic["spool_identity"])):
            require((self.paths.app if name == "directory" else s.state).stat().st_ino == f[1],
                    "protected service storage inode drifted")
        for path, field in ((s.lock, "lock"), (s.state / "authority.key", "authority")):
            require(read(path, 0o644 if field == "lock" else 0o600)[0][1:] == historic[field][1:],
                    "retained supervisor lock/authority drifted")
        self.original_backup(starting)
        self.old_facts = {path: read(path, 0o600)[0] for path in (
            s.intent, s.drain, s.lease_file, s.state / "prepared.json", s.state / "plan.json", s.state / "authority.key",
        )}

    def original_backup(self, starting):
        facts = self.record["backup"]
        name = facts["archive"]
        require(name == Path(name).name and name != self.archive.name
                and (facts["starting_sha"], facts["starting_tag"]) == starting, "historical backup path or release differs")
        self.backup_files = [(self.paths.receipt, facts["receipt_fact"]),
                             (self.paths.backups / name, facts["archive_fact"])]
        for path, original in self.backup_files:
            require(stable_fact(self.paths.file_fact(path, 0o600)) == stable_fact(original),
                    "historical backup bytes, inode or permissions changed")
        # The original authenticated journal was written only after the archive's
        # sealed dataset and integrity checks. Identical bytes are historical
        # evidence, never a substitute for the fresh backup below.
        require(facts["sha256"] == facts["archive_fact"][-1]
                and (self.paths.backups / name).stat().st_size == facts["bytes"], "historical backup receipt differs")

    def gate(self):
        s = self.s
        marker, raw = read(BOOT_MARKER, 0o644)
        require(raw.decode().strip() == boot_id() and read(s.state / "boot-closed", 0o600)[1] == b"closed\n",
                "persistent boot gate or closure marker missing")
        startup_fact, _ = read(s.state / "startup.json", 0o600)
        require(s.authenticated(s.state / "startup.json")["boot"] == self.old_boot,
                "current or foreign startup authorization")
        gate = {str(p): file_state(p, owner=0) for p in (s.root / "startup-check.py", UNIT_STORE / BOOT_UNIT)}
        for path in map(Path, gate):
            trust_path(path)
            require(gate[str(path)] is not None and gate[str(path)][1] == 0o644, "unprotected boot gate")
        current_boot_unit = Path("/run/systemd/system") / BOOT_UNIT
        require(read(current_boot_unit, 0o644)[0][-1] == gate[str(UNIT_STORE / BOOT_UNIT)][0],
                "effective boot gate changed")
        launch = f"{self.paths.python} -IB {s.root}/startup-check.py"
        props = show(BOOT_UNIT, "ActiveState", "ExecStart", "FragmentPath", "DropInPaths", "NeedDaemonReload")
        require(props["ActiveState"] == "active" and props["FragmentPath"] == str(current_boot_unit)
                and not props["DropInPaths"] and props["NeedDaemonReload"] == "no"
                and f"argv[]={launch} boot ;" in effective_exec(props["ExecStart"]), "boot gate is not active and pinned")
        units = {}
        for unit in (*s.writer_units, s.private_unit):
            observed, config = s.unit_config(unit)
            require(read(UNIT_STORE / unit, 0o644)[0][-1] == observed[-1], "boot-persisted writer unit differs")
            units[unit] = [observed, config]
            if unit == s.private_unit:
                continue
            dependency = show(unit, "Requires", "After")
            require(all(BOOT_UNIT in dependency[k].split() for k in dependency), "writer can bypass boot order")
            if unit.endswith(".service"):
                require(f"argv[]={launch} ;" in config["ExecCondition"], "writer lacks the boot admission check")
        return [marker, startup_fact, gate, units, read(s.state / "boot-closed", 0o600)[0]]

    def exclusion(self):
        require(set(os.listdir("/sys/class/net")) == {"lo"} and self.s._locked
                and all(os.readlink(f"/proc/self/ns/{k}") == os.readlink(f"/proc/1/ns/{k}") for k in ("mnt", "pid")),
                "maintenance is not in the protected guest namespace")
        s = self.s
        require(s.stopped() == self.writers, "writer unit invocation changed")
        for unit in s.writer_units:
            cgroup = Path("/sys/fs/cgroup/system.slice") / unit / "cgroup.events"
            require(not cgroup.exists() or "populated 0" in cgroup.read_text().splitlines(), "writer cgroup remains populated")
        facts = [self.paths.db.stat(), *(p.stat() for p in self.paths.media.rglob("*") if p.is_file())]
        writer_holders({(os.major(f.st_dev), os.minor(f.st_dev), f.st_ino) for f in facts})
        require(stable_data(self.paths.frozen()) == self.sealed, "SQLite, media or protected storage differs from original seal")
        require(self.gate() == self.current_gate, "current boot admission proof changed")

    def authorize(self):
        self.auth_fact, self.auth = self.packet(self.authorization)
        self.key_fact = read(self.authority, 0o600)[0]
        now = int(time.time())
        issued = self.auth.get("issued")
        expires = self.auth.get("expires")
        require(set(self.auth) == {"action", "boot", "old_boot", "journal", "plan", "issued", "expires", "gate"}
                and type(issued) is int and type(expires) is int and issued <= now < expires <= issued + MAX_AGE
                and self.auth["action"] == ACTION and self.auth["boot"] == boot_id()
                and self.auth["old_boot"] == self.old_boot and self.auth["journal"] == digest(self.journal_bytes)
                and self.auth["plan"] == self.tx.plan_sha, "missing, expired or foreign current-boot maintenance authorization")
        self.current_gate = self.gate()
        require(self.auth["gate"] == digest(json_bytes(self.current_gate)), "maintenance authorization does not bind current boot gate")

    def check(self):
        require(self.packet(self.authorization) == (self.auth_fact, self.auth)
                and read(self.authority, 0o600)[0] == self.key_fact
                and int(time.time()) < self.auth["expires"] and boot_id() == self.auth["boot"],
                "maintenance authority lost or expired")
        require(all(read(path, 0o600)[0] == fact for path, fact in self.old_facts.items()),
                "original release evidence changed during maintenance")
        for path, original in self.backup_files:
            require(stable_fact(self.paths.file_fact(path, 0o600)) == stable_fact(original),
                    "historical backup changed during maintenance")
        source = self.tx.journal if self.journal_pending else self.history
        require(read(source, 0o600)[0] == self.journal_fact
                and self.tx.identity_state() in self.identities, "original journal or current release identity changed")
        if self.history_fact is not None:
            require(read(self.history, 0o600)[0] == self.history_fact, "archived original journal changed")
        self.exclusion()
        if self.grant_fact is not None:
            require(read(self.s.grant, 0o644) == (self.grant_fact, CLOSED), "writer grant no longer closed")
        if self.fresh_fact is not None:
            require(self.paths.file_fact(self.archive, 0o600) == self.fresh_fact, "fresh backup changed")

    def close_grant(self):
        self.check()
        fact, payload = read(self.s.grant, 0o644)
        require(payload in {OPEN, CLOSED}, "unrecognized writer grant")
        if os.path.lexists(self.closed):
            _, evidence = self.packet(self.closed)
            require(evidence["boot"] == boot_id() and evidence["journal"] == digest(self.journal_bytes)
                    and (payload == CLOSED or evidence["before"] == fact), "stale writer grant changed")
        else:
            self.publish(self.closed, {"boot": boot_id(), "journal": digest(self.journal_bytes),
                                       "before": fact, "prior_grant": payload.decode()})
        if payload == OPEN:
            self.check()
            replace(self.s.grant, CLOSED, 0o644)
        self.grant_fact, _ = read(self.s.grant, 0o644)
        self.check()

    def fresh_backup(self):
        self.check()
        tx, p = self.tx, self.paths
        sha, tag = tx.plan[f"{self.original}_sha"], tx.plan[f"{self.original}_tag"]
        if not os.path.lexists(self.archive):
            require(not os.path.lexists(self.disposition), "authenticated completion has no retained backup")
            fd, name = tempfile.mkstemp(prefix=".maintenance-backup-", dir=p.backups)
            scratch = Path(name)
            try:
                with os.fdopen(fd, "wb") as output:
                    with tarfile.open(fileobj=output, mode="w:gz") as archive:
                        archive.add(p.db, arcname="maintenance/db.sqlite3")
                        archive.add(p.media, arcname="maintenance/media")
                        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                        data = (f"created_at_utc={stamp}\napp_dir={p.app}\ndb_path={p.db}\n"
                                f"media_dir={p.media}\ngit_commit={sha}\n").encode()
                        entry = tarfile.TarInfo("maintenance/manifest.txt")
                        entry.size = len(data)
                        archive.addfile(entry, io.BytesIO(data))
                    output.flush()
                    os.fsync(output.fileno())
                self.check()
                require(not os.path.lexists(self.archive), "unexpected maintenance backup")
                scratch.replace(self.archive)
                sync_dir(p.backups)
            finally:
                scratch.unlink(missing_ok=True)
        receipt = _inspect_backup_archive(tx.app, self.archive, sha, tag, self.root,
                                          binding=p, sealed=p.frozen())
        stamp = datetime.strptime(receipt["created_at_utc"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        require(self.auth["issued"] <= int(stamp.timestamp()) <= int(time.time())
                and self.archive.stat().st_mtime_ns >= self.auth["issued"] * 10**9,
                "backup predates this maintenance authorization")
        self.fresh_fact = receipt["archive_fact"]
        self.check()
        return receipt

    def source(self, *, exact=False):
        self.tx.verify(self.original, partial=not exact)
        for name in self.tx.plan[self.original]:
            self.paths.path_fact(safe_path(self.tx.app, name))

    def restore_code(self):
        self.source()
        self.check()
        control("stop", self.s.private_unit)
        for name, contents in sorted(self.tx.plan["delta"].items()):
            self.check()
            self.source()
            path = safe_path(self.tx.app, name)
            expected = self.tx.expected_source(self.original, name)
            if file_state(path, owner=0) != expected:
                replace(path, decoded(contents[0 if self.original == "base" else 1]), expected[1], scratch=self.tx.state)
        self.source(exact=True)
        self.check()
        if self.tx.identity_state() != self.identities[0]:
            replace(self.tx.identity, decoded(self.record["identity"][0]), self.record["identity"][1], scratch=self.tx.state)
        self.check()

    def readiness(self):
        self.check()
        self.source(exact=True)
        require(self.tx.identity_state() == self.identities[0], "starting identity not restored")
        self.s.private_identity(active=False)
        self.check()
        control("start", self.s.private_unit)
        self.s.private_identity(wait=True)
        self.check()
        self.s.adapter.preflight(self.tx, self.original)
        self.check()
        self.source(exact=True)
        require(self.tx.identity_state() == self.identities[0], "starting identity changed during readiness")

    def run(self):
        self.paths.directory(self.root, 0o700)
        with release_lock(self.tx), self.s.hold():
            self.grant_fact = self.fresh_fact = self.history_fact = None
            self.historical()
            self.authorize()
            if os.path.lexists(self.disposition):
                _, existing = self.packet(self.disposition)
                require(existing["journal"] == digest(self.journal_bytes)
                        and existing["authorization"] == self.auth_fact, "foreign recovery disposition")
            context = self.s.context(full=True)
            require(stable_context(context) == self.original_context
                    and stable_binding(context["split_binding"]) == self.old_binding,
                    "stable authenticated service or dependency context changed")
            self.writers = self.s.stopped()
            self.check()
            self.source()
            self.close_grant()
            receipt = self.fresh_backup()
            self.check()
            if os.path.lexists(self.history):
                require(read(self.history, 0o600)[1] == self.journal_bytes, "archived original journal differs")
            else:
                require(self.journal_pending, "original journal unavailable")
                replace(self.history, self.journal_bytes, 0o600)
            self.history_fact = read(self.history, 0o600)[0]
            proof = {"boot": boot_id(), "journal": digest(self.journal_bytes), "action": ACTION,
                     "plan": self.tx.plan_sha, "restored": self.record["identity"],
                     "data": digest(json_bytes(self.sealed)), "backup": receipt, "authorization": self.auth_fact}
            if os.path.lexists(self.disposition):
                require(self.packet(self.disposition)[1] == proof, "recovery disposition does not match original evidence")
            else:
                require(self.journal_pending, "missing journal without authenticated completion")
                self.restore_code()
            self.readiness()
            self.check()
            if not os.path.lexists(self.disposition):
                self.publish(self.disposition, proof)
            require(self.packet(self.disposition)[1] == proof, "recovery disposition did not persist")
            self.check()
            if self.journal_pending:
                remove(self.tx.journal)
            require(read(self.history, 0o600)[1] == self.journal_bytes, "archive missing after disposition")
        print("Maintenance restored starting code; admission remains closed", flush=True)


def control(*args):
    return subprocess.run(["/usr/bin/systemctl", *args], check=True, timeout=45, capture_output=True, text=True).stdout


def show(unit, *fields):
    return dict(line.split("=", 1) for line in control("show", "--all", unit, "-p", ",".join(fields)).splitlines())


def main():
    require(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated
            and Path(__file__) == INSTALL / "code_only_maintenance_recovery.py"
            and set(os.listdir("/sys/class/net")) == {"lo"}
            and Path("/proc/1/comm").read_text().strip() == "systemd"
            and Path("/rehearsal").stat().st_dev != Path("/").stat().st_dev and len(sys.argv) == 1,
            "refusing non-fixture maintenance recovery")
    trust_path(Path(__file__))
    MaintenanceRecovery().run()


if __name__ == "__main__":
    main()
