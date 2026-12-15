"""Explicit-authority native ratings adapter; no installer or serving entrypoint."""

from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass
import hmac
import json
import os
from pathlib import Path
import stat
import sys

from code_only_runtime import FencedRuntime, LocalCheckout, Runtime, WriterSupervisor
from code_only_transaction import (
    FenceLost, ReleaseError, RATINGS_RESTORATION_PROFILE, RATINGS_RESTORATION_REVIEWED,
    decoded, digest, file_state, json_bytes, validate_ratings_profile,
)


PIP_BOOTSTRAP = """
from pathlib import Path
import runpy
import sys
dependencies = Path(sys.argv[1])
if dependencies.resolve(strict=True) != dependencies or not dependencies.is_dir():
    raise SystemExit("noncanonical protected dependency path")
sys.path.insert(0, str(dependencies))
import pip
if not Path(pip.__file__).resolve(strict=True).is_relative_to(dependencies):
    raise SystemExit("pip imported outside protected dependencies")
sys.argv = ["pip", "--isolated", "check"]
runpy.run_module("pip", run_name="__main__")
"""


@dataclass(frozen=True)
class NativeBinding:
    app: Path
    db: Path
    media: Path
    config: Path
    dotenv: Path
    settings: Path
    python: Path
    dependencies: Path
    backups: Path
    receipt: Path
    stage: Path

    def path_fact(self, path, *, directory=False):
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise FenceLost("native binding contains an alias")
        for ancestor in (path, *path.parents):
            if ancestor.is_symlink():
                raise FenceLost("native binding contains a symlink ancestor")
        info = path.lstat()
        valid = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        if not valid:
            raise FenceLost("native binding type or hard-link count differs")
        return [str(path), info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid]

    def file_fact(self, path, mode=None):
        facts = self.path_fact(path)
        info = path.stat()
        if mode is not None and facts[3] != mode:
            raise FenceLost("native private file mode differs")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if (opened.st_dev, opened.st_ino, opened.st_nlink) != (facts[1], facts[2], 1):
                raise FenceLost("native file replaced while opening")
            import hashlib
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        if self.path_fact(path) != facts or path.stat().st_ctime_ns != info.st_ctime_ns:
            raise FenceLost("native file changed while reading")
        return [*facts, info.st_ctime_ns, checksum]

    def context(self):
        return {
            "app": self.path_fact(self.app, directory=True),
            "db": str(self.db), "media": str(self.media),
            "data_directories": [self.path_fact(self.db.parent, directory=True),
                                 self.path_fact(self.media, directory=True)],
            "config": self.path_fact(self.config, directory=True),
            "dotenv": self.file_fact(self.dotenv), "settings": self.file_fact(self.settings),
            "python": self.file_fact(self.python),
            "dependencies": self.path_fact(self.dependencies, directory=True),
            "backups": self.path_fact(self.backups, directory=True), "receipt": str(self.receipt),
            "stage": self.path_fact(self.stage, directory=True),
        }

    def frozen(self):
        if any(os.path.lexists(str(self.db) + suffix) for suffix in ("-wal", "-shm", "-journal")):
            raise FenceLost("native authoritative SQLite sidecar remains")
        return {
            "binding": self.context(), "db": self.file_fact(self.db),
            "media": {path.relative_to(self.media).as_posix():
                      [*self.path_fact(path, directory=True), None] if path.is_dir() else self.file_fact(path)
                      for path in sorted(self.media.rglob("*"))},
        }


class NativeMaintenanceAuthority(WriterSupervisor, ABC):
    """Trusted maintenance process supplies this object, never request/env data.

    No live implementation is supplied. The administrator must independently
    retain admission, ancestry/ACL, privilege, descriptor, runtime and egress
    control. Implementations must fail closed rather than repair observations.
    A same-UID disposable implementation demonstrates integration only.
    """

    @abstractmethod
    def hold(self):
        """Exclude authority/lease changes until context exit."""

    @abstractmethod
    def verify_closed(self):
        """Verify retained drain, OS denial and every restart/ingress path."""

    @abstractmethod
    def verify_binding(self, binding):
        """Verify protected ancestry/ACLs, interpreter/dependencies and identities."""

    @abstractmethod
    def read_lease(self):
        """Return original protected lease identity tuple and authenticated document."""

    @abstractmethod
    def boot_identity(self):
        """Return independently observed current native maintenance boot epoch."""

    @abstractmethod
    def journal_owner(self, observed):
        """Verify the exact trusted transaction-writer identity."""

    @abstractmethod
    def stage_snapshot(self, tx, side):
        """Context: yield protected exact-source snapshot, excluding data/secrets."""

    @abstractmethod
    def compatibility_command(self, args, **kwargs):
        """Execute only the reviewed compatibility command as the read-only probe."""

    @abstractmethod
    def private_probe(self, snapshot, side):
        """Context: identify only private probe, yield loopback health URL; reap it."""

    @abstractmethod
    def verify_probe(self):
        """Verify effective source/config/interpreter/UID/socket and no egress."""


class NativePrivateRuntime(FencedRuntime):
    """Narrow ratings specialization; never relaxes the Linux adapter policy."""

    def __init__(self, app, plan, authority, binding):
        if sys.platform != "darwin" or not isinstance(authority, NativeMaintenanceAuthority):
            raise FenceLost("explicit trusted native maintenance authority required")
        if not isinstance(binding, NativeBinding) or Path(app) != binding.app:
            raise FenceLost("native authoritative binding required")
        Runtime.__init__(self, app, "http://127.0.0.1:1/healthz", str(binding.receipt))
        self.supervisor, self.split, self.python = authority, binding, binding.python
        self._lease = self._transaction = None
        self.plan = plan
        self.checkout = LocalCheckout(self.app, ratings_plan=plan,
                                      checkpoint=lambda: self.checkpoint(self._transaction))
        self.supervisor.verify_binding(binding)

    def check_plan(self, tx):
        validate_ratings_profile(tx.plan)
        if (tx.plan != self.plan or tx.plan.get("profile") != RATINGS_RESTORATION_PROFILE
                or tx.plan.get("reviewed_sha") != RATINGS_RESTORATION_REVIEWED
                or tx.app != self.app or self._lease is not None):
            raise FenceLost("native adapter requires the exact cumulative ratings plan")

    def boot_identity(self):
        return self.supervisor.boot_identity()

    def read_lease(self):
        self.supervisor.verify_binding(self.split)
        return self.supervisor.read_lease()

    def journal_owner(self, observed):
        return self.supervisor.journal_owner(observed)

    def runtime_fact(self):
        return self.split.frozen()

    def preserve_recovery_modes(self, app):
        return app == self.app

    def baseline_identity(self):
        return {"release": self.plan["base_tag"], "commit_sha": self.plan["base_sha"]}

    def capture_checkout(self, plan, identity):
        return self.checkout.capture(plan, identity)

    def verify_checkout(self, state, side, partial=False):
        return self.checkout.verify(state, side, partial)

    def set_checkout(self, state, side, restoring=False):
        self.checkpoint(self._transaction)
        return self.checkout.set(state, side, restoring)

    def verify_record(self, tx, record):
        fields = {"fence", "plan_sha256", "identity", "destination", "checkout", "backup",
                  "local_modes", "local_modes_sha256", "static"}
        action = self._document["action"]
        original, destination = ("base", "target") if action == "forward" else ("target", "base")
        if (set(record) != fields or record["plan_sha256"] != tx.plan_sha
                or record["destination"] != destination
                or record["local_modes_sha256"] != tx.mode_record_hash(record)):
            raise FenceLost("native ratings journal schema or local modes differ")
        fence = record["fence"]
        expected = self.record_mac({key: value for key, value in record.items() if key != "fence"})
        if (set(fence) != {"action", "lease", "mac"} or fence["lease"] != list(self._lease)
                or fence["action"] != action or not hmac.compare_digest(fence["mac"], expected)):
            raise FenceLost("native journal is not authenticated by original lease")
        content, mode, side = record["identity"]
        if side != original or mode not in (0o600, 0o644) or content is None:
            raise FenceLost("native starting identity mode or side differs")
        before = json.loads(decoded(content))
        if (before.get("commit_sha"), before.get("release")) != (
                tx.plan[f"{original}_sha"], tx.plan[f"{original}_tag"]):
            raise FenceLost("native journal starting release differs")
        self.verify_checkout(record["checkout"], original, partial=True)
        tx.bind_local_modes(record["local_modes"])
        advanced = {"release": tx.plan[f"{destination}_tag"],
                    "commit_sha": tx.plan[f"{destination}_sha"],
                    "rollback_target": tx.plan[f"{original}_tag"], "artifact_sha256": tx.plan_sha}
        if record["checkout"]:
            advanced["return_ref"] = record["checkout"]["base_ref"]
        self._identities = ([digest(decoded(content)), mode], [digest(json_bytes(advanced)), mode])
        if self._recovering and self.verify_backup(tx, original) != record["backup"]:
            raise FenceLost("original native backup no longer verifies")
        self._recovering = False

    def validate(self, recovery):
        self.supervisor.verify_closed()
        self.supervisor.verify_binding(self.split)

    @contextmanager
    def compatibility_stage(self, tx):
        side = "target" if tx.read_identity()[2] == "base" else "base"
        with self.supervisor.stage_snapshot(tx, side) as stage:
            yield stage

    def compatibility_inputs(self):
        self.supervisor.verify_binding(self.split)
        return self.split.dotenv, self.split.db, {
            "PYTHONPATH": os.pathsep.join((str(self.split.config), str(self.split.dependencies))),
            "DJANGO_SETTINGS_MODULE": "fixture_split_settings",
        }, (str(self.split.dotenv), str(self.split.media), str(self.python), str(self.split.settings))

    def compatibility_command(self, args, **kwargs):
        return self.supervisor.compatibility_command(args, **kwargs)

    def preflight(self, tx, side):
        self.checkpoint(tx)
        from code_only_runtime import PROBE
        interpreter_check = "Path(sys.executable) != Path(sys.argv[4])"
        if PROBE.count(interpreter_check) != 1:
            raise FenceLost("reviewed compatibility interpreter guard changed")
        native_probe = PROBE.replace(interpreter_check, (
            "(Path(sys.argv[4]).resolve(strict=True) != Path(sys.argv[4]) "
            "or Path(sys.executable).resolve(strict=True) != Path(sys.argv[4]) "
            "or not Path(sys.executable).samefile(Path(sys.argv[4])))"
        ))
        dotenv, db, settings_env, extra = self.compatibility_inputs()
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "PIP_DISABLE_PIP_VERSION_CHECK": "1", **settings_env}
        with self.exact_snapshot(tx, side) as stage:
            env.update(HOME=str(stage), TMPDIR=str(stage))
            for label, args in (
                ("pip", [str(self.python), "-IB", "-c", PIP_BOOTSTRAP, str(self.split.dependencies)]),
                ("Django", [str(self.python), "-Bs", "-c", native_probe, str(db), *extra]),
            ):
                result = self.compatibility_command(args, cwd=stage, env=env, timeout=60)
                if result.returncode:
                    raise ReleaseError(f"native private {label} compatibility failed")
        self.expect_bundle(tx, "base" if side == "target" else "target")
        self.health()
        self.checkpoint(tx)

    def activate(self):
        if self._transaction is None or self._record_hash is None:
            raise FenceLost("native private activation requires authenticated journal")
        self.checkpoint(self._transaction)

    def verify_snapshot(self, tx, side, snapshot):
        if (not snapshot.is_absolute() or not snapshot.is_dir() or snapshot.resolve(strict=True) != snapshot
                or snapshot.parent != self.split.stage):
            raise FenceLost("private snapshot escaped protected staging")
        expected = set(tx.plan[side])
        directories = {parent.as_posix() for name in expected for parent in Path(name).parents
                       if parent != Path(".")}
        observed = set()
        for path in snapshot.rglob("*"):
            name = path.relative_to(snapshot).as_posix()
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                if name not in directories:
                    raise FenceLost("private snapshot contains an extra directory")
            elif name not in expected or not stat.S_ISREG(info.st_mode):
                raise FenceLost("private snapshot contains an extra or unsafe entry")
            else:
                observed.add(name)
        if observed != expected:
            raise FenceLost("private snapshot is missing an exact plan path")
        for name, (checksum, mode) in tx.plan[side].items():
            state = file_state(snapshot / name)
            if state is None or state[0] != checksum or state[1] not in (mode, {0o644: 0o600, 0o755: 0o700}[mode]):
                raise FenceLost("private snapshot bytes or mode differ from exact plan")

    @contextmanager
    def exact_snapshot(self, tx, side):
        with self.supervisor.stage_snapshot(tx, side) as snapshot:
            self.verify_snapshot(tx, side, snapshot)
            yield snapshot
            self.verify_snapshot(tx, side, snapshot)

    def health(self):
        tx = self._transaction
        self.checkpoint(tx)
        side = self.ratings_side
        if side not in {"base", "target"}:
            raise FenceLost("private ratings side not bound")
        with self.exact_snapshot(tx, side) as snapshot:
            with self.supervisor.private_probe(snapshot, side) as url:
                Runtime(self.app, url)  # Validate private loopback URL without replacing adapter state.
                self.url = url
                self.supervisor.verify_probe()
                Runtime.health(self)
                from urllib.request import ProxyHandler, Request, build_opener
                from code_only_runtime import NoRedirects, SMOKE_HEADERS
                with build_opener(ProxyHandler({}), NoRedirects()).open(Request(
                        url.removesuffix("/healthz") + "/api/site/summary/", headers=SMOKE_HEADERS), timeout=5) as response:
                    data = json.load(response)
                    if response.status != 200 or not isinstance(data.get("stays"), list):
                        raise FenceLost("private DB-backed readiness failed")
                self.supervisor.verify_probe()
        self.checkpoint(tx)
