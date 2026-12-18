"""Publish committed work orders using the existing local registry transport."""
import time

from django.core.management.base import BaseCommand, CommandError

from bookings.maintenance_sync import MaintenanceQueue
from bookings.property_sync import persist


class Command(BaseCommand):
    help = "Publish pending work-order versions. No database mutations."

    def handle(self, *args, **options):
        MaintenanceQueue.config()
        failure = MaintenanceQueue.root / "failure.json"
        try:
            count = MaintenanceQueue.run()
        except BlockingIOError:
            return "Maintenance publisher already active."
        except Exception as exc:
            persist(failure, {"error": type(exc).__name__, "time": int(time.time())})
            raise CommandError(f"Maintenance publication held: {type(exc).__name__}") from None
        failure.unlink(missing_ok=True)
        return f"Published {count} work order versions."
