"""Drain the private, owner-enabled local Properties queue."""
import subprocess
import time

from django.core.management.base import BaseCommand, CommandError

from bookings.property_sync import PropertyQueue, persist


class Command(BaseCommand):
    help = "Publish queued property changes. Use --reconcile to queue the current approved set first."

    def add_arguments(self, parser):
        parser.add_argument("--reconcile", action="store_true")

    def handle(self, *args, **options):
        PropertyQueue.config()
        try:
            if options["reconcile"]:
                PropertyQueue.enqueue()
            revision = PropertyQueue.run()
        except BlockingIOError:
            return "Properties publisher already active."
        except Exception as exc:
            # Do not put repository payloads, mailboxes or provider output in logs.
            failure = {"error": type(exc).__name__, "time": int(time.time())}
            if isinstance(exc, subprocess.CalledProcessError):
                failure.update(tool=exc.cmd[0], exit=exc.returncode,
                               quota=b"rateLimitExceeded" in (exc.stderr or b""))
            persist(PropertyQueue.root / "failure.json", failure)
            raise CommandError(f"Properties sync held: {type(exc).__name__}") from None
        (PropertyQueue.root / "failure.json").unlink(missing_ok=True)
        return revision
