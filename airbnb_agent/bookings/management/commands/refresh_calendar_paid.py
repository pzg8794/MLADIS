"""Consume a redacted delta from the signed-in host. Never fetch credentials or write inventory."""
import fcntl
import json
import sys

from django.core.management.base import BaseCommand, CommandError

from bookings.calendar_mirror import CalendarAnalytics, CalendarMirror
from bookings.calendar_paid import PaidHistory, require
from bookings.models import BookableItem, BookingCategory


class Command(BaseCommand):
    help = "Validate Airbnb Paid prefix from stdin; --apply advances local history and Calendar Drive."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--anchor", action="store_true")

    def handle(self, *args, **options):
        try:
            mirror = CalendarMirror()
            store = PaidHistory(mirror.root)
            with (mirror.root / "paid.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                old = store.current()
                require(old)
                CalendarAnalytics.history(old)
                if options["anchor"]:
                    return json.dumps(old["rows"][:3])
                listings = list(BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY)
                                .exclude(airbnb_listing_id="").values_list("airbnb_listing_id", flat=True))
                require(sorted(listings) == sorted(old["listings"]))
                raw = sys.stdin.read(256_001)
                require(len(raw) <= 256_000)
                batch = json.loads(raw)
                new = store.advance(old, batch, listings)
                status = "validated"
                if options["apply"]:
                    if new != old:
                        store.commit(new, mirror)
                    receipt = mirror.root / "status.json"
                    collected = mirror.root / "collected/current.json"
                    expected = "airbnb-paid-" + CalendarAnalytics.history(new)[1] + ".json"
                    if (old != new or mirror.pending.exists() or not receipt.exists() or not collected.exists()
                            or json.loads(receipt.read_bytes()).get("status") != "sent"
                            or json.loads(collected.read_bytes()).get("paid_history") != expected):
                        mirror.drain(False)
                    status = "updated" if old != new else "unchanged"
                return f"{status}: {len(new['rows'])} payouts checked through {new['as_of']}"
        except (ValueError, OSError, TypeError, KeyError, RuntimeError, AttributeError):
            if options.get("traceback"):
                raise
            raise CommandError("Paid refresh incomplete. Check source, anchor, ledger and mirror status.") from None
