"""Emit only reviewed, Paid-supported opaque references to a private pipe, never a terminal."""
import fcntl
import hashlib
import json
from pathlib import Path
import re
import sys


def snapshot():
    from bookings.calendar_mirror import CalendarAnalytics, CalendarMirror
    from bookings.calendar_paid import PaidHistory, private_bytes
    from bookings.guest_gmail import GuestMailbox
    from bookings.management.commands.refresh_calendar_paid import Command
    from bookings.models import AirbnbGuestRecord
    from django.db import connection

    mirror = CalendarMirror()
    box = GuestMailbox()
    with (box.folder / "gmail.lock").open("rb") as mail, (mirror.root / "paid.lock").open("rb") as paid:
        for lock in (mail, paid):
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA query_only=ON")
        data = private_bytes(box.file)
        state = json.loads(data)
        progress = json.loads(private_bytes(box.folder / "gmail-progress.json"))
        if (hashlib.sha256(data).hexdigest() != progress["sha256"] or state["pending"] or "started" in state
                or json.loads(private_bytes(box.folder / "daily-private.json"))["held_names"]):
            raise ValueError("Outstanding review")
        excluded = {"host-" + hashlib.sha256(c.encode()).hexdigest() for c in state["held"]}
        ledger = PaidHistory(mirror.root).current()
        cutoff, sha, spans = CalendarAnalytics.history(ledger)
        if not ledger or mirror.pending.exists() or not Command.projection_hash(mirror, sha):
            raise ValueError("Unverified history")
        refs = {}
        rows = AirbnbGuestRecord.objects.filter(customer_profile__isnull=False,
                                                source_message_id__startswith="host-").values_list(
            "source_message_id", "airbnb_listing_id", "item__airbnb_listing_id", "check_in", "check_out")
        for key, listing, item_listing, arrival, departure in rows:
            if (listing, arrival, departure) not in spans:
                continue
            if listing != item_listing or not re.fullmatch("host-[a-f0-9]{64}", key):
                raise ValueError("Unresolved reference")
            refs[key] = [listing, arrival.isoformat(), departure.isoformat()]
        if len(refs) != len(spans) or len(set(map(tuple, refs.values()))) != len(spans):
            raise ValueError("History does not match the reviewed guest set")
        return dict(as_of=cutoff, source_sha256=sha, payout_rows=len(ledger["rows"]), paid=refs,
                    held=sorted(excluded.intersection(refs)))


if __name__ == "__main__":
    import os
    import stat
    if not stat.S_ISFIFO(os.fstat(sys.stdout.fileno()).st_mode):
        sys.exit("A private pipe is required.")
    sys.path.insert(0, str(Path.cwd()))
    import django
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    django.setup()
    print(json.dumps(snapshot(), sort_keys=True, separators=(",", ":")))
