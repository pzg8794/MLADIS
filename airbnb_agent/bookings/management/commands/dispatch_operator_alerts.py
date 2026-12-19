from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from bookings.models import OperatorDelivery
from bookings.operator_alerts import OperatorAlerts
from bookings.operator_routing import Routing
from bookings.guest_delivery import ConfirmationNotices
from bookings.customer_sync import CustomerQueue
from django.conf import settings
from django.core.management import call_command


class Command(BaseCommand):
    help = "Drain pending opt-in staff notifications once. Never retry ambiguous deliveries."

    def handle(self, **options):
        OperatorDelivery.objects.filter(status="sending", updated_at__lt=timezone.now()-timedelta(minutes=5)).update(
            status="uncertain")
        Routing.escalate()
        OperatorAlerts.remind()
        processed = 0
        for row in OperatorDelivery.objects.filter(status="queued").select_related("notice__user").order_by("pk").iterator():
            processed += OperatorAlerts.dispatch(row)
            if processed >= 100:
                break
        self.stdout.write(f"Processed: {processed}")
        ConfirmationNotices.drain()
        if not settings.RUNNING_TESTS and (CustomerQueue.root / "config.json").is_file():
            call_command("sync_customer_registry")
