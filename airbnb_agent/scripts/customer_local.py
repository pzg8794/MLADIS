"""Read-only adapter for the canonical local database. Does not start the site."""
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path.home() / ".mladis-customers"


def forward(module):
    import fcntl
    import re
    import subprocess
    from django.db import transaction
    from bookings.calendar_paid import private_bytes
    from bookings.property_sync import digest, encode, persist, require

    with (ROOT/"forward.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with transaction.atomic():
            batches = {}
            for listing, groups in module.collect().items():
                name = module.feature_name(listing, "Customers")
                objects = {}
                for uid, group in groups.items():
                    thread = [dict(event_ref=e, reservation_ref=r) for _, e, r in sorted(group["events"])]
                    row = dict(customer_id=uid, version=1, previous=None,
                               ready_to_archive=group["closed"], thread=thread)
                    objects[digest(encode(row))] = row
                batches[name] = dict(listing=name, objects=objects)
            links = {}
            for stay in module.AirbnbGuestRecord.objects.filter(
                    customer_profile__isnull=False, item__isnull=False).select_related("customer_profile"):
                key = stay.source_message_id
                require(key not in links, "Ambiguous booking link")
                links[key] = [module.customer(stay.customer_profile), stay.airbnb_listing_id,
                              str(stay.check_in), str(stay.check_out)]
        snapshot = dict(batches=batches, links=links)
        sha = digest(encode(snapshot))
        receipt = ROOT/"forward.json"
        previous = json.loads(receipt.read_bytes())["digest"] if receipt.exists() else None
        if previous == sha:
            return
        host = json.loads(private_bytes(Path.home()/".mladis-calendar/collected/notice-worker.json"))["host"]
        require(re.fullmatch("[a-z][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", host), "Worker binding")
        result = subprocess.run([
            "/usr/bin/ssh", "-T", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=7",
            "-i", str(Path.home()/".ssh/google_compute_engine"), host,
            "cd ~/.mladis-jobs/customers && ~/airbnb_agent/.venv/bin/python -EsB customer_worker.py receive"],
            input=encode(dict(previous=previous, snapshot=snapshot)), capture_output=True,
            timeout=60, check=True)
        require(result.stdout.decode().strip() == sha, "Worker receipt mismatch")
        persist(receipt, dict(digest=sha))


def main():
    os.umask(0o077)
    for path in (ROOT, ROOT/"config.json", ROOT/"identity.key"):
        if path.resolve() != path or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
            raise ValueError("Unsafe binding")
    config = json.loads((ROOT/"config.json").read_bytes())
    base = Path(config["checkout"])
    db = base / "db.sqlite3"
    if not db.is_file() or db.resolve() != db or str(db) != config["database"]:
        raise ValueError("Wrong database")
    sys.path.insert(0, str(base))
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    import django
    from django.conf import settings
    if str(settings.DATABASES["default"]["NAME"]) != str(db):
        raise ValueError("Wrong database")
    settings.DATABASES["default"].update(NAME=db.as_uri()+"?mode=ro", OPTIONS={"uri":True})
    settings.MLADIS_DATASTORE_LIVE_SYNC_DRIVE = False
    settings.SECRET_KEY = (ROOT/"identity.key").read_text().strip()
    django.setup()
    from django.db import connection
    from bookings.models import BookingInquiry
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA query_only=ON")
        tables = set(connection.introspection.table_names())
    missing = {"bookings_reservationnotice", "bookings_reservationmessage"} - tables
    if len(missing) == 1 or bool(missing) == hasattr(BookingInquiry, "confirmation_notices"):
        raise ValueError("Customer message schema mismatch")
    spec = importlib.util.spec_from_file_location("bookings.customer_companion", ROOT/"customer_sync.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.NAMES = ROOT / "feature-names.json"
    module.LEGACY = bool(missing)
    if sys.argv[1:] == ["forward"]:
        return forward(module)
    if sys.argv[1:] == ["check"]:
        for listing, groups in module.collect().items():
            print(listing, len(groups), "closed", sum(g["closed"] for g in groups.values()))
        return
    if sys.argv[1:]:
        raise ValueError("Unexpected command")
    class LocalQueue(module.CustomerQueue):
        @classmethod
        def config(cls):
            if (settings.RUNNING_TESTS or str(settings.BASE_DIR) != str(base)
                    or connection.settings_dict["NAME"] != db.as_uri()+"?mode=ro"):
                raise ValueError("Not canonical local")
            for target in (ROOT/"pending", ROOT/"state.json"):
                if target.resolve() != target or target.stat().st_uid != os.getuid() or target.stat().st_mode & 0o077:
                    raise ValueError("Invalid queue")
            return config
    try:
        LocalQueue.run()
    except BlockingIOError:
        return
    except Exception as exc:
        from bookings.property_sync import persist
        info = {"error":type(exc).__name__}
        if hasattr(exc, "stderr"):
            err = (exc.stderr or b"").lower()
            info.update(tool=Path(exc.cmd[0]).name, quota=b"quota" in err or b"rate limit" in err)
        persist(ROOT/"failure.json", info)
        raise SystemExit(1)
    (ROOT/"failure.json").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
