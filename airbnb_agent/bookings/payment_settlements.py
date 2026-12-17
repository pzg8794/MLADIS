"""Private derived host statements, never guest invoices or proof of a stay."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
import json
import re
from hashlib import sha256

from django.conf import settings

from .calendar_mirror import CalendarAnalytics, CalendarMirror
from .calendar_paid import PaidHistory, encoded, private_bytes, require
from .models import AirbnbGuestRecord, BookableItem, BookingCategory


class ReviewedPayouts:
    """Private, signed-integer transfer details. No inventory or guest mutations."""
    kinds = {
        "reservation": "Reservation payout", "adjustment": "Adjustment",
        "resolution": "Resolution payout", "resolution_adjustment": "Resolution adjustment",
        "fee": "Cancellation fee", "refund": "Cancellation fee refund",
    }
    states = {
        "standard": "", "canceled": "Cancellation related",
        "conflict": "Calendar cancellation flag unconfirmed",
        "supplement": "Additional Paid line outside Calendar extract",
        "amended": "Original dates before extension",
    }
    sources = {"host": "Airbnb Paid details", "notice": "Airbnb payout notice",
               "both": "Airbnb Paid details and payout notice"}

    def __init__(self, root):
        self.rows = {}
        head = root / "collected" / "payment-review-head.json"
        if not head.exists() and not head.is_symlink():
            return
        digest = json.loads(private_bytes(head))
        require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest))
        raw = private_bytes(head.with_name(f"payment-review-{digest}.json"))
        require(sha256(raw).hexdigest() == digest)
        data = json.loads(raw)
        require(data["schema_version"] == 1 and isinstance(data["rows"], dict))
        self.rows = data["rows"]

    def statement(self, row, listings, names, canceled, recovered=(), pending=()):
        review = self.rows.get(sha256(encoded(row)).hexdigest())
        if review is None:
            return None
        source = self.sources[review["source"]]
        detail = review["lines"]
        # The original extract sometimes stopped before the last visible detail.
        # Only allow an explicitly reviewed suffix, never change the source lines.
        require([line["span"] for line in detail[:len(row[2])]] == row[2])
        parts = []
        for i, line in enumerate(detail):
            listing, start, end = line["span"]
            cents, kind, state = line["cents"], line["kind"], line["state"]
            require(len(listings.get(listing, [])) == 1 and date.fromisoformat(start) < date.fromisoformat(end))
            require(type(cents) is int and cents != 0)
            require((cents < 0) == (kind in {"adjustment", "resolution_adjustment", "fee"}))
            require((i >= len(row[2])) == (state == "supplement"))
            require(tuple(line["span"]) not in canceled or state in {"canceled", "conflict"})
            note = self.states[state]
            if state == "supplement" and tuple(line["span"]) in recovered:
                note = "Matched to Calendar"
            if tuple(line["span"]) in pending:
                note = "Stay dates under review; excluded from Calendar counts"
            parts.append({
                "listing": names[listings[listing][0]], "check_in": start, "check_out": end,
                "kind": self.kinds[kind], "note": note, "cents": cents,
                "amount": f"{Decimal(cents).scaleb(-2):,.2f} USD",
            })
        require(sum(part["cents"] for part in parts) == row[1])
        return {"parts": parts, "evidence": source,
                "listing": " + ".join(dict.fromkeys(part["listing"] for part in parts)),
                "reference": sha256(encoded([row, review])).hexdigest()}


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
        recovered = PaidHistory.reviewed_spans(ledger)
        pending = set(map(tuple, ledger.get("pending_review", [])))
        mapped = []
        for row in ledger["rows"]:
            sent, cents, lines = row
            require(lines and type(cents) is int and cents > 0)
            if any(line[0] == "other" for line in lines):
                require(all(line[0] == "other" for line in lines))
                continue
            mapped.append(row)

        reviewed = ReviewedPayouts(CalendarMirror().root)
        require(len({encoded(row) for row in mapped}) == len(mapped))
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
            statement = reviewed.statement(row, listings, names, canceled, recovered, pending)
            if statement:
                entry.update(statement)
            elif any(tuple(line) in pending for line in lines):
                entry["review"] = "Dates under review"
            elif any(tuple(line) in canceled for line in lines):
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
        return {"object": "ops.payments.workspace", "kind": "host_settlements", "schema_version": 2,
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
