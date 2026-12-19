from decimal import Decimal

from django import forms
from django.conf import settings
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from .models import SiteContentBlock, SiteSettings
from .ops_finance import PaymentTransactionFilters, PaymentTransactionQueryService, PaymentsTransactionsService


class DepositDefaultsForm(forms.Form):
    revision = forms.CharField()
    amount = forms.DecimalField(min_value=Decimal("0.01"), decimal_places=2, max_digits=8)

    @staticmethod
    def editable(user):
        return user.has_perms(("bookings.change_sitesettings", "bookings.change_damagedeposit"))

    @transaction.atomic
    def save(self, user, site):
        if self.cleaned_data["revision"] != site.updated_at.isoformat() or not SiteSettings.objects.filter(
            pk=site.pk, updated_at=site.updated_at
        ).update(updated_at=timezone.now()):
            return False
        amount = int(self.cleaned_data["amount"] * 100)
        SiteContentBlock.objects.update_or_create(
            key=site.DEPOSIT_KEY,
            defaults={"title": "Damage deposit default", "body": f"{settings.DEPOSIT_CURRENCY.upper()}:{amount}",
                      "is_active": True},
        )
        LogEntry.objects.create(user=user, content_type=ContentType.objects.get_for_model(site),
                                object_id=str(site.pk), object_repr=str(site), action_flag=CHANGE,
                                change_message=f"Damage deposit default: {settings.DEPOSIT_CURRENCY.upper()} {amount / 100:.2f}")
        return True


class FinancePeriod:
    def __init__(self, period):
        today = timezone.localdate()
        self.end = today
        self.start = today.replace(day=1, month={"month": today.month, "quarter": 1 + 3 * ((today.month - 1) // 3),
                                                "year": 1}[period])
        self.service = PaymentsTransactionsService()
        self.rows = PaymentTransactionQueryService().filter_transactions(
            self.service.live_transactions(), PaymentTransactionFilters(date_from=self.start, date_to=self.end)
        )

    def summary(self, user):
        payout = self.service.payout_report(user, {"date_from": str(self.start), "date_to": str(self.end)})
        return {"start": self.start, "end": self.end, "count": len(self.rows),
                "cards": self.service.summary_cards(self.rows),
                "payout": payout.get("total") if payout else None,
                "asOf": payout.get("as_of") if payout else None}
