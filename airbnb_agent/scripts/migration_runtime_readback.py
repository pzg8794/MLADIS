"""Read-only, no-Django readiness observations for the existing SQLite runtime."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess


def private_file(path):
    info = path.lstat()
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid() and not info.st_mode & 0o077


def backup_evidence(directory, sha, tag, now):
    """Verify receipt binding without extraction, writes or a new backup."""
    result = {"directory": "absent", "archives": 0, "receipts": 0, "matched": 0, "archive_integrity": "not checked"}
    if not directory.exists():
        return result
    if directory.is_symlink() or not directory.is_dir():
        return {**result, "directory": "unsupported"}
    result["directory"] = "private" if not directory.stat().st_mode & 0o077 else "not owner-only"
    result["directory_writable"] = os.access(directory, os.W_OK | os.X_OK)
    archives = [path.stat() for path in directory.glob("mladis-runtime-*.tar.gz")
                if not path.is_symlink() and path.is_file()]
    result["archives"] = len(archives)
    if archives:
        newest = max(archives, key=lambda info: info.st_mtime_ns)
        result["newest_archive_age_seconds"] = int(now.timestamp() - newest.st_mtime)
        result["newest_archive_owner_only"] = not bool(newest.st_mode & 0o077)
    for path in directory.glob("*.json"):
        result["receipts"] += 1
        try:
            if not private_file(path) or path.stat().st_size > 16384:
                continue
            receipt = json.loads(path.read_bytes())
            filename = receipt["archive"]
            if (not re.fullmatch(r"mladis-runtime-[0-9]{8}T[0-9]{6}Z\.tar\.gz", filename)
                    or not sha or not tag or receipt["starting_sha"] != sha or receipt["starting_tag"] != tag):
                continue
            archive = directory / filename
            captured = datetime.strptime(filename.removeprefix("mladis-runtime-").removesuffix(".tar.gz"),
                                         "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if not 0 <= (now - captured).total_seconds() <= 3600 or not private_file(archive):
                continue
            before = archive.stat()
            if before.st_size != receipt["bytes"]:
                continue
            with archive.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            after = archive.stat()
            if (digest == receipt["sha256"] and before.st_ino == after.st_ino
                    and before.st_size == after.st_size and before.st_mtime_ns == after.st_mtime_ns):
                result["matched"] += 1
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
    # Existing code-only verifier is the separate archive extraction and quick-check gate.
    return result


def observe_unit(unit):
    result = subprocess.run(
        ["systemctl", "show", "--no-pager", "-p", "LoadState", "-p", "ActiveState", "-p", "SubState",
         "-p", "UnitFileState", "-p", "MainPID", "--", unit],
        capture_output=True, text=True, timeout=10, check=False,
    )
    values = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if result.returncode or not {"LoadState", "ActiveState", "SubState"} <= values.keys():
        return {"state": "unknown"}
    pid = values.get("MainPID")
    return {"state": values.pop("ActiveState"), "substate": values.pop("SubState"),
            "definition": values.pop("LoadState"), "enablement": values.get("UnitFileState", ""),
            "has_main_pid": None if pid is None else pid.isdecimal() and int(pid) > 0}


def sqlite_evidence(database):
    """Inspect a stable non-WAL view. Never create SQLite sidecar files."""
    if database.is_symlink() or not database.is_file():
        return {"schema": "unknown"}
    sidecars = tuple(database.with_name(database.name + suffix) for suffix in ("-wal", "-shm", "-journal"))
    before = database.stat()
    summary = {"schema": "unknown", "database_bytes": before.st_size,
               "filesystem_available_bytes": shutil.disk_usage(database.parent).free}
    if any(path.exists() or path.is_symlink() for path in sidecars):
        return {**summary, "reason": "SQLite sidecar present"}
    try:
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA query_only=ON")
            latest = db.execute(
                "SELECT name FROM django_migrations WHERE app = ? ORDER BY id DESC LIMIT 1", ("bookings",),
            ).fetchone()
            columns = {row[1] for row in db.execute("PRAGMA table_info(bookings_bookinginquiry)")}
    except sqlite3.Error:
        return {**summary, "reason": "SQLite schema unavailable"}
    after = database.stat()
    if ((before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns)
            or any(path.exists() or path.is_symlink() for path in sidecars)):
        return {**summary, "reason": "SQLite changed during observation"}
    return {**summary, "schema": latest[0] if latest and columns else "unknown",
            "reviewed_quote_column": "reviewed_quote" in columns}


def visible_database_handles(database):
    """Linux file-descriptor snapshot, explicitly limited to readable processes."""
    proc = Path("/proc")
    if not proc.is_dir():
        return {"visibility": "unsupported", "visible_writable_handles": None}
    targets = {str(database) + suffix for suffix in ("", "-wal", "-journal", "-shm")}
    handles = skipped = 0
    for process in proc.iterdir():
        if not process.name.isdecimal():
            continue
        try:
            for fd in (process / "fd").iterdir():
                try:
                    if os.readlink(fd) not in targets:
                        continue
                    lines = (process / "fdinfo" / fd.name).read_text().splitlines()
                    flags = next((line.split()[1] for line in lines if line.startswith("flags:")), None)
                    if flags is None:
                        skipped += 1
                    elif int(flags, 8) & os.O_ACCMODE in {os.O_WRONLY, os.O_RDWR}:
                        handles += 1
                except (FileNotFoundError, ProcessLookupError):
                    continue
        except (FileNotFoundError, ProcessLookupError):
            continue
        except PermissionError:
            skipped += 1
    return {"visibility": "partial" if skipped else "point-in-time",
            "visible_writable_handles": handles}


def runtime_readback(app, role, sha=None, tag=None):
    if not app.is_absolute() or app.name != "airbnb_agent" or app.resolve(strict=True) != app:
        raise ValueError("expected canonical app directory")
    database = app / "db.sqlite3"
    identity_path = app / ".mladis-release-identity.json"
    identity_source = "caller corroboration" if sha or tag else "unknown"
    if identity_path.is_file() and not identity_path.is_symlink():
        identity = json.loads(identity_path.read_bytes())
        sha, tag = identity.get("commit_sha"), identity.get("release")
        identity_source = "runtime identity file"
    if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{40}", sha):
        sha = None
    if not isinstance(tag, str) or not re.fullmatch(r"(?:release|hotfix|rollback)/[A-Za-z0-9._-]+", tag):
        tag = None
    writers = {"manual_and_external": "unverified; process observation cannot close admission"}
    if role == "vm":
        writers.update(web=observe_unit("mladis"), payment_timer=observe_unit("mladis-payment-lifecycle.timer"),
                       scheduled_payments=observe_unit("mladis-payment-lifecycle.service"))
    else:
        writers.update(web="check canonical listener separately", scheduled_payments="not independently inventoried")
    return {"role": role, "observed_sha": sha, "observed_tag": tag, "identity_source": identity_source, "writers": writers,
            "database": sqlite_evidence(database), "handles": visible_database_handles(database),
            "backup": backup_evidence(app / "runtime_backups", sha, tag, datetime.now(timezone.utc)),
            "retained_writer_fence": "not established", "ready": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("vm", "local"))
    parser.add_argument("app", type=Path)
    parser.add_argument("--sha")
    parser.add_argument("--tag")
    args = parser.parse_args()
    print(json.dumps(runtime_readback(args.app, args.role, args.sha, args.tag), sort_keys=True))
