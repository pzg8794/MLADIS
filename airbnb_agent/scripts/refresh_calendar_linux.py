"""Pinned sidecar for a compatible Django release; no site restart or URL persistence."""
import fcntl
import json
import os
from pathlib import Path
import sys


def run():
    app = Path.cwd()
    jobs = Path(__file__).resolve().parent
    sys.path[:0] = [str(app), str(jobs / "lib")]
    import django

    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    release = json.loads((app / ".mladis-release-identity.json").read_bytes())["commit_sha"]
    if release != os.environ["MLADIS_WORKER_RELEASE"] or (app / ".mladis-code-only/pending.json").exists():
        raise RuntimeError("Unexpected application release")
    django.setup()
    from django.conf import settings
    from django.db import connection
    import bookings

    # Extend this process only with the pinned importer, not a second Django installation.
    bookings.__path__.insert(0, str(jobs / "bookings"))
    from bookings.calendar_import import AirbnbICalSyncService
    from bookings.models import AvailabilityBlock

    db = app / "db.sqlite3"
    if (connection.vendor != "sqlite" or not db.is_file() or db.resolve() != db
            or Path(connection.settings_dict["NAME"]) != db or settings.MLADIS_DATASTORE_ROOT):
        raise RuntimeError("Unexpected runtime")
    links = json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"]) / "feeds.json").read_bytes())
    if sorted(links) != sorted(os.environ["MLADIS_LISTINGS"].split(",")):
        raise RuntimeError("Unexpected listing set")
    with (jobs / "calendar.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        counts = AirbnbICalSyncService.sync_private_feeds(links)
        blocks = AvailabilityBlock.objects.filter(notes__startswith="airbnb:v1:", is_active=True)
        if (blocks.count() != sum(counts)
                or not all(AirbnbICalSyncService.managed(b) for b in blocks)):
            raise RuntimeError("Inventory readback")
        print(json.dumps({"feeds": len(counts), "ranges": sum(counts),
                          "reserved": blocks.filter(reason=AirbnbICalSyncService.reserved_label).count(),
                          "release": release, "invocation": os.getenv("INVOCATION_ID")}))


if __name__ == "__main__":
    try:
        with Path(".mladis-code-only/lock").open("rb") as release_lock:
            fcntl.flock(release_lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            run()
    except Exception as error:
        sys.exit("Calendar refresh incomplete: " + type(error).__name__)
