from django.core.management.base import BaseCommand, CommandError

from bookings.payment_settlements import AirbnbSettlements


class Command(BaseCommand):
    help = "Prepare a private, content-addressed Airbnb host statement snapshot. No invoice writes."

    def handle(self, *args, **options):
        try:
            digest, rows, matched = AirbnbSettlements.save_snapshot()
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            raise CommandError("Unable to verify Paid or its private prepared storage.") from exc
        self.stdout.write(f"snapshot={digest} payouts={rows} matched={matched} review={rows-matched}")
