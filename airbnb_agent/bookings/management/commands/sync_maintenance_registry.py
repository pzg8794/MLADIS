"""Publish committed work orders using the existing local registry transport."""
import subprocess
import time

from django.core.management.base import BaseCommand, CommandError

from bookings.maintenance_sync import MaintenanceQueue
from bookings.property_sync import persist


class Command(BaseCommand):
    help = "Register missing feature orders and publish pending versions on bound local."

    def handle(self, *args, **options):
        config = MaintenanceQueue.config()
        failure = MaintenanceQueue.root / "failure.json"
        try:
            count = MaintenanceQueue.run()
            MaintenanceQueue.capture_features()
            if config.get("publisher") != "linux" or any((MaintenanceQueue.root / "pending").glob("*.json")):
                count += MaintenanceQueue.run()
        except BlockingIOError:
            return "Maintenance publisher already active."
        except Exception as exc:
            diagnostic = {"error": type(exc).__name__, "time": int(time.time())}
            if isinstance(exc, subprocess.CalledProcessError):
                step = tuple(exc.cmd[:2])
                if step in {("gh", "api"), ("rclone", "lsjson"), ("rclone", "copyto")}:
                    diagnostic["step"] = " ".join(step)
                diagnostic["exit"] = exc.returncode
                diagnostic["rate_limited"] = b"ratelimit" in (exc.stderr or b"").lower()
            persist(failure, diagnostic)
            raise CommandError(f"Maintenance publication held: {type(exc).__name__}") from None
        failure.unlink(missing_ok=True)
        if config.get("publisher") == "linux":
            return f"Handed off {count} work order versions to Linux."
        return f"Published {count} work order versions."
