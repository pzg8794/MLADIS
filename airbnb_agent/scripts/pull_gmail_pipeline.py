"""Pull verified Airbnb events through the Calendar transport; publish no CRM or settlement writes."""
import fcntl
from hashlib import sha256
import json
import os
import subprocess
import tempfile
import time

from cryptography.fernet import Fernet
from django.conf import settings


def project(events, matches, records):
    rows, blocked, review = {}, set(), 0
    for event in events:
        if event["kind"] == "review":
            blocked.update(event["holds"])
            review += 1
        elif event["kind"] == "reservation":
            key, row = event["key"], event["row"]
            if key != "host-" + sha256(row["confirmation_code"].encode()).hexdigest():
                raise ValueError("confirmation binding")
            prior = rows.setdefault(key, row)
            if matches.get(key) != "calendar_match" or prior != row:
                blocked.add(key)
        elif event["kind"] != "payout":
            raise ValueError("unsupported notice")
    return dict(rows=[r for k, r in rows.items() if k not in blocked],
                review=review+len(blocked.intersection(rows)), notices=records, settled=False)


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

    def __call__(self, data, envelopes, matches):
        from bookings.calendar_paid import require
        require(data["through"] >= self.prev.get("through", 0))
        require(set(self.prev.get("sources", {})) <= envelopes.keys())
        events = []
        for key, token in envelopes.items():
            event = json.loads(self.cipher.decrypt(token.encode()))
            require(event["id"] == key and 0 < event["received"] <= data["through"]+60)
            events.append(event)
        events.sort(key=lambda e: (e["received"], e["id"]))
        batch = project(events, matches, data["records"])
        sources = {e["id"]: self.publish("raw", e) for e in events}
        require(self.prev.get("sources", {}).items() <= sources.items())
        index = self.publish("prepared", dict(ordered=list(sources.values()), matches=matches,
                                             notices=data["records"]))
        mined = self.publish("mined", dict(prepared=index, **batch))
        self.next = dict(through=data["through"], sources=sources, objects=self.objects,
                         prepared=index, mined=mined,
                         snapshot=self.cipher.encrypt(json.dumps(batch).encode()).decode())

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


def main():
    import django
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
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
            publisher.commit()
            box._save(status, dict(at=time.time(), ok=True, through=publisher.next["through"]))
        except Exception:
            box._save(status, dict(at=time.time(), ok=False))
            raise SystemExit("Gmail projection incomplete; check worker and private Drive bindings.") from None
        try:
            publisher.mirror()
        except (OSError, subprocess.SubprocessError):
            raise SystemExit("Private Drive upload pending; local snapshot ready.") from None


if __name__ == "__main__":
    main()
