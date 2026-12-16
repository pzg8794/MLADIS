"""Calendar-only projection. The broad object-lake switch stays independent."""
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .data_lake import DataLakeDriveMirror
from .calendar_import import AirbnbICalSyncService
from .calendar_paid import PaidHistory, encoded, private_bytes
from .models import AvailabilityBlock, BookableItem, BookingCategory, BookingInquiry
from .services import BookingCalendarService, CustomerAccountService


class CalendarAnalytics:
    """Read-only channel evidence, never a source of sellable inventory."""

    @staticmethod
    def can_view_payouts(user):
        # The agent administrator is also a superuser. Staff access is not ownership.
        if not (user.is_authenticated and user.is_active and user.is_staff and user.is_superuser):
            return False
        username = user.get_username().strip().casefold()
        if not username or username not in {name.casefold() for name in settings.MLADIS_WORKBOARD_OWNER_USERNAMES}:
            return False
        email = CustomerAccountService.verified_email(user)
        return bool(email and email in {address.lower() for address in settings.MLADIS_WORKBOARD_OWNER_EMAILS})

    @staticmethod
    def history(ledger=None):
        root = Path(settings.MLADIS_CALENDAR_ROOT).expanduser()
        if not root.is_absolute() or root.resolve() != root:
            raise ValueError
        source = root / "collected" / "airbnb-paid.json"
        checksum = source.with_suffix(".sha256")
        ledger = ledger or PaidHistory(root).current()
        if ledger:
            expected = hashlib.sha256(encoded(PaidHistory.sanitized(ledger))).hexdigest()
            source = source.with_name(f"airbnb-paid-{expected}.json")
        else:
            expected = private_bytes(checksum).decode().strip()
        data = private_bytes(source)
        sha = hashlib.sha256(data).hexdigest()
        if sha != expected:
            raise ValueError
        doc = json.loads(data)
        if (doc["object"], doc["source"], doc["schema_version"]) != ("ops.calendar", "airbnb.paid", 1):
            raise ValueError
        cutoff = date.fromisoformat(doc["as_of"])
        if cutoff > timezone.localdate():
            raise ValueError
        spans = set()
        for row in doc["stays"]:
            listing = row["listing_id"]
            start, end = date.fromisoformat(row["check_in"]), date.fromisoformat(row["check_out"])
            if not listing.isdecimal() or not start < end <= cutoff:
                raise ValueError
            if row.get("canceled") is not True:
                spans.add((listing, start, end))
        return cutoff.isoformat(), sha, spans

    @classmethod
    def project(cls, stays, *, owner=False, private_feed_ids=()):
        units = {s.pk: {c.pk for c in s.physical_components.all()} or {s.pk} for s in stays}
        listings = {}
        for stay in stays:
            if stay.airbnb_listing_id:
                listings.setdefault(stay.airbnb_listing_id, []).append(stay.pk)
        direct = BookingInquiry.objects.filter(
            item_id__in=units, status__in=BookingCalendarService.ACTIVE_BOOKING_STATUSES,
            is_admin_test=False, check_in__isnull=False, check_out__isnull=False,
        ).values_list("item_id", "check_in", "check_out")
        spans = {key: "direct" for key in direct if key[1] < key[2]}
        excluded = 0
        extra = {}
        try:
            ledger = PaidHistory(settings.MLADIS_CALENDAR_ROOT).current() if owner else None
            as_of, sha, paid = cls.history(ledger)
            if ledger:
                extra["payouts"] = PaidHistory.for_owner(ledger, listings)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            as_of, sha, paid = None, None, set()
        for listing, start, end in paid:
            ids = listings.get(listing, [])
            if len(ids) != 1:
                excluded += 1
                continue
            spans.setdefault((ids[0], start, end), "paid")
        blocks = {}
        reserved = AvailabilityBlock.objects.filter(
            item_id__in=units, is_active=True, reason=AirbnbICalSyncService.reserved_label,
            item__calendar_feed__is_active=True,
        )
        if private_feed_ids:
            reserved = reserved.filter(item_id__in=private_feed_ids)
        else:
            reserved = reserved.exclude(item__calendar_feed__airbnb_ical_url="")
        for block in reserved:
            if AirbnbICalSyncService.managed(block):
                key = block.item_id, block.start_date, block.end_date + timedelta(days=1)
                blocks[block.pk] = key
                spans.setdefault(key, "ical")

        # Payout adjustments can leave incompatible old and new date ranges.
        # Keep direct confirmations authoritative; quarantine conflicting channel dates.
        active, conflicts = [], set()
        for key in sorted(spans, key=lambda x: x[1]):
            active = [other for other in active if other[2] > key[1]]
            for other in active:
                if units[key[0]] & units[other[0]]:
                    conflicts.update(k for k in (key, other) if spans[k] != "direct")
            active.append(key)
        return {
            **extra,
            "as_of": as_of, "source_sha256": sha, "excluded": excluded + len(conflicts),
            "reserved_blocks": sorted(pk for pk, key in blocks.items() if key not in conflicts),
            "stays": [
                {"item_id": item, "start": start.isoformat(), "end": end.isoformat(), "source": source}
                for (item, start, end), source in sorted(spans.items())
                if (item, start, end) not in conflicts
            ],
        }


class CalendarMirror:
    watched = {"bookings.bookableitem", "bookings.calendarfeed", "bookings.bookinginquiry",
               "bookings.availabilityblock", "bookings.dailypriceoverride"}

    @classmethod
    def enabled(cls):
        return bool(settings.MLADIS_CALENDAR_ROOT and settings.MLADIS_CALENDAR_DRIVE_FOLDER_ID)

    def __init__(self):
        self.root = Path(settings.MLADIS_CALENDAR_ROOT).expanduser()
        if not self.enabled() or not self.root.is_absolute() or self.root.resolve() != self.root:
            raise ValueError("Calendar mirror not configured.")
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.stat().st_mode & 0o077 or self.root.stat().st_uid != os.getuid():
            raise ValueError("Calendar mirror requires a private directory.")
        self.pending = self.root / "pending"

    @classmethod
    def changed(cls, model, using):
        if cls.enabled() and model in cls.watched:
            transaction.on_commit(cls.enqueue, using=using, robust=True)

    @classmethod
    def enqueue(cls):
        mirror = cls()
        mirror.pending.touch(mode=0o600)
        # One worker per pending batch. The worker owns the upload lock, not the web request.
        import fcntl
        with (mirror.root / "dispatch.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if (mirror.root / "active").exists():
                pid = (mirror.root / "active").read_text().strip()
                if pid.isdecimal():
                    try:
                        os.kill(int(pid), 0)
                        return
                    except ProcessLookupError:
                        pass
            child = subprocess.Popen(
                [sys.executable, "-B", "manage.py", "mirror_calendar", "--queued"],
                cwd=settings.BASE_DIR, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            (mirror.root / "active").write_text(str(child.pid))

    @staticmethod
    def projection(first_month):
        service = BookingCalendarService()
        stays = []
        items = BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY).order_by("slug")
        for item in items:
            nights = []
            month = first_month
            for _ in range(12):
                for week in service.build_month(item, month)["weeks"]:
                    for day in week:
                        if day["in_month"]:
                            price = day["price"]
                            nights.append({
                                "date": day["date"].isoformat(), "state": day["status"],
                                "price": None if price is None else f"{price:.2f}",
                                "price_source": day["price_source"] if price is not None else None,
                            })
                month = (month + timedelta(days=32)).replace(day=1)
            stays.append({"stay": item.slug, "nights": nights, "physical_components":
                          sorted(item.physical_components.values_list("slug", flat=True))})
        return stays

    def publish(self, queued):
        month = timezone.localdate().replace(day=1)
        with transaction.atomic():
            stays = self.projection(month)
            analytics = CalendarAnalytics.project(BookableItem.objects.filter(
                is_active=True, category=BookingCategory.STAY).prefetch_related("physical_components"))
            analytics.pop("reserved_blocks")
        context = {"schema_version": 1, "object": "ops.calendar", "period": month.isoformat(),
                   "months": 12, "currency": settings.DEPOSIT_CURRENCY.upper()}
        fingerprint = hashlib.sha256(json.dumps([context, stays, analytics], sort_keys=True).encode()).hexdigest()
        if queued:
            try:
                last = json.loads((self.root / "status.json").read_bytes())
                if (last.get("status") == "sent" and last.get("fingerprint") == fingerprint
                        and all((self.root / stage / "current.json").is_file()
                                for stage in ("collected", "prepared"))):
                    return
            except (OSError, ValueError, AttributeError):
                pass
        context["as_of_utc"] = timezone.now().isoformat()
        prepared = {**context, "stage": "prepared", "stays": stays, "analytics": analytics}
        mirror = DataLakeDriveMirror.from_settings(self.root)
        path = self._write("prepared/current.json", prepared)
        source = {**context, "stage": "collected", "models": sorted(self.watched),
                  "source": "BookingCalendarService.build_month", "prepared": "prepared/current.json",
                  "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
        if analytics["source_sha256"] and (self.root / "collected/paid-head.json").exists():
            source["paid_history"] = f"airbnb-paid-{analytics['source_sha256']}.json"
        # The reference is the commit point. Readers must reject a hash mismatch.
        for dest in (path, self._write("collected/current.json", source)):
            if not mirror.copy_path(dest, calendar=True):
                raise RuntimeError("Calendar Drive transfer failed")
        self._write("status.json", {"status": "sent", "at": timezone.now().isoformat(),
                                    "fingerprint": fingerprint, "sha256": source["sha256"]})

    def _write(self, name, data):
        path = self.root / name
        path.parent.mkdir(mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
            json.dump(data, f, sort_keys=True, separators=(",", ":"))
        os.replace(f.name, path)
        return path

    def drain(self, queued):
        import fcntl
        if not queued:
            self.pending.touch(mode=0o600)
        with (self.root / "upload.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            while True:
                with (self.root / "dispatch.lock").open("a") as dispatch:
                    fcntl.flock(dispatch, fcntl.LOCK_EX)
                    if not self.pending.exists():
                        if queued:
                            (self.root / "active").unlink(missing_ok=True)
                        return
                    self.pending.unlink()
                try:
                    self.publish(queued)
                except Exception:
                    with (self.root / "dispatch.lock").open("a") as dispatch:
                        fcntl.flock(dispatch, fcntl.LOCK_EX)
                        self.pending.touch(mode=0o600)
                        if queued:
                            (self.root / "active").unlink(missing_ok=True)
                    self._write("status.json", {"status": "retry", "at": timezone.now().isoformat()})
                    raise
