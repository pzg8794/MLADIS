from django.core.management.base import BaseCommand
from bookings.maintenance_history import WebsiteHistory
from bookings.maintenance_sync import MaintenanceQueue


class Command(BaseCommand):
    help = "Register one Operations work item per website feature on bound local. Dry run by default."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        MaintenanceQueue.config()
        history = WebsiteHistory()
        count = history.register(apply=options["apply"])
        verb = "Created" if options["apply"] else "Would create"
        return f"{verb} {count} orders; {len(history.orders)} mapped features."
