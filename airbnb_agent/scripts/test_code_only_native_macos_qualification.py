"""Disposable native macOS evidence only; never a serving-environment adapter."""

from contextlib import closing, contextmanager
import errno
import fcntl
import hmac
import importlib.util
import io
import json
import os
from pathlib import Path
from datetime import datetime, timezone
import plistlib
import secrets
import select
import shutil
import signal
import socket
import sqlite3
import stat
import subprocess
import sys
import sysconfig
import tempfile
import tarfile
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest import mock

from code_only_release import ROOT, read_app
from code_only_runtime import FencedRuntime, FencedSystemd, Runtime, verify_backup_receipt
from code_only_native_private import NativeBinding, NativeMaintenanceAuthority, NativePrivateRuntime
from code_only_transaction import (
    AGENT_PROMPT_BASE, AGENT_PROMPT_BASE_TAG, RATINGS_RESTORATION_PROFILE,
    RATINGS_RESTORATION_REVIEWED, RATINGS_RUNTIME_PATHS, RATINGS_PROFILES, ReleaseError, Transaction,
    FenceLost, decoded, digest, encoded, file_state, json_bytes, replace,
)
from test_code_only_release import backup_fixture


def disk(*args, check=True):
    return subprocess.run(["/usr/bin/hdiutil", *map(str, args)], capture_output=True,
                          check=check, timeout=35)


def dataset(mount):
    expected = (mount / "db.sqlite3", mount / "media/fixture.txt")
    if any(path.resolve(strict=True) != path or path.stat().st_dev != mount.stat().st_dev
           for path in expected):
        raise ReleaseError("fixture dataset binding changed")
    return [file_state(path) for path in expected]


def binding(root):
    mount, image = root / "mount", root / "data.dmg"
    devices = plistlib.loads(disk("info", "-plist").stdout)["images"]
    matches = [entity["dev-entry"] for item in devices if item.get("image-path") == str(image)
               for entity in item["system-entities"] if entity.get("mount-point") == str(mount)]
    if (len(matches) != 1 or mount.resolve(strict=True) != mount
            or mount.stat().st_dev == root.stat().st_dev
            or not os.statvfs(mount).f_flag & os.ST_RDONLY):
        raise ReleaseError("original read-only fixture attachment not retained")
    st = image.lstat()
    return [matches[0], mount.stat().st_dev, st.st_dev, st.st_ino, dataset(mount)]


def signed(root, name, value=None):
    path = root / name
    key = (root / "fixture-key").read_bytes()
    if value is not None:
        replace(path, json_bytes([value, hmac.digest(key, json_bytes(value), "sha256").hex()]), 0o600)
        return value
    value, mac = json.loads(path.read_bytes())
    if not hmac.compare_digest(mac, hmac.digest(key, json_bytes(value), "sha256").hex()):
        raise ReleaseError("fixture evidence authentication failed")
    return value


def exact_plan(app):
    snapshots = {side: {name.removeprefix("airbnb_agent/"): item for name, item in read_app(ROOT, sha).items()}
                 for side, sha in (("base", AGENT_PROMPT_BASE), ("target", RATINGS_RESTORATION_REVIEWED))}
    for name, (content, mode) in snapshots["base"].items():
        path = app / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        replace(path, content, {0o644: 0o600, 0o755: 0o700}[mode])
    return {
        "base_sha": AGENT_PROMPT_BASE, "base_tag": AGENT_PROMPT_BASE_TAG,
        "target_sha": RATINGS_RESTORATION_REVIEWED, "reviewed_sha": RATINGS_RESTORATION_REVIEWED,
        "target_tag": "fixture/native-ratings", "profile": RATINGS_RESTORATION_PROFILE,
        **{side: {name: [digest(content), mode] for name, (content, mode) in files.items()}
           for side, files in snapshots.items()},
        "delta": {name: [encoded(snapshots[side][name][0]) for side in ("base", "target")]
                  for name in RATINGS_RUNTIME_PATHS},
    }


def fixture_env(root, *, readonly=True):
    return {"PATH": "/usr/bin:/bin", "HOME": str(root), "TMPDIR": str(root), "LC_ALL": "C",
            "SECRET_KEY": "native-isolated-fixture-not-a-credential", "DEBUG": "True",
            "PYTHONPATH": str(root), "DJANGO_SETTINGS_MODULE": "fixture_settings",
            "FIXTURE_MOUNT": str(root / "mount"), "FIXTURE_MODE": "ro" if readonly else "rwc"}


def fixture_checkout(root, plan):
    # Disposable object-backed fixture, not a clone or an additional worktree.
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    objects = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-path", "objects"],
                             check=True, capture_output=True, text=True).stdout.strip()
    alternate = root / ".git/objects/info/alternates"
    replace(alternate, (objects + "\n").encode(), 0o600)
    for args in (("read-tree", plan["base_sha"]),
                 ("update-ref", "refs/heads/fixture-owner", plan["base_sha"]),
                 ("symbolic-ref", "HEAD", "refs/heads/fixture-owner")):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
    for name in RATINGS_PROFILES[plan["profile"]][2]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(["git", "-C", str(ROOT), "show", f"{plan['base_sha']}:{name}"], capture_output=True)
        if result.returncode == 0:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            replace(path, result.stdout, 0o600)


class FixtureAuthority(NativeMaintenanceAuthority):
    """Same-UID disposable authority; not proof of administrator separation."""

    def __init__(self, root, plan, *, django_probe=False):
        self.root, self.plan, self.django_probe = root, plan, django_probe
        self.lease_file = root / "fenced-release.json"
        self.probe = None
        self.paths = NativeBinding(
            root / "airbnb_agent", root / "mount/db.sqlite3", root / "mount/media",
            root, root / "fixture.env", root / "fixture_split_settings.py",
            Path(sys.executable).resolve(), Path(sysconfig.get_paths()["purelib"]).resolve(),
            root / "backups", root / "backups/receipt.json", root / "stages",
        )

    @contextmanager
    def hold(self):
        with (self.root / "authority.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def verify_closed(self):
        if (signed(self.root, "closed.json") != [digest(json_bytes(self.plan)), binding(self.root)]
                or (self.root / "reopened").exists()):
            raise FenceLost("fixture maintenance boundary not retained")

    def verify_binding(self, paths):
        if paths != self.paths:
            raise FenceLost("unexpected explicit fixture binding")
        self.verify_closed()
        if not self.root.name.startswith("native-") or not self.root.is_relative_to(Path(tempfile.gettempdir()).resolve()):
            raise FenceLost("disposable native fixture required")
        paths.context()

    def boot_identity(self):
        return "disposable-native-epoch"

    def journal_owner(self, observed):
        return observed.st_uid == os.getuid()

    def read_lease(self):
        document = signed(self.root, "lease-auth.json")
        info = self.lease_file.lstat()
        content = self.lease_file.read_bytes()
        if (stat.S_IMODE(info.st_mode) != 0o600 or info.st_uid != os.getuid()
                or info.st_nlink != 1 or json.loads(content) != document):
            raise FenceLost("fixture original lease changed")
        return (info.st_dev, info.st_ino, info.st_ctime_ns, digest(content)), document

    def prepare(self, action):
        self.verify_closed()
        if (self.paths.app / ".mladis-code-only/pending.json").exists():
            return
        document = {
            "boot": self.boot_identity(), "host": os.uname().nodename, "app": str(self.paths.app),
            "database": self.paths.frozen(), "sealed": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
            "key": secrets.token_hex(32), "action": action, "plan_sha256": digest(json_bytes(self.plan)),
            "split_binding": digest(json_bytes(self.paths.context())),
        }
        replace(self.lease_file, json_bytes(document), 0o600)
        signed(self.root, "lease-auth.json", document)
        self.backup("base" if action == "forward" else "target")

    def backup(self, side):
        # Exercise the established SQLite Backup API script against actual RO split paths.
        result = subprocess.run(
            ["/bin/bash", str(self.paths.app / "scripts/backup_runtime_state.sh")],
            cwd=self.paths.app, env={
                "PATH": "/usr/bin:/bin:/opt/homebrew/bin", "TMPDIR": str(self.root),
                "PYTHON_BIN": str(self.paths.python), "MLADIS_DB_PATH": str(self.paths.db),
                "MLADIS_MEDIA_DIR": str(self.paths.media), "MLADIS_BACKUP_DIR": str(self.paths.backups),
                "COPYFILE_DISABLE": "1",
            }, capture_output=True, text=True, timeout=40, umask=0o077,
        )
        if result.returncode:
            raise ReleaseError("existing disposable split backup script failed: " + result.stderr)
        archives = list(self.paths.backups.glob("mladis-runtime-*.tar.gz"))
        if not archives:
            raise ReleaseError("existing backup script produced no archive")
        archive = max(archives, key=lambda path: path.stat().st_mtime_ns)
        with tarfile.open(archive) as bundle:
            databases = [member for member in bundle if Path(member.name).name == "db.sqlite3" and member.isfile()]
            if len(databases) == 1:
                archived_db = bundle.extractfile(databases[0]).read()
                source_db = self.paths.db.read_bytes()
                if digest(archived_db) != digest(source_db):
                    print("disposable SQLite Backup API byte mismatch:",
                          "source=" + digest(source_db), "archive=" + digest(archived_db),
                          "header_offsets=" + repr([index for index, pair in enumerate(zip(source_db[:100], archived_db[:100]))
                                                    if pair[0] != pair[1]]), flush=True)
        replace(self.paths.receipt, json_bytes({
            "archive": archive.name, "sha256": digest(archive.read_bytes()), "bytes": archive.stat().st_size,
            "starting_sha": self.plan[side + "_sha"], "starting_tag": self.plan[side + "_tag"],
        }), 0o600)
        print("established backup_runtime_state.sh: disposable RO authoritative split paths", flush=True)

    @contextmanager
    def stage_snapshot(self, tx, side):
        self.verify_binding(self.paths)
        with tempfile.TemporaryDirectory(prefix="snapshot-", dir=self.paths.stage) as work:
            stage = Path(work)
            for name, (checksum, mode) in tx.plan[side].items():
                delta = tx.plan["delta"].get(name)
                content = decoded(delta[0 if side == "base" else 1]) if delta else (tx.app / name).read_bytes()
                if digest(content) != checksum:
                    raise FenceLost("fixture exact snapshot differs")
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                replace(path, content, {0o644: 0o600, 0o755: 0o700}[mode])
            yield stage
            self.verify_binding(self.paths)

    def compatibility_command(self, args, **kwargs):
        if not self.django_probe:
            # Synthetic orchestration coverage only, not a Django compatibility claim.
            if args[0] != str(self.paths.python) or kwargs["cwd"].parent != self.paths.stage:
                raise FenceLost("fixture compatibility invocation escaped snapshot")
            return subprocess.CompletedProcess(args, 0)
        result = subprocess.run(args, capture_output=True, **kwargs)
        if result.returncode:
            # Only this disposable fixture may expose diagnostics; no serving config is loaded.
            print("disposable compatibility returncode:", result.returncode, flush=True)
            print("disposable compatibility stdout:", result.stdout.decode(errors="replace"), flush=True)
            print("disposable compatibility stderr:", result.stderr.decode(errors="replace"), flush=True)
        else:
            print("disposable protected compatibility PASS:", "pip" if args[1] == "-IB" else "Django", flush=True)
        return result

    @contextmanager
    def private_probe(self, snapshot, side):
        with closing(socket.socket()) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            self.probe = (snapshot, listener.getsockname(), side)
            with tempfile.TemporaryFile(dir=self.root) as log:
                if self.django_probe:
                    command = [str(self.paths.python), "-Bm", "gunicorn", "config.wsgi:application",
                               "--bind", f"fd://{listener.fileno()}"]
                    env = fixture_env(self.root)
                    env["PYTHONPATH"] = os.pathsep.join((str(self.root), str(self.paths.dependencies)))
                    env["DJANGO_SETTINGS_MODULE"] = "fixture_split_settings"
                else:
                    command = [str(self.paths.python), "-Bc", SYNTHETIC_PROBE,
                               str(listener.fileno()), str(self.paths.db), str(snapshot)]
                    env = {"PATH": "/usr/bin:/bin"}
                child = subprocess.Popen(command, cwd=snapshot, env=env, pass_fds=(listener.fileno(),),
                                         stdout=log, stderr=log, start_new_session=True)
                self.child = child
                try:
                    yield f"http://127.0.0.1:{listener.getsockname()[1]}/healthz"
                finally:
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait(timeout=5)
                    except ProcessLookupError:
                        child.wait(timeout=5)
                    self.probe = None

    def verify_probe(self):
        if self.probe is None or self.child.poll() is not None:
            raise FenceLost("fixture private probe unavailable")
        self.verify_closed()


SYNTHETIC_PROBE = r"""
import json, socket, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
fd, db, snapshot = int(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as con:
            assert con.execute('SELECT value FROM fixture_guard').fetchall() == [('original',)]
        if self.path == '/healthz':
            body = b'ok'
        elif self.path == '/api/site/summary/':
            body = b'{"stays":[]}'
        elif self.path == '/':
            body = b'<script src="/static/frontend/modern-dashboard/assets/app.js"></script><link href="/static/frontend/modern-dashboard/assets/app.css">'
        elif self.path.startswith('/static/'):
            body = (snapshot / 'bookings/static' / self.path.removeprefix('/static/')).read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)
server = HTTPServer(('127.0.0.1', 0), Handler, bind_and_activate=False)
server.socket.close()
server.socket = socket.socket(fileno=fd)
server.server_address = server.socket.getsockname()
server.serve_forever()
"""


class SealedFixture(NativePrivateRuntime):
    def __init__(self, root, plan, fault=""):
        authority = FixtureAuthority(root, plan, django_probe=(root / "django-probe").exists())
        super().__init__(root / "airbnb_agent", plan, authority, authority.paths)
        self.root, self.fault = root, fault

    def after_file(self):
        self.checkpoint(self._transaction)
        if self.fault == "interrupt":
            os.kill(os.getpid(), signal.SIGKILL)
        if self.fault == "fence":
            replace(self.root / "reopened", b"lost fixture admission", 0o600)
            self.checkpoint(self._transaction)

    def health(self):
        if self.fault == "health" and self.ratings_side == "target":
            self.fault = ""
            raise ReleaseError("injected private health failure")
        result = super().health()
        print("real Django private readiness PASS" if self.supervisor.django_probe
              else "synthetic private readiness PASS", self.ratings_side, flush=True)
        return result


DENIAL = """
import errno, os, sqlite3, sys
from pathlib import Path
mount = Path(sys.argv[1])
db = mount / 'db.sqlite3'
media = mount / 'media/fixture.txt'
for label, attempt in (
    ('DB truncate', lambda: db.write_bytes(b'forbidden')),
    ('DB unlink', db.unlink),
    ('DB rename', lambda: db.rename(mount / 'other.sqlite3')),
    ('DB same-volume replace', lambda: (mount / 'replacement').replace(db)),
    ('DB cross-volume replace', lambda: (mount.parent / 'replacement').replace(db)),
    ('WAL create', lambda: (mount / 'db.sqlite3-wal').touch()),
    ('SHM create', lambda: (mount / 'db.sqlite3-shm').touch()),
    ('media truncate', lambda: media.write_bytes(b'forbidden')),
    ('media unlink', media.unlink),
    ('media parent rename', lambda: media.parent.rename(mount / 'other-media')),
    ('writable ancestor rename of mounted root', lambda: mount.rename(mount.parent / 'alias')),
):
    try:
        attempt()
    except OSError as error:
        allowed = {errno.EROFS, errno.EBUSY, errno.EPERM, errno.EACCES}
        if label == 'DB cross-volume replace':
            allowed.add(errno.EXDEV)
        assert error.errno in allowed, (label, error)
        print(f'{label}: {errno.errorcode[error.errno]}')
    else:
        raise AssertionError(label + ' unexpectedly succeeded')
with sqlite3.connect(db.as_uri() + '?mode=rw', uri=True) as con:
    try:
        con.execute("INSERT INTO fixture_guard VALUES ('forbidden')")
    except sqlite3.OperationalError as error:
        assert error.sqlite_errorcode & 255 == sqlite3.SQLITE_READONLY, error
        print('SQLite mutation: SQLITE_READONLY')
    else:
        raise AssertionError('SQLite mutation unexpectedly succeeded')
"""


@unittest.skipUnless(sys.platform == "darwin" and os.environ.get("MLADIS_TEST_NATIVE_MAINTENANCE") == "1",
                     "explicit opt-in required for disposable native macOS mounts")
class NativeRatingsMaintenanceTest(unittest.TestCase):
    def worker(self, action, fault="", code=0, expected=""):
        result = subprocess.run([sys.executable, "-B", __file__, "fixture-worker", str(self.root), action, fault],
                                capture_output=True, text=True, timeout=115)
        print(result.stdout, end="", flush=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertIn(expected, result.stderr)

    def test_exact_ratings_under_native_read_only_mount(self):
        with tempfile.TemporaryDirectory(prefix="native-", dir=os.environ.get("MLADIS_FIXTURE_PARENT")) as work:
            self.root = root = Path(work).resolve()
            self.exercise(root)

    @unittest.skipUnless(importlib.util.find_spec("django") and importlib.util.find_spec("gunicorn"),
                         "real Django private readiness requires existing dependencies; no installs")
    def test_real_django_private_readiness_integration(self):
        with tempfile.TemporaryDirectory(prefix="native-", dir=os.environ.get("MLADIS_FIXTURE_PARENT")) as work:
            self.root = root = Path(work).resolve()
            self.exercise(root, django_probe=True)

    def exercise(self, root, django_probe=False):
        mount, image, app = (root / name for name in ("mount", "data.dmg", "airbnb_agent"))
        mount.mkdir(mode=0o700)
        app.mkdir(mode=0o700)
        plan = exact_plan(app)
        fixture_checkout(root, plan)
        (root / "stages").mkdir(mode=0o700)
        (root / "backups").mkdir(mode=0o700)
        replace(root / "fixture.env", b"SECRET_KEY=native-disposable-not-a-credential\nDEBUG=True\n", 0o600)
        if django_probe:
            replace(root / "django-probe", b"fixture only", 0o600)
        replace(app / Transaction.IDENTITY, json_bytes({"release": AGENT_PROMPT_BASE_TAG,
                                                        "commit_sha": AGENT_PROMPT_BASE}), 0o600)
        replace(root / "plan.json", json_bytes(plan), 0o600)
        replace(root / "fixture-key", secrets.token_bytes(32), 0o600)
        replace(root / "fixture_settings.py", b"""from config.settings import *
SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'
MEDIA_ROOT = Path(os.environ['FIXTURE_MOUNT']) / 'media'
DATABASES['default'].update(NAME=(MEDIA_ROOT.parent / 'db.sqlite3').as_uri() + '?mode=' + os.environ['FIXTURE_MODE'], OPTIONS={'uri': True})
""", 0o600)
        replace(root / "fixture_split_settings.py", (
            "from config.settings import *\n"
            "SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'\n"
            "EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'\n"
            f"MEDIA_ROOT = Path({str(mount / 'media')!r})\n"
            "DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', "
            f"'NAME': {(mount / 'db.sqlite3').as_uri() + '?mode=ro'!r}, 'OPTIONS': {{'uri': True}}}}}}\n"
        ).encode(), 0o600)
        disk("create", "-size", "96m", "-fs", "HFS+", "-volname", "MLADIS-Native-QA", image)
        image.chmod(0o600)
        attach = ("attach", "-nobrowse", "-noautoopen", "-mountpoint", mount, image)
        disk(*attach)
        try:
            db = mount / "db.sqlite3"
            if django_probe:
                subprocess.run([sys.executable, "-B", "manage.py", "migrate", "--noinput", "--verbosity=0"],
                               cwd=app, env=fixture_env(root, readonly=False), timeout=90, check=True)
                subprocess.run([sys.executable, "-B", "manage.py", "shell", "-c",
                                "from bookings.models import SiteSettings; SiteSettings.current()"],
                               cwd=app, env=fixture_env(root, readonly=False), timeout=20, check=True)
            with closing(sqlite3.connect(db)) as connection, connection:
                connection.execute("BEGIN")
                connection.execute("CREATE TABLE fixture_guard (value TEXT)")
                connection.execute("INSERT INTO fixture_guard VALUES ('original')")
            db.chmod(0o600)
            (mount / "media").mkdir(mode=0o700)
            replace(mount / "media/fixture.txt", b"original fixture media", 0o600)
            replace(mount / "replacement", b"untrusted write candidate", 0o600)
            child = subprocess.Popen([sys.executable, "-Bc", "import sys; f=open(sys.argv[1], 'rb+'); "
                                      "print('ready', flush=True); sys.stdin.readline()", str(db)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            try:
                self.assertTrue(select.select([child.stdout], [], [], 8)[0], "fixture writer did not start")
                self.assertEqual(child.stdout.readline().strip(), "ready")
                self.assertNotEqual(disk("detach", mount, check=False).returncode, 0)
                print("unforced detach rejected admitted writable descriptor", flush=True)
            finally:
                try:
                    child.communicate("stop\n", timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.communicate(timeout=5)
            disk("detach", mount)
            disk(attach[0], "-readonly", *attach[1:])
            seal = binding(root)
            signed(root, "closed.json", [digest(json_bytes(plan)), seal])
            replace(root / "replacement", b"untrusted sibling", 0o600)
            subprocess.run([sys.executable, "-Bc", DENIAL, str(mount)], timeout=15, check=True)
            self.worker("forward", "interrupt", -signal.SIGKILL)
            pending = app / ".mladis-code-only/pending.json"
            self.assertTrue(pending.is_file())
            self.assertEqual(binding(root), seal)
            subprocess.run([sys.executable, "-Bc", DENIAL, str(mount)], timeout=15, check=True)
            self.worker("forward", code=1, expected="unfinished release")
            saved = pending.read_bytes()
            replace(pending, saved + b"\n", 0o600)
            self.worker("recover", code=1, expected="fenced transaction journal changed")
            replace(pending, saved, 0o600)
            self.worker("recover")
            self.assertFalse(pending.exists())
            self.assert_side(app, plan, "base")
            self.worker("forward", "health", 1, "injected private health failure")
            self.assertFalse(pending.exists())
            self.assert_side(app, plan, "base")
            self.worker("forward")
            self.assert_side(app, plan, "target")
            self.worker("rollback")
            self.assert_side(app, plan, "base")
            self.worker("forward", "fence", 1, "fixture maintenance boundary not retained")
            self.assertTrue(pending.is_file(), "fence loss must retain the authenticated journal")
            (root / "reopened").unlink()
            self.worker("recover")
            self.assert_side(app, plan, "base")
            self.assertEqual(binding(root), seal)
            self.assertFalse(pending.exists())
            permit = [seal, digest((app / Transaction.IDENTITY).read_bytes()), secrets.token_hex(16)]
            signed(root, "permit.json", permit)
            permit_path = root / "permit.json"
            permit_bytes = permit_path.read_bytes()
            forged = json.loads(permit_bytes)
            forged[0][-1] = "wrong maintenance epoch"
            replace(permit_path, json_bytes(forged), 0o600)
            with self.assertRaisesRegex(ReleaseError, "authentication failed"):
                signed(root, "permit.json")
            replace(permit_path, permit_bytes, 0o600)
            self.assertEqual(signed(root, "permit.json"), permit)
            # Fixture owner consumes authorization while still sealed. Live admission is not implemented.
            os.rename(root / "permit.json", root / "reopened")
            disk("detach", mount)
            with self.assertRaisesRegex(ReleaseError, "attachment not retained"):
                binding(root)
            disk(*attach)
            with self.assertRaisesRegex(ReleaseError, "attachment not retained"):
                binding(root)
            self.assertEqual(dataset(mount), seal[-1])
            with closing(sqlite3.connect(db)) as connection, connection:
                connection.execute("INSERT INTO fixture_guard VALUES ('after reopening')")
            replace(mount / "media/fixture.txt", b"new legitimate fixture media", 0o600)
            with closing(sqlite3.connect(db)) as connection:
                self.assertEqual(connection.execute("SELECT value FROM fixture_guard").fetchall(),
                                 [("original",), ("after reopening",)])
            self.assertEqual((mount / "media/fixture.txt").read_bytes(), b"new legitimate fixture media")
            self.assertFalse((root / "permit.json").exists())
            print("fresh recovery, explicit rollback and authorized fixture reopening preserved data", flush=True)
            # The same fixture owner can write the detached image. Read-only mounting is not
            # an authorization boundary against that account's raw storage/control rights.
            disk("detach", mount)
            with image.open("r+b") as backing:
                byte = backing.read(1)
                backing.seek(0)
                self.assertEqual(backing.write(byte), 1)
            print("same-UID raw backing-image write accepted after detach: actual-host HOLD", flush=True)
        finally:
            entries = plistlib.loads(disk("info", "-plist").stdout)["images"]
            for item in entries:
                if item.get("image-path") == str(image):
                    device = next(entity["dev-entry"] for entity in item["system-entities"])
                    disk("detach", device)

    def assert_side(self, app, plan, side):
        identity = app / Transaction.IDENTITY
        self.assertEqual(stat.S_IMODE(identity.stat().st_mode), 0o600)
        self.assertEqual(json.loads(identity.read_bytes())["commit_sha"], plan[f"{side}_sha"])
        for name, (checksum, mode) in plan[side].items():
            self.assertEqual(file_state(app / name), [checksum, {0o644: 0o600, 0o755: 0o700}[mode]], name)


@unittest.skipUnless(sys.platform == "darwin" and os.environ.get("MLADIS_TEST_NATIVE_MAINTENANCE") == "1",
                     "explicit opt-in required for disposable native macOS mounts")
class NativeBackupFormatTests(unittest.TestCase):
    def test_established_split_backup_member_and_preservation_contract(self):
        with tempfile.TemporaryDirectory(prefix="native-format-") as work:
            root = Path(work).resolve()
            app, mount, image = root / "airbnb_agent", root / "mount", root / "data.dmg"
            app.mkdir(mode=0o700)
            mount.mkdir(mode=0o700)
            plan = exact_plan(app)
            fixture_checkout(root, plan)
            for name in ("backups", "stages"):
                (root / name).mkdir(mode=0o700)
            replace(root / "fixture-key", secrets.token_bytes(32), 0o600)
            replace(root / "fixture.env", b"SECRET_KEY=disposable-format-only\n", 0o600)
            replace(root / "fixture_split_settings.py", b"# Archive-only fixture; no Django process.\n", 0o600)
            script = app / "scripts/backup_runtime_state.sh"
            self.assertNotIn(b"COPYFILE_DISABLE=1", script.read_bytes(),
                             "diagnostic must exercise the frozen application's original backup script")
            disk("create", "-size", "96m", "-fs", "HFS+", "-volname", "MLADIS-Native-QA", image)
            image.chmod(0o600)
            disk("attach", "-nobrowse", "-noautoopen", "-mountpoint", mount, image)
            try:
                with closing(sqlite3.connect(mount / "db.sqlite3")) as connection, connection:
                    connection.execute("BEGIN")
                    connection.execute("CREATE TABLE fixture_guard(value TEXT)")
                    connection.execute("INSERT INTO fixture_guard VALUES ('original')")
                (mount / "db.sqlite3").chmod(0o600)
                (mount / "media").mkdir(mode=0o700)
                replace(mount / "media/fixture.txt", b"original fixture media", 0o600)
                disk("detach", mount)
                disk("attach", "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", mount, image)
                original = binding(root)
                signed(root, "closed.json", [digest(json_bytes(plan)), original])
                authority = FixtureAuthority(root, plan)
                authority.prepare("forward")
                adapter = NativePrivateRuntime(app, plan, authority, authority.paths)
                tx = Transaction(app, plan, adapter)
                tx.state.mkdir(mode=0o700)
                with adapter.hold_fence(tx, "forward"):
                    receipt = adapter.verify_backup(tx, "base")
                archive = authority.paths.backups / receipt["archive"]
                with tarfile.open(archive) as bundle:
                    names = [member.name for member in bundle]
                print("corrected invocation archive members:", json.dumps(names), flush=True)
                print("strict split archive verification PASS:", receipt["sha256"], receipt["bytes"], flush=True)
                self.assertEqual(len({Path(name).parts[0] for name in names}), 1)
                self.assertEqual(binding(root), original)
                bad = json.loads(authority.paths.receipt.read_bytes())
                bad["starting_sha"] = "0" * 40
                replace(authority.paths.receipt, json_bytes(bad), 0o600)
                with self.assertRaisesRegex(ReleaseError, "starting release does not match"):
                    verify_backup_receipt(app, str(authority.paths.receipt), plan["base_sha"], plan["base_tag"],
                                          tx.state, binding=authority.paths, sealed=authority.paths.frozen())
                self.assertEqual(binding(root), original)
                print("wrong-release receipt rejected; authoritative DB/media unchanged", flush=True)
            finally:
                entries = plistlib.loads(disk("info", "-plist").stdout)["images"]
                for item in entries:
                    if item.get("image-path") == str(image):
                        device = next(entity["dev-entry"] for entity in item["system-entities"])
                        disk("detach", device)


class SplitBackupFidelityTests(unittest.TestCase):
    """Portable verifier tests; native OS writer denial is qualified separately."""

    def setUp(self):
        storage = tempfile.TemporaryDirectory(prefix="split-backup-fidelity-")
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        for directory in ("app", "data/media", "config", "backups", "stage", "dependencies", "scratch"):
            (self.root / directory).mkdir(mode=0o700, parents=True, exist_ok=True)
        for name in ("config/fixture.env", "config/fixture_settings.py", "python"):
            replace(self.root / name, b"fixture only; not executed", 0o600)
        self.paths = NativeBinding(
            self.root / "app", self.root / "data/db.sqlite3", self.root / "data/media",
            self.root / "config", self.root / "config/fixture.env", self.root / "config/fixture_settings.py",
            self.root / "python", self.root / "dependencies", self.root / "backups",
            self.root / "backups/receipt.json", self.root / "stage",
        )
        with closing(sqlite3.connect(self.paths.db)) as connection:
            connection.execute("CREATE TABLE synthetic(value INTEGER)")
            connection.commit()
            for value in range(3):
                connection.execute("INSERT INTO synthetic VALUES (?)", (value,))
                connection.commit()
        self.paths.db.chmod(0o600)
        replace(self.paths.media / "fixture.txt", b"original synthetic media", 0o600)
        self.sealed = self.paths.frozen()
        self.sha, self.tag = "a" * 40, "fixture/backup-fidelity"

    def archive(self, mutation=None, media=b"original synthetic media"):
        payload = self.root / "backup.sqlite3"
        if payload.exists():
            payload.unlink()
        with closing(sqlite3.connect(self.paths.db.as_uri() + "?mode=ro", uri=True)) as source, \
                closing(sqlite3.connect(payload)) as destination:
            source.backup(destination)
        if mutation == "corruption":
            payload.write_bytes(b"not a SQLite database")
        elif mutation:
            with closing(sqlite3.connect(payload)) as connection:
                connection.execute(mutation)
                connection.commit()
        self.payload_digest = digest(payload.read_bytes())
        archive = self.paths.backups / "mladis-runtime-unit.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(payload, arcname="payload/db.sqlite3")
            member = tarfile.TarInfo("payload/media")
            member.type = tarfile.DIRTYPE
            bundle.addfile(member)
            content = (
                f"created_at_utc={datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}\n"
                f"app_dir={self.paths.app}\ndb_path={self.paths.db}\nmedia_dir={self.paths.media}\n"
                f"git_commit={self.sha}\n"
            ).encode()
            for name, value in (("manifest.txt", content), ("media/fixture.txt", media)):
                member = tarfile.TarInfo("payload/" + name)
                member.size = len(value)
                bundle.addfile(member, io.BytesIO(value))
        archive.chmod(0o600)
        replace(self.paths.receipt, json_bytes({
            "archive": archive.name, "sha256": digest(archive.read_bytes()), "bytes": archive.stat().st_size,
            "starting_sha": self.sha, "starting_tag": self.tag,
        }), 0o600)

    def verify(self):
        return verify_backup_receipt(self.paths.app, str(self.paths.receipt), self.sha, self.tag,
                                     self.root / "scratch", binding=self.paths, sealed=self.sealed)

    def test_faithful_api_backup_passes_without_modifying_raw_source_seal(self):
        self.archive()
        self.assertNotEqual(self.payload_digest, self.sealed["db"][-1])
        self.verify()
        self.assertEqual(self.paths.frozen(), self.sealed)

    def test_changed_backup_rows_are_rejected(self):
        self.archive("UPDATE synthetic SET value=99")
        with self.assertRaisesRegex(ReleaseError, "differs from the sealed"):
            self.verify()
        self.assertEqual(self.paths.frozen(), self.sealed)

    def test_changed_backup_schema_is_rejected(self):
        self.archive("ALTER TABLE synthetic ADD COLUMN unauthorized TEXT")
        with self.assertRaisesRegex(ReleaseError, "differs from the sealed"):
            self.verify()

    def test_corrupt_backup_is_rejected(self):
        self.archive("corruption")
        with self.assertRaisesRegex(ReleaseError, "integrity check failed"):
            self.verify()

    def test_changed_media_is_rejected(self):
        self.archive(media=b"unauthorized replacement")
        with self.assertRaisesRegex(ReleaseError, "differs from the sealed"):
            self.verify()

    def test_raw_source_drift_before_verification_is_rejected(self):
        self.archive()
        with closing(sqlite3.connect(self.paths.db)) as connection:
            connection.execute("INSERT INTO synthetic VALUES (99)")
            connection.commit()
        with self.assertRaisesRegex(FenceLost, "changed before"):
            self.verify()

    def test_raw_source_drift_during_snapshot_is_rejected(self):
        self.archive()
        original_connect = sqlite3.connect
        source_uri = self.paths.db.as_uri() + "?mode=ro"

        class CompetingWriter:
            def __init__(proxy, connection):
                proxy.connection = connection

            def backup(proxy, target, **kwargs):
                proxy.connection.backup(target, **kwargs)
                with closing(original_connect(self.paths.db)) as writer:
                    writer.execute("INSERT INTO synthetic VALUES (99)")
                    writer.commit()

            def close(proxy):
                proxy.connection.close()

        def connect(name, *args, **kwargs):
            connection = original_connect(name, *args, **kwargs)
            return CompetingWriter(connection) if name == source_uri else connection

        with mock.patch("code_only_runtime.sqlite3.connect", side_effect=connect):
            with self.assertRaisesRegex(FenceLost, "changed during"):
                self.verify()

    def test_unavailable_snapshot_fails_with_bounded_deadline(self):
        self.archive()
        with mock.patch("code_only_runtime.time.monotonic", side_effect=[0, 10]):
            with self.assertRaisesRegex(ReleaseError, "snapshot deadline exceeded"):
                self.verify()

    def test_real_sqlite_lock_fails_closed_without_modifying_source(self):
        self.archive()
        with closing(sqlite3.connect(self.paths.db)) as writer:
            writer.execute("BEGIN EXCLUSIVE")
            started = monotonic()
            try:
                with self.assertRaisesRegex(ReleaseError, "snapshot deadline exceeded"):
                    self.verify()
            finally:
                writer.rollback()
            self.assertLess(monotonic() - started, 8)
        self.assertEqual(self.paths.frozen(), self.sealed)


class NativeAdapterContractTests(unittest.TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory(prefix="native-snapshot-")
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name).resolve()
        self.snapshot = self.root / "snapshot"
        self.snapshot.mkdir()
        self.adapter = NativePrivateRuntime.__new__(NativePrivateRuntime)
        self.adapter.split = SimpleNamespace(stage=self.root)
        self.tx = SimpleNamespace(plan={"base": {"source.py": [digest(b"exact"), 0o644]}})
        replace(self.snapshot / "source.py", b"exact", 0o600)

    def test_snapshot_missing_and_extra_entries_fail_with_fence_lost(self):
        self.adapter.verify_snapshot(self.tx, "base", self.snapshot)
        (self.snapshot / "source.py").unlink()
        with self.assertRaisesRegex(FenceLost, "missing an exact plan path"):
            self.adapter.verify_snapshot(self.tx, "base", self.snapshot)
        replace(self.snapshot / "source.py", b"exact", 0o600)
        replace(self.snapshot / "extra.py", b"not reviewed", 0o600)
        with self.assertRaisesRegex(FenceLost, "extra or unsafe entry"):
            self.adapter.verify_snapshot(self.tx, "base", self.snapshot)

    def test_snapshot_rejects_symlink_extra_directory_and_changed_bytes(self):
        (self.snapshot / "alias").symlink_to(self.snapshot / "source.py")
        with self.assertRaises(FenceLost):
            self.adapter.verify_snapshot(self.tx, "base", self.snapshot)
        (self.snapshot / "alias").unlink()
        (self.snapshot / "extra").mkdir()
        with self.assertRaisesRegex(FenceLost, "extra directory"):
            self.adapter.verify_snapshot(self.tx, "base", self.snapshot)
        (self.snapshot / "extra").rmdir()
        replace(self.snapshot / "source.py", b"wrong", 0o600)
        with self.assertRaisesRegex(FenceLost, "bytes or mode"):
            self.adapter.verify_snapshot(self.tx, "base", self.snapshot)

    def test_platform_types_and_missing_authority_fail_closed(self):
        self.assertTrue(issubclass(NativePrivateRuntime, FencedRuntime))
        self.assertTrue(issubclass(FencedSystemd, FencedRuntime))
        self.assertFalse(issubclass(NativePrivateRuntime, FencedSystemd))
        with self.assertRaisesRegex(FenceLost, "explicit trusted native"):
            NativePrivateRuntime(self.root, {}, None, None)
        if sys.platform != "linux":
            with self.assertRaisesRegex(ReleaseError, "trusted Linux supervisor"):
                FencedSystemd(self.root, "http://127.0.0.1:1/healthz", "", None)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fixture-worker"]:
        if sys.platform != "darwin" or os.environ.get("MLADIS_TEST_NATIVE_MAINTENANCE") != "1":
            sys.exit("native fixture opt-in required")
        root, action, fault = Path(sys.argv[2]), sys.argv[3], sys.argv[4]
        if not (root.name.startswith("native-") and root.resolve(strict=True) == root
                and root.is_relative_to(Path(tempfile.gettempdir()).resolve())):
            sys.exit("expected a disposable native fixture path")
        plan = json.loads((root / "plan.json").read_bytes())
        try:
            adapter = SealedFixture(root, plan, fault)
            adapter.supervisor.prepare(action)
            Transaction(root / "airbnb_agent", plan, adapter).run(action)
        except ReleaseError as error:
            sys.exit(str(error))
    else:
        unittest.main()
