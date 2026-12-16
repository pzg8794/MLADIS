"""Exact staged-source migration bindings; never grant writer admission."""

from dataclasses import dataclass
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import threading

from code_only_release import read_app
from code_only_runtime import (
    LocalCheckout, PRIVATE_BACKUP_DIRECTORY, STATIC_DIR, backup_directory, inspect_backup_archive,
    verify_backup_receipt,
)
from code_only_transaction import ReleaseError, decoded, digest, encoded, file_state, json_bytes, replace, safe_path
from migration_operational_contract import OperationalAdapter, REQUIRED_WRITERS
from migration_release import MigrationTransaction, NEW, OLD, SQLiteMigrationState
from migration_rehearsal_runtime import DJANGO_STAGE


TARGET = "32673b077a4477a1fc88e60935cdd3237831a718"
CALENDAR_TARGET = "ffb00efde7221329350a3297f1c090eb53bc9113"
STAGED_TARGETS = frozenset({TARGET, CALENDAR_TARGET})
SERVING = "cb1b89edb48a25a9213c45cd818cd1e5ad619a4d"
SERVING_TAG = "release/2026.12.12-3"
OWNER_APP_PATHS = frozenset({"scripts/test_signin_contracts.sh"})
EXCLUSIONS = (":(exclude)airbnb_agent/.mladis-code-only", ":(exclude)airbnb_agent/.mladis-release-identity.json",
              ":(exclude).mladis-release-backups")


def checkout_state(app):
    checkout = LocalCheckout(app)
    paths = (".", *EXCLUSIONS)
    untracked = checkout.git("ls-files", "--others", "--exclude-standard", "-z", "--", *paths)
    files = {}
    for name in untracked.decode().split("\0"):
        if not name:
            continue
        if name.startswith("airbnb_agent/") and name not in {
            "airbnb_agent/scripts/store_airbnb_agent_airbnb_password.sh",
        }:
            raise ReleaseError("unreviewed untracked application source")
        files[name] = file_state(safe_path(app.parent, name))
    return {
        "head": checkout.head(),
        "index": digest(checkout.git("ls-files", "--stage", "-z")),
        "diff": digest(checkout.git("diff", "--binary", "HEAD", "--", *paths)),
        "status": digest(checkout.git("status", "--porcelain", "-z", "--untracked-files=all", "--", *paths)),
        "untracked": files,
    }


def protected_state(app):
    state = {".env": file_state(app / ".env")}
    if state[".env"] is None or state[".env"][1] != 0o600:
        raise ReleaseError("existing private configuration is required")
    media = app / "media"
    state["media"] = None
    if media.exists() or media.is_symlink():
        if media.is_symlink() or not media.is_dir():
            raise ReleaseError("media must be a nonsymlink directory")
        state["media"] = {}
        for path in sorted(media.rglob("*")):
            if path.is_symlink():
                raise ReleaseError("media contains an alias")
            if path.is_file():
                state["media"][str(path.relative_to(media))] = file_state(path)
    return state


@dataclass(frozen=True)
class LocalBookingManifest:
    checksum: str
    writers: dict


class LocalBookingArtifacts:
    """Pin serving identity independently from already-staged application bytes."""

    def __init__(self, repository, app, target_tag, writers, *, plan=None, expected_digest=None, python=None,
                 source_sha=TARGET):
        self.app = Path(app)
        if self.app.name != "airbnb_agent" or self.app.resolve(strict=True) != self.app:
            raise ReleaseError("a nonsymlink canonical-shaped app path is required")
        if plan is not None:
            source_sha = plan.get('source_sha')
        if not isinstance(source_sha, str) or source_sha not in STAGED_TARGETS:
            raise ReleaseError('an exact supported staged-source revision is required')
        self.source_files = {name.removeprefix("airbnb_agent/"): value for name, value in read_app(repository, source_sha).items()}
        self.files = {"base": self.source_files, "target": self.source_files}
        if plan is None:
            if (set(writers) != REQUIRED_WRITERS or not all(isinstance(v, str) and v.strip() for v in writers.values())
                    or len(set(writers.values())) != len(writers)):
                raise ReleaseError("complete distinct writer inventory is required")
            if not target_tag or target_tag == SERVING_TAG:
                raise ReleaseError("a distinct destination identity is required")
            observed = {}
            for name, (content, mode) in self.source_files.items():
                current = file_state(safe_path(self.app, name))
                if current is None or current[1] not in {mode, mode & ~0o077}:
                    raise ReleaseError("staged source missing or permissions not review-compatible: " + name)
                if name not in OWNER_APP_PATHS and current[0] != digest(content):
                    raise ReleaseError("staged source differs from exact reviewed target: " + name)
                observed[name] = current
            identity = self.app / MigrationTransaction.IDENTITY
            initial = file_state(identity)
            if initial is None or initial[1] != 0o600:
                raise ReleaseError("private starting identity is required")
            value = json.loads(identity.read_bytes())
            if value.get("commit_sha") != SERVING or value.get("release") != SERVING_TAG:
                raise ReleaseError("unexpected serving identity")
            plan = {
                "mode": "local-staged-booking-32673-v1", "migration": ["bookings", OLD, NEW],
                "app": str(self.app), "database_id": SQLiteMigrationState(self.app / 'db.sqlite3').database_id(),
                "python": str(Path(python or sys.executable).absolute()),
                "python_target": str(Path(python or sys.executable).resolve(strict=True)),
                "python_state": file_state(Path(python or sys.executable).resolve(strict=True)),
                "source_sha": source_sha, "base_sha": SERVING, "base_tag": SERVING_TAG,
                "target_sha": source_sha, "target_tag": target_tag, "writers": dict(writers),
                "base": observed, "target": observed, "checkout": checkout_state(self.app),
                "protected": protected_state(self.app), "starting_identity": [encoded(identity.read_bytes()), initial[1]],
            }
            plan["manifest_sha256"] = digest(json_bytes(plan))
        if plan is not None and expected_digest is not None and digest(json_bytes(plan)) != expected_digest:
            raise ReleaseError("original approved local binding digest changed")
        if (plan.get("mode") != "local-staged-booking-32673-v1" or plan.get("source_sha") != source_sha
                or plan.get("app") != str(self.app)
                or plan.get("target_sha") != source_sha or plan.get("base_sha") != SERVING
                or plan.get("migration") != ["bookings", OLD, NEW]
                or set(plan.get("base", {})) != set(self.source_files) or plan.get("base") != plan.get("target")):
            raise ReleaseError("unsupported local binding plan")
        unsigned = {key: value for key, value in plan.items() if key != "manifest_sha256"}
        if digest(json_bytes(unsigned)) != plan.get("manifest_sha256"):
            raise ReleaseError("local manifest digest mismatch")
        for name, (content, mode) in self.source_files.items():
            actual = plan["target"][name]
            if (actual[1] not in {mode, mode & ~0o077}
                    or name not in OWNER_APP_PATHS and actual[0] != digest(content)):
                raise ReleaseError("local binding contains an unreviewed source override")
        self.plan = plan
        self.manifest = LocalBookingManifest(plan["manifest_sha256"], plan["writers"])

    def verify(self):
        unsigned = {key: value for key, value in self.plan.items() if key != 'manifest_sha256'}
        if digest(json_bytes(unsigned)) != self.manifest.checksum:
            raise ReleaseError('original local plan changed')
        interpreter = Path(self.plan['python']).resolve(strict=True)
        if str(interpreter) != self.plan['python_target'] or file_state(interpreter) != self.plan['python_state']:
            raise ReleaseError('approved interpreter identity changed')
        if SQLiteMigrationState(self.app / 'db.sqlite3').database_id() != self.plan['database_id']:
            raise ReleaseError('original database inode changed')
        for name, expected in self.plan["target"].items():
            if file_state(safe_path(self.app, name)) != expected:
                raise ReleaseError("staged source or owner mode changed: " + name)
        if checkout_state(self.app) != self.plan["checkout"]:
            raise ReleaseError("owner checkout/index/HEAD changed")
        if protected_state(self.app) != self.plan["protected"]:
            raise ReleaseError("protected configuration or media changed")
        identity = self.app / MigrationTransaction.IDENTITY
        observed_identity = file_state(identity)
        if observed_identity is None or [encoded(identity.read_bytes()), observed_identity[1]] != self.plan['starting_identity']:
            raise ReleaseError('original serving identity changed')

    def save(self, path):
        replace(Path(path), json_bytes(self.plan), 0o600)

    @classmethod
    def load(cls, repository, app, path, expected_digest):
        path = Path(path)
        if (not isinstance(expected_digest, str) or not re.fullmatch(r'[a-f0-9]{64}', expected_digest)
                or path.parent != Path(app) / '.mladis-code-only' or path.resolve(strict=True) != path
                or stat.S_IMODE(path.parent.stat().st_mode) != 0o700):
            raise ReleaseError('exact approved digest and original private binding location are required')
        observed = file_state(path)
        if observed is None or observed[1] != 0o600:
            raise ReleaseError("original private local binding is required")
        return cls(repository, app, None, None, plan=json.loads(path.read_bytes()), expected_digest=expected_digest)


READINESS = """
import socket, sys
from pathlib import Path
def offline(*args, **kwargs):
    raise RuntimeError('private readiness cannot contact a provider')
socket.socket.connect = socket.socket.connect_ex = socket.getaddrinfo = offline
from django.conf import settings
app = Path.cwd()
database = Path(sys.argv[1])
config = settings.DATABASES['default']
if config['ENGINE'] != 'django.db.backends.sqlite3' or Path(config['NAME']) != app / 'db.sqlite3':
    raise SystemExit('unexpected private database binding')
config.update(NAME=database.as_uri() + '?mode=ro', OPTIONS={'uri': True})
import django
django.setup()
from django.db import connection, OperationalError
from django.test import Client
client = Client(HTTP_HOST='localhost', HTTP_DNT='1', HTTP_SEC_GPC='1', HTTP_COOKIE='mladis_analytics_consent=denied')
for path in ('/healthz', '/', '/accounts/login/'):
    response = client.get(path)
    if response.status_code != 200 or path == '/healthz' and response.content != b'ok':
        raise SystemExit('private Django readiness failed')
try:
    with connection.cursor() as cursor:
        cursor.execute('CREATE TABLE forbidden_readiness_write (id INTEGER)')
except OperationalError as error:
    if 'readonly' not in str(error).lower():
        raise
else:
    raise SystemExit('private readiness was unexpectedly writable')
print('READONLY_DJANGO_READY')
"""


class LocalBookingRuntime(SQLiteMigrationState):
    """Real offline Django migration/collection/readiness, not normal writer startup."""

    def __init__(self, artifacts, python):
        self.artifacts, self.app = artifacts, artifacts.app
        self.python = str(python)
        if self.python != artifacts.plan['python']:
            raise ReleaseError('runtime must use the exact pinned interpreter invocation')
        super().__init__(self.app / "db.sqlite3")
        self.guard = lambda: (_ for _ in ()).throw(ReleaseError("maintenance adapter is not bound"))
        self.prepared = False

    @contextmanager
    def quiesced(self):
        # Admission is owned by the qualified injected writer, not by a flock here.
        yield

    def check(self):
        self.guard()
        self.artifacts.verify()

    def spawn(self, operation, *, code=DJANGO_STAGE):
        self.check()
        environment = {
            "PATH": "/usr/bin:/bin", "HOME": str(self.app.parent), "TMPDIR": str(self.app.parent),
            "DJANGO_SETTINGS_MODULE": "config.settings", "ALLOWED_HOSTS": "localhost", "DEBUG": "False",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend", "SECRET_KEY": "private-readiness-not-a-session-issuer",
            "OPENAI_API_KEY": "", "STRIPE_SECRET_KEY": "", "PAYPAL_CLIENT_ID": "", "PAYPAL_CLIENT_SECRET": "",
            "MLADIS_DATASTORE_ROOT": "", "MLADIS_DATASTORE_LIVE_SYNC_DRIVE": "False",
        }
        arguments = [operation, str(self.database), STATIC_DIR] if code == DJANGO_STAGE else [str(self.database)]
        outcome = subprocess.run([self.python, "-Bs", "-c", code, *arguments], cwd=self.app,
                                 env=environment, capture_output=True, text=True, timeout=90)
        if outcome.returncode:
            raise ReleaseError("private Django " + operation + " failed; admission remains closed")
        self.check()
        return outcome.stdout

    def plan_migration(self, files, database_id):
        self.check()
        if self.database_id() != database_id:
            raise ReleaseError("database identity changed before migration planning")
        return [tuple(row) for row in json.loads(self.spawn("plan"))]

    def verify_backup(self, tx, side):
        self.check()
        if threading.active_count() != 1 or threading.current_thread() is not threading.main_thread():
            raise ReleaseError('backup capture requires the single-threaded release coordinator')
        parent = self.app.parent / PRIVATE_BACKUP_DIRECTORY
        parent.mkdir(mode=0o700, exist_ok=True)
        with backup_directory(self.app, parent / 'capture-parent-check.json') as (parent_fd, _):
            capture_name = 'capture-' + secrets.token_hex(16)
            os.mkdir(capture_name, 0o700, dir_fd=parent_fd)
        directory = parent / capture_name
        # Validate privacy before creating any archive, then retain the verified directory fd.
        with backup_directory(self.app, directory / 'local-booking-receipt.json') as (directory_fd, strict):
            if not strict:
                raise ReleaseError('local migration requires the private backup directory')
            before = set(directory.glob("mladis-runtime-*.tar.gz"))
            helper = self.app / "scripts/backup_runtime_state.sh"
            # fchdir is portable to macOS; /dev/fd/N/child traversal is not.
            result = subprocess.run(["/bin/bash", str(helper), '.'],
                                    env={"PATH": "/usr/bin:/bin", "PYTHON_BIN": self.python,
                                         "PYTHONDONTWRITEBYTECODE": "1",
                                         "TMPDIR": str(tx.state), "COPYFILE_DISABLE": "1"},
                                    capture_output=True, timeout=60, umask=0o077, pass_fds=(directory_fd,),
                                    preexec_fn=lambda: os.fchdir(directory_fd))
        after = set(directory.glob("mladis-runtime-*.tar.gz"))
        if result.returncode or len(after - before) != 1:
            raise ReleaseError("fresh private maintenance backup was not created")
        archive = (after - before).pop()
        source_head = self.artifacts.plan["checkout"]["head"][0]
        tag = self.artifacts.plan[side + "_tag"]
        receipt = inspect_backup_archive(self.app, archive, source_head, tag, tx.state)
        path = directory / "local-booking-receipt.json"
        replace(path, json_bytes(receipt), 0o600)
        self.check()
        return {"path": str(path), "receipt": receipt}

    def retained_backup(self, tx, record):
        self.check()
        captured = record["backup"]
        receipt = captured["receipt"]
        actual = verify_backup_receipt(self.app, captured["path"], receipt["starting_sha"], receipt["starting_tag"], tx.state,
                                       retained_receipt=receipt)
        if actual != receipt:
            raise ReleaseError("original maintenance backup changed")

    def migrate(self, database_id):
        self.check()
        if self.schema(database_id) != "0033":
            raise ReleaseError("only the exact forward 0034 migration is permitted")
        self.spawn("migrate")

    def prepare(self, side, files):
        self.spawn("prepare")
        for kind in ("js", "css"):
            source = f"bookings/static/{STATIC_DIR}/app.{kind}"
            collected = self.app / "staticfiles" / STATIC_DIR / f"app.{kind}"
            if digest(collected.read_bytes()) != files[source][0]:
                raise ReleaseError("collected bundle does not match the approved pair")
        self.prepared = True

    def activate(self, side):
        self.check()
        if side != "target" or not self.prepared:
            raise ReleaseError("only the prepared exact target may reach private readiness")

    def health(self, side):
        if side != "target" or "READONLY_DJANGO_READY" not in self.spawn("readiness", code=READINESS):
            raise ReleaseError("private read-only readiness failed")

    def checkpoint(self, _label):
        self.check()


class LocalBookingTransaction(MigrationTransaction):
    IDENTITY_SIDES = ("base",)

    def verify(self, side, *, partial=False):
        if side not in {'base', 'target'}:
            raise ReleaseError("no compatible fallback application is approved")
        self.adapter.check_writers()
        self.artifacts.verify()

    def read_identity(self):
        result = super().read_identity()
        if result[1] != 0o600:
            raise ReleaseError("serving identity permissions changed")
        if result[2] == "base" and list(result[:2]) != self.plan["starting_identity"]:
            raise ReleaseError("starting serving identity bytes or mode changed")
        return result

    def complete(self, side, database_id):
        if side != 'target' or self.adapter.schema(database_id) != '0034':
            raise ReleaseError('only the migrated target can reach private readiness')
        self.adapter.prepare(side, self.plan[side])
        self.adapter.activate(side)
        self.adapter.health(side)
        self.verify(side)
        if self.adapter.schema(database_id) != '0034':
            raise ReleaseError('database changed during private readiness')
        self.adapter.checkpoint('before-readiness-record')
        self.read_identity()
        self.adapter.check_writers()
        replace(self.state / 'local-ready.json', json_bytes({
            'status': 'PRIVATE_READY_SERVING_NOT_VERIFIED', 'target_sha': self.plan['target_sha'],
            'schema': '0034', 'plan_sha256': self.plan_sha,
            'database_id': database_id, 'writer_fence': self.adapter.proof(),
        }), 0o600)
        self.adapter.checkpoint('readiness-written')
        # Normal activation must verify its real process/bundle before finalizing this journal.

    def set_source(self, side):
        # Source is already staged. Never replace owner bytes, Git refs or modes.
        self.verify(side)

    def run(self, action):
        if action == "rollback":
            raise ReleaseError("no schema-compatible rollback is approved; use explicit target recovery")
        super().run(action)

    def restore(self, record, *, operator_requested=False):
        if not operator_requested:
            raise ReleaseError("migration failed; retain journal and fence for explicit target recovery")
        if (set(record) != {"plan_sha256", "database_id", "backup", "writer_fence"}
                or record["plan_sha256"] != self.plan_sha or record["writer_fence"] != self.adapter.proof()):
            raise ReleaseError("recovery requires the exact original plan, journal and writer lease")
        self.read_identity()
        self.verify("target")
        self.adapter.retained_backup(self, record)
        database_id = record["database_id"]
        schema = self.adapter.schema(database_id)
        pending = self.adapter.plan_migration(self.artifacts.files["target"], database_id)
        if schema == "0033":
            if pending != [("bookings", NEW, False)]:
                raise ReleaseError("recovery migration plan changed")
            self.adapter.migrate(database_id)
        elif schema != "0034" or pending:
            raise ReleaseError("recovery schema is not the approved target")
        self.adapter.checkpoint("recovery-ready")
        self.complete("target", database_id)


class LocalBookingBinding:
    """Compose existing transaction/lease semantics without inventing native control."""

    def __init__(self, artifacts, runtime, writer):
        if (runtime.artifacts is not artifacts or runtime.app != artifacts.app
                or runtime.database != artifacts.app / 'db.sqlite3'):
            raise ReleaseError('runtime, source and database must share the exact local binding')
        qualification = getattr(writer, "validate_local_binding", None)
        if qualification is None:
            raise ReleaseError("qualified native local writer control is required; no simulated fallback")
        qualification(artifacts.app, artifacts.manifest.checksum)
        self.adapter = OperationalAdapter(artifacts.manifest, runtime, writer)
        runtime.guard = self.adapter.check_writers
        self.transaction = LocalBookingTransaction(artifacts, self.adapter)
        if writer.journal != self.transaction.journal:
            raise ReleaseError("writer lease and local migration must bind the same journal")

    def run(self, action):
        self.transaction.run(action)
