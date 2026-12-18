"""Headless equivalent of Update calendars for explicitly selected local stays."""
from contextlib import chdir
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError
from django.utils import timezone

from bookings.calendar_import import AirbnbICalSyncService
from bookings.calendar_mirror import CalendarMirror
from bookings.models import BookingCategory, CalendarFeed


class Command(BaseCommand):
    help = "Refresh connected Airbnb availability on the designated local Calendar writer."

    def add_arguments(self, parser):
        parser.add_argument("--listing", action="append", required=True)
        parser.add_argument("--local-db", required=True)

    def handle(self, *args, **options):
        database = settings.DATABASES["default"]
        expected = Path(options["local_db"])
        if (not expected.is_absolute() or not expected.is_file() or expected.is_symlink()
                or database["ENGINE"] != "django.db.backends.sqlite3"
                or Path(database["NAME"]).resolve() != expected):
            raise CommandError("Unexpected Calendar database; no feeds requested.")
        self.refresh(set(options["listing"]))
        if CalendarMirror.enabled():
            import subprocess
            from bookings.calendar_notice_sync import pull
            from bookings.gmail_pipeline import configured
            if configured():
                from scripts.pull_gmail_pipeline import refresh
                try:
                    # launchd starts this standalone command outside the canonical app.
                    with chdir(settings.BASE_DIR):
                        result = refresh(calendar_writer=True)
                except Exception:
                    raise CommandError("Calendar refreshed; guest catch-up incomplete. Check private worker.") from None
                self.stdout.write(f"Linux guest catch-up: {result['added']} added, {result['review']} to review, "
                                  f"{result.get('deferred', 0)} deferred.")
                return
            try:
                result = pull(CalendarMirror())
            except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
                raise CommandError("Calendar refreshed; payout notice sync unverified. Check the private worker.") from None
            if result:
                self.stdout.write("Payout notices: " + result)

    def refresh(self, listings):
        feeds = list(CalendarFeed.objects.select_related("item").filter(
            is_active=True, item__is_active=True, item__category=BookingCategory.STAY,
            item__airbnb_listing_id__in=listings,
        ).exclude(airbnb_ical_url="").order_by("item_id"))
        if len(feeds) != len(listings) or {feed.item.airbnb_listing_id for feed in feeds} != listings:
            raise CommandError("Missing or ambiguous Calendar bindings.")
        failed = 0
        for feed in feeds:
            try:
                count = AirbnbICalSyncService.sync(feed)
            except (ValidationError, DatabaseError):
                failed += 1
                self.stderr.write(f"Stay {feed.item_id}: refresh not confirmed.")
            else:
                self.stdout.write(f"{timezone.now().isoformat()} stay={feed.item_id} ranges={count}")
        if CalendarMirror.enabled():
            # Wait for pending post-commit work before launchd reaps this job's children.
            CalendarMirror().drain(queued=True)
        if failed:
            raise CommandError(f"{failed} calendar refresh(es) failed.")
