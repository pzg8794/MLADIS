"""Offline Django adapter for disposable migration fixtures, never a live service."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from code_only_runtime import STATIC_DIR, verify_backup_receipt
from code_only_transaction import ReleaseError, digest, file_state
from migration_release import NEW, SQLiteMigrationState, exclusive_writer_gate


DJANGO_STAGE = """
import json
from importlib.metadata import version
from pathlib import Path
import socket
import sys
from pip._vendor.packaging.requirements import Requirement

def offline(*args, **kwargs):
    raise RuntimeError("fixture cannot contact the network")

socket.socket.connect = socket.socket.connect_ex = socket.getaddrinfo = offline
from django.conf import settings
from django.core.management import call_command

app = Path.cwd()
operation, name, static_dir = sys.argv[1:]
database = Path(name)
config = settings.DATABASES["default"]
if set(settings.DATABASES) != {"default"} or config["ENGINE"] != "django.db.backends.sqlite3":
    raise SystemExit("not an isolated SQLite configuration")
if Path(config["NAME"]) != app / "db.sqlite3" or config.get("OPTIONS"):
    raise SystemExit("unexpected database configuration")
if operation == "plan":
    config.update(NAME=database.as_uri() + "?mode=ro", OPTIONS={"uri": True})
else:
    config.update(NAME=database, OPTIONS={"transaction_mode": "IMMEDIATE", "timeout": 0})
if Path(settings.STATIC_ROOT) != app / "staticfiles":
    raise SystemExit("unexpected static configuration")
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client

if operation == "seed":
    call_command("migrate", interactive=False, verbosity=0)
elif operation == "migrate":
    call_command("migrate", "bookings", "0034_reviewed_quote", interactive=False, verbosity=0)
elif operation in {"plan", "prepare"}:
    executor = MigrationExecutor(connection)
    executor.loader.check_consistent_history(connection)
    graph = executor.loader.graph
    applied = set(executor.loader.applied_migrations)
    if applied - set(graph.nodes):
        raise SystemExit("unexpected applied migrations")
    pending = [(m.app_label, m.name, backwards) for m, backwards in executor.migration_plan(graph.leaf_nodes())]
    if operation == "plan":
        for line in (app / "requirements.txt").read_text().splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                req = Requirement(line)
                if not req.specifier.contains(version(req.name), prereleases=True):
                    raise SystemExit("fixture dependencies do not match requirements")
        print(json.dumps(pending))
    else:
        if pending:
            raise SystemExit("application still has outstanding migrations")
        call_command("check", verbosity=0)
        call_command("makemigrations", check=True, dry_run=True, verbosity=0)
        call_command("collectstatic", interactive=False, verbosity=0)
elif operation == "health":
    from django.contrib.staticfiles.storage import staticfiles_storage
    from django.contrib.auth import get_user_model
    from django.urls import reverse
    from bookings.models import BookingInquiry
    client = Client(HTTP_DNT="1", HTTP_SEC_GPC="1", HTTP_HOST="localhost")
    response = client.get("/healthz")
    if (response.status_code, response.content) != (200, b"ok") or client.get("/").status_code != 200:
        raise SystemExit("fixture health or home failed")
    for name in ("app.js", "app.css"):
        if not staticfiles_storage.exists(f"{static_dir}/{name}"):
            raise SystemExit("committed bundle missing from collected static")
    if any(field.name == "reviewed_quote" for field in BookingInquiry._meta.get_fields()):
        staff = get_user_model().objects.get(username="fixture-staff")
        client.force_login(staff)
        response = client.get(reverse("bookings:ops-deposits-api"))
        if response.status_code != 200:
            raise SystemExit("staff deposits failed")
        for row in response.json()["rows"]:
            if row["actions"]["can_approve"] or row["actions"]["can_release"] or row["receipt"]["can_generate"]:
                raise SystemExit("unsupported financial action became available")
        for inquiry in BookingInquiry.objects.all():
            if inquiry.reviewed_quote and client.get(reverse("bookings:reviewed-quote", args=[inquiry.pk])).status_code != 200:
                raise SystemExit("reviewed quote is not available to its owner")
else:
    raise SystemExit("unsupported rehearsal operation")
"""


class RehearsalRuntime(SQLiteMigrationState):
    def __init__(self, scratch, app, capture, *, interrupt=None, failure=None):
        if app != Path(scratch).resolve() / "airbnb_agent" or app.resolve() != app:
            raise ReleaseError("the rehearsal runtime must be the fixture app")
        super().__init__(app / "db.sqlite3")
        self.app = app
        self.scratch = Path(scratch)
        self.capture = capture
        self.interrupt = interrupt
        self.failure = failure
        self.active = None
        self.writer_fd = None

    def spawn(self, operation, *, source=None, code=DJANGO_STAGE, extra=()):
        env = {
            "PATH": "/usr/bin:/bin", "HOME": str(self.scratch), "TMPDIR": str(self.scratch),
            "DJANGO_SETTINGS_MODULE": "config.settings", "ALLOWED_HOSTS": "localhost",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend", "SECRET_KEY": "rehearsal-fixture-only",
            "DEBUG": "False" if operation == "health" else "True",
        }
        outcome = subprocess.run(
            [sys.executable, "-Bs", "-c", code, operation, str(self.database), STATIC_DIR, *extra],
            cwd=source or self.app, env=env, capture_output=True, text=True, timeout=60,
            pass_fds=() if self.writer_fd is None else (self.writer_fd,),
        )
        if outcome.returncode:
            diagnostic = outcome.stderr.strip().splitlines()
            raise ReleaseError(f"isolated Django {operation} failed: {diagnostic[-1] if diagnostic else 'no diagnostic'}")
        return outcome.stdout

    @contextmanager
    def quiesced(self):
        with exclusive_writer_gate(self.scratch / "writers.lock") as fd:
            self.writer_fd = fd
            try:
                yield
            finally:
                self.writer_fd = None

    def plan_migration(self, files, database_id):
        if self.database_id() != database_id:
            raise ReleaseError("fixture database changed before planning")
        with tempfile.TemporaryDirectory(prefix="preflight-", dir=self.scratch) as staging:
            source = Path(staging)
            for name, (content, mode) in files.items():
                target = source / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                target.chmod(mode)
            return [tuple(migration) for migration in json.loads(self.spawn("plan", source=source))]

    def verify_backup(self, tx, side):
        return verify_backup_receipt(self.app, self.capture, tx.plan[f"{side}_sha"], tx.plan[f"{side}_tag"], tx.state)

    def recovery_side(self, schema, *, operator_requested=False):
        return {"0033": "base", "0034": "fallback"}[schema]

    def migrate(self, database_id):
        if self.writer_fd is None or self.schema(database_id) != "0033":
            raise ReleaseError(f"only the forward {NEW} migration is supported")
        self.spawn("migrate")

    def prepare(self, side, files):
        if side == "target" and self.failure == "static":
            raise ReleaseError("injected static collection failure")
        self.spawn("prepare")
        for kind in ("js", "css"):
            source = f"bookings/static/{STATIC_DIR}/app.{kind}"
            collected = self.app / "staticfiles" / STATIC_DIR / f"app.{kind}"
            if file_state(self.app / source) != files[source] or digest(collected.read_bytes()) != files[source][0]:
                # WhiteNoise rewrites CSS image references only in the hashed copy.
                raise ReleaseError("collected bundle differs from the pinned application")

    def activate(self, side):
        self.active = side  # Deliberately no runtime/service command.

    def health(self, side):
        if self.active != side or self.failure == f"{side}-health":
            raise ReleaseError("fixture activation failed health")
        self.spawn("health")

    def checkpoint(self, label):
        if self.interrupt == label:
            os._exit(85)
