"""Disposable native macOS evidence only; never a serving-environment adapter."""

from contextlib import closing
import errno
import hmac
import json
import os
from pathlib import Path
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
import tempfile
from time import monotonic
import unittest

from code_only_release import ROOT, read_app
from code_only_runtime import Runtime, verify_backup_receipt
from code_only_transaction import (
    AGENT_PROMPT_BASE, AGENT_PROMPT_BASE_TAG, RATINGS_RESTORATION_PROFILE,
    RATINGS_RESTORATION_REVIEWED, RATINGS_RUNTIME_PATHS, ReleaseError, Transaction,
    digest, encoded, file_state, json_bytes, replace,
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


class SealedFixture(Runtime):
    def __init__(self, root, plan, fault=""):
        super().__init__(root / "airbnb_agent", "http://127.0.0.1:1/healthz")
        self.root, self.plan, self.fault = root, plan, fault
        self.journal = self.app / ".mladis-code-only/pending.json"

    def preserve_recovery_modes(self, _app):
        return True

    def validate(self, recovery=False):
        if (signed(self.root, "closed.json") != [digest(json_bytes(self.plan)), binding(self.root)]
                or (self.root / "reopened").exists()):
            raise ReleaseError("fixture maintenance boundary not retained")
        if recovery and signed(self.root, "journal.json") != digest(self.journal.read_bytes()):
            raise ReleaseError("fixture pending journal no longer matches")

    def preflight(self, tx, side):
        self.expect_bundle(tx, "base" if side == "target" else "target")
        self.health()

    def verify_backup(self, tx, side):
        self.validate()
        mirror = self.root / ("backup-" + side)
        mirror.mkdir(mode=0o700, exist_ok=True)
        mount = self.root / "mount"
        with closing(sqlite3.connect((mount / "db.sqlite3").as_uri() + "?mode=ro", uri=True)) as source, \
                closing(sqlite3.connect(mirror / "db.sqlite3")) as destination:
            source.backup(destination)
            if list(source.iterdump()) != list(destination.iterdump()):
                raise ReleaseError("fixture backup contents differ from the protected dataset")
        (mirror / "db.sqlite3").chmod(0o600)
        shutil.copytree(mount / "media", mirror / "media", dirs_exist_ok=True)
        if (mirror / "media/fixture.txt").read_bytes() != (mount / "media/fixture.txt").read_bytes():
            raise ReleaseError("fixture media copy differs from protected media")
        sha, tag = (tx.plan[f"{side}_{field}"] for field in ("sha", "tag"))
        receipt = backup_fixture(mirror, sha, tag)
        result = verify_backup_receipt(mirror, receipt, sha, tag, tx.state)
        print(f"fixture backup verified: {side}, {result['bytes']} bytes", flush=True)
        return result

    def after_file(self):
        self.validate()
        signed(self.root, "journal.json", digest(self.journal.read_bytes()))
        if self.fault == "interrupt":
            os.kill(os.getpid(), signal.SIGKILL)

    def activate(self):
        self.validate()

    def health(self):
        self.validate()
        if self.fault == "health" and self.ratings_side == "target":
            self.fault = ""
            raise ReleaseError("injected private health failure")
        started = monotonic()
        with closing(socket.socket()) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            self.url = f"http://127.0.0.1:{listener.getsockname()[1]}/healthz"
            fd = listener.fileno()
            with tempfile.TemporaryFile(dir=self.root) as log:
                child = subprocess.Popen(
                    [sys.executable, "-Bm", "gunicorn", "config.wsgi:application", "--bind", f"fd://{fd}"],
                    cwd=self.app, env=fixture_env(self.root), pass_fds=(fd,), stdout=log, stderr=log,
                    start_new_session=True,
                )
                try:
                    super().health()
                    # /healthz alone does not exercise the database.
                    from urllib.request import ProxyHandler, Request, build_opener
                    from code_only_runtime import SMOKE_HEADERS

                    url = self.url.removesuffix("/healthz") + "/api/site/summary/"
                    with build_opener(ProxyHandler({})).open(Request(url, headers=SMOKE_HEADERS), timeout=5) as response:
                        if not json.load(response)["stays"]:
                            raise ReleaseError("fixture summary did not read the protected SQLite data")
                except Exception:
                    log.seek(0)
                    print(log.read().decode(errors="replace"), file=sys.stderr)
                    raise
                finally:
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait(timeout=5)
                    except ProcessLookupError:
                        child.wait(timeout=5)
        self.validate()
        print(f"private Django {self.ratings_side}: health, homepage, JS/CSS, SQLite summary ({monotonic()-started:.2f}s)",
              flush=True)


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

    def exercise(self, root):
        mount, image, app = (root / name for name in ("mount", "data.dmg", "airbnb_agent"))
        mount.mkdir(mode=0o700)
        app.mkdir(mode=0o700)
        plan = exact_plan(app)
        replace(app / Transaction.IDENTITY, json_bytes({"release": AGENT_PROMPT_BASE_TAG,
                                                        "commit_sha": AGENT_PROMPT_BASE}), 0o600)
        replace(root / "plan.json", json_bytes(plan), 0o600)
        replace(root / "fixture-key", secrets.token_bytes(32), 0o600)
        replace(root / "fixture_settings.py", b"""from config.settings import *
SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'
MEDIA_ROOT = Path(os.environ['FIXTURE_MOUNT']) / 'media'
DATABASES['default'].update(NAME=(MEDIA_ROOT.parent / 'db.sqlite3').as_uri() + '?mode=' + os.environ['FIXTURE_MODE'], OPTIONS={'uri': True})
""", 0o600)
        disk("create", "-size", "96m", "-fs", "HFS+", "-volname", "MLADIS-Native-QA", image)
        image.chmod(0o600)
        attach = ("attach", "-nobrowse", "-noautoopen", "-mountpoint", mount, image)
        disk(*attach)
        try:
            subprocess.run([sys.executable, "-B", "manage.py", "migrate", "--noinput", "--verbosity=0"],
                           cwd=app, env=fixture_env(root, readonly=False), timeout=90, check=True)
            subprocess.run([sys.executable, "-B", "manage.py", "shell", "-c",
                            "from bookings.models import SiteSettings; SiteSettings.current()"],
                           cwd=app, env=fixture_env(root, readonly=False), timeout=20, check=True)
            db = mount / "db.sqlite3"
            db.chmod(0o600)
            with closing(sqlite3.connect(db)) as connection, connection:
                connection.execute("CREATE TABLE fixture_guard (value TEXT)")
                connection.execute("INSERT INTO fixture_guard VALUES ('original')")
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
            self.worker("recover", code=1, expected="pending journal no longer matches")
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
            Transaction(root / "airbnb_agent", plan, SealedFixture(root, plan, fault)).run(action)
        except ReleaseError as error:
            sys.exit(str(error))
    else:
        unittest.main()
