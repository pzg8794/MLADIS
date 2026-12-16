"""Reviewed, minimal Airbnb import into the existing guest aggregate, never inventory."""
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from functools import cached_property

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.crypto import constant_time_compare

from .airbnb_import import AirbnbGuestImportService
from .calendar_mirror import CalendarAnalytics
from .models import AirbnbGuestRecord, BookableItem, BookingCategory, ContactSource, CustomerProfile


class ReviewedGuestImport(AirbnbGuestImportService):
    # A confirmation identifies a reservation, not a person. Never reuse a
    # profile by display name or import consent or account credentials.
    required = ("bookings.add_customerprofile", "bookings.add_airbnbguestrecord")
    code_pattern = re.compile(r"HM[A-Z0-9]{8}")
    max_bytes = 1_000_000

    @staticmethod
    def _date(value):
        for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                continue
        raise ValueError

    def parse(self, raw):
        if len(raw.encode()) > self.max_bytes:
            raise ValidationError("Choose a file smaller than 1 MB.")
        try:
            raw = raw.lstrip("\ufeff").strip()
            if raw.startswith(("{", "[")):
                rows = json.loads(raw)
                if isinstance(rows, dict):
                    rows = rows.get("guest_contact_list", rows.get("messages", rows.get("responses")))
            else:
                rows = list(csv.DictReader(io.StringIO(raw)))
            if not isinstance(rows, list) or not 1 <= len(rows) <= 1000 or not all(isinstance(r, dict) for r in rows):
                raise ValueError
        except (ValueError, csv.Error, RecursionError):
            raise ValidationError("Use a structured Airbnb CSV or JSON file with 1 to 1,000 rows.") from None
        return rows

    def _normalize(self, row):
        fields = {re.sub(r"[ -]", "_", str(k).strip().lower()): str(v or "").strip() for k, v in row.items()}
        code = fields.get("confirmation_code", "").upper()
        name = fields.get("guest_name") or fields.get("guest", "")
        listing = fields.get("airbnb_listing_id") or fields.get("listing_id")
        if not listing:
            listing = self.parser.LISTING_IDS_BY_TITLE.get(fields.get("listing") or fields.get("listing_title"))
        start, end = fields.get("check_in") or fields.get("start_date"), fields.get("check_out") or fields.get("end_date")
        if "body" in fields:
            if not re.match(r"^(reservation confirmed|reserva confirmada)\b", fields.get("subject", ""), re.I):
                raise ValueError
            found = set(re.findall(r"\bHM[A-Z0-9]{8}\b", fields["body"]))
            if len(found) != 1:
                raise ValueError
            code = found.pop()
            parsed = self.parser.parse_message({"body": fields["body"], "subject": fields["subject"]})
            listing, start, end = parsed.airbnb_listing_id, str(parsed.check_in), str(parsed.check_out)
            arrival = re.match(r"^(?:reservation confirmed|reserva confirmada)\s*[-:–]\s*(.+?)\s+(?:arrives|llega)\b",
                               fields["subject"], re.I)
            name = arrival.group(1) if arrival else parsed.guest_name or name
        name = re.sub(r"\u2068([^\u2069]+)\u2069", r"\1", name)
        if not self.code_pattern.fullmatch(code):
            raise ValueError
        if (not listing or not start or not end or not 1 <= len(name) <= 160
                or not name[0].isalpha() or any(c in name for c in "\r\n<>@") or not name.isprintable()):
            raise ValueError
        if fields.get("status", "").lower() not in ("", "confirmed", "completed", "paid", "past guest", "upcoming"):
            raise ValueError
        return code, name, listing, self._date(start), self._date(end)

    @staticmethod
    def calendar_matches(*, private_feed_ids=()):
        stays = list(BookableItem.objects.filter(category=BookingCategory.STAY, is_active=True)
                     .prefetch_related("physical_components"))
        listings = defaultdict(list)
        for item in stays:
            listings[item.airbnb_listing_id].append(item)
        calendar = CalendarAnalytics.project(stays, private_feed_ids=private_feed_ids)
        spans = {(s["item_id"], s["start"], s["end"]): s["source"] for s in calendar["stays"]
                 if s["source"] in ("ical", "paid")}
        return listings, spans, calendar["as_of"]

    def _resolve_labels(self, row, listings, spans):
        """Resolve yearless host notices against one existing stay, never today's year."""
        matches = listings.get(str(row.get("listing_id", "")), ())
        if len(matches) != 1:
            raise ValueError
        received = self._date(str(row.get("received", "")))
        labels = (row.get("arrival_label"), row.get("departure_label"))

        def label(day):
            return f"{day:%a, %b} {day.day}"

        candidates = []
        for item_id, start, end in spans:
            if item_id != matches[0].pk:
                continue
            arrival, departure = self._date(start), self._date(end)
            if (label(arrival), label(departure)) == labels and -1 <= (arrival - received).days <= 365:
                candidates.append((start, end))
        if len(candidates) != 1:
            raise ValueError
        start, end = candidates[0]
        return dict(row, check_in=start, check_out=end)

    def review(self, raw, *, private_feed_ids=()):
        listings, spans, cutoff = self.calendar_matches(private_feed_ids=private_feed_ids)
        records = list(AirbnbGuestRecord.objects.select_related("customer_profile"))
        existing = {r.source_message_id: r for r in records}
        occupied = {(r.airbnb_listing_id, r.check_in, r.check_out) for r in records}
        rows, invalid = [], []
        for i, row in enumerate(self.parse(raw), 1):
            try:
                if "arrival_label" in row or "departure_label" in row:
                    row = self._resolve_labels(row, listings, spans)
                rows.append((i, *self._normalize(row)))
            except (TypeError, ValueError, OverflowError):
                invalid.append({"number": i, "result": "Review missing or unsupported fields"})
        codes = defaultdict(set)
        dates = defaultdict(set)
        for _, code, name, listing, start, end in rows:
            codes[code].add((name, listing, start, end))
            dates[listing, start, end].add(code)
        report, ready, seen = invalid, [], set()
        for i, code, name, listing, start, end in rows:
            item = listings[listing][0] if len(listings[listing]) == 1 else None
            source = spans.get((item.pk, start.isoformat(), end.isoformat())) if item else None
            key = "host-" + hashlib.sha256(code.encode()).hexdigest()
            previous = existing.get(key)
            if len(codes[code]) != 1 or len(dates[listing, start, end]) != 1:
                result = "Conflicting source rows"
            elif code in seen:
                result = "Duplicate"
            elif not source:
                result = "No current Calendar match"
            elif previous:
                result = "Already loaded" if (
                    previous.guest_name, previous.item_id, previous.check_in, previous.check_out
                ) == (name, item.pk, start, end) and previous.customer_profile_id else "Existing record differs"
            elif (listing, start, end) in occupied:
                result = "Review existing stay"
            else:
                result = "Ready"
                ready.append((key, name, item, start, end, source))
            seen.add(code)
            report.append(dict(number=i, name=name, listing=item.name if item else "Unmatched",
                               dates=f"{start} to {end}", source=source or "", result=result))
        return sorted(report, key=lambda r: r["number"]), ready, cutoff

    @staticmethod
    def digest(report, ready):
        payload = [report, [(key, item.pk) for key, _, item, *_ in ready]]
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

    def preview(self, raw, *, private_feed_ids=()):
        report, ready, cutoff = self.review(raw, private_feed_ids=private_feed_ids)
        counts = Counter(row["result"] for row in report)
        return dict(rows=report, counts=dict(counts), ready=len(ready), cutoff=cutoff, digest=self.digest(report, ready))

    @transaction.atomic
    def apply(self, raw, expected):
        report, ready, _ = self.review(raw)
        if not ready or not constant_time_compare(expected, self.digest(report, ready)):
            raise ValidationError("The preview changed. Review the current data before loading.")
        for key, name, item, start, end, source in ready:
            profile = CustomerProfile.objects.create(name=name, source=ContactSource.AIRBNB)
            AirbnbGuestRecord.objects.create(
                guest_name=name, customer_profile=profile, item=item, airbnb_listing_id=item.airbnb_listing_id,
                source_message_id=key, listing_title=item.business_display_name,
                source_email_subject="Airbnb host history" if source == "paid" else "Airbnb host calendar",
                check_in=start, check_out=end,
            )
        return len(ready)


class GuestCalendarEvidence:
    """One lazy projection per directory read. A stored import is not proof of a current stay."""

    @cached_property
    def matches(self):
        return ReviewedGuestImport.calendar_matches()

    def source(self, record):
        if not record.check_in or not record.check_out or not (record.source_message_id or "").startswith("host-"):
            return None
        listings, spans, _ = self.matches
        items = listings.get(record.airbnb_listing_id, ())
        if len(items) == 1 and items[0].pk == record.item_id:
            return spans.get((record.item_id, record.check_in.isoformat(), record.check_out.isoformat()))
        return None
