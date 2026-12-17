from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

from django.views.decorators.cache import never_cache

from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import TemplateView

from .calendar_mirror import CalendarAnalytics
from .guest_intake import ReviewedGuestImport
from .ops_finance import PaymentsTransactionsService, _test_checkout
from .models import (
    AgentConversation,
    AirbnbGuestRecord,
    BookableItem,
    BookingCategory,
    BookingInquiry,
    BookingStatus,
    CalendarFeed,
    ClientSegment,
    ContactSource,
    Coupon,
    CustomerFeedback,
    CustomerProfile,
    DamageDeposit,
    Donation,
    Invoice,
    PageVisit,
    Promotion,
)


ops_staff_required = user_passes_test(
    lambda user: user.is_active and user.is_staff,
    login_url=reverse_lazy("bookings:login"),
)


@dataclass(frozen=True)
class ReportPeriod:
    start: date
    end: date

    @classmethod
    def parse(cls, params):
        if "start" in params or "end" in params:
            start = date.fromisoformat(params.get("start", ""))
            end = date.fromisoformat(params.get("end", ""))
            if "days" in params or not 0 <= (end - start).days < 366:
                raise ValueError
        else:
            days = int(params.get("days", "30"))
            if not 1 <= days <= 366:
                raise ValueError
            end = timezone.localdate()
            start = end - timedelta(days=days - 1)
        if start.year < 1900 or end.year > 9998:
            raise ValueError
        return cls(start, end)

    @property
    def length(self):
        return (self.end - self.start).days + 1

    @property
    def previous_start(self):
        return self.start - timedelta(days=self.length)

    def current(self, queryset):
        return queryset.filter(created_at__date__range=(self.start, self.end))


class OperationalReport:
    """Aggregate the existing Calendar and Payments projections without copying their ledgers."""

    def __init__(self, period, user):
        self.period = period
        self.user = user

    def _stay_activity(self, context):
        period = self.period
        stays = list(BookableItem.objects.filter(
            is_active=True, category=BookingCategory.STAY,
        ).prefetch_related("physical_components").order_by("pk"))
        projection = CalendarAnalytics.project(stays)
        units = {s.pk: {unit.pk for unit in s.physical_components.all()} or {s.pk} for s in stays}
        arrivals, occupied = Counter(), set()
        channel_arrivals = set()
        by_source = {source: Counter() for source in ("direct", "paid", "ical")}
        nights = Counter()
        for row in projection["stays"]:
            item = row["item_id"]
            start, end = date.fromisoformat(row["start"]), date.fromisoformat(row["end"])
            arrivals[start] += 1
            if period.start <= start <= period.end:
                by_source[row["source"]][item] += 1
                if row["source"] in ("paid", "ical"):
                    channel_arrivals.add((item, start, end))
            # Clip carry-ins and exclude the checkout night. A combined stay uses two units.
            day = max(period.start, start)
            while day < end and day <= period.end:
                for unit in units[item]:
                    if (unit, day) not in occupied:
                        nights[item] += 1
                        occupied.add((unit, day))
                day += timedelta(days=1)

        # Count coverage of actual channel arrivals, never imported names or canceled rows.
        matched = self._guest_coverage(channel_arrivals, stays)
        mix = sum(by_source.values(), Counter())
        for key, totals, title in [
            ("stay_mix", mix, "Arrivals by listing"),
            ("stay_direct", by_source["direct"], "Direct arrivals"),
            ("stay_paid", by_source["paid"], "Airbnb paid history arrivals"),
            ("stay_ical", by_source["ical"], "Calendar feed arrivals"),
            ("stay_nights", nights, "Booked unit-nights"),
        ]:
            context[key] = self._with_widths(title, [
                {"label": stay.business_display_name, "total": totals[stay.pk]} for stay in stays
            ])
        self._timelines(context, "stay", "Arrivals by day", arrivals)
        context["night_timeline"] = self._timeline(
            "Booked unit-nights by day", Counter(day for _, day in occupied), period.start,
        )
        coverage = (f'Paid stays through {projection["as_of"]}' if projection["as_of"]
                    else "Partial coverage: paid history unavailable")
        return [
            self._card("Stay arrivals", sum(mix.values()), "Check-ins across active stays"),
            self._card("Booked nights", len(occupied), "Physical units, including carry-ins"),
            self._card("Airbnb guest links", f"{matched} of {len(channel_arrivals)}",
                       "Arrivals with one matching guest profile"),
            self._card("Calendar coverage", coverage, f'{projection["excluded"]} source conflicts or unmatched stays excluded across history.'),
        ]

    def _guest_coverage(self, arrivals, stays):
        listings = {stay.pk: stay.airbnb_listing_id for stay in stays}
        unique = Counter(listings.values())
        matches = Counter()
        guests = AirbnbGuestRecord.objects.filter(
            item_id__in=listings, source_message_id__startswith="host-",
            check_in__range=(self.period.start, self.period.end), customer_profile__isnull=False,
        ).values_list("item_id", "check_in", "check_out", "airbnb_listing_id")
        for item, start, end, listing in guests:
            if listing and unique[listing] == 1 and listings[item] == listing:
                matches[item, start, end] += 1
        return sum(matches[span] == 1 for span in arrivals)

    def _collections(self):
        service = PaymentsTransactionsService()
        period = self.period
        transactions = [
            tx for tx in service.live_transactions()
            if period.start <= timezone.localdate((getattr(tx, "invoice", None) or tx.hold).created_at) <= period.end
        ]
        direct = service.summary_cards(transactions)[0]
        yield self._card(direct["label"], direct["value"] if transactions else "None recorded",
                         direct["trend"] + " · by record creation date")
        paid = service.payout_report(self.user, {"date_from": period.start.isoformat(), "date_to": period.end.isoformat()})
        if paid is not None:
            if not paid.get("available") or "total" not in paid:
                yield self._card("Airbnb host payouts", "Unavailable", "Paid ledger could not be verified")
            elif period.start.isoformat() > paid["as_of"]:
                yield self._card("Airbnb host payouts", "Outside coverage", f'History through {paid["as_of"]}')
            else:
                yield self._card("Airbnb host payouts", paid["total"],
                                 f'{len(paid["rows"])} sent · history through {paid["as_of"]}')

    def build(self):
        period = self.period
        context = {"report_since": period.start, "report_until": period.end}
        activity = self._stay_activity(context)
        requests = BookingInquiry.objects.filter(is_admin_test=False)
        reservations = period.current(requests)
        invoices = period.current(Invoice.objects.exclude(inquiry__is_admin_test=True))
        donations = period.current(Donation.objects.all())
        deposits = period.current(DamageDeposit.objects.exclude(inquiry__is_admin_test=True))
        traffic = PageVisit.objects.filter(event_name__in=("", "landing_visit")).exclude(user__is_staff=True)
        visits = period.current(traffic)
        conversations = period.current(AgentConversation.objects.exclude(user__is_staff=True)).exclude(
            metadata__synthetic__isnull=False, metadata__synthetic=True,
        )
        clients = period.current(CustomerProfile.objects.exclude(user__is_staff=True))
        feedback = period.current(CustomerFeedback.objects.all())
        listings = BookableItem.objects.filter(is_active=True)
        self._timelines(context, "booking", "Reservation requests by day", self._counts(requests))
        self._timelines(context, "visit", "Visits by day", self._counts(traffic))
        context["agent_timeline"] = self._timeline("Agent chats by day", self._counts(conversations), period.start)
        context.update(
            {
                "summary_cards": [
                    *activity,
                    self._card("Direct requests", reservations.count(), "Submitted in this period"),
                    self._card("Visits", visits.count(), "Non-staff page views"),
                    self._card("Agent chats", conversations.count(), "Non-staff conversations"),
                    *self._collections(),
                    self._card("New clients", clients.count(), "Profiles created"),
                    self._card("Feedback entries", feedback.count(), "Feedback received"),
                    self._card("Time zone", timezone.get_current_timezone_name(), "Activity dates · stay dates use the booking calendar"),
                ],
                "reservation_status_chart": self._choice_chart(
                    reservations,
                    "status",
                    BookingStatus.choices,
                    "Reservations by status",
                ),
                "booking_category_chart": self._choice_chart(
                    listings,
                    "category",
                    BookingCategory.choices,
                    "Active inventory now",
                ),
                "item_chart": self._query_chart(
                    reservations.values("item__name").annotate(total=Count("id")).order_by("-total", "item__name")[:10],
                    "item__name",
                    "Reservations by listing/service",
                    empty_label="Flexible / unassigned",
                ),
                "visit_chart": self._groups(visits, "path", "Most visited pages",
                    lambda path: "Home" if path == "/" else "Stays" if path.startswith("/stays/") else "Other"),
                "agent_topic_chart": self._groups(conversations, "question_topic", "Agent question topics",
                    lambda topic: topic.title() if topic in {
                        "amenities", "parking", "booking", "availability", "pricing", "location",
                        "rules", "payment", "general", "cancellation", "transport",
                    } else "Other"),
                "client_segment_chart": self._choice_chart(
                    clients,
                    "segment",
                    ClientSegment.choices,
                    "Clients by segment",
                ),
                "feedback_source_chart": self._choice_chart(
                    feedback,
                    "source",
                    ContactSource.choices,
                    "Feedback by source",
                ),
                "feedback_listing_chart": self._query_chart(
                    feedback.values("item__name").annotate(total=Count("id")).order_by("-total", "item__name")[:10],
                    "item__name",
                    "Feedback by listing",
                ),
                "invoice_status_chart": self._query_chart(
                    invoices.values("status").annotate(total=Count("id")).order_by("-total", "status"),
                    "status",
                    "Invoices by status",
                    transform=str.title,
                ),
                "deposit_status_chart": self._with_widths("Damage deposits by recorded status", [
                    {"label": label, "total": total} for label, total in sorted(Counter(
                        row.get_status_display() for row in deposits if not _test_checkout(row)
                    ).items())
                ]),
                "donation_status_chart": self._query_chart(
                    donations.values("status").annotate(total=Count("id")).order_by("-total", "status"),
                    "status",
                    "Donations by status",
                    transform=lambda value: str(value).replace("_", " ").title(),
                ),
                "campaign_status_chart": self._campaign_status_chart(Coupon.objects.all(), Promotion.objects.all()),
                "calendar_chart": self._calendar_chart(),
            }
        )
        return context

    @staticmethod
    def _card(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    def _groups(self, queryset, field, title, group):
        totals = Counter()
        for row in queryset.values(field).annotate(n=Count("pk")).order_by():
            totals[group(row[field] or "")] += row["n"]
        return self._with_widths(title, [{"label": k, "total": n} for k, n in totals.most_common()])

    def _choice_chart(self, queryset, field_name, choices, title):
        counts = dict(queryset.values_list(field_name).annotate(n=Count("pk")).order_by())
        return self._with_widths(title, [{"label": label, "total": counts.get(value, 0)} for value, label in choices])

    def _query_chart(self, queryset, label_field, title, empty_label="Unassigned", transform=None):
        rows = []
        for row in queryset:
            label = row.get(label_field) or empty_label
            if transform:
                label = transform(label)
            rows.append({"label": label, "total": row.get("total", 0)})
        return self._with_widths(title, rows)

    def _counts(self, queryset):
        scoped = queryset.filter(created_at__date__range=(self.period.previous_start, self.period.end))
        return dict(scoped.annotate(day=TruncDate("created_at")).values_list("day").annotate(n=Count("pk")).order_by())

    def _timeline(self, title, totals, start):
        days = (start + timedelta(days=i) for i in range(self.period.length))
        return self._with_widths(title, [{"label": day.isoformat(), "total": totals.get(day, 0)} for day in days])

    def _timelines(self, context, key, title, totals):
        context[key + "_timeline"] = self._timeline(title, totals, self.period.start)
        context["previous_" + key + "_timeline"] = self._timeline("Previous: " + title, totals, self.period.previous_start)

    def _calendar_chart(self):
        total_stays = BookableItem.objects.filter(category=BookingCategory.STAY, is_active=True).count()
        configured = CalendarFeed.objects.filter(is_active=True, item__category=BookingCategory.STAY, item__is_active=True).exclude(airbnb_ical_url="").count()
        rows = [
            {"label": "Active stays", "total": total_stays},
            {"label": "Configured calendar feeds", "total": configured},
            {"label": "Needs setup", "total": max(total_stays - configured, 0)},
        ]
        return self._with_widths("Calendar setup now", rows)

    def _campaign_status_chart(self, coupons, promotions):
        rows = [
            {"label": "Active coupons", "total": coupons.filter(is_active=True).count()},
            {"label": "Inactive coupons", "total": coupons.filter(is_active=False).count()},
        ]
        for row in promotions.values("status").annotate(total=Count("id")).order_by("-total", "status"):
            label = str(row.get("status") or "unassigned").replace("_", " ").title()
            rows.append({"label": f"{label} promotions", "total": row.get("total", 0)})
        return self._with_widths("Coupons and promotions now", rows)

    @staticmethod
    def _with_widths(title, rows):
        max_total = max([row["total"] for row in rows] or [0])
        normalized = []
        for row in rows:
            width = int((row["total"] / max_total) * 100) if max_total else 0
            normalized.append({**row, "width": max(width, 3) if row["total"] else 0})
        return {"title": title, "rows": normalized, "max_total": max_total}


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsReportsView(TemplateView):
    template_name = "bookings/modern_dashboard.html"


@method_decorator(ops_staff_required, name="dispatch")
class OpsReportsAPIView(View):
    @method_decorator(never_cache)
    def get(self, request):
        try:
            period = ReportPeriod.parse(request.GET)
        except (ValueError, OverflowError):
            return JsonResponse({"error": "Choose a valid period of 1 to 366 days."}, status=400)
        context = OperationalReport(period, request.user).build()
        chart_keys = [key for key in context if key not in ("report_since", "report_until", "summary_cards")]
        return JsonResponse(
            {
                "summary_cards": context["summary_cards"],
                "charts": [
                    {**context[key], "id": key, "category": self._category_for(key)}
                    for key in chart_keys
                ],
                "report_since": context["report_since"].isoformat(),
                "report_until": context["report_until"].isoformat(),
                "legacy_url": reverse("bookings:ops-reports"),
                "calendar_url": reverse("bookings:calendar-ops"),
                "guest_import_url": (reverse("bookings:ops-guests") + "?editor=airbnb"
                                     if request.user.has_perms(ReviewedGuestImport.required) else ""),
            }
        )

    @staticmethod
    def _category_for(key):
        if "agent" in key:
            return "agent"
        if "deposit" in key or "invoice" in key or "donation" in key or "campaign" in key:
            return "money"
        if "client" in key or "feedback" in key:
            return "customers"
        if "visit" in key:
            return "traffic"
        if "calendar" in key:
            return "calendar"
        return "booking"
