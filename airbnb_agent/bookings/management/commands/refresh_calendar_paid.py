"""Consume a redacted delta from the signed-in host. Never fetch credentials or write inventory."""
import fcntl
import hashlib
import json
import sys

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from bookings.calendar_mirror import CalendarAnalytics, CalendarMirror
from bookings.calendar_paid import PaidHistory, private_bytes, require
from bookings.models import BookableItem, BookingCategory


class Command(BaseCommand):
    help = "Validate Airbnb Paid prefix from stdin; --apply advances local history and Calendar Drive."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--anchor", action="store_true")

    @staticmethod
    def projection_hash(mirror, sha):
        """Check the complete local mirror chain, not just its last upload status."""
        try:
            receipt = json.loads((mirror.root / "status.json").read_bytes())
            source = json.loads(private_bytes(mirror.root / "collected/current.json"))
            raw = private_bytes(mirror.root / "prepared/current.json")
            digest = hashlib.sha256(raw).hexdigest()
            if (receipt["status"] == "sent" and receipt["sha256"] == source["sha256"] == digest
                    and source["paid_history"] == f"airbnb-paid-{sha}.json" and source["bytes"] == len(raw)
                    and json.loads(raw)["analytics"]["source_sha256"] == sha):
                return digest
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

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
                    require(store.current() == new)
                    sha = CalendarAnalytics.history(new)[1]
                    if old != new or mirror.pending.exists() or not self.projection_hash(mirror, sha):
                        mirror.drain(False)
                    prepared = self.projection_hash(mirror, sha)
                    require(prepared)
                    status = "updated" if old != new else "unchanged"
                    mirror._write("paid-refresh.json", {
                        "checked_at": timezone.now().isoformat(), "status": status,
                        "as_of": new["as_of"], "rows": len(new["rows"]),
                        "added": len(new["rows"]) - len(old["rows"]),
                        "source_sha256": sha, "prepared_sha256": prepared,
                    })
                return f"{status}: {len(new['rows'])} payouts checked through {new['as_of']}"
        except (ValueError, OSError, TypeError, KeyError, RuntimeError, AttributeError):
            if options.get("traceback"):
                raise
            raise CommandError("Paid refresh incomplete. Check source, anchor, ledger and mirror status.") from None
