"""On-demand customer backup. Invoked over the existing pinned worker SSH channel."""
import fcntl
import os
from pathlib import Path
import re
import sys
from uuid import UUID

ROOT = Path.home() / ".mladis-jobs/customers"
sys.path.insert(0, str(ROOT.parent / "maintenance/bin"))
from scripts import maintenance_linux as worker
from bookings.maintenance_version import digest, encode, require


def validate(batch):
    require(set(batch) == {"listing", "objects"})
    require(batch["listing"] in ("G101Customers", "G102Customers", "G0Customers"))
    require(isinstance(batch["objects"], dict) and batch["objects"])
    for sha, row in batch["objects"].items():
        require(digest(encode(row)) == sha)
        require(set(row) == {"customer_id", "version", "previous", "ready_to_archive", "thread"})
        uid, version = row["customer_id"], row["version"]
        require(str(UUID(uid)) == uid and UUID(uid).version == 4)
        require(type(version) is int and version > 0 and type(row["ready_to_archive"]) is bool)
        previous = "release-" + uid + (f"-v{version-1:03}" if version > 2 else "")
        require(row["previous"] == (previous if version > 1 else None))
        require(isinstance(row["thread"], list) and row["thread"])
        for entry in row["thread"]:
            require(set(entry) == {"reservation_ref", "event_ref"})
            require(all(re.fullmatch("[a-f0-9]{64}", v) for v in entry.values()))


def main():
    import json
    os.umask(0o077)
    for path in (ROOT, ROOT/"state", ROOT/"binding.json"):
        require(path.resolve() == path and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077)
    worker.STATE = ROOT / "state"
    batch = json.load(sys.stdin)
    validate(batch)
    with (worker.STATE / "backup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        archive = worker.Archive(worker.read(ROOT/"binding.json")[batch["listing"]])
        receipt = archive.put(encode(batch))
        receipt.update(listing=batch["listing"], objects=len(batch["objects"]))
        worker.write(worker.STATE / (receipt["sha256"] + ".json"), encode(receipt))
        sys.stdout.buffer.write(encode(receipt))


if __name__ == "__main__":
    main()
