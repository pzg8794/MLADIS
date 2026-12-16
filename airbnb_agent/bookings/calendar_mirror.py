"""Calendar-only projection. The broad object-lake switch stays independent."""
from datetime import timedelta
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
from .models import BookableItem, BookingCategory
from .services import BookingCalendarService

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
        context = {"schema_version": 1, "object": "ops.calendar", "period": month.isoformat(),
                   "months": 12, "currency": settings.DEPOSIT_CURRENCY.upper()}
        fingerprint = hashlib.sha256(json.dumps([context, stays], sort_keys=True).encode()).hexdigest()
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
        prepared = {**context, "stage": "prepared", "stays": stays}
        mirror = DataLakeDriveMirror.from_settings(self.root)
        path = self._write("prepared/current.json", prepared)
        source = {**context, "stage": "collected", "models": sorted(self.watched),
                  "source": "BookingCalendarService.build_month", "prepared": "prepared/current.json",
                  "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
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
