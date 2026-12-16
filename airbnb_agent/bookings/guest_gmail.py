"""One private resumable Airbnb scan. OAuth and message bodies stay in the browser."""
import fcntl
import hashlib
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

from .calendar_paid import encoded, private_bytes
from .guest_intake import ReviewedGuestImport


class GuestMailbox:
    batch_size = 10
    overlap = 48 * 3600
    lease = 180

    def __init__(self):
        root = getattr(settings, "MLADIS_GUEST_ROOT", "")
        if not root and settings.MLADIS_CALENDAR_ROOT:
            root = Path(settings.MLADIS_CALENDAR_ROOT).expanduser().with_name(".mladis-guests")
        self.root = Path(root)
        if not self.root.is_absolute() or self.root.resolve() != self.root:
            raise ValueError
        self.root.mkdir(mode=0o700, exist_ok=True)
        self.folder = self.root / "prepared"
        self.folder.mkdir(mode=0o700, exist_ok=True)
        for path in (self.root, self.folder):
            if path.resolve() != path or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
                raise ValueError
        self.file = self.folder / "gmail-private.json"

    def _save(self, path, state):
        with tempfile.NamedTemporaryFile(dir=self.folder, delete=False) as f:
            try:
                f.write(encoded(state))
                f.flush()
                os.fsync(f.fileno())
                os.replace(f.name, path)
            finally:
                Path(f.name).unlink(missing_ok=True)

    def _mirror(self, summary):
        # The Git feature dictionary binds the protected folder. Never upload the working file.
        path = self.folder / "gmail-progress.json"
        self._save(path, summary)
        if settings.RUNNING_TESTS:
            return False
        try:
            index = settings.BASE_DIR.parent / "docs/architecture/booking-neuron/ops.guests/prepared/index.json"
            binding = json.loads(index.read_text())
            folder = binding["drive_folder_id"]
            cursor = binding["gmail_cursor"]
            self._check(binding["feature_id"] == summary["feature_id"] and
                        cursor["progress_file"] == path.name and folder and cursor["progress_id"])
            remote = settings.MLADIS_DATASTORE_DRIVE_REMOTE
            # The local cursor always advances. Coalesce only timestamp-only
            # changes within one UTC hour, never unacknowledged data changes.
            state = json.loads(private_bytes(self.file))
            self._check(hashlib.sha256(encoded(state)).hexdigest() == summary["sha256"])
            window = state.pop("through") // 3600
            receipt = self.folder / "gmail-mirror.json"
            key = hashlib.sha256(encoded([remote, folder, cursor["progress_id"], window, state])).hexdigest()
            if receipt.exists():
                last = json.loads(private_bytes(receipt))
                if last["key"] == key:
                    return True if last["sha256"] == summary["sha256"] else None
            subprocess.run(["rclone", "copyto", str(path), f"{remote}:{path.name}",
                            "--drive-root-folder-id", folder, "--checksum", "--retries", "1",
                            "--low-level-retries", "2", "--drive-pacer-min-sleep", "350ms",
                            "--drive-pacer-burst", "1", "--tpslimit", "2"],
                           check=True, timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self._save(receipt, {"key": key, "sha256": summary["sha256"]})
            return True
        except (KeyError, TypeError, ValueError, ValidationError, OSError, subprocess.SubprocessError):
            return False

    @staticmethod
    def _check(ok):
        if not ok:
            raise ValidationError("Scan checkpoint mismatch. Reopen Load from Gmail.")

    def apply(self, user, raw, review):
        with (self.folder / "gmail.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                snapshot = private_bytes(self.file)
            except (OSError, ValueError):
                raise ValidationError("Refresh the Gmail preview.") from None
            self._check(hashlib.sha256(snapshot).hexdigest() == review["checkpoint"]
                        and json.loads(snapshot)["user"] == user)
            return ReviewedGuestImport().apply(raw, review["digest"])

    def step(self, data, user):
        mailbox = data["mailbox"]
        self._check(re.fullmatch("[a-f0-9]{64}", mailbox))
        with (self.folder / "gmail.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            now = int(time.time())
            if self.file.exists() or self.file.is_symlink():
                state = json.loads(private_bytes(self.file))
                if state["mailbox"] != mailbox:
                    raise ValidationError("Choose the original host Gmail account.")
                self._check(state["user"] == user)
            else:
                # Never silently restart the historical scan on checkpoint loss.
                self._check(not (self.folder / "gmail-progress.json").exists())
                state = dict(mailbox=mailbox, user=user, through=0, seen=[], pending={}, held=[])
            action = data["step"]
            if action == "start":
                if state.get("expires", 0) > now:
                    raise ValidationError("A scan is running. Retry after three minutes if interrupted.")
                state.update(run=secrets.token_hex(16), expires=now + self.lease)
                state.setdefault("started", now)
            else:
                self._check(state.get("run") and data["run"] == state["run"])
                if action == "pause":
                    state.pop("run")
                    state["expires"] = 0
                    self._save(self.file, state)
                    return {}
                state["expires"] = now + self.lease
                if action == "list":
                    ids = data["ids"]
                    self._check("queue" not in state and isinstance(ids, list) and len(ids) <= 1000)
                    self._check(all(re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", i) for i in ids))
                    known = set(state["seen"])
                    state["queue"] = [i for i in dict.fromkeys(ids) if i not in known]
                    state["total"] = len(state["queue"])
                elif action == "batch":
                    batch = data["batch"]
                    self._check(batch and [r["id"] for r in batch] == state["queue"][:self.batch_size])
                    for item in batch:
                        self._accept(state, item)
                    del state["queue"][:len(batch)]
                else:
                    self._check(action == "finish" and state["queue"] == [])
                    return self._finish(state)
            self._save(self.file, state)
            result = dict(run=state["run"], after=max(0, state["through"] - self.overlap))
            if "queue" in state:
                result.update(ids=state["queue"][:self.batch_size], total=state["total"],
                              done=state["total"] - len(state["queue"]))
            return result

    def _accept(self, state, item):
        state["seen"].append(item["id"])
        result = item["result"] or {}
        for code in result.get("hold", []):
            self._check(ReviewedGuestImport.code_pattern.fullmatch(code))
            state["pending"].pop(code, None)
            if code not in state["held"]:
                state["held"].append(code)
        if "row" not in result:
            return
        code, row = result["code"], result["row"]
        self._check(ReviewedGuestImport.code_pattern.fullmatch(code))
        self._check(set(row) in ({"subject", "body"}, {"confirmation_code", "guest_name", "listing_id",
                                                        "arrival_label", "departure_label", "received"}))
        self._check(all(isinstance(v, str) and len(v) <= 512 for v in row.values()))
        if "body" in row:
            self._check(re.findall(r"\bHM[A-Z0-9]{8}\b", row["body"]) == [code])
        else:
            self._check(row["confirmation_code"] == code)
        if code not in state["held"]:
            state["pending"].setdefault(code, []).append(row)

    def _finish(self, state):
        # Retain unresolved rows for Calendar re-matching, even if preview was closed.
        candidates = [(code, row) for code, rows in state["pending"].items() for row in rows]
        rows = [row for _, row in candidates]
        preview = ReviewedGuestImport().preview(json.dumps(rows)) if rows else None
        if preview:
            for entry in preview["rows"]:
                if entry["result"] == "Already loaded":
                    state["pending"].pop(candidates[entry["number"] - 1][0], None)
        first = not state["through"]
        state["through"] = state.pop("started")
        total = state.pop("total")
        for key in ("queue", "run", "expires"):
            state.pop(key)
        self._save(self.file, state)
        summary = dict(feature_id="ops.guests.workspace", version=1, through=state["through"],
                       checked=len(state["seen"]), pending=len(state["pending"]), held=len(state["held"]),
                       sha256=hashlib.sha256(encoded(state)).hexdigest())
        mirrored = self._mirror(summary)
        return dict(first=first, scanned=total, rows=rows, preview=preview, mirrored=mirrored is True,
                    deferred=mirrored is None, checkpoint=summary["sha256"])
