"""Concrete Linux writer fence for the migration operational contract.

No serving entrypoint calls this module. Callers must supply reviewed
control bindings and an independent inventory of all other writers.
"""

from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import time

from code_only_transaction import ReleaseError, digest, file_state, json_bytes, replace
from migration_operational_contract import REQUIRED_WRITERS, WriterObservation
from writer_admission import OPEN


def run(*args):
    try:
        return subprocess.run(args, check=True, capture_output=True, text=True,
                              timeout=8).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise ReleaseError(f"cannot read or control verified {args[0]} state") from error


@contextmanager
def lock(path):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ReleaseError("unsafe writer lock")
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ReleaseError("writer or release operation already holds its lock") from error
        yield


def directory(path, mode):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ReleaseError("writer state requires a canonical path")
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != mode):
        raise ReleaseError("writer state directory permissions drifted")


def stop_timeout_microseconds(value):
    """Read a finite seconds/minutes systemctl timespan, not a unit-file expression."""
    match = re.fullmatch(
        r"(?:(?P<minutes>[1-9][0-9]{0,11})min(?: (?=[0-9])|$))?"
        r"(?:(?P<seconds>0|[1-9][0-9]{0,13})(?:\.(?P<fraction>[0-9]{1,6}))?s)?",
        value,
    )
    if not value or not match:
        return None
    minutes = int(match["minutes"] or "0")
    seconds = int(match["seconds"] or "0")
    if minutes and seconds >= 60:
        return None
    fraction = int((match["fraction"] or "").ljust(6, "0"))
    duration = (60 * minutes + seconds) * 1_000_000 + fraction
    # UINT64_MAX is systemd's infinity sentinel.
    return duration if duration < (1 << 64) - 1 else None


@dataclass(frozen=True)
class LinuxWriterControls:
    web: str
    payment: str
    payment_condition: tuple[str, ...]
    ingress: tuple[tuple[str, int, str], ...]
    graceful_seconds: int
    slice_path: str = "/system.slice"
    web_command: tuple[str, ...] = ()
    payment_command: tuple[str, ...] = ()
    namespace: str = ""

    def __post_init__(self):
        if (self.web == self.payment
                or not all(re.fullmatch(r"[\w.-]+\.service", name) for name in (self.web, self.payment))
                or not self.ingress or not self.payment_condition
                or not re.fullmatch(r"(?:/[A-Za-z0-9_.-]+\.slice)+", self.slice_path)
                or self.graceful_seconds <= 0):
            raise ReleaseError("explicit reviewed service and ingress bindings are required")

    def inspect(self, unit, *properties, optional=()):
        properties = (*properties, *optional)
        output = run("systemctl", "show", "--all", *[f"--property={key}" for key in properties], unit)
        values = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
        # systemctl omits unset arrays even with --all, unlike scalar properties.
        for key in optional:
            values.setdefault(key, "")
        if values.keys() != set(properties):
            raise ReleaseError("incomplete systemd unit observation: " + ", ".join(sorted(set(properties) - values.keys())))
        return values

    def validate(self):
        web = self.inspect(self.web, "LoadState", "Slice", "KillMode", "KillSignal", "TimeoutStopUSec",
                           "ExecStart", optional=("ExecStop", "ExecStopPost"))
        payment = self.inspect(self.payment, "LoadState", "Slice", "Type", "ExecStart", "ExecCondition", "SuccessAction",
                               optional=("ExecStopPost", "SuccessExitStatus"))
        timeout = stop_timeout_microseconds(web["TimeoutStopUSec"])
        slice_name = self.slice_path.rsplit("/", 1)[1]
        if (web["LoadState"] != "loaded" or payment["LoadState"] != "loaded"
                or web["Slice"] != slice_name or payment["Slice"] != slice_name
                or web["KillMode"] != "mixed" or web["KillSignal"] != "15"
                or timeout is None or timeout <= self.graceful_seconds * 1_000_000
                or not re.search(r"(?:^| )--graceful-timeout " + str(self.graceful_seconds) + r"(?: |$)", web["ExecStart"])
                or web["ExecStop"] or web["ExecStopPost"]
                or payment["Type"] != "oneshot" or payment["ExecStopPost"]
                or payment["SuccessExitStatus"] or payment["SuccessAction"] != "none"
                or not self.matches_command(payment["ExecCondition"], self.payment_condition)
                or self.web_command and not self.matches_command(web["ExecStart"], self.web_command)
                or self.payment_command and not self.matches_command(payment["ExecStart"], self.payment_command)
                or self.namespace and any(
                    self.inspect(unit, "NetworkNamespacePath")["NetworkNamespacePath"] != self.namespace
                    for unit in (self.web, self.payment)
                )):
            raise ReleaseError("effective graceful stop or positive payment admission does not match review")

    @staticmethod
    def matches_command(value, command):
        prefix = "{ path=" + command[0] + " ; argv[]=" + " ".join(command) + " ;"
        return value.startswith(prefix) and value.count("{ path=") == 1 and "ignore_errors=no" in value

    def ingress_is(self, status):
        for host, port, path in self.ingress:
            conn = HTTPConnection("127.0.0.1", port, timeout=2)
            try:
                conn.request("GET", path, headers={"Host": host})
                with conn.getresponse() as response:
                    if response.status != status or (status == 503 and (
                            response.getheader("Retry-After") != "120"
                            or response.getheader("Cache-Control") != "no-store"
                            or response.getheader("X-MLADIS-Writer-Admission") != "closed")):
                        return False
            except (OSError, HTTPException):
                return False
            finally:
                conn.close()
        return True

    def describe(self, unit):
        snapshot = self.inspect(unit, "ActiveState", "MainPID", "ControlPID", "Job", "Result",
                                "ExecMainStatus", "InvocationID", "ControlGroup")
        observed = snapshot["ControlGroup"]
        if (observed and observed != f"{self.slice_path}/{unit}"
                or not observed and snapshot["ActiveState"] in {"active", "activating", "deactivating"}
                and (snapshot["MainPID"] != "0" or snapshot["ControlPID"] != "0")):
            raise ReleaseError("loaded writer cgroup differs from the reviewed topology")
        return snapshot

    def cgroup(self, unit):
        # Read the service cgroup even after systemd clears ControlGroup.
        hierarchy = Path("/sys/fs/cgroup")
        if not (hierarchy / "cgroup.controllers").is_file():
            raise ReleaseError("the system cgroup v2 hierarchy is not visible")
        return hierarchy / self.slice_path.lstrip("/") / unit

    def members(self, unit):
        path = self.cgroup(unit)
        try:
            return {int(pid) for pid in (path / "cgroup.procs").read_text().split()}
        except FileNotFoundError:
            if path.exists():
                raise ReleaseError("writer cgroup cannot be read")
            return set()

    def populated(self, unit):
        if self.members(unit):
            return True
        path = self.cgroup(unit)
        try:
            events = dict(line.split() for line in (path / "cgroup.events").read_text().splitlines())
        except FileNotFoundError:
            if path.exists():
                raise ReleaseError("writer cgroup population cannot be verified")
            return False
        return events.get("populated") != "0"

    def idle(self, unit):
        snapshot = self.describe(unit)
        return (snapshot["ActiveState"] == "inactive" and snapshot["MainPID"] == snapshot["ControlPID"] == "0"
                and snapshot["Job"] in {"", "0"} and snapshot["Result"] == "success"
                and snapshot["ExecMainStatus"] == "0" and not self.populated(unit))

    def web_starting_point(self):
        snapshot = self.describe(self.web)
        master = int(snapshot["MainPID"])
        members = self.members(self.web)
        workers = members - {master}
        if (snapshot["ActiveState"] != "active" or master not in members
                or not re.fullmatch(r"[0-9a-f]{32}", snapshot["InvocationID"]) or not workers):
            raise ReleaseError("cannot identify the Gunicorn invocation and existing workers")
        return {"invocation": snapshot["InvocationID"], "workers": sorted(workers)}

    def web_completed(self, begin):
        log = run("journalctl", "--no-pager", "-o", "cat",
                  "_SYSTEMD_INVOCATION_ID=" + begin["invocation"])
        return ("Handling signal: term" in log and "Shutting down: Master" in log
                and not re.search(r"SIGKILL|WORKER TIMEOUT|force killing", log, re.I)
                and all(re.search(rf"Worker exiting \(pid: {pid}\)", log) for pid in begin["workers"]))


class LinuxWriterDrain:
    """Retained lease and bounded drain; compatible with OperationalAdapter."""

    def __init__(self, controls, gate, state, journal, other_writers, *, wait_seconds=30):
        self.controls, self.gate, self.state = controls, Path(gate), Path(state)
        self.journal, self.other_writers = Path(journal), other_writers
        if self.journal.name != "pending.json":
            raise ReleaseError("the original migration journal path is required")
        self.grant = self.gate / "admission"
        if self.controls.payment_condition[-2:] != (str(self.grant), str(os.geteuid())):
            raise ReleaseError("payment admission does not use the retained writer grant")
        self.record = self.state / "writer-fence.json"
        self.wait_seconds = wait_seconds

    @contextmanager
    def held(self):
        directory(self.state, 0o700)
        directory(self.gate, 0o755)
        with lock(self.state / "writer-fence.lock"):
            yield

    def data(self):
        try:
            info = self.record.lstat()
            if info.st_uid != os.geteuid() or file_state(self.record)[1] != 0o600:
                raise ReleaseError("writer lease ownership or permissions drifted")
            record = json.loads(self.record.read_bytes())
            if (not isinstance(record, dict)
                    or not re.fullmatch(r"[0-9a-f]{48}", record.get("lease", ""))
                    or not {"manifest", "inventory", "begin", "phase"} <= record.keys()):
                raise ValueError("invalid writer record")
            return record
        except (ValueError, TypeError, FileNotFoundError) as error:
            raise ReleaseError("retained writer lease is missing or invalid") from error

    def write(self, record):
        replace(self.record, json_bytes(record), 0o600)

    def closed(self, record):
        wanted = json_bytes({"closed_for": record["lease"]})
        if (file_state(self.grant) != [digest(wanted), 0o644]
                or self.grant.lstat().st_uid != os.geteuid()
                or not self.controls.ingress_is(503)):
            raise ReleaseError("retained admission is inconsistent or ingress is not verified closed")

    def inventory(self, inventory):
        observed = list(self.other_writers())
        expected = [value for key, value in inventory.items() if key not in ("web", "scheduled_payments")]
        if (sorted(item.writer for item in observed) != sorted(expected)
                or any(item.state != "drained" or item.fenced is not True for item in observed)):
            raise ReleaseError("manual/external writer inventory is missing, active or uncontrolled")
        return observed

    def acquire_fence(self, manifest_sha, inventory):
        if (not re.fullmatch(r"[0-9a-f]{64}", manifest_sha)
                or not REQUIRED_WRITERS <= inventory.keys()
                or inventory["web"] != self.controls.web
                or inventory["scheduled_payments"] != self.controls.payment):
            raise ReleaseError("writer inventory and reviewed control bindings disagree")
        inventory = dict(inventory)
        with self.held():
            self.controls.validate()
            self.inventory(inventory)
            if file_state(self.record) is None or self.data()["phase"] == "reopened":
                if (file_state(self.journal) is not None
                        or file_state(self.grant) != [digest(OPEN), 0o644]
                        or self.grant.lstat().st_uid != os.geteuid()):
                    raise ReleaseError("missing valid starting admission or previous migration journal")
                begin = self.controls.web_starting_point()
                record = {"manifest": manifest_sha, "inventory": inventory, "begin": begin,
                          "lease": secrets.token_hex(24), "phase": "closing"}
                self.write(record)
            else:
                record = self.data()
            if record["manifest"] != manifest_sha or record["inventory"] != inventory:
                raise ReleaseError("the original manifest and writer inventory must be retained")
            if record["phase"] == "closing":
                # A crash before publication has not granted a writer proof.
                replace(self.grant, json_bytes({"closed_for": record["lease"]}), 0o644)
                record["phase"] = "draining"
                self.write(record)
            self.closed(record)
            if record["phase"] == "draining":
                web = self.controls.describe(self.controls.web)
                if web["ActiveState"] == "active":
                    if web["InvocationID"] != record["begin"]["invocation"]:
                        raise ReleaseError("Gunicorn invocation changed before graceful stop")
                    run("systemctl", "stop", "--no-block", self.controls.web)
                deadline = time.monotonic() + self.wait_seconds
                while not (self.controls.idle(self.controls.web) and self.controls.idle(self.controls.payment)):
                    if time.monotonic() >= deadline:
                        raise ReleaseError("timed out awaiting admitted writers; fence retained")
                    self.closed(record)
                    time.sleep(0.1)
                if not self.controls.web_completed(record["begin"]):
                    raise ReleaseError("Gunicorn did not positively demonstrate graceful completion")
                self.closed(record)
                self.inventory(inventory)
                record["phase"] = "drained"
                self.write(record)
            if record["phase"] not in {"drained", "verified"}:
                raise ReleaseError("writer lease is not in a releasable phase")
            return record["lease"]

    def check(self, lease, record):
        if record["lease"] != lease or record["phase"] not in {"drained", "verified"}:
            raise ReleaseError("original drained writer lease required")
        self.controls.validate()
        self.closed(record)
        observations = self.inventory(record["inventory"])
        for unit in (self.controls.web, self.controls.payment):
            if not self.controls.idle(unit):
                raise ReleaseError("a controlled unit is no longer draining safely")
            observations.append(WriterObservation(unit, "drained", True))
        return observations

    def observe(self, lease):
        with self.held():
            return self.check(lease, self.data())

    def mark_verified(self, lease, side, database_id):
        with self.held():
            record = self.data()
            self.check(lease, record)
            if side not in {"base", "target", "fallback"} or not database_id:
                raise ReleaseError("verified release side and database proof required")
            try:
                pending = json.loads(self.journal.read_bytes()) if file_state(self.journal) else {}
            except ValueError as error:
                raise ReleaseError("invalid migration journal") from error
            if pending.get("writer_fence") != lease or pending.get("database_id") != database_id:
                raise ReleaseError("verification does not match the original journal and database")
            record.update(phase="verified", verification={"side": side, "database_id": database_id})
            self.write(record)

    def reopen(self, lease, *, authorized, verify_destination, verify_private_health):
        directory(self.journal.parent, 0o700)
        with lock(self.journal.parent / "lock"), self.held():
            record = self.data()
            if (not authorized or record["lease"] != lease or record["phase"] not in {"verified", "opening"}
                    or file_state(self.journal) is not None):
                raise ReleaseError("explicit approval and destination readback without a pending journal required")
            if record["phase"] == "opening" and file_state(self.grant) == [digest(OPEN), 0o644]:
                # The explicit publication already committed. Reconcile by readback,
                # not by closing and republishing while new work may be admitted.
                try:
                    self.controls.validate()
                    self.inventory(record["inventory"])
                    if (self.grant.lstat().st_uid != os.geteuid()
                            or not verify_private_health() or not self.controls.ingress_is(200)
                            or verify_destination() != record["verification"]):
                        raise ReleaseError("previously published admission could not be verified")
                    record["phase"] = "reopened"
                    self.write(record)
                    return
                except BaseException:
                    replace(self.grant, json_bytes({"closed_for": lease}), 0o644)
                    raise
            if verify_destination() != record["verification"]:
                raise ReleaseError("destination readback does not match verified release")
            if record["phase"] == "verified":
                self.check(lease, record)
                record["phase"] = "opening"
                self.write(record)
            else:
                self.closed(record)
            try:
                self.closed(record)
                self.controls.validate()
                # Start behind closed ingress. Never start the payment service here.
                run("systemctl", "start", self.controls.web)
                if not verify_private_health() or verify_destination() != record["verification"]:
                    raise ReleaseError("destination did not verify after private startup")
                self.closed(record)
                self.inventory(record["inventory"])
                if not self.controls.idle(self.controls.payment):
                    raise ReleaseError("payment service is not idle behind the retained fence")
                # This is the explicit, durable admission commit point.
                replace(self.grant, OPEN, 0o644)
                if not self.controls.ingress_is(200):
                    raise ReleaseError("public reopen readback failed")
                record["phase"] = "reopened"
                self.write(record)
            except BaseException:
                replace(self.grant, json_bytes({"closed_for": lease}), 0o644)
                raise
