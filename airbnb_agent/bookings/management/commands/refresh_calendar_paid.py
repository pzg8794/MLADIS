"""Consume a redacted delta from the signed-in host. Never fetch credentials or write inventory."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from bookings.calendar_mirror import CalendarAnalytics, CalendarMirror
from bookings.calendar_paid import PaidHistory, encoded, private_bytes, require
from bookings.models import BookableItem, BookingCategory


class Command(BaseCommand):
    help = "Validate Airbnb Paid prefix from stdin; --apply advances local history and Calendar Drive."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--anchor", action="store_true")
        parser.add_argument("--scheduled", action="store_true",
                            help="Require today's private delta, pinned release and read-only Django DB.")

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
            if options["scheduled"]:
                require(not options["anchor"] and re.fullmatch("[0-9a-f]{32}", os.environ["INVOCATION_ID"]))
                app = Path.cwd()
                with (app / ".mladis-code-only/lock").open("rb") as lock:
                    fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
                    require(not (app / ".mladis-code-only/pending.json").exists())
                    release = json.loads((app / ".mladis-release-identity.json").read_bytes())
                    require(re.fullmatch("[0-9a-f]{40}", release["commit_sha"])
                            and os.environ["MLADIS_WORKER_RELEASE"] == release["commit_sha"])
                    db = Path(connection.settings_dict["NAME"])
                    require(connection.vendor == "sqlite" and db.is_file() and db.resolve() == db
                            and db == app / "db.sqlite3" and not settings.MLADIS_DATASTORE_ROOT)
                    with connection.cursor() as cursor:
                        cursor.execute("PRAGMA query_only=ON")
                    return self.refresh(options)
            return self.refresh(options)
        except (ValueError, OSError, TypeError, KeyError, RuntimeError, AttributeError):
            if options.get("traceback"):
                raise
            raise CommandError("Paid refresh incomplete. Check source, anchor, ledger and mirror status.") from None

    @staticmethod
    def incoming(root):
        day = timezone.localdate().isoformat()
        path = root / "incoming" / f"paid-{day}.json"
        require(path.is_file() and path.stat().st_size <= 256_000)
        raw = private_bytes(path)
        require(len(raw) <= 256_000)
        return raw

    def refresh(self, options):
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
            raw = self.incoming(mirror.root) if options["scheduled"] else sys.stdin.read(256_001)
            require(len(raw) <= 256_000)
            batch = json.loads(raw)
            scheduled = options["scheduled"] and options["apply"]
            pending = store.folder / "paid-inflight.json"
            current = old
            if scheduled:
                digest = hashlib.sha256(raw).hexdigest()
                if pending.exists() or pending.is_symlink():
                    marker = json.loads(private_bytes(pending))
                    if marker["input"] == digest:
                        # Revalidate against the original three anchors if the head
                        # advanced but the projection or receipt did not finish.
                        before = marker["before"]
                        require(re.fullmatch("[0-9a-f]{64}", before))
                        prior = private_bytes(store.folder / f"ledger-{before}.json")
                        require(hashlib.sha256(prior).hexdigest() == before)
                        old = json.loads(prior)
                        require(sorted(old["listings"]) == sorted(listings))
                        receipt = mirror.root / "paid-refresh.json"
                        if receipt.exists():
                            require(json.loads(receipt.read_bytes()).get("input_sha256") != digest)
            new = store.advance(old, batch, listings)
            require(current == old or current == new)
            status = "validated"
            if options["apply"]:
                if new != current:
                    if scheduled:
                        mirror._write("collected/paid-inflight.json", {
                            "before": hashlib.sha256(encoded(current)).hexdigest(), "input": digest,
                        })
                    store.commit(new, mirror)
                require(store.current() == new)
                sha = CalendarAnalytics.history(new)[1]
                if current != new or mirror.pending.exists() or not self.projection_hash(mirror, sha):
                    mirror.drain(False)
                prepared = self.projection_hash(mirror, sha)
                require(prepared)
                status = "updated" if old != new else "unchanged"
                mirror._write("paid-refresh.json", {
                    "checked_at": timezone.now().isoformat(), "status": status,
                    "as_of": new["as_of"], "rows": len(new["rows"]),
                    "added": len(new["rows"]) - len(old["rows"]),
                    "source_sha256": sha, "prepared_sha256": prepared,
                    **({"invocation": os.environ["INVOCATION_ID"],
                        "input_sha256": digest} if scheduled else {}),
                })
                if scheduled:
                    pending.unlink(missing_ok=True)
            return f"{status}: {len(new['rows'])} payouts checked through {new['as_of']}"
