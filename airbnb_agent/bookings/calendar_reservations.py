"""Reconcile explicit Airbnb reservations from the same validated Calendar fetch."""
from collections import Counter
from datetime import timedelta
import hashlib
import json
import os
import re
import tempfile

from django.db import transaction
from django.utils import timezone
from icalendar import Calendar

from .calendar_import import AirbnbICalSyncService as Sync
from .calendar_mirror import CalendarAnalytics
from .calendar_paid import private_bytes
from .models import AirbnbGuestRecord, AvailabilityBlock, BookableItem, BookingCategory


class ReservationRefresh:
    """Only reviewed references count as links. Never infer identities from a date."""

    def __init__(self, root):
        self.root = root

    def observe(self, feed, content, spans):
        self.items.add(feed.item_id)
        for event in Calendar.from_ical(content).walk("VEVENT"):
            uid = hashlib.sha256(event["UID"].encode()).hexdigest()
            if uid not in spans or not spans[uid][2]:
                continue
            codes = set(re.findall(r"\bHM[A-Z0-9]{8}\b", str(event.get("DESCRIPTION", ""))))
            key = "host-" + hashlib.sha256(codes.pop().encode()).hexdigest() if len(codes) == 1 else None
            self.refs[Sync.marker(feed.item_id, uid)] = key

    @transaction.atomic
    def reconcile(self, counts, reviewed):
        stays = list(BookableItem.objects.filter(category=BookingCategory.STAY, is_active=True)
                     .prefetch_related("physical_components"))
        listings = {s.pk: s.airbnb_listing_id for s in stays}
        blocks = list(AvailabilityBlock.objects.filter(notes__startswith="airbnb:v1:", is_active=True))
        reserved = [b for b in blocks if b.reason == Sync.reserved_label]
        if (set(listings) != self.items or len(blocks) != sum(counts)
                or len({b.notes for b in blocks}) != len(blocks) or not all(Sync.managed(b) for b in blocks)
                or {b.notes for b in reserved} != self.refs.keys()):
            raise ValueError("Calendar readback changed")
        projection = CalendarAnalytics.project(stays, private_feed_ids=self.items)
        valid = {(s["item_id"], s["start"], s["end"]) for s in projection["stays"] if s["source"] == "ical"}
        current = {key: [listing, a.isoformat(), b.isoformat()] if listings.get(item) == listing else None
                   for key, item, listing, a, b in
                   AirbnbGuestRecord.objects.filter(source_message_id__in=list(filter(None, self.refs.values())),
                                                     customer_profile__isnull=False, check_in__isnull=False,
                                                     check_out__isnull=False)
                   .values_list("source_message_id", "item_id", "airbnb_listing_id", "check_in", "check_out")}
        refs = Counter(self.refs.values())
        rows, linked = [], set()
        for block in reserved:
            key = self.refs[block.notes]
            start = block.start_date.isoformat()
            end = (block.end_date + timedelta(days=1)).isoformat()
            span = [listings[block.item_id], start, end]
            if not key or refs[key] != 1 or (block.item_id, start, end) not in valid:
                status = "ambiguous"
            elif (key in current and current[key] != span) or (key in reviewed and reviewed[key] != span):
                status = "changed"
            elif current.get(key) == span:
                status = "server_link"
                linked.add(key)
            elif reviewed.get(key) == span:
                status = "reviewed_reference"
                linked.add(key)
            else:
                status = "review"
            rows.append(dict(key=key, span=span, status=status))
        absent = sorted(key for key, span in reviewed.items()
                        if key not in refs and span[2] > timezone.localdate().isoformat())
        return rows, absent, dict(feeds=len(counts), ranges=sum(counts), reserved=len(rows),
                                  matched=len(linked), pending=len(rows)-len(linked), absent=len(absent),
                                  server_links=sum(r["status"] == "server_link" for r in rows))

    def run(self, links, release):
        self.refs, self.items = {}, set()
        counts = Sync.sync_private_feeds(links, observe=self.observe)
        reviewed = json.loads(private_bytes(self.root / "prepared" / "reviewed.json"))
        rows, absent, stats = self.reconcile(counts, reviewed)
        receipt = dict(stats, release=release, invocation=os.getenv("INVOCATION_ID"),
                       checked_at=timezone.now().isoformat())
        # Keep only an atomic private projection. Missing from iCal does not prove cancellation.
        target = self.root / "prepared" / "reservations.json"
        data = dict(receipt=receipt, active=rows, missing=absent)
        with tempfile.NamedTemporaryFile("w", dir=target.parent, delete=False) as out:
            try:
                json.dump(data, out, sort_keys=True)
                out.flush()
                os.fsync(out.fileno())
                os.replace(out.name, target)
            finally:
                if os.path.exists(out.name):
                    os.unlink(out.name)
        if json.loads(private_bytes(target)) != data:
            raise ValueError("Reservation readback failed")
        return receipt

