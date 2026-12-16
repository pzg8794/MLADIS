"""One-way import of Airbnb unavailable nights. Never create a reservation."""
from datetime import date, timedelta
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
import requests



class AirbnbICalSyncService:
    label = "Airbnb unavailable"
    reserved_label = "Airbnb reserved"
    max_bytes = 1_000_000

    @staticmethod
    def allowed(user):
        return user.has_perms([
            "bookings.change_calendarfeed", "bookings.add_availabilityblock",
            "bookings.change_availabilityblock", "bookings.delete_availabilityblock",
        ])

    @staticmethod
    def validate_url(item, url):
        try:
            link = urlsplit(url)
        except ValueError:
            raise ValidationError("Invalid Airbnb link.") from None
        # Current Airbnb exports are opaque. The host's listing page, not
        # the token, identifies the listing during initial connection.
        token = (link.netloc == "www.airbnb.com"
                 and re.fullmatch(r"/calendar/ical/t/[0-9a-f]{32}\.ics", link.path)
                 and not link.query)
        legacy = (link.path == f"/calendar/ical/{item.airbnb_listing_id}.ics"
                  and re.fullmatch(r"s=[A-Za-z0-9_-]+(?:&[A-Za-z0-9_-]+=[A-Za-z0-9_-]+)*", link.query))
        if not (len(url) <= 1000 and url.isascii() and url.isprintable()
                and link.scheme == "https" and link.netloc in {"www.airbnb.com", "airbnb.com"}
                and re.fullmatch(r"[0-9]+", item.airbnb_listing_id)
                and url == link.geturl() and (legacy or token) and not link.fragment):
            raise ValidationError("Use the Airbnb calendar export link for this listing.")

    @classmethod
    def fetch(cls, url):
        # Darwin getaddrinfo can abort a forked Gunicorn worker. Exec a fresh
        # interpreter for network I/O only; keep private feed URLs out of argv.
        if sys.platform == "darwin":
            try:
                response = subprocess.run(
                    [sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                    input=url.encode("ascii"), stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, timeout=15, env={},
                )
            except (OSError, subprocess.TimeoutExpired):
                raise ValidationError("Airbnb could not be reached. Try again.") from None
            if response.returncode:
                raise ValidationError("Airbnb download failed. Check the export link.")
            return response.stdout
        return cls._direct_fetch(url)

    @classmethod
    def _direct_fetch(cls, url):
        with requests.Session() as client:
            client.trust_env = False
            return cls._download(client, url)

    @classmethod
    def _download(cls, client, url):
        try:
            with client.get(url, timeout=(3, 8), allow_redirects=False, stream=True) as response:
                if response.status_code != 200:
                    raise ValidationError("Airbnb did not return a calendar. Check the export link.")
                body = bytearray()
                for chunk in response.iter_content(16384):
                    body.extend(chunk)
                    if len(body) > cls.max_bytes:
                        raise ValidationError("Calendar exceeds the import limit.")
                return bytes(body)
        except requests.RequestException:
            raise ValidationError("Airbnb could not be reached. Try again.") from None

    @staticmethod
    def parse(content, *, with_kind=False):
        from icalendar import Calendar

        try:
            raw = content.decode("utf-8-sig").strip()
            if not raw.startswith("BEGIN:VCALENDAR") or not raw.endswith("END:VCALENDAR"):
                raise ValueError
            cal = Calendar.from_ical(raw)
            events = cal.walk("VEVENT")
            if (cal.name != "VCALENDAR" or cal.errors or str(cal.get("VERSION")) != "2.0"
                    or "airbnb" not in str(cal.get("PRODID", "")).lower()
                    or len(events) != raw.upper().count("BEGIN:VEVENT") or len(events) > 1500
                    or len(events) != len(cal.subcomponents)):
                raise ValueError
            seen, spans = set(), {}
            for event in events:
                uid = event.get("UID")
                if (not isinstance(uid, str) or not uid.strip() or uid in seen or event.errors
                        or any(k in event for k in ("RRULE", "RDATE", "EXDATE", "RECURRENCE-ID"))):
                    raise ValueError
                seen.add(uid)
                if event.get("STATUS") == "CANCELLED":
                    continue
                start, stop = event.decoded("DTSTART"), event.decoded("DTEND")
                if type(start) is not date or type(stop) is not date or not 0 < (stop - start).days <= 3660:
                    raise ValueError
                # Preserve only the explicit channel classification, never guest text.
                reserved = (str(event.get("SUMMARY", "")).strip().casefold() == "reserved"
                            and event.get("STATUS", "CONFIRMED") == "CONFIRMED")
                dates = (start, stop - timedelta(days=1))
                spans[hashlib.sha256(uid.encode()).hexdigest()] = (*dates, reserved) if with_kind else dates
            return spans
        except Exception:
            raise ValidationError("Invalid or unsupported Airbnb calendar. Existing dates kept.") from None

    # A signed per-listing source key distinguishes imported blocks from staff notes.
    @staticmethod
    def marker(item_id, key):
        mac = salted_hmac("calendar.airbnb", f"{item_id}:{key}", algorithm="sha256").hexdigest()
        return f"airbnb:v1:{key}:{mac}"

    @classmethod
    def managed(cls, block):
        if not block.notes.startswith("airbnb:v1:"):
            return False
        return block.notes == cls.marker(block.item_id, block.notes.split(":")[2])

    @classmethod
    def sync(cls, feed, link=""):
        if not feed.is_active:
            raise ValidationError("This feed is inactive.")
        url = link.strip() or feed.airbnb_ical_url
        cls.validate_url(feed.item, url)
        spans = cls.parse(cls.fetch(url), with_kind=True)
        return cls._apply_spans(feed, spans, url)

    @classmethod
    def sync_private_feeds(cls, links, *, observe=None):
        """Linux: validate all exports before locking; keep private URLs outside Django."""
        from .models import BookingCategory, CalendarFeed

        feeds = list(CalendarFeed.objects.select_related("item").filter(
            is_active=True, item__category=BookingCategory.STAY, item__is_active=True,
        ).order_by("item_id"))
        if (not links or len(feeds) != len(links) or len(set(links.values())) != len(links)
                or {f.item.airbnb_listing_id for f in feeds} != set(links)):
            raise ValidationError("Incomplete or ambiguous feed binding.")
        for feed in feeds:
            url = links[feed.item.airbnb_listing_id]
            cls.validate_url(feed.item, url)
            if feed.airbnb_ical_url and feed.airbnb_ical_url != url:
                raise ValidationError("Conflicting feed binding.")
        exports = []
        for feed in feeds:
            content = cls.fetch(links[feed.item.airbnb_listing_id])
            spans = cls.parse(content, with_kind=True)
            if observe:
                observe(feed, content, spans)
            exports.append(spans)
        with transaction.atomic():
            return [cls._apply_spans(f, spans, f.airbnb_ical_url) for f, spans in zip(feeds, exports, strict=True)]

    @classmethod
    def _apply_spans(cls, feed, spans, url):
        from .models import AvailabilityBlock, CalendarFeed

        desired = {cls.marker(feed.item_id, key): span for key, span in spans.items()}
        now = timezone.now()
        with transaction.atomic():
            # Compare-and-set acquires SQLite's writer before reading managed blocks.
            changed = CalendarFeed.objects.filter(
                pk=feed.pk, item_id=feed.item_id, is_active=True, updated_at=feed.updated_at,
                airbnb_ical_url=feed.airbnb_ical_url, item__airbnb_listing_id=feed.item.airbnb_listing_id,
            ).update(airbnb_ical_url=url, last_checked_at=now, updated_at=now)
            if not changed:
                raise ValidationError("Calendar changed during import. Refresh and retry.")
            if url and CalendarFeed.objects.exclude(pk=feed.pk).filter(airbnb_ical_url=url).exists():
                raise ValidationError("This calendar is already connected to another stay.")
            existing = AvailabilityBlock.objects.filter(item_id=feed.item_id, notes__startswith="airbnb:v1:")
            for block in existing:
                if not cls.managed(block):
                    raise ValidationError("Unverified import identity. Existing dates kept.")
                span = desired.pop(block.notes, None)
                if span is None:
                    block.delete()
                    continue
                start, end, reserved = span
                reason = cls.reserved_label if reserved else cls.label
                if not block.is_active or (start, end, reason) != (block.start_date, block.end_date, block.reason):
                    block.start_date, block.end_date, block.reason = start, end, reason
                    block.is_active = True
                    block.save()
            for marker, (start, end, reserved) in desired.items():
                AvailabilityBlock.objects.create(item_id=feed.item_id, start_date=start, end_date=end,
                                                 reason=cls.reserved_label if reserved else cls.label, notes=marker)
            feed.refresh_from_db()
            feed.save(update_fields=["last_checked_at"])
        return len(spans)


if __name__ == "__main__":
    url = sys.stdin.buffer.read(1001).decode("ascii")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc not in {"airbnb.com", "www.airbnb.com"}
            or not parsed.path.startswith("/calendar/ical/") or len(url) > 1000):
        sys.exit(2)
    sys.stdout.buffer.write(AirbnbICalSyncService._direct_fetch(url))
