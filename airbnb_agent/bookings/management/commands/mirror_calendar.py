from django.core.management.base import BaseCommand, CommandError
from bookings.calendar_mirror import CalendarMirror


class Command(BaseCommand):
    help = "Publish only the protected Calendar projection, or retry a pending transfer."

    def add_arguments(self, parser):
        parser.add_argument("--queued", action="store_true")

    def handle(self, *args, **options):
        if not CalendarMirror.enabled():
            raise CommandError("Calendar mirror is disabled.")
        CalendarMirror().drain(options["queued"])
