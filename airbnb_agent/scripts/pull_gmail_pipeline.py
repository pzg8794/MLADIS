"""Mirror Linux guests. Only the scheduled canonical Calendar writer may auto-link."""
import fcntl
from hashlib import sha256
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from cryptography.fernet import Fernet

from django.conf import settings

from scripts.guest_pipeline import ordered, project, reference, verify


def transfer(folder, name, payload):
    args = ["--drive-root-folder-id", folder, "--retries", "1", "--low-level-retries", "2",
            "--drive-pacer-min-sleep", "350ms", "--drive-pacer-burst", "1", "--tpslimit", "2"]
    remote = settings.MLADIS_DATASTORE_DRIVE_REMOTE + ":" + name
    with tempfile.NamedTemporaryFile() as f:
        f.write(payload)
        f.flush()
        subprocess.run(["rclone", "copyto", f.name, remote, "--immutable", "--checksum", *args],
                       check=True, timeout=50, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if subprocess.check_output(["rclone", "cat", remote, *args], timeout=50, stderr=subprocess.DEVNULL) != payload:
        raise ValueError("Drive readback")


class Publisher:
    def __init__(self, box):
        from bookings.calendar_paid import private_bytes
        self.box = box
        self.cipher = Fernet(private_bytes(box.folder / "pipeline.key"))
        self.folders = json.loads(private_bytes(box.folder / "pipeline-folders.json"))
        self.head = box.folder / "pipeline.json"
        self.prev = json.loads(private_bytes(self.head)) if self.head.exists() else {}
        self.objects = self.prev.get("objects", {}).copy()
        self.queue = dict(self.prev.get("queue", {}))

    def publish(self, stage, value):
        from bookings.calendar_paid import encoded, private_bytes
        # Reuse the exact sealed bytes after a failed readback, even across restarts.
        digest = sha256(stage.encode()+encoded(value)).hexdigest()
        if digest in self.objects:
            return self.objects[digest]
        pending = self.box.folder / ("pending-" + digest + ".json")
        if not pending.exists():
            token = self.cipher.encrypt(encoded({"stage": stage, "data": value})).decode()
            self.box._save(pending, {"sealed": token})
        payload = private_bytes(pending)
        if json.loads(self.cipher.decrypt(json.loads(payload)["sealed"].encode())) != {"stage": stage, "data": value}:
            raise ValueError("invalid pending object")
        name = sha256(payload).hexdigest() + ".json"
        self.queue[digest] = stage
        self.objects[digest] = name
        return name

    def __call__(self, data, envelopes, matches, *, register=None, invocation=None, publication=None):
        from bookings.calendar_paid import require
        require(data["through"] >= self.prev.get("through", 0))
        require(set(self.prev.get("sources", {})) <= envelopes.keys())
        events = ordered(self.cipher, envelopes, data["through"])
        batch = project(events, matches, data["records"])
        self.verified = None if register is None else verify(
            self.cipher, register, data, envelopes, batch, invocation)
        if self.prev.get("publisher") == "linux" and publication is None and register is not None:
            raise ValueError("Linux publication unavailable")
        if publication is not None:
            self.receive(publication, data, events, matches, batch, invocation)
            return
        sources = {e["id"]: self.publish("raw", e) for e in events}
        require(self.prev.get("sources", {}).items() <= sources.items())
        index = self.publish("prepared", dict(ordered=list(sources.values()), matches=matches,
                                             notices=data["records"]))
        mined = self.publish("mined", dict(prepared=index, **batch))
        self.next = dict(through=data["through"], sources=sources, objects=self.objects,
                         prepared=index, mined=mined,
                         snapshot=self.cipher.encrypt(json.dumps(batch).encode()).decode())

    def receive(self, publication, data, events, matches, batch, invocation):
        """Reuse Linux object references. Never mint a second set on the Mac."""
        from bookings.calendar_paid import encoded, require
        manifest = json.loads(self.cipher.decrypt(publication.encode()))
        require(self.verified and not self.queue and manifest["invocation"] == invocation
                and manifest["through"] == data["through"] and manifest["version"] == 1)
        objects = manifest["objects"]
        self.objects.update(objects)

        def lookup(stage, value):
            key = sha256(stage.encode() + encoded(value)).hexdigest()
            name = objects[key]
            require(re.fullmatch(r"[0-9a-f]{64}\.json", name)
                    and self.prev.get("objects", {}).get(key, name) == name)
            return name

        sources = {e["id"]: lookup("raw", e) for e in events}
        require(self.prev.get("sources", {}).items() <= sources.items())
        index = lookup("prepared", dict(ordered=list(sources.values()), matches=matches,
                                        notices=data["records"]))
        mined = lookup("mined", dict(prepared=index, **batch))
        require(len(objects) == len(sources) + 2 and len(set(objects.values())) == len(objects))
        self.next = dict(through=data["through"], sources=sources, objects=self.objects,
                         prepared=index, mined=mined, publisher="linux",
                         snapshot=self.cipher.encrypt(encoded(batch)).decode())

    def commit(self):
        self.next["queue"] = list(self.queue.items())
        self.box._save(self.head, self.next)

    def mirror(self):
        from bookings.calendar_paid import private_bytes
        # Persist the verified local batch first. Drive availability is independent.
        stages = ("raw", "prepared", "mined")
        for digest in sorted(self.queue, key=lambda k: stages.index(self.queue[k])):
            pending = self.box.folder / ("pending-" + digest + ".json")
            payload = private_bytes(pending)
            name = self.objects[digest]
            if sha256(payload).hexdigest() + ".json" != name:
                raise ValueError("changed upload")
            transfer(self.folders[self.queue[digest]], name, payload)
            del self.queue[digest]
            self.commit()
            pending.unlink()


def reconcile(box, register):
    from bookings.calendar_paid import private_bytes, require
    from bookings.guest_intake import ReviewedGuestImport
    from scripts import refresh_airbnb_guests as daily

    rows = register["batch"]["rows"]
    with (box.folder / "gmail.lock").open("rb") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        legacy = private_bytes(box.file)
        progress = json.loads(private_bytes(box.folder / "gmail-progress.json"))
        require(sha256(legacy).hexdigest() == progress["sha256"])
        source = json.loads(legacy)
        require(not source["pending"] and "started" not in source)
        names = json.loads(private_bytes(box.folder / "daily-private.json"))["held_names"]
        coverage = daily.calendar(require_today=False)
        counts = dict(added=0, review=register["batch"]["review"])
        if rows:
            report, ready, _ = ReviewedGuestImport().review(json.dumps(rows))
            counts["existing"] = sum(r["result"] == "Already loaded" for r in report)
            for row, outcome in zip(rows, report, strict=True):
                if (reference(row) in names or row["confirmation_code"] in source["held"]
                        or outcome["result"] not in {"Ready", "Already loaded"}):
                    counts["review"] += 1
            exact = all(source_type == "ical" and register["spans"][key] ==
                        [item.airbnb_listing_id, a.isoformat(), b.isoformat()]
                        for key, _, item, a, b, source_type in ready)
            if ready:
                if (not exact or register["guests"]["unscoped_hold"]
                        or counts["review"] > register["batch"]["review"]):
                    counts["deferred"] = len(ready)
                else:
                    counts["added"] = daily.sync_ready(box, rows, coverage)
                    coverage = daily.calendar(require_today=False)
        return dict(through=register["through"], **coverage, **counts)


def catch_up(box, register):
    from bookings.calendar_paid import require
    from django.db import connection
    app = Path.cwd()
    db = app / "db.sqlite3"
    control = app / ".mladis-code-only"
    require(app == settings.BASE_DIR == Path(__file__).resolve().parents[1]
            and not settings.MLADIS_DATASTORE_ROOT and control.resolve() == control
            and connection.vendor == "sqlite" and db.is_file() and db == db.resolve()
            and Path(connection.settings_dict["NAME"]) == db)
    with (control / "lock").open("rb") as guard:
        fcntl.flock(guard, fcntl.LOCK_SH | fcntl.LOCK_NB)
        require(not os.path.lexists(control / "pending.json"))
        receipt = reconcile(box, register)
        box._save(box.folder / "linux-guests.json", receipt)
        return receipt


def refresh(*, calendar_writer=False):
    from bookings.calendar_mirror import CalendarMirror
    from bookings.calendar_notice_sync import pull
    from bookings.guest_gmail import GuestMailbox
    box = GuestMailbox()
    status = box.folder / "pull.json"
    with (box.folder / "pipeline.key").open("rb") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        box._save(status, {"at": time.time(), "pending": True})
        try:
            publisher = Publisher(box)
            if not pull(CalendarMirror(), pipeline=publisher):
                raise ValueError("worker not bound")
            register = publisher.verified
            if register is None:
                raise ValueError("missing guest register")
            publisher.commit()
            box._save(status, dict(at=time.time(), ok=True, through=publisher.next["through"]))
        except Exception:
            box._save(status, dict(at=time.time(), ok=False))
            raise ValueError("Gmail projection incomplete; check worker and private Drive bindings.") from None
        try:
            return catch_up(box, register) if calendar_writer else None
        finally:
            publisher.mirror()


def main():
    import django
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    try:
        refresh()
    except Exception:
        raise SystemExit("Gmail projection or mirror incomplete.") from None


if __name__ == "__main__":
    main()
