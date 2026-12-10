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


BASE = "d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942"
CANDIDATE = "0546fb05a024019cbedfdd32255d747548bac6c5"
FALLBACK = "fd7c33552baf0c42c44aec2e5e0270cf1c66afbd"
OLD = "0033_sitesettings_homepage_featured_stay"
NEW = "0034_reviewed_quote"
MIGRATION = f"bookings/migrations/{NEW}.py"
BOOKING_TABLE = "bookings_bookinginquiry"
SIDES = ("base", "target", "fallback")


class ReleaseArtifacts:
    """Resolve each immutable tree once; the recovery journal pins all three."""

    def __init__(self, root):
        self.files = {}
        self.plan = {"mode": "migration-rehearsal", "migration": ["bookings", OLD, NEW]}
        for side, commit in zip(SIDES, (BASE, CANDIDATE, FALLBACK), strict=True):
            tree = git(root, "rev-parse", f"{commit}:airbnb_agent").decode().strip()
            files = {name.removeprefix("airbnb_agent/"): payload for name, payload in read_app(root, commit).items()}
            self.files[side] = files
            self.plan.update({
                f"{side}_sha": commit, f"{side}_tag": f"rehearsal/{side}",
                f"{side}_tree": tree, side: {name: [digest(data), mode] for name, (data, mode) in files.items()},
            })
        baseline, target, fallback = (self.files[side] for side in SIDES)
        if MIGRATION in baseline or target.get(MIGRATION) is None or target[MIGRATION] != fallback.get(MIGRATION):
            raise ReleaseError("pinned migration files do not agree")
        for files in (target, fallback):
            delta = {name for name in baseline.keys() | files.keys() if baseline.get(name) != files.get(name)}
            if {name for name in delta if name.startswith("bookings/migrations/")} != {MIGRATION}:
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
        schema = "0033" if side == "base" else "0034"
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
        remove(self.journal)

    def run_locked(self, action):
        has_pending = file_state(self.journal) is not None
        if has_pending != (action == "recover"):
            raise ReleaseError("pending migration release requires recover" if has_pending else "no migration release to recover")
        with self.adapter.quiesced():
            if has_pending:
                record = json.loads(self.journal.read_bytes())
                self.restore(record)
                return
            _, _, original = self.read_identity()
            expected = {"forward": {"base", "fallback"}, "rollback": {"target"}}[action]
            if original not in expected:
                raise ReleaseError("wrong starting release identity")
            self.verify(original)
            database_id = self.adapter.database_id()
            schema = self.adapter.schema(database_id)
            if schema != ("0033" if original == "base" else "0034"):
                raise ReleaseError("starting identity and schema do not agree")
            destination = "target" if action == "forward" else "fallback"
            current = self.adapter.plan_migration(self.artifacts.files[destination], database_id)
            if current != ([("bookings", NEW, False)] if schema == "0033" else []):
                raise ReleaseError("the migration plan is not the explicitly approved forward step")
            backup = self.adapter.verify_backup(self, original)
            record = {"plan_sha256": self.plan_sha, "database_id": database_id, "backup": backup}
            replace(self.journal, json_bytes(record), 0o600)
            try:
                self.set_source(destination)
                self.adapter.checkpoint("before-migration")
                if schema == "0033":
                    self.adapter.migrate(database_id)
                self.adapter.checkpoint("after-migration")
                self.complete(destination, database_id)
            except Exception:
                self.restore(record)
                raise

    def restore(self, record):
        if record.get("plan_sha256") != self.plan_sha or not record.get("backup"):
            raise ReleaseError("recovery requires the original migration plan and backup receipt")
        self.read_identity()
        self.verify("base", partial=True)
        database_id = record["database_id"]
        side = {"0033": "base", "0034": "fallback"}[self.adapter.schema(database_id)]
        if self.adapter.plan_migration(self.artifacts.files[side], database_id):
            raise ReleaseError("recovery source has unexpected pending migrations")
        self.set_source(side)
        self.complete(side, database_id)


class SQLiteMigrationState:
    """Read the real migration record and column together under a SQLite writer probe."""

    def __init__(self, database):
        self.database = Path(database)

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
        if OLD not in applied or not columns or ((NEW in applied) != ("reviewed_quote" in columns)):
            raise ReleaseError("SQLite migration history and quote column disagree")
        return "0034" if NEW in applied else "0033"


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
