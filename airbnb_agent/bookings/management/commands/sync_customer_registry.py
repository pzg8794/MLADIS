from django.core.management.base import BaseCommand, CommandError

from bookings.customer_sync import CustomerQueue


class Command(BaseCommand):
    help = "Reconcile reservation threads, archive closed customers and advance the private parent."

    def handle(self, **options):
        try:
            return CustomerQueue.run()
        except BlockingIOError:
            return "Customer sync already running."
        except Exception as exc:
            raise CommandError(f"Customer sync held: {type(exc).__name__}") from None
