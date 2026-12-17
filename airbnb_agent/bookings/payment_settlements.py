"""Private derived host statements, never guest invoices or proof of a stay."""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256

from django.conf import settings

from .calendar_mirror import CalendarAnalytics, CalendarMirror
from .calendar_paid import PaidHistory, encoded, private_bytes, require
from .models import AirbnbGuestRecord, BookableItem, BookingCategory


class AirbnbSettlements:
    @classmethod
    def project(cls):
        ledger = PaidHistory(settings.MLADIS_CALENDAR_ROOT).current()
        require(ledger is not None)
        cutoff, source, _ = CalendarAnalytics.history(ledger)
        require(sum(row[1] for row in ledger["rows"]) == ledger["usd_cents"])
        listings = defaultdict(list)
        names = {}
        for stay in BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY):
            listings[stay.airbnb_listing_id].append(stay.pk)
            names[stay.pk] = stay.business_display_name

        guests = defaultdict(list)
        for guest in AirbnbGuestRecord.objects.filter(check_in__isnull=False, check_out__isnull=False).only(
            "airbnb_listing_id", "check_in", "check_out", "source_message_id", "item_id"
        ):
            guests[(guest.airbnb_listing_id, guest.check_in.isoformat(), guest.check_out.isoformat())].append(guest)

        # Test uniqueness over the whole ledger, never just the filtered page.
        spans = Counter(tuple(line) for _, _, lines in ledger["rows"] for line in lines)
        canceled = set(map(tuple, ledger["canceled"]))
        mapped = []
        for row in ledger["rows"]:
            sent, cents, lines = row
            require(lines and type(cents) is int and cents > 0)
            if any(line[0] == "other" for line in lines):
                require(all(line[0] == "other" for line in lines))
                continue
            mapped.append(row)

        entries = []
        for row, payout in zip(mapped, PaidHistory.for_owner(ledger, listings), strict=True):
            sent, cents, lines = row
            entry = {
                "sent": sent, "cents": cents, "currency": "USD",
                "listing": " + ".join(names[i] for i in payout["items"]),
                "amount": f"{Decimal(cents).scaleb(-2):,.2f} USD",
            }
            span = tuple(lines[0])
            matches = guests[span]
            if any(tuple(line) in canceled for line in lines):
                entry["review"] = "Cancellation"
            elif len(lines) != 1:
                entry["review"] = "Multiple lines"
            elif spans[span] != 1:
                entry["review"] = "Repeated stay"
            elif (len(matches) != 1 or not (matches[0].source_message_id or "").startswith("host-")
                  or matches[0].item_id != payout["items"][0] or span[2] > cutoff):
                entry["review"] = "Check guest link"
            else:
                entry.update(
                    reference=sha256(encoded([row, matches[0].source_message_id])).hexdigest(),
                    guest_record_id=matches[0].pk, check_in=span[1], check_out=span[2],
                )
            entries.append(entry)
        return {"object": "ops.payments.workspace", "kind": "host_settlements", "schema_version": 1,
                "as_of": cutoff, "calendar_source": source, "entries": entries}

    @classmethod
    def save_snapshot(cls):
        mirror = CalendarMirror()
        data = cls.project()
        digest = sha256(encoded(data)).hexdigest()
        name = f"prepared/payments-{digest}.json"
        path = mirror.root / name
        path.parent.mkdir(mode=0o700, exist_ok=True)
        require(path.parent.resolve() == path.parent and path.parent.stat().st_mode & 0o077 == 0)
        if not path.exists() and not path.is_symlink():
            mirror._write(name, data)
        require(private_bytes(path) == encoded(data))
        return digest, len(data["entries"]), sum("reference" in row for row in data["entries"])
