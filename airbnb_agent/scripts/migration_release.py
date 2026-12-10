"""Schema-aware release transaction exercised only in the isolated rehearsal."""

from contextlib import closing, contextmanager
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import stat

from code_only_release import git, read_app
from code_only_transaction import ReleaseError, Transaction, digest, file_state, json_bytes, remove, replace, safe_path
from migration_operational_contract import OperationalAdapter


BASE = "d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942"
CANDIDATE = "0546fb05a024019cbedfdd32255d747548bac6c5"
FALLBACK = "fd7c33552baf0c42c44aec2e5e0270cf1c66afbd"
OLD = "0033_sitesettings_homepage_featured_stay"
NEW = "0034_reviewed_quote"
BOOKING_TABLE = "bookings_bookinginquiry"
SIDES = ("base", "target", "fallback")


class ReleaseArtifacts:
    """Resolve each immutable tree once; the recovery journal pins all three."""

    def __init__(self, root, manifest=None):
        self.files = {}
        commits, migration = ((BASE, CANDIDATE, FALLBACK), (OLD, NEW)) if manifest is None else (
            (manifest.base, manifest.target, manifest.fallback), (manifest.previous_migration, manifest.forward_migration),
        )
        self.plan = {"mode": "migration-rehearsal", "migration": ["bookings", *migration]}
        if manifest is not None:
            self.plan.update(mode="migration-capable", manifest_sha256=manifest.checksum)
        tags = tuple(f"rehearsal/{side}" for side in SIDES) if manifest is None else manifest.tags
        for side, commit, tag in zip(SIDES, commits, tags, strict=True):
            tree = git(root, "rev-parse", f"{commit}:airbnb_agent").decode().strip()
            files = {name.removeprefix("airbnb_agent/"): payload for name, payload in read_app(root, commit).items()}
            self.files[side] = files
            self.plan.update({
                f"{side}_sha": commit, f"{side}_tag": tag,
                f"{side}_tree": tree, side: {name: [digest(data), mode] for name, (data, mode) in files.items()},
            })
        baseline, target, fallback = (self.files[side] for side in SIDES)
        migration_path = f"bookings/migrations/{migration[1]}.py"
        if migration_path in baseline or target.get(migration_path) is None or target[migration_path] != fallback.get(migration_path):
            raise ReleaseError("pinned migration files do not agree")
        for files in (target, fallback):
            delta = {name for name in baseline.keys() | files.keys() if baseline.get(name) != files.get(name)}
            if {name for name in delta if name.startswith("bookings/migrations/")} != {migration_path}:
                raise ReleaseError("artifact contains another migration")
            if any(not name.startswith("bookings/") or name not in files for name in delta):
                raise ReleaseError("artifact changes runtime, dependencies, or an unsupported release path")
        self.names = baseline.keys() | target.keys() | fallback.keys()


class MigrationTransaction(Transaction):
    """Select recovery code from the durable database state, never the last logged step."""

    IDENTITY_SIDES = SIDES

    def __init__(self, artifacts, adapter):
        self.artifacts = artifacts
        self.configure(adapter.app, artifacts.plan, adapter)
        _, self.previous, self.forward = self.plan["migration"]
        if self.plan.get("manifest_sha256") != getattr(adapter, "manifest_sha256", None):
            raise ReleaseError("application plan and operational adapter approval do not agree")

    def verify(self, side, *, partial=False):
        for name in self.artifacts.names:
            states = SIDES if partial else (side,)
            allowed = [self.plan[state].get(name) for state in states]
            observed = file_state(safe_path(self.app, name))
            if observed not in allowed:
                raise ReleaseError(f"unexpected source or owner file: {name}")

    def set_source(self, side):
        for name in sorted(self.artifacts.names):
            path = safe_path(self.app, name)
            target = self.plan[side].get(name)
            if file_state(path) == target:
                continue
            if target is None:
                remove(path)
            else:
                replace(path, *self.artifacts.files[side][name], scratch=self.state)
        self.verify(side)

    def complete(self, side, database_id):
        schema = self.previous[:4] if side == "base" else self.forward[:4]
        if self.adapter.schema(database_id) != schema:
            raise ReleaseError("destination is incompatible with the on-disk schema")
        self.adapter.prepare(side, self.plan[side])
        self.adapter.activate(side)
        self.adapter.health(side)
        self.verify(side)
        if self.adapter.schema(database_id) != schema:
            raise ReleaseError("database changed during activation")
        replace(self.identity, json_bytes({
            "release": self.plan[f"{side}_tag"], "commit_sha": self.plan[f"{side}_sha"],
            "artifact_sha256": self.plan_sha, "schema": schema,
        }), 0o600, scratch=self.state)
        self.adapter.checkpoint("identity-written")
        if self.plan.get("manifest_sha256"):
            self.adapter.finish(side, database_id)
        remove(self.journal)

    def run_locked(self, action):
        has_pending = file_state(self.journal) is not None
        if has_pending != (action == "recover"):
            raise ReleaseError("pending migration release requires recover" if has_pending else "no migration release to recover")
        with self.adapter.quiesced():
            if has_pending:
                record = json.loads(self.journal.read_bytes())
                self.restore(record, operator_requested=True)
                return
            _, _, original = self.read_identity()
            expected = {"forward": {"base", "fallback"}, "rollback": {"target"}}[action]
            if original not in expected:
                raise ReleaseError("wrong starting release identity")
            self.verify(original)
            database_id = self.adapter.database_id()
            schema = self.adapter.schema(database_id)
            if schema != (self.previous[:4] if original == "base" else self.forward[:4]):
                raise ReleaseError("starting identity and schema do not agree")
            destination = "target" if action == "forward" else "fallback"
            if action == "rollback" and self.adapter.recovery_side(schema, operator_requested=True) != destination:
                raise ReleaseError("rollback destination is not approved")
            current = self.adapter.plan_migration(self.artifacts.files[destination], database_id)
            if current != ([("bookings", self.forward, False)] if original == "base" else []):
                raise ReleaseError("the migration plan is not the explicitly approved forward step")
            backup = self.adapter.verify_backup(self, original)
            record = {"plan_sha256": self.plan_sha, "database_id": database_id, "backup": backup}
            if self.plan.get("manifest_sha256"):
                record["writer_fence"] = self.adapter.proof()
            replace(self.journal, json_bytes(record), 0o600)
            try:
                self.set_source(destination)
                self.adapter.checkpoint("before-migration")
                if original == "base":
                    self.adapter.migrate(database_id)
                self.adapter.checkpoint("after-migration")
                self.complete(destination, database_id)
            except Exception:
                self.restore(record)
                raise

    def restore(self, record, *, operator_requested=False):
        if record.get("plan_sha256") != self.plan_sha or not record.get("backup"):
            raise ReleaseError("recovery requires the original migration plan and backup receipt")
        if self.plan.get("manifest_sha256") and record.get("writer_fence") != self.adapter.proof():
            raise ReleaseError("recovery requires the original retained writer fence")
        self.read_identity()
        self.verify("base", partial=True)
        database_id = record["database_id"]
        side = self.adapter.recovery_side(self.adapter.schema(database_id), operator_requested=operator_requested)
        if self.adapter.plan_migration(self.artifacts.files[side], database_id):
            raise ReleaseError("recovery source has unexpected pending migrations")
        self.set_source(side)
        self.complete(side, database_id)


class MigrationReleaseRunner:
    """Compose the verified release transaction and its retained admission control."""

    def __init__(self, artifacts, manifest, runtime, writer, *, failure_scope=None):
        self.runtime, self.writer = runtime, writer
        self.adapter = OperationalAdapter(manifest, runtime, writer, failure_scope=failure_scope)
        self.transaction = MigrationTransaction(artifacts, self.adapter)
        if writer.journal != self.transaction.journal:
            raise ReleaseError("writer fence and release runner must share the original journal")

    def run(self, action):
        self.transaction.run(action)

    def destination(self):
        tx = self.transaction
        current = json.loads(tx.identity.read_bytes())
        _, _, side = tx.read_identity()
        tx.verify(side)
        database_id = self.runtime.database_id()
        schema = self.runtime.schema(database_id)
        if (current.get("artifact_sha256") != tx.plan_sha or current.get("schema") != schema
                or schema != (tx.previous if side == "base" else tx.forward)[:4]):
            raise ReleaseError("completed release identity, artifacts and schema do not agree")
        return {"side": side, "database_id": database_id}

    def reopen(self, lease, *, authorized, verify_private_health):
        self.writer.reopen(lease, authorized=authorized, verify_destination=self.destination,
                           verify_private_health=verify_private_health)


class SQLiteMigrationState:
    """Read the real migration record and column together under a SQLite writer probe."""

    def __init__(self, database, previous=OLD, forward=NEW):
        self.database = Path(database)
        self.previous = previous
        self.forward = forward

    def database_id(self):
        info = self.database.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ReleaseError("release requires an independent SQLite database")
        return [info.st_dev, info.st_ino]

    def schema(self, expected_identity):
        if self.database_id() != expected_identity:
            raise ReleaseError("SQLite file identity changed; manual reconciliation required")
        try:
            with closing(sqlite3.connect(self.database.as_uri() + "?mode=rw", uri=True, timeout=0)) as db:
                db.execute("BEGIN IMMEDIATE")
                applied = {row[0] for row in db.execute(
                    "SELECT name FROM django_migrations WHERE app = ?", ("bookings",),
                )}
                columns = {row[1] for row in db.execute(f"PRAGMA table_info({BOOKING_TABLE})")}
                db.rollback()
        except sqlite3.Error as error:
            raise ReleaseError("SQLite is busy or its migration state is unreadable") from error
        if self.previous not in applied or not columns or ((self.forward in applied) != ("reviewed_quote" in columns)):
            raise ReleaseError("SQLite migration history and quote column disagree")
        return (self.forward if self.forward in applied else self.previous)[:4]


@contextmanager
def exclusive_writer_gate(path):
    """Hold the gate used by every synthetic writer for the whole transaction."""
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            raise ReleaseError("writer gate is not an operator-owned independent file")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ReleaseError("writers are not quiesced") from error
        # Children that can touch SQLite must share this lease if the parent exits.
        yield fd
    finally:
        os.close(fd)
