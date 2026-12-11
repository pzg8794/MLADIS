"""Disposable Linux rehearsal only. Not a production admission broker."""

from contextlib import closing, contextmanager
import fcntl
import json
import os
from pathlib import Path
import pwd
import sqlite3
import stat
import subprocess
import sys

from code_only_transaction import ReleaseError, json_bytes, remove, replace
from migration_operational_contract import OperationalAdapter, WriterObservation
from migration_writer_drain import lock, run
from test_writer_drain_linux import build, eventually, refused
from writer_admission import OPEN, admitted


OPERATOR = 60_001
RUNTIME = pwd.getpwnam("nobody").pw_uid
GID = pwd.getpwnam("nobody").pw_gid
FIXTURE_WRITER = "direct-operator-fixture"
MANIFEST = "a" * 64
CLOSED = b"manual-admission-closed\n"


class ManualFixture:
    def __init__(self, root):
        self.root = root
        self.store = root / "private-store"
        self.db = self.store / "state.sqlite"
        self.marker = self.store / "media" / "admitted.txt"
        self.gate = root / "gate/admission"
        self.manual = root / "gate/manual"
        self.slot = root / "state/manual.lock"
        self.ready = self.store / "work.ready"
        self.finish = root / "finish-allowlisted-work"

    def prepare(self):
        self.store.mkdir(mode=0o700)
        self.marker.parent.mkdir(mode=0o700)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("CREATE TABLE completed(action TEXT)")
        for item in (self.store, self.marker.parent, self.db):
            os.chown(item, RUNTIME, GID)
        self.db.chmod(0o600)
        replace(self.manual, OPEN, 0o644)
        replace(self.slot, b"", 0o600)

    @contextmanager
    def worker_slot(self):
        with os.fdopen(os.open(self.slot, os.O_RDONLY | os.O_NOFOLLOW), "rb") as handle:
            info = os.fstat(handle.fileno())
            if (info.st_uid != 0 or info.st_nlink != 1 or not stat.S_ISREG(info.st_mode)
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise ReleaseError("invalid manual work lock")
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ReleaseError("manual work in progress") from error
            yield handle.fileno()

    def start(self, operation):
        if operation != "complete-fixture":
            raise ReleaseError("manual operation is not allowlisted")
        with self.worker_slot() as fd:
            if not (admitted(self.manual, 0) and admitted(self.gate, 0)):
                raise ReleaseError("manual admission closed")
            # The fixed child inherits the locked file description; no shell,
            # operator environment, user arguments, or detached descendants.
            return subprocess.Popen(
                [sys.executable, "-IB", "-c",
                 "import sqlite3, pathlib, sys, time\n"
                 "from contextlib import closing\n"
                 "db, marker, ready, finish = map(pathlib.Path, sys.argv[1:])\n"
                 "with closing(sqlite3.connect(db)) as conn, conn:\n"
                 " conn.execute('PRAGMA journal_mode=WAL')\n"
                 " conn.execute(\"INSERT INTO completed VALUES ('verified')\")\n"
                 " ready.touch()\n"
                 " for _ in range(300):\n"
                 "  if finish.is_file(): break\n"
                 "  time.sleep(.05)\n"
                 " else: raise RuntimeError('fixture work not released')\n"
                 " marker.write_text('verified')\n",
                 *map(str, (self.db, self.marker, self.ready, self.finish))],
                pass_fds=(fd,), user=RUNTIME, group=GID, extra_groups=(),
                umask=0o077, cwd="/", env={"PATH": "/usr/bin:/bin"},
            )

    def close(self):
        replace(self.manual, CLOSED, 0o644)

    def idle(self):
        try:
            with self.worker_slot():
                return True
        except ReleaseError:
            return False

    def fenced(self):
        try:
            for path, owner, mode in ((self.root, 0, 0o755), (self.store, RUNTIME, 0o700),
                                      (self.marker.parent, RUNTIME, 0o700)):
                info = path.lstat()
                if (not stat.S_ISDIR(info.st_mode) or info.st_uid != owner
                        or stat.S_IMODE(info.st_mode) != mode):
                    return False
            return self.manual.read_bytes() == CLOSED and self.idle()
        except OSError:
            return False

    def verify_denied(self):
        options = dict(user=OPERATOR, group=OPERATOR, extra_groups=(), cwd="/",
                       env={"PATH": "/usr/bin:/bin"}, timeout=5, capture_output=True, text=True)
        shell = subprocess.run(
            ["/bin/sh", "-c", 'printf denied >> "$1"', "fixture", str(self.db)], **options,
        )
        assert shell.returncode != 0 and "Permission denied" in shell.stderr
        checks = subprocess.run(
            [sys.executable, "-IB", "-c",
             "import os, sqlite3, sys\nfrom pathlib import Path\n"
             "db, media, parent, gate = map(Path, sys.argv[1:])\n"
             "def sqlite_write():\n"
             " from contextlib import closing\n"
             " with closing(sqlite3.connect(db.as_uri() + '?mode=rw', uri=True)) as conn, conn:\n"
             "  conn.execute(\"INSERT INTO completed VALUES ('denied')\")\n"
             "checks = [sqlite_write, lambda: db.write_bytes(b'no'),\n"
             "lambda: media.write_bytes(b'no'), lambda: (media.parent/'new').touch(),\n"
             "lambda: (parent/'replacement').touch(), lambda: parent.rename(parent.with_suffix('.moved')),\n"
             "lambda: gate.write_bytes(b'open')]\n"
             "checks += [lambda p=p: p.touch() for p in (Path(str(db)+s) for s in ('-wal','-shm','-journal'))]\n"
             "for check in checks:\n"
             " try: check()\n"
             " except (PermissionError, sqlite3.OperationalError): pass\n"
             " else: sys.exit('unexpected write access')\n",
             *map(str, (self.db, self.marker, self.store, self.manual))],
            **options,
        )
        assert checks.returncode == 0, checks.stderr


def scenario(root, name, condition, phase):
    manual = ManualFixture(root)
    drain, controls, inventory = build(root, name, condition, version_matched=True)
    inventory["direct_operator"] = FIXTURE_WRITER
    previous = drain.other_writers

    def observe():
        fenced = manual.fenced()
        return [*previous(), WriterObservation(FIXTURE_WRITER, "drained" if fenced else "unknown", fenced)]

    drain.other_writers = observe
    if phase == ["close"]:
        manual.close()
        eventually(manual.idle, seconds=20)
        return
    if phase == ["acquire"]:
        drain.acquire_fence(MANIFEST, inventory)
        return

    manual.prepare()
    manual.verify_denied()
    refused(manual.start, "arbitrary-command")
    for grant, bad in ((manual.manual, b"invalid\n"), (manual.gate, b"invalid\n")):
        original = grant.read_bytes()
        replace(grant, bad, 0o644)
        refused(manual.start, "complete-fixture", expected="manual admission closed")
        replace(grant, original, 0o644)
    print("PASS: direct shell, Python, SQLite, all sidecars, media, storage parent and grant writes refused")

    with manual.start("complete-fixture") as job:
        eventually(manual.ready.is_file)
        assert Path(str(manual.db) + "-wal").is_file() and Path(str(manual.db) + "-shm").is_file()
        manual.verify_denied()
        with subprocess.Popen([sys.executable, "-B", *sys.argv, "close"]) as controller:
            eventually(lambda: not admitted(manual.manual, 0))
            assert not manual.idle() and job.poll() is None
            controller.kill()
            assert controller.wait(timeout=5) == -9
        refused(manual.start, "complete-fixture")
        refused(drain.acquire_fence, MANIFEST, inventory, expected="manual/external writer inventory")
        assert not admitted(manual.manual, 0)
        manual.finish.touch()
        assert job.wait(timeout=5) == 0
    assert manual.fenced()
    refused(manual.start, "complete-fixture", expected="manual admission closed")
    print("PASS: admitted SQLite/media work finished; manual close survived controller SIGKILL")

    eventually(lambda: controls.ingress_is(200))
    manual.marker.parent.chmod(0o755)
    refused(drain.acquire_fence, MANIFEST, inventory, expected="manual/external writer inventory")
    manual.marker.parent.chmod(0o700)
    (root / "unknown").touch()
    refused(drain.acquire_fence, MANIFEST, inventory, expected="manual/external writer inventory")
    (root / "unknown").unlink()
    with subprocess.Popen(["curl", "--noproxy", "*", "-fsS", "--max-time", "16",
                           "-H", "Host: primary.fixture.invalid:18081", "http://127.0.0.1:18081/hold"],
                          stdout=subprocess.PIPE, text=True) as request:
        eventually((root / "data/web.ready").is_file)
        with subprocess.Popen([sys.executable, "-B", *sys.argv, "acquire"]) as controller:
            eventually(lambda: controls.describe(controls.web)["ActiveState"] == "deactivating")
            retained = drain.data()["lease"]
            controller.kill()
            assert controller.wait(timeout=5) == -9
        assert controls.ingress_is(503)
        (root / "data/web.finish").touch()
        assert request.communicate(timeout=8)[0] == "fixture response" and request.returncode == 0

    lease = drain.acquire_fence(MANIFEST, inventory)
    assert lease == retained
    assert any(x.writer == FIXTURE_WRITER and x.fenced for x in drain.observe(lease))
    print("PASS: unknown writer rejected; same enclosing release lease recovered after controller SIGKILL")

    class Manifest:
        checksum, writers = MANIFEST, inventory

    state = [manual.db.stat().st_ino, "fixture-store"]
    expected = {"side": "base", "database_id": state}
    adapter = OperationalAdapter(Manifest(), object(), drain)
    adapter.lease = lease
    replace(drain.journal, json_bytes({"writer_fence": lease, "database_id": state}), 0o600)
    adapter.finish("base", state)

    def health():
        try:
            return run("curl", "--noproxy", "*", "-fsS", "--max-time", "2",
                       "http://127.0.0.1:18082/") == "fixture response"
        except ReleaseError:
            return False

    def destination():
        if manual.db.stat().st_ino != state[0] or manual.marker.read_text() != "verified":
            return {}
        with closing(sqlite3.connect(manual.db.as_uri() + "?mode=ro", uri=True)) as conn:
            if conn.execute("SELECT action FROM completed").fetchall() != [("verified",)]:
                return {}
        return expected

    def reopen_manual(authorized, verified, healthy):
        with lock(drain.journal.parent / "lock"), drain.held():
            proof = drain.data()
            if (not authorized or drain.journal.exists() or not manual.fenced()
                    or not admitted(manual.gate, 0) or proof["lease"] != lease
                    or proof["phase"] != "reopened" or verified() != proof["verification"] or not healthy()):
                raise ReleaseError("manual reopen not authorized or verified")
            replace(manual.manual, OPEN, 0o644)

    checks = dict(authorized=True, verify_destination=destination, verify_private_health=lambda: False)
    refused(drain.reopen, lease, **checks)
    refused(reopen_manual, True, destination, health)
    remove(drain.journal)
    refused(drain.reopen, lease, **{**checks, "authorized": False})
    refused(drain.reopen, lease, **{**checks, "verify_destination": lambda: {}})
    refused(drain.reopen, lease, **checks)
    assert not admitted(manual.manual, 0)
    eventually(health)
    drain.reopen(lease, **{**checks, "verify_private_health": health})
    refused(manual.start, "complete-fixture", expected="manual admission closed")
    refused(reopen_manual, False, destination, health)
    refused(reopen_manual, True, lambda: {}, health)
    refused(reopen_manual, True, destination, lambda: False)
    reopen_manual(True, destination, health)
    manual.verify_denied()
    with manual.start("complete-fixture") as job:
        assert job.wait(timeout=5) == 0
    with closing(sqlite3.connect(manual.db)) as conn:
        assert conn.execute("SELECT action FROM completed ORDER BY rowid").fetchall() == [("verified",)] * 2
    assert manual.db.stat().st_ino == state[0] and manual.marker.read_text() == "verified"
    print("PASS: pending journal or invalid approval/readback refused; supervised reopen preserved storage denial")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    assert (sys.platform.startswith("linux") and os.geteuid() == 0
            and root.parent == Path("/var/tmp") and root.resolve() == root
            and root.name.startswith("mladis-drain.") and root.stat().st_uid == 0)
    assert len(sys.argv) in (4, 5) and sys.argv[4:] in ([], ["acquire"], ["close"])
    scenario(root, *sys.argv[2:4], sys.argv[4:])
