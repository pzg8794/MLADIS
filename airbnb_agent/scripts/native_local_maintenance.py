"""Native maintenance primitives, not a serving-host installer or entrypoint.

The root controller is stdlib-only and may execute reviewed application code
only after an irreversible child credential drop. Unprivileged tests exercise
journal/rename semantics; they never qualify the native authority. Admission,
writer drain and the existing LocalBookingBinding must be qualified separately
before this controller can run a migration or return authoritative storage.
"""

import ctypes
from contextlib import contextmanager
import errno
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import threading


CALENDAR = "ffb00efde7221329350a3297f1c090eb53bc9113"
PROTECTED_ROOT = Path("/Library/Application Support/MLADIS/LocalMaintenance")
SHA256 = re.compile(r"[a-f0-9]{64}")


class MaintenanceError(RuntimeError):
    pass


def packed(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def checksum(value):
    return hashlib.sha256(value).hexdigest()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def physical(path, *, directory=False):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise MaintenanceError("physical absolute path required")
    for parent in path.parents:
        if parent.is_symlink():
            raise MaintenanceError("aliased ancestry")
    info = path.lstat()
    valid = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not valid:
        raise MaintenanceError("independent file or physical directory required")
    return {"path": str(path), "device": info.st_dev, "inode": info.st_ino,
            "uid": info.st_uid, "gid": info.st_gid, "mode": stat.S_IMODE(info.st_mode)}


def exclusive_rename(source, destination):
    """Darwin kernel no-overwrite rename; never use check-then-os.rename."""
    if sys.platform != "darwin":
        raise MaintenanceError("native no-overwrite rename requires Darwin")
    source, destination = Path(source), Path(destination)
    before = source.lstat()
    if source.parent.resolve(strict=True) != source.parent or destination.parent.resolve(strict=True) != destination.parent:
        raise MaintenanceError("aliased relocation parent")
    if before.st_dev != destination.parent.stat().st_dev:
        raise MaintenanceError("cross-filesystem relocation forbidden")
    libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    rename = libc.renameatx_np
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    flags = 0x00000004 | 0x00000010  # RENAME_EXCL | RENAME_NOFOLLOW_ANY
    fds = []
    try:
        for parent in (source.parent, destination.parent):
            fds.append(os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        if rename(fds[0], os.fsencode(source.name), fds[1], os.fsencode(destination.name), flags):
            number = ctypes.get_errno()
            raise OSError(number, os.strerror(number), str(destination))
        after = destination.lstat()
        if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
            raise MaintenanceError("relocation changed inode")
        for fd in fds:
            os.fsync(fd)
    finally:
        for fd in fds:
            os.close(fd)


def confined_directory(path, root):
    path, root = Path(path), Path(root)
    fact = physical(path, directory=True)
    if path != root and root not in path.parents:
        raise MaintenanceError("child working directory escaped protected root")
    return fact


class EvidenceJournal:
    """Authenticate retained evidence alongside, not instead of, the release journal.

    owner_uid is explicit so isolated same-UID tests can exercise persistence.
    Only NativeCredentialController imposes/claims the administrator boundary.
    """

    def __init__(self, root, owner_uid):
        self.root, self.owner_uid = Path(root), owner_uid
        self._verify_root()
        self.key_path, self.path = self.root / "authority.key", self.root / "authority.json"

    def _verify_root(self):
        fact = physical(self.root, directory=True)
        if fact["uid"] != self.owner_uid or fact["mode"] != 0o700:
            raise MaintenanceError("evidence directory owner or mode differs")

    @contextmanager
    def _locked(self):
        self._verify_root()
        fd = os.open(self.root / "authority.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != self.owner_uid
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise MaintenanceError("authority lock differs")
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def _read(self, path):
        self._verify_root()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != self.owner_uid or stat.S_IMODE(info.st_mode) != 0o600):
                raise MaintenanceError("protected evidence owner/type/mode differs")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                value = stream.read(4 * 1024 * 1024 + 1)
            after = path.lstat()
            if (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_size) != (
                    after.st_dev, after.st_ino, after.st_ctime_ns, after.st_size) or len(value) > 4 * 1024 * 1024:
                raise MaintenanceError("evidence changed while reading")
            return value
        finally:
            os.close(fd)

    def _write(self, path, value, *, create=False):
        self._verify_root()
        fd, name = tempfile.mkstemp(prefix=".authority-", dir=self.root)
        pending = Path(name)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(value)
                stream.flush()
                os.fsync(stream.fileno())
            if create:
                exclusive_rename(pending, path)
            else:
                self._read(path)
                os.replace(pending, path)
                sync_directory(self.root)
        finally:
            if pending.exists():
                pending.unlink()

    def create(self, plan, boot_id, credentials):
        with self._locked():
            return self._create(plan, boot_id, credentials)

    def _create(self, plan, boot_id, credentials):
        if os.path.lexists(self.key_path) or os.path.lexists(self.path):
            raise MaintenanceError("original authority must be recovered, never recreated")
        CredentialLease.validate(credentials)
        if (not boot_id or not isinstance(boot_id, str) or plan.get("source_sha") != CALENDAR
                or not SHA256.fullmatch(plan.get("manifest_sha256", ""))
                or not Path(plan.get("transaction_journal", "")).is_absolute()):
            raise MaintenanceError("exact calendar plan, journal and boot required")
        key = secrets.token_bytes(32)
        self._write(self.key_path, key, create=True)
        document = {"format": "native-calendar-authority-v1", "plan": plan,
                    "boot_id": boot_id, "lease": secrets.token_hex(32),
                    "credentials": credentials, "phase": "prepared", "moves": {}, "proofs": {}}
        self._write(self.path, packed(self._seal(document, key)), create=True)
        return document

    @staticmethod
    def _seal(document, key):
        return {"document": document, "mac": hmac.new(key, packed(document), hashlib.sha256).hexdigest()}

    def load(self, expected_plan, *, boot_id):
        key = self._read(self.key_path)
        if len(key) != 32:
            raise MaintenanceError("authority key differs")
        try:
            envelope = json.loads(self._read(self.path))
            if set(envelope) != {"document", "mac"}:
                raise ValueError("envelope")
            value = envelope["document"]
            if not hmac.compare_digest(self._seal(value, key)["mac"], envelope["mac"]):
                raise ValueError("authentication")
            if value["format"] != "native-calendar-authority-v1" or value["plan"] != expected_plan:
                raise ValueError("plan")
            if value["boot_id"] != boot_id:
                raise ValueError("previous boot requires separately reviewed maintenance recovery")
            CredentialLease.validate(value["credentials"])
        except (ValueError, KeyError, TypeError) as error:
            raise MaintenanceError("original native evidence does not authenticate") from error
        return value

    def update(self, expected, value):
        with self._locked():
            current = self.load(expected["plan"], boot_id=expected["boot_id"])
            if current != expected:
                raise MaintenanceError("stale authority state")
            fixed = ("format", "plan", "boot_id", "lease", "credentials")
            if any(value.get(k) != current[k] for k in fixed):
                raise MaintenanceError("immutable authority identity changed")
            for name, proof in current["proofs"].items():
                if value.get("proofs", {}).get(name) != proof:
                    raise MaintenanceError("retained authority proof changed")
            for name, move in current["moves"].items():
                proposed = value.get("moves", {}).get(name)
                allowed = (move, {**move, "status": "complete"}) if move["status"] == "intent" else (move,)
                if proposed not in allowed:
                    raise MaintenanceError("retained relocation identity or progress changed")
            self._write(self.path, packed(self._seal(value, self._read(self.key_path))))
            return value

    def bind_transaction(self, document, raw):
        """Pin the existing transaction's bytes without inventing its schema."""
        value = json.loads(raw)
        if (value.get("plan_sha256") != document["plan"]["transaction_plan_sha256"]
                or value.get("writer_fence") != document["lease"] or not value.get("backup")):
            raise MaintenanceError("transaction journal is not bound to this authority")
        digest = checksum(raw)
        previous = document["proofs"].get("transaction_sha256")
        if previous is not None and previous != digest:
            raise MaintenanceError("retained transaction changed")
        changed = json.loads(packed(document))
        changed["proofs"]["transaction_sha256"] = digest
        return self.update(document, changed)


class CredentialLease:
    @staticmethod
    def validate(value):
        if (not isinstance(value, dict) or set(value) != {"migration_uid", "probe_uid", "gid"}
                or any(type(v) is not int or not 100000 <= v < 2**31 for v in value.values())
                or len(set(value.values())) != 3):
            raise MaintenanceError("three distinct high numeric credentials required")

    @classmethod
    def qualify(cls, value, inventory):
        cls.validate(value)
        # The native inventory must account for directory, process and launchd
        # namespaces. A list of current processes alone is not sufficient.
        if (not isinstance(inventory, dict)
                or set(inventory) != {"directory_uids", "directory_gids", "process_uids", "process_gids",
                               "job_uids", "job_gids", "complete"} or inventory["complete"] is not True):
            raise MaintenanceError("complete independently obtained native identity inventory required")
        for name, collection in inventory.items():
            if name != "complete" and (type(collection) is not list or any(
                    type(identifier) is not int or not 0 <= identifier < 2**31 for identifier in collection)):
                raise MaintenanceError("native identity collections require valid integer identifiers")
        uids, gid = {value["migration_uid"], value["probe_uid"]}, value["gid"]
        if any(uids.intersection(inventory[name]) for name in ("directory_uids", "process_uids", "job_uids")):
            raise MaintenanceError("transient UID already in use")
        if any(gid in inventory[name] for name in ("directory_gids", "process_gids", "job_gids")):
            raise MaintenanceError("transient GID already in use")

    @staticmethod
    def drop(uid, gid):
        if os.geteuid() != 0:
            raise MaintenanceError("only authenticated root may assign transient credentials")
        os.setgroups([])
        os.setgid(gid)
        os.setuid(uid)
        if (os.getuid(), os.geteuid(), os.getgid(), os.getegid(), os.getgroups()) != (uid, uid, gid, gid, []):
            raise MaintenanceError("child credentials were not irreversibly dropped")
        try:
            os.setuid(0)
        except OSError as error:
            if error.errno != errno.EPERM:
                raise
        else:
            raise MaintenanceError("child can regain root")


class Relocation:
    """Journal same-inode moves; never restore a historical database copy."""

    def __init__(self, store, document):
        self.store, self.document = store, document

    def move(self, label, source, destination, expected, *, directory=False, checkpoint=lambda _: None):
        if label not in {"database-out", "media-out", "database-return", "media-return"}:
            raise MaintenanceError("unsupported native storage transition")
        source, destination = Path(source), Path(destination)
        current = self.store.load(self.document["plan"], boot_id=self.document["boot_id"])
        if current != self.document:
            raise MaintenanceError("relocation must recover current original evidence")
        entry = current["moves"].get(label)
        proposed = {"source": str(source), "destination": str(destination), "expected": expected,
                    "directory": directory, "status": "intent"}
        if entry is not None and {**entry, "status": "intent"} != proposed:
            raise MaintenanceError("retained relocation changed")
        if entry is None:
            observed = physical(source, directory=directory)
            if observed != expected:
                raise MaintenanceError("original relocation identity changed")
            if os.path.lexists(destination):
                raise MaintenanceError("return/relocation destination exists")
            changed = json.loads(packed(current))
            changed["moves"][label] = proposed
            self.document = self.store.update(current, changed)
            checkpoint("intent")
        source_exists, destination_exists = os.path.lexists(source), os.path.lexists(destination)
        if source_exists == destination_exists:
            raise MaintenanceError("ambiguous relocation; keep admission closed")
        if entry is not None and entry["status"] == "complete" and source_exists:
            raise MaintenanceError("completed relocation cannot be replayed after return")
        if source_exists:
            if physical(source, directory=directory) != expected:
                raise MaintenanceError("relocation source substituted")
            exclusive_rename(source, destination)
            checkpoint("renamed")
        actual = physical(destination, directory=directory)
        if any(actual[k] != expected[k] for k in ("device", "inode", "uid", "gid", "mode")):
            raise MaintenanceError("relocated object identity/metadata differs")
        # Recovery may start after the kernel rename but before either parent
        # was durably synced. Complete that durability boundary before evidence.
        sync_directory(source.parent)
        sync_directory(destination.parent)
        changed = json.loads(packed(self.document))
        changed["moves"][label]["status"] = "complete"
        self.document = self.store.update(self.document, changed)
        return actual


class NativeCredentialController:
    """Administrator-only command executor; no default admission or live CLI.

    Constructing this class does not drain writers or qualify native safety.
    Each fixed operation requires the retained external admission proof. The
    operational binding must supply that proof, never an operator boolean.
    """

    ENV_KEYS = frozenset({"PATH", "LC_ALL", "PYTHONHOME", "PYTHONPATH", "PYTHONNOUSERSITE",
                          "PYTHONDONTWRITEBYTECODE", "DYLD_FRAMEWORK_PATH", "DYLD_LIBRARY_PATH",
                          "DJANGO_SETTINGS_MODULE", "EMAIL_BACKEND", "SECRET_KEY", "ALLOWED_HOSTS",
                          "DEBUG", "MLADIS_DATASTORE_ROOT", "MLADIS_DATASTORE_LIVE_SYNC_DRIVE"})

    def __init__(self, root, plan, boot_id, admission):
        if sys.platform != "darwin" or os.getuid() != 0 or os.geteuid() != 0:
            raise MaintenanceError("native administrator authentication unavailable")
        root = Path(root)
        if root.parent != PROTECTED_ROOT or not re.fullmatch(r"[a-f0-9]{32}", root.name):
            raise MaintenanceError("controller must use the approved protected root")
        for path in (root, *root.parents):
            facts = physical(path, directory=True)
            if facts["uid"] != 0 or facts["mode"] & 0o022:
                raise MaintenanceError("native controller has writable ancestry")
        self.store, self.plan, self.boot_id = EvidenceJournal(root, 0), plan, boot_id
        self.admission = admission

    def verify(self):
        document = self.store.load(self.plan, boot_id=self.boot_id)
        # Native adapter must verify actual ingress, writers, descriptors and
        # original process identities. This cannot default to a fixture fence.
        self.admission.verify_native_closed(document)
        return document

    def execute(self, operation, inventory):
        if operation not in {"migration", "probe"}:
            raise MaintenanceError("only exact migration/readiness child operations are admitted")
        if threading.active_count() != 1 or threading.current_thread() is not threading.main_thread():
            raise MaintenanceError("credential executor requires a single-threaded controller")
        document = self.verify()
        CredentialLease.qualify(document["credentials"], inventory)
        command = self.plan["commands"][operation]
        if set(command) != {"argv", "env", "cwd", "files"} or set(command["env"]) - self.ENV_KEYS:
            raise MaintenanceError("unreviewed native child invocation")
        for filename, expected in command["files"].items():
            path = Path(filename)
            facts = physical(path)
            if facts["uid"] != 0 or facts["mode"] & 0o022 or checksum(path.read_bytes()) != expected:
                raise MaintenanceError("protected child file differs")
            for parent in path.parents:
                fact = physical(parent, directory=True)
                if fact["uid"] != 0 or fact["mode"] & 0o022:
                    raise MaintenanceError("child executable/dependency ancestry is writable")
        cwd = Path(command["cwd"])
        confined_directory(cwd, self.store.root)
        for parent in (cwd, *cwd.parents):
            fact = physical(parent, directory=True)
            if fact["uid"] != 0 or fact["mode"] & 0o022:
                raise MaintenanceError("child working-directory ancestry is writable")
        if command["argv"][0] not in command["files"]:
            raise MaintenanceError("unbound native child executable or working directory")
        identity = document["credentials"]
        uid = identity["migration_uid"] if operation == "migration" else identity["probe_uid"]
        result = subprocess.run(command["argv"], cwd=command["cwd"], env=command["env"],
                                stdin=subprocess.DEVNULL, capture_output=True, close_fds=True,
                                start_new_session=True, timeout=90,
                                preexec_fn=lambda: CredentialLease.drop(uid, identity["gid"]))
        self.verify()
        if result.returncode:
            raise MaintenanceError("native child failed; retain original lease and closed admission")
        return result
