"""Standalone qualification supervisor. Fixed offline guest binding; not installed on serving hosts."""

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import pwd
import re
import secrets
import stat
import subprocess
import sys
import time

# Only the read-only, guest-owned tool installation may be imported by the launcher.
INSTALL = Path("/fixture/airbnb_agent/scripts")
ROOT = Path("/fixture/work/standalone")
APP = ROOT / "airbnb_agent"
STATE = ROOT / "release-lease"
DB = APP / "db.sqlite3"
GRANT = ROOT / "control/grant"
PRIVATE = "mladis-fixture-standalone-private.service"
WEB = "mladis-fixture-standalone-web.service"
PAYMENT = "mladis-fixture-standalone-payment.service"
TIMER = "mladis-fixture-standalone-payment.timer"
UNITS = (WEB, PAYMENT, TIMER, PRIVATE)
WRITER, PROBE = 61002, 61004
HEALTH = "http://127.0.0.1:18118/healthz"
PYTHON = Path("/usr/local/bin/python3.13")
LOCK = ROOT / "admission.lock"
TOOL_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "SYSTEMD_PAGER": "", "SYSTEMD_COLORS": "0"}
OPEN, CLOSED = b"mladis-writers-open-v1\n", b"closed-v1\n"
UNIT_FIELDS = ("Id", "Names", "FragmentPath", "DropInPaths", "NeedDaemonReload", "WorkingDirectory",
               "User", "Group", "SupplementaryGroups", "ExecStart", "ExecCondition", "ExecStartPre",
               "ExecStartPost", "ExecStop", "ExecStopPost", "EnvironmentFiles", "Environment",
               "NoNewPrivileges", "Delegate", "CapabilityBoundingSet", "RestrictAddressFamilies",
               "KillMode", "Restart", "TimeoutStopUSec", "Type", "Triggers")
LIFECYCLE = ("ActiveState", "SubState", "MainPID", "ControlGroup", "InvocationID", "Result",
             "ExecMainCode", "ExecMainStatus", "ExecMainStartTimestampMonotonic", "InactiveEnterTimestampMonotonic",
             "InactiveExitTimestampMonotonic")
EXEC_FIELDS = tuple(key for key in UNIT_FIELDS if key.startswith("Exec"))


def trust_path(path, *, allow_writer_directory=False):
    if path.resolve(strict=True) != path:
        raise RuntimeError("noncanonical privileged path")
    for part in (path, *path.parents):
        info = part.lstat()
        mode = stat.S_IMODE(info.st_mode)
        trusted_exception = ((part == Path("/fixture/work") and mode == 0o1777)
                             or (allow_writer_directory and part == APP
                                 and info.st_gid == WRITER and mode == 0o2770))
        if info.st_uid != 0 or (info.st_mode & 0o022 and not trusted_exception):
            raise RuntimeError(f"untrusted privileged path: {part} ({info.st_uid}, {mode:o})")


if __name__ == "__main__":
    if (sys.platform != "linux" or os.geteuid() != 0 or not sys.flags.isolated
            or Path(sys.executable).resolve() != PYTHON or Path(__file__) != INSTALL / Path(__file__).name
            or set(os.listdir("/sys/class/net")) != {"lo"}
            or Path("/proc/1/comm").read_text().strip() != "systemd"):
        raise SystemExit("refusing non-fixture standalone execution")
    for pinned in (PYTHON, *(INSTALL / name for name in (
        "code_only_writer_supervisor.py", "code_only_runtime.py", "code_only_transaction.py",
    ))):
        trust_path(pinned)
    sys.path.insert(0, str(INSTALL))

from code_only_runtime import FencedSystemd, SPLIT_GUEST_PATHS, WriterSupervisor
from code_only_transaction import FenceLost, Transaction, digest, file_state, json_bytes, replace, sync_dir


def read(path, mode):
    trust_path(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        st = os.fstat(stream.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1
                or stat.S_IMODE(st.st_mode) != mode or st.st_size > 8_000_000):
            raise FenceLost("unprotected supervisor file")
        data = stream.read(8_000_001)
        now = path.lstat()
        if (now.st_dev, now.st_ino, now.st_ctime_ns, now.st_size) != (
                st.st_dev, st.st_ino, st.st_ctime_ns, len(data)):
            raise FenceLost("supervisor file changed during read")
    return [st.st_dev, st.st_ino, st.st_ctime_ns, digest(data)], data


def command(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, env=TOOL_ENV, timeout=20).stdout


def systemd_show(unit):
    out = command("/usr/bin/systemctl", "show", "--all", unit, "-p", ",".join(UNIT_FIELDS + LIFECYCLE))
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def effective_exec(value):
    # systemd includes timestamps, PIDs and exit status in Exec* observations.
    return re.sub(r" ; start_time=[^}]*}", " ; }", value)


def file_digest(path):
    trust_path(path, allow_writer_directory=True)
    return file_state(path, owner=0)


def protected_tree(root):
    """Fingerprint the offline tool/dependency installation, excluding no files."""
    entries = []
    for path in (root, *sorted(root.rglob("*"))):
        info = path.lstat()
        target = path.resolve(strict=True)
        trust_path(target)
        if not path.is_symlink():
            trust_path(path)
        if path.is_symlink():
            if not target.is_relative_to(root):
                raise FenceLost("dependency alias outside trusted installation")
            value = str(target)
        elif stat.S_ISREG(info.st_mode):
            with path.open("rb") as stream:
                value = hashlib.file_digest(stream, "sha256").hexdigest()
        elif stat.S_ISDIR(info.st_mode):
            value = ""
        else:
            raise FenceLost("unexpected dependency type")
        entries.append((str(path), info.st_uid, info.st_mode, value))
    return digest(json_bytes(entries))


def authenticated(path, state=STATE):
    _, key = read(state / "authority.key", 0o600)
    _, data = read(path, 0o600)
    packet = json.loads(data)
    if set(packet) != {"payload", "mac"} or not hmac.compare_digest(
            packet["mac"], hmac.digest(key, json_bytes(packet["payload"]), "sha256").hex()):
        raise FenceLost("standalone record authentication failed")
    return packet["payload"]


def publish(path, payload, state=STATE):
    _, key = read(state / "authority.key", 0o600)
    if os.path.lexists(path):
        raise FenceLost("refusing to overwrite original evidence")
    replace(path, json_bytes({"payload": payload,
                              "mac": hmac.digest(key, json_bytes(payload), "sha256").hex()}), 0o600)


def socket_owners(pids, master, app=APP):
    seen = set()
    for name in ("tcp", "tcp6"):
        table = Path("/proc/net") / name
        if name == "tcp6" and not table.exists():
            continue
        for line in table.read_text().splitlines()[1:]:
            f = line.split()
            if f[3] == "0A" and f[1].endswith(f":{18118:04X}"):
                seen.add((f[1], f[9]))
    if not seen:
        return None
    if len(seen) != 1 or next(iter(seen))[0] != f"0100007F:{18118:04X}":
        raise FenceLost("private listener differs")
    _, inode = next(iter(seen))
    for pid in pids:
        proc = Path("/proc") / pid
        status = dict(line.split(":", 1) for line in (proc / "status").read_text().splitlines())
        if (any({int(v) for v in status[k].split()} != {PROBE} for k in ("Uid", "Gid"))
                or any(int(status[k], 16) for k in ("CapEff", "CapPrm", "CapAmb"))
                or status["NoNewPrivs"].strip() != "1" or (proc / "cwd").resolve() != app
                or (proc / "exe").resolve() != PYTHON):
            raise FenceLost("private readiness process differs")
        if pid == master and not any(os.readlink(fd) == f"socket:[{inode}]" for fd in (proc / "fd").iterdir()):
            raise FenceLost("private readiness master does not own listener")
    return inode


def writer_holders(identities):
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            status = (proc / "stat").read_text().rpartition(") ")[2].split()
            if status[0] == "Z" or int(status[6]) & 0x00200000:  # PF_KTHREAD
                continue
            if os.readlink(proc / "ns/pid") != os.readlink("/proc/self/ns/pid"):
                raise FenceLost("unknown process PID namespace in fixture")
            if os.readlink(proc / "ns/mnt") != os.readlink("/proc/self/ns/mnt"):
                exe = Path("/usr/lib/systemd/systemd-journald")
                if ((proc / "exe").resolve() != exe or (proc / "cgroup").read_text().strip() not in {
                        "0::/system.slice/systemd-journald.service", "0::/systemd-journald.service",
                }):
                    raise FenceLost(f"unknown process mount namespace in fixture: {(proc / 'comm').read_text().strip()}")
                trust_path(exe)
            for fd in (proc / "fd").iterdir():
                try:
                    info = fd.stat()
                    if (os.major(info.st_dev), os.minor(info.st_dev), info.st_ino) not in identities:
                        continue
                    flags = next(line.split()[1] for line in (proc / "fdinfo" / fd.name).read_text().splitlines()
                                 if line.startswith("flags:"))
                    if int(flags, 8) & os.O_ACCMODE != os.O_RDONLY:
                        raise FenceLost("writable SQLite descriptor remains")
                except FileNotFoundError:
                    continue
            for entry in (proc / "maps").read_text().splitlines():
                _, mode, _, dev, ino, *_ = entry.split()
                if mode[1] == "w" and mode[3] == "s" and (
                    *(int(i, 16) for i in dev.split(":")), int(ino)
                ) in identities:
                    raise FenceLost("writable shared SQLite mapping remains")
            if status[19] != (proc / "stat").read_text().rpartition(") ")[2].split()[19]:
                raise FenceLost("descriptor inspection PID changed")
        except FileNotFoundError:
            if proc.exists():
                raise FenceLost("descriptor inspection incomplete") from None


class StandaloneSupervisor(WriterSupervisor):
    private_unit, writer_units = PRIVATE, (WEB, PAYMENT, TIMER)
    probe_uid, health, probe_parent = PROBE, HEALTH, ROOT
    lease_file = STATE / "fenced-release.json"
    intent = STATE / "closed-intent.json"
    drain = STATE / "original-drain.json"
    root, app, state, db, grant, lock = ROOT, APP, STATE, DB, GRANT, LOCK
    units, web, payment, timer = UNITS, WEB, PAYMENT, TIMER
    split_paths = None

    def __init__(self):
        self._locked = False
        self.plan_fact, payload = read(self.state / "plan.json", 0o600)
        self.plan = json.loads(payload)
        self.receipt = self.split_paths.receipt if self.split_paths else self.app / "runtime_backups/fixture-receipt.json"
        self.adapter = FencedSystemd(self.app, HEALTH, str(self.receipt), self)
        self.tx = Transaction(self.app, self.plan, self.adapter)

    def authenticated(self, path):
        return authenticated(path, self.state)

    def publish(self, path, payload):
        return publish(path, payload, self.state)

    @contextmanager
    def hold(self):
        read(self.lock, 0o644)
        with self.lock.open("rb") as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._locked = True
            try:
                yield
            finally:
                self._locked = False

    def unit_config(self, unit):
        props = systemd_show(unit)
        file = Path("/run/systemd/system") / unit
        if (props["Id"] != unit or props["Names"] != unit or props["FragmentPath"] != str(file)
                or props.get("DropInPaths") or props["NeedDaemonReload"] != "no"):
            raise FenceLost("effective systemd unit changed")
        return [read(file, 0o644)[0], {
            k: effective_exec(props.get(k, "")) if k in EXEC_FIELDS else props.get(k, "") for k in UNIT_FIELDS
        }]

    def context(self, *, full=False):
        if set(os.listdir("/sys/class/net")) != {"lo"} or not self._locked:
            raise FenceLost("uncontained or unlocked supervisor")
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        if read(self.state / "plan.json", 0o600)[0] != self.plan_fact:
            raise FenceLost("protected plan changed")
        app = self.app.lstat()
        spool = self.state.lstat()
        if not stat.S_ISDIR(app.st_mode) or app.st_uid != 0 or self.app.resolve() != self.app:
            raise FenceLost("unexpected storage ancestry")
        if not stat.S_ISDIR(spool.st_mode) or stat.S_IMODE(spool.st_mode) != 0o700:
            raise FenceLost("unexpected supervisor state directory mode")
        for uid in (61001, WRITER, 61003, PROBE):
            identity = pwd.getpwuid(uid)
            if identity.pw_gid != uid or identity.pw_shell != "/usr/sbin/nologin":
                raise FenceLost("fixture principal is not separate and non-login")
        runtime_config = (self.app / ".env", self.app / ".venv/bin/gunicorn") if not self.split_paths else ()
        for name in (self.root, INSTALL, self.state, *(() if self.split_paths else (self.app / ".venv/bin",))):
            trust_path(name, allow_writer_directory=True)
        config = {
            "boot": boot, "host": os.uname().nodename, "app": str(self.app), "spool": str(self.state),
            "mount": digest(Path("/proc/self/mountinfo").read_bytes()),
            "directory": [app.st_dev, app.st_ino], "plan": self.tx.plan_sha,
            "spool_identity": [spool.st_dev, spool.st_ino], "lock": read(self.lock, 0o644)[0],
            "authority": read(self.state / "authority.key", 0o600)[0],
            "units": {unit: self.unit_config(unit) for unit in self.units},
            "files": {str(path): file_digest(path) for path in (
                PYTHON, *runtime_config, self.root / "job.py", self.root / "admission.py",
                *(INSTALL / file for file in ("code_only_writer_supervisor.py", "code_only_runtime.py",
                                              "code_only_transaction.py")),
                *(Path("/etc") / file for file in ("passwd", "group")),
            )},
        }
        if self.split_paths:
            config["split_binding"] = self.split_paths.context()
        elif (self.app / ".venv/bin/python").resolve(strict=True) != PYTHON:
            raise FenceLost("Django runtime interpreter changed")
        if full:
            config["dependencies"] = protected_tree(Path("/usr/local/lib/python3.13"))
        return config

    def close(self):
        with self.hold():
            if (any(os.path.lexists(p) for p in (self.intent, self.drain, self.lease_file, self.tx.journal))
                    or read(self.grant, 0o644)[1] != OPEN):
                raise FenceLost("cannot establish original admission epoch")
            context = self.context(full=True)
            admitted = {unit: systemd_show(unit) for unit in (self.web, self.payment)}
            if any(not re.fullmatch("[a-f0-9]{32}", p.get("InvocationID", ""))
                   or p.get("ActiveState") not in ("active", "activating")
                   or not p.get("ControlGroup", "").startswith("/system.slice/")
                   for p in admitted.values()):
                raise FenceLost("cannot identify admitted writers")
            replace(self.grant, CLOSED, 0o644)
            original_db = self.db.lstat()
            if (not stat.S_ISREG(original_db.st_mode) or original_db.st_uid != 0
                    or original_db.st_nlink != 1):
                raise FenceLost("cannot identify the original SQLite file")
            self.publish(self.intent, {"context": context, "admitted": admitted, "grant": read(self.grant, 0o644)[0],
                                       "database_id": [original_db.st_dev, original_db.st_ino]})
            # The fixture controller waits for those exact invocations to exit.

    def verify_intent(self, *, full=False):
        intent = self.authenticated(self.intent)
        context = dict(intent["context"])
        if not full:
            del context["dependencies"]
        if (self.context(full=full) != context or read(self.grant, 0o644) != (intent["grant"], CLOSED)):
            raise FenceLost("original admission context changed")
        return intent

    def stopped(self):
        state = {}
        for unit in self.writer_units:
            props = systemd_show(unit)
            state[unit] = {k: props.get(k, "") for k in LIFECYCLE}
            if props.get("ActiveState") != "inactive" or props.get("MainPID", "0") != "0":
                raise FenceLost("writer unit is not drained")
        return state

    def verify_descriptors(self, intent):
        admitted = intent["admitted"]
        for unit, original in admitted.items():
            group = Path("/sys/fs/cgroup") / original["ControlGroup"].lstrip("/")
            if group.name != unit or (group.exists() and
                    "populated 0" not in (group / "cgroup.events").read_text().splitlines()):
                raise FenceLost("writer cgroup remains or coverage is incomplete")
        facts = self.db.lstat()
        if (facts.st_nlink != 1 or not stat.S_ISREG(facts.st_mode)
                or [facts.st_dev, facts.st_ino] != intent["database_id"]):
            raise FenceLost("untrusted SQLite inode")
        # The disposable host admits no namespaces with another view of storage.
        # A hidden mount/PID namespace is a coverage failure, not an empty scan.
        for name in ("mnt", "pid"):
            own = os.readlink(f"/proc/self/ns/{name}")
            if os.readlink(f"/proc/1/ns/{name}") != own:
                raise FenceLost("supervisor namespace differs from guest PID 1")
        files = [facts]
        if self.split_paths:
            files.extend(p.lstat() for p in self.split_paths.media.rglob("*") if not p.is_dir())
        writer_holders({(os.major(f.st_dev), os.minor(f.st_dev), f.st_ino) for f in files})

    def seal(self):
        with self.hold():
            if any(os.path.lexists(p) for p in (self.drain, self.lease_file, self.tx.journal)):
                raise FenceLost("cannot replace original drain")
            intent = self.verify_intent(full=True)
            stopped = self.stopped()
            for unit, original in intent["admitted"].items():
                history = command("/usr/bin/journalctl", "--no-pager", "-o", "json",
                                  "_SYSTEMD_INVOCATION_ID=" + original["InvocationID"])
                expected = "Shutting down: Master" if unit == self.web else "synthetic job completed"
                completed = any(expected in entry.get("MESSAGE", "") and entry.get("_SYSTEMD_UNIT") == unit
                                and entry.get("_UID") == str(WRITER)
                                for entry in map(json.loads, history.splitlines()))
                if (stopped[unit]["Result"] != "success" or stopped[unit]["ExecMainStatus"] != "0"
                        or not completed):
                    raise FenceLost(f"original writer completion unverified: {unit}")
            self.verify_descriptors(intent)
            if any(os.path.lexists(str(self.db) + suffix) for suffix in ("-wal", "-shm", "-journal")):
                raise FenceLost("SQLite sidecar still present")
            os.chown(self.db.parent, 0, PROBE)
            self.db.parent.chmod(0o750)
            os.chown(self.db, 0, PROBE)
            self.db.chmod(0o440)
            self.verify_descriptors(intent)
            self.publish(self.drain, {"intent": read(self.intent, 0o600)[0], "units": stopped,
                                      "database": self.adapter.runtime_fact()})

    def verify_original_drain(self):
        intent = self.verify_intent()
        proof = self.authenticated(self.drain)
        if (read(self.intent, 0o600)[0] != proof["intent"] or self.stopped() != proof["units"]
                or self.adapter.runtime_fact() != proof["database"]):
            raise FenceLost("original sealed writer drain changed")
        self.verify_descriptors(intent)

    def verify_closed(self):
        self.verify_original_drain()
        if self.split_paths:
            self.verify_prepared()

    def prepare(self, action):
        with self.hold():
            self.verify_intent(full=True)
            self.verify_original_drain()
            if os.path.lexists(self.tx.journal):
                raise FenceLost("unfinished fenced journal")
            if os.path.lexists(self.lease_file):
                previous = self.authenticated(self.state / "completed.json")
                if previous != self.completion():
                    raise FenceLost("cannot replace an uncompleted lease")
                (self.state / "completed.json").unlink()
                sync_dir(self.state)
            original = "base" if action == "forward" else "target"
            if self.tx.read_identity()[2] != original:
                raise FenceLost("unexpected starting identity")
            prepared = self.state / "prepared.json"
            if prepared.exists():
                prepared.unlink()
                sync_dir(self.state)
            document = {
                "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                "host": os.uname().nodename, "app": str(self.app), "database": self.adapter.runtime_fact(),
                "sealed": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
                "key": secrets.token_hex(32), "action": action, "plan_sha256": self.tx.plan_sha,
            }
            if self.split_paths:
                document["split_binding"] = digest(json_bytes(self.split_paths.context()))
            replace(self.lease_file, json_bytes(document), 0o600)
            self.publish(prepared, self.prepared_lease())

    def prepared_lease(self):
        return [read(self.lease_file, 0o600)[0], read(self.drain, 0o600)[0]]

    def verify_prepared(self):
        if self.authenticated(self.state / "prepared.json") != self.prepared_lease():
            raise FenceLost("original prepared lease or drain was replaced")

    def private_identity(self, *, active=True, wait=False):
        _, props = self.unit_config(self.private_unit)
        launch = f"{self.app}/.venv/bin/gunicorn"
        env_file = self.app / ".env"
        env = ""
        if self.split_paths:
            launch = f"{self.split_paths.python} -B -m gunicorn"
            env_file = self.split_paths.dotenv
            env = f"PYTHONPATH={self.split_paths.config} DJANGO_SETTINGS_MODULE=fixture_split_settings"
            self.split_paths.context()
        argv = f"{launch} --no-control-socket --workers 1 --bind 127.0.0.1:18118 config.wsgi:application"
        if (props["User"] != str(PROBE) or props["Group"] != str(PROBE) or props["SupplementaryGroups"]
                or props["NoNewPrivileges"] != "yes" or props["CapabilityBoundingSet"]
                or props["Delegate"] != "no" or props["WorkingDirectory"] != str(self.app)
                or f"argv[]={argv} ;" not in props["ExecStart"]
                or props["EnvironmentFiles"] != f"{env_file} (ignore_errors=no)"
                or props["Environment"] != env
                or any(props[k] for k in ("ExecCondition", "ExecStartPre", "ExecStartPost", "ExecStop",
                                          "ExecStopPost"))):
            raise FenceLost("unsafe private service")
        status = systemd_show(self.private_unit)
        if status["ActiveState"] != "active" and not active:
            return None
        pid, invocation = status["MainPID"], status["InvocationID"]
        cgroup = Path("/sys/fs/cgroup") / status["ControlGroup"].lstrip("/")
        if (status["ActiveState"] != "active" or cgroup.name != self.private_unit or not pid.isdecimal()
                or not re.fullmatch("[a-f0-9]{32}", invocation)):
            raise FenceLost("private unit not active")
        deadline = time.monotonic() + 5
        while True:
            pids = (cgroup / "cgroup.procs").read_text().split()
            if pid not in pids:
                raise FenceLost("private master not in expected cgroup")
            listener = socket_owners(pids, pid, self.app)
            if listener:
                return invocation, pid, listener
            if not wait or time.monotonic() >= deadline:
                raise FenceLost("private listener missing")
            time.sleep(0.025)

    def execute(self, action):
        with self.hold():
            self.verify_intent(full=True)
            self.verify_closed()
            self.verify_prepared()
            if os.path.lexists(self.state / "completed.json"):
                raise FenceLost("this lease already completed")
        self.tx.run(action)
        with self.hold():
            self.verify_closed()
            self.verify_prepared()
            self.publish(self.state / "completed.json", self.completion())

    def completion(self):
        return [read(self.lease_file, 0o600)[0], self.tx.identity_state(), self.tx.read_identity()[2]]

    def reopen(self):
        if self.split_paths:
            raise FenceLost("split release qualification does not authorize a writer reopen")
        with self.hold():
            self.verify_intent(full=True)
            self.verify_closed()
            self.verify_prepared()
            lease = read(self.lease_file, 0o600)[0]
            if (os.path.lexists(self.tx.journal) or authenticated(STATE / "completed.json") != self.completion()
                    or authenticated(STATE / "reopen.json") != [lease, self.tx.read_identity()[2]]):
                raise FenceLost("reopen authorization or committed identity differs")
            self.tx.verify(self.tx.read_identity()[2])
            self.adapter.expect_bundle(self.tx, self.tx.read_identity()[2])
            self.adapter.health()
            self.verify_closed()
            os.chown(DB, 0, WRITER)
            DB.chmod(0o660)
            os.chown(APP, 0, WRITER)
            APP.chmod(0o2770)
            replace(GRANT, OPEN, 0o644)


class SplitGuestSupervisor(StandaloneSupervisor):
    """Fixed name and paths for the isolated split-binding guest only."""

    split_paths = SPLIT_GUEST_PATHS
    root, app, db = split_paths.root, split_paths.app, split_paths.db
    state, grant, lock = root / "release-lease", root / "control/grant", root / "admission.lock"
    probe_parent = split_paths.stage
    private_unit = split_paths.unit
    web, payment, timer = tuple(unit.replace("standalone", "split-binding") for unit in (WEB, PAYMENT, TIMER))
    writer_units = (web, payment, timer)
    units = (*writer_units, private_unit)
    lease_file, intent, drain = (state / "fenced-release.json", state / "closed-intent.json",
                                state / "original-drain.json")

    def uses_fixed_split_paths(self):
        return True


def main():
    operations = {
        "close": lambda s: s.close(), "seal": lambda s: s.seal(),
        "prepare-forward": lambda s: s.prepare("forward"), "prepare-rollback": lambda s: s.prepare("rollback"),
        "forward": lambda s: s.execute("forward"), "rollback": lambda s: s.execute("rollback"),
        "recover": lambda s: s.execute("recover"), "reopen": lambda s: s.reopen(),
    }
    if len(sys.argv) != 2 or sys.argv[1] not in operations:
        raise SystemExit("specify one fixed offline supervisor operation")
    try:
        operations[sys.argv[1]](StandaloneSupervisor())
    except Exception as error:
        raise SystemExit(f"supervisor HOLD: {type(error).__name__}: {error}") from None


if __name__ == "__main__":
    main()
