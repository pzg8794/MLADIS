from __future__ import annotations

import re
from hashlib import sha256
from smtplib import SMTPException
from urllib.parse import urlencode
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from bookings.data_lake import DataLakeObjectEventWriter
from bookings.guest_delivery import ConfirmationNotices, GuestDelivery
from bookings.models import ReservationMessage
from bookings.models import (
    AirbnbGuestRecord,
    BookingInquiry,
    BookingStatus,
    ClientSegment,
    ContactSource,
    CustomerFeedback,
    CustomerProfile,
    DamageDeposit,
    Invoice,
    InvoiceStatus,
    MarketingConsentStatus,
    ReservationPaymentHold,
)


def _money_payload(cents: int | Decimal | None, currency: str = "USD") -> dict[str, Any]:
    amount_cents = int(cents or 0)
    currency_code = (currency or "USD").upper()
    display = f"${amount_cents / 100:,.2f}"
    return {
        "amount_cents": amount_cents,
        "currency": currency_code,
        "display": display,
        "with_currency": f"{display} {currency_code}",
    }


def _date_label(value) -> str:
    if not value:
        return ""
    if hasattr(value, "date") and not isinstance(value, date):
        value = value.date()
    return value.strftime("%b %-d, %Y")


def _datetime_label(value) -> str:
    if not value:
        return ""
    return timezone.localtime(value).strftime("%b %-d, %Y %-I:%M %p")


def _status_payload(value: str, label: str = "", tone: str = "") -> dict[str, str]:
    normalized = value or "active"
    return {
        "value": normalized,
        "label": label or normalized.replace("_", " ").title(),
        "tone": tone or {
            "vip": "warning",
            "favorite": "info",
            "repeat": "success",
            "average": "neutral",
            "new": "info",
            "blacklisted": "danger",
            "blocked": "danger",
            "active": "success",
            "inactive": "neutral",
            "archived": "neutral",
        }.get(normalized, "neutral"),
    }


def _normalized_email(value: str | None) -> str:
    return (value or "").strip().lower()


def _normalized_phone(value: str | None) -> str:
    digits = re.sub(r"\D+", "", value or "")
    return digits if len(digits) >= 7 else ""


@dataclass(frozen=True)
class GuestTagProjection:
    label: str
    slug: str
    tone: str = "neutral"

    def to_payload(self) -> dict[str, str]:
        return {"label": self.label, "slug": self.slug, "tone": self.tone}


class Guest:
    """Guest aggregate wrapper around real profile and reservation records."""

    COUNTRY_POOL = (
        ("Dominican Republic", "DO"),
        ("United States", "US"),
        ("Canada", "CA"),
        ("France", "FR"),
        ("Spain", "ES"),
        ("Mexico", "MX"),
        ("Colombia", "CO"),
    )

    def __init__(
        self,
        profile: CustomerProfile,
        request=None,
        aliases: list[CustomerProfile] | None = None,
        reservation_aliases: list[BookingInquiry] | None = None,
        virtual_id: str = "",
        calendar_evidence=None,
    ):
        from bookings.guest_intake import GuestCalendarEvidence
        self.calendar_evidence = calendar_evidence or GuestCalendarEvidence()
        self.profile = profile
        self.request = request
        self._virtual_id = virtual_id
        by_id: dict[int, CustomerProfile] = {}
        for candidate in [profile, *(aliases or [])]:
            if candidate and candidate.pk:
                by_id[candidate.pk] = candidate
        self._profiles = tuple(by_id.values()) or (profile,)
        reservation_by_id: dict[int, BookingInquiry] = {}
        for booking in reservation_aliases or []:
            if booking and booking.pk:
                reservation_by_id[booking.pk] = booking
        self._reservation_aliases = tuple(reservation_by_id.values())

    @property
    def profiles(self) -> tuple[CustomerProfile, ...]:
        return self._profiles

    @property
    def profile_ids(self) -> list[int]:
        return [profile.pk for profile in self.profiles if profile.pk]

    @property
    def reservation_aliases(self) -> tuple[BookingInquiry, ...]:
        return self._reservation_aliases

    @property
    def id(self) -> str:
        if self.profile.pk:
            return str(self.profile.pk)
        first_booking = self._primary_reservation()
        return self._virtual_id or (f"reservation-guest-{first_booking.pk}" if first_booking else "reservation-guest")

    @property
    def key(self) -> str:
        return f"guest-{self.id}"

    @property
    def display_name(self) -> str:
        for profile in self.profiles:
            if profile.name:
                return profile.name
        for profile in self.profiles:
            if profile.email:
                return profile.email
        booking = self._primary_reservation()
        if booking and booking.guest_name:
            return booking.guest_name
        return f"Guest {self.id}"

    def initials(self) -> str:
        parts = [part for part in self.display_name.replace("@", " ").replace(".", " ").split() if part]
        if not parts:
            return "G"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return f"{parts[0][0]}{parts[1][0]}".upper()

    def country(self) -> tuple[str, str]:
        return "Not captured", ""

    def past_stay_count(self) -> int:
        return len(self._booking_inquiries()) + AirbnbGuestRecord.objects.filter(customer_profile_id__in=self.profile_ids).count()

    def past_confirmed(self):
        today = timezone.localdate()
        imported = sum(1 for profile in self.profiles if profile.pk for stay in profile.airbnb_guest_records.all()
                       if self.calendar_evidence.source(stay) == "paid" and stay.check_out <= today)
        return imported + sum(1 for stay in self._booking_inquiries()
                   if not stay.is_admin_test and stay.status == BookingStatus.CONFIRMED and stay.check_out and stay.check_out <= today)

    def paid_invoices_label(self):
        totals = defaultdict(int)
        for profile in self.profiles:
            if profile.pk:
                for invoice in profile.invoices.all():
                    if invoice.status == InvoiceStatus.PAID:
                        totals[invoice.currency] += invoice.total_cents
        return " / ".join(_money_payload(v, k)["with_currency"] for k, v in sorted(totals.items())) or "None"

    def total_spend_cents(self) -> int:
        invoice_total = Invoice.objects.filter(customer_profile_id__in=self.profile_ids).aggregate(total=Coalesce(Sum("total_cents"), 0))["total"] or 0
        booking_total = sum(int(booking.total_cents or 0) for booking in self._booking_inquiries())
        return int(invoice_total or booking_total or 0)

    def last_contact_at(self):
        timestamps = [profile.updated_at for profile in self.profiles if profile.updated_at]
        for booking in self._booking_inquiries():
            if booking.updated_at:
                timestamps.append(booking.updated_at)
        for profile in self.profiles:
            if profile.pk:
                for related in (profile.airbnb_guest_records, profile.feedback_entries, profile.invoices):
                    timestamps.extend(item.updated_at for item in related.all() if item.updated_at)
        return max(timestamps) if timestamps else self.profile.updated_at

    def segment_value(self) -> str:
        if any(profile.segment == ClientSegment.BLACKLISTED for profile in self.profiles):
            return "blacklisted"
        if any(profile.segment == ClientSegment.VIP for profile in self.profiles):
            return "vip"
        if self.past_confirmed() >= 2:
            return "repeat"
        if self.profile.segment == ClientSegment.FAVORITE:
            return ClientSegment.FAVORITE
        if self.past_confirmed() == 0:
            if self.profile.source == ContactSource.AIRBNB:
                return "imported"
            return "new"
        return self.profile.segment or ClientSegment.AVERAGE

    def segment_label(self) -> str:
        value = self.segment_value()
        if value == "imported":
            return "Imported"
        if value == "repeat":
            return "Repeat"
        if value == "new":
            return "New"
        if value == "blacklisted":
            return "Blocked"
        return dict(ClientSegment.choices).get(self.profile.segment, self.profile.segment.title())

    def status_value(self) -> str:
        return "blocked" if any(profile.is_blacklisted for profile in self.profiles) else "active"

    def tags(self) -> list[GuestTagProjection]:
        tags = [
            GuestTagProjection(self.segment_label(), slugify(self.segment_label()), self._tag_tone(self.segment_value())),
            GuestTagProjection(self._source_label(), slugify(self._source_label()), "info"),
        ]
        if self.past_confirmed() >= 2:
            tags.append(GuestTagProjection("Repeat", "repeat", "success"))
        if self._can_receive_promotions():
            tags.append(GuestTagProjection("Marketing OK", "marketing-ok", "success"))
        if len(self.profile_ids) > 1:
            tags.append(GuestTagProjection(f"{len(self.profile_ids)} source records", "source-records", "neutral"))
        if self.reservation_aliases:
            tags.append(GuestTagProjection(f"{len(self.reservation_aliases)} reservation source", "reservation-source", "info"))
        for tag in dict.fromkeys(re.findall(r"(?<!\S)#([\w-]{1,40})(?!\S)", self.profile.notes)):
            tags.append(GuestTagProjection("#" + tag, slugify(tag), "info"))
        return list({tag.label: tag for tag in tags}.values())

    def preferences(self) -> list[dict[str, str]]:
        return [
            {"key": "preferred_language", "label": "Preferred language", "value": (self.profile.preferred_language or "en").upper(), "source": "profile"},
            {"key": "source", "label": "Source", "value": self._source_label(), "source": "profile"},
            {"key": "travel_style", "label": "Travel style", "value": self._travel_style(), "source": "derived"},
        ]

    def row_projection(self) -> dict[str, Any]:
        country, country_code = self.country()
        return {
            "id": self.id,
            "key": self.key,
            "initials": self.initials(),
            "name": self.display_name,
            "email": self._contact_email(),
            "phone": self._contact_phone(),
            "country": country,
            "country_code": country_code,
            "source": self._source_label(),
            "source_value": self._source_value(),
            "past_stays": self.past_stay_count(),
            "past_confirmed": self.past_confirmed(),
            "paid_invoices": self.paid_invoices_label(),
            "total_spend": _money_payload(self.total_spend_cents()),
            "status": _status_payload(self.status_value(), "Blocked" if self.status_value() == "blocked" else "Active"),
            "segment": _status_payload(self.segment_value(), self.segment_label()),
            "marketing_consent": self._marketing_consent_label(),
            "last_contact_at": self.last_contact_at().isoformat() if self.last_contact_at() else "",
            "last_contact_label": _date_label(self.last_contact_at()),
            "source_profile_count": len(self.profile_ids),
            "source_profile_ids": self.profile_ids,
        }

    def profile_projection(self) -> dict[str, Any]:
        return {
            "birthday": self._birthday(),
            "travel_style": self._travel_style(),
            "guest_since": _date_label(self._first_seen_at()),
            "notes": self._profile_notes(),
            "admin_url": self._absolute_admin_url(),
            "full_profile_url": f"/ops/guests/?guest={self.id}",
        }

    def message_projection(self) -> dict[str, Any]:
        messages = []
        for feedback in CustomerFeedback.objects.filter(customer_profile_id__in=self.profile_ids):
            messages.append((feedback.created_at, f"feedback-{feedback.pk}", None, feedback.feedback_text))
        for booking in self._booking_inquiries():
            if booking.message:
                messages.append((booking.created_at, f"reservation-message-{booking.pk}", booking.pk, booking.message))
        messages.extend(ConfirmationNotices.history(self.profile.pk))
        items = []
        for at, key, stay_id, text in sorted(messages, reverse=True):
            notice = key.startswith("notice-")
            items.append({"id": key, "sender_label": "MLADIS" if notice else self.display_name,
                          "body": text, "reservation_id": stay_id, "status": "" if notice else "received",
                          "timestamp": _datetime_label(at), "at": at, "from_staff": notice})
        return {"draft": "", "items": items}

    def documents_projection(self) -> list[dict[str, Any]]:
        documents = []
        if self.profile.pk:
            documents.extend(
                [
                    {
                        "id": f"profile-{self.profile.pk}",
                        "title": "Guest profile record",
                        "type": "profile",
                        "status": "available",
                        "url": self._absolute_admin_url(),
                        "created_at": _date_label(self.profile.created_at),
                    },
                    {
                        "id": f"marketing-{self.profile.pk}",
                        "title": "Marketing consent",
                        "type": "consent",
                        "status": self._marketing_consent_label(),
                        "url": self._absolute_admin_url(),
                        "created_at": _date_label(self.profile.marketing_consent_at or self.profile.marketing_consent_requested_at),
                    },
                ]
            )
        for alias in self.profiles:
            if alias.pk == self.profile.pk or not alias.pk:
                continue
            documents.append(
                {
                    "id": f"profile-{alias.pk}",
                    "title": f"Linked guest profile #{alias.pk}",
                    "type": "profile_alias",
                    "status": "linked",
                    "url": self._absolute_url(reverse("admin:bookings_customerprofile_change", args=[alias.pk])),
                    "created_at": _date_label(alias.created_at),
                }
            )
        for booking in self._booking_inquiries():
            documents.append(
                {
                    "id": f"reservation-{booking.pk}",
                    "title": f"Reservation request {booking.request_key}",
                    "type": "reservation",
                    "status": booking.get_status_display(),
                    "url": self._absolute_url(reverse("admin:bookings_bookinginquiry_change", args=[booking.pk])),
                    "created_at": _date_label(booking.created_at),
                }
            )
        for record in AirbnbGuestRecord.objects.filter(customer_profile_id__in=self.profile_ids).order_by("-created_at"):
            documents.append(
                {
                    "id": f"airbnb-{record.pk}",
                    "title": record.source_email_subject or "Airbnb guest record",
                    "type": "airbnb_record",
                    "status": "imported",
                    "url": record.airbnb_thread_url,
                    "created_at": _date_label(record.created_at),
                }
            )
        return documents

    def stays_projection(self) -> list[dict[str, Any]]:
        stays = []
        for booking in self._booking_inquiries():
            listing = booking.item.business_display_name if booking.item else "Flexible MLADIS stay"
            stays.append(
                {
                    "id": f"reservation-{booking.pk}",
                    "reservation_key": booking.request_key,
                    "listing_name": listing,
                    "date_range": self._booking_date_range(booking),
                    "total": _money_payload(booking.total_cents, booking.currency),
                    "status": booking.get_status_display(),
                    "status_value": booking.status,
                    "reservation_url": reverse("bookings:ops-reservations") + "?" + urlencode(
                        {"selected": f"direct-{booking.pk}", "search": booking.request_key}
                    ),
                    "start": booking.check_in.isoformat() if booking.check_in else "",
                    "past": bool(booking.status == BookingStatus.CONFIRMED and booking.check_out
                                 and booking.check_out <= timezone.localdate()),
                    "upcoming": bool(booking.status == BookingStatus.CONFIRMED and booking.check_in
                                     and booking.check_in >= timezone.localdate()),
                    "guests": booking.guests,
                }
            )
        for record in AirbnbGuestRecord.objects.filter(customer_profile_id__in=self.profile_ids).select_related("item").order_by("-check_in", "-updated_at"):
            listing = record.listing_title or (record.item.business_display_name if record.item else "Airbnb stay")
            source = self.calendar_evidence.source(record)
            stays.append(
                {
                    "id": f"airbnb-{record.pk}",
                    "reservation_key": f"AIRBNB-{record.pk}",
                    "listing_name": listing,
                    "date_range": record.stay_dates,
                    "total": _money_payload(0),
                    "status": "Imported",
                    "status_value": "imported",
                    "past": source == "paid" and record.check_out <= timezone.localdate(),
                    "upcoming": source == "ical" and record.check_in >= timezone.localdate(),
                    "reservation_url": reverse("bookings:ops-reservations") + f"?selected=airbnb-{record.pk}",
                    "start": record.check_in.isoformat() if record.check_in else "",
                    "guests": record.guests or 0,
                }
            )
        return sorted(stays, key=lambda stay: stay["start"], reverse=True)

    def payments_projection(self) -> dict[str, Any]:
        invoices = list(Invoice.objects.filter(customer_profile_id__in=self.profile_ids).order_by("-issue_date", "-created_at"))
        items = [
            {
                "id": f"invoice-{invoice.pk}",
                "label": invoice.invoice_number,
                "amount": _money_payload(invoice.total_cents, invoice.currency),
                "status": invoice.get_status_display(),
                "status_value": invoice.status,
                "date": _date_label(invoice.issue_date),
                "url": self._absolute_url(reverse("admin:bookings_invoice_change", args=[invoice.pk])),
            }
            for invoice in invoices
        ]
        hold_query = Q()
        if self.profile_ids:
            hold_query |= Q(inquiry__customer_profile_id__in=self.profile_ids)
        booking_ids = [booking.pk for booking in self._booking_inquiries()]
        if booking_ids:
            hold_query |= Q(inquiry_id__in=booking_ids)
        for email in self._contact_emails():
            hold_query |= Q(email__iexact=email)
        holds = (
            ReservationPaymentHold.objects.filter(hold_query).select_related("inquiry").distinct().order_by("-created_at")
            if hold_query.children
            else []
        )
        for hold in holds:
            items.append(
                {
                    "id": f"payment-hold-{hold.pk}",
                    "label": "Stay payment hold",
                    "amount": _money_payload(hold.amount_cents, hold.currency),
                    "status": hold.get_status_display(),
                    "status_value": hold.status,
                    "date": _date_label(hold.created_at),
                    "url": self._absolute_url(reverse("admin:bookings_reservationpaymenthold_change", args=[hold.pk])),
                }
            )
        return {
            "total_spend": _money_payload(self.total_spend_cents()),
            "payment_count": len(items),
            "last_payment_at": items[0]["date"] if items else "",
            "items": items,
        }

    def deposits_projection(self) -> dict[str, Any]:
        deposit_query = Q()
        if self.profile_ids:
            deposit_query |= Q(inquiry__customer_profile_id__in=self.profile_ids)
        booking_ids = [booking.pk for booking in self._booking_inquiries()]
        if booking_ids:
            deposit_query |= Q(inquiry_id__in=booking_ids)
        for email in self._contact_emails():
            deposit_query |= Q(email__iexact=email)
        deposits = (
            list(
                DamageDeposit.objects.filter(deposit_query)
                .select_related("inquiry", "item")
                .distinct()
                .order_by("-created_at")
            )
            if deposit_query.children
            else []
        )
        active_values = {"new", "checkout_created", "requires_capture", "requires_configuration"}
        released_values = {"canceled"}
        items = [
            {
                "id": f"deposit-{deposit.pk}",
                "label": deposit.item.business_display_name if deposit.item else "Damage deposit hold",
                "amount": _money_payload(deposit.amount_cents, deposit.currency),
                "status": deposit.get_status_display(),
                "status_value": deposit.status,
                "date": _date_label(deposit.created_at),
                "url": self._absolute_url(reverse("admin:bookings_damagedeposit_change", args=[deposit.pk])),
            }
            for deposit in deposits
        ]
        return {
            "active_holds": sum(1 for deposit in deposits if deposit.status in active_values),
            "released_holds": sum(1 for deposit in deposits if deposit.status in released_values),
            "dispute_count": sum(1 for deposit in deposits if deposit.status == "failed"),
            "items": items,
        }

    def activity_projection(self) -> list[dict[str, Any]]:
        events = [
            {
                "type": "guest_created",
                "_at": self._first_seen_at(),
                "label": "Guest profile created",
                "actor": "MLADIS",
                "timestamp": _datetime_label(self._first_seen_at()),
                "note": self._source_label(),
            }
        ]
        for alias in self.profiles:
            if alias.pk == self.profile.pk or not alias.pk:
                continue
            events.append(
                {
                    "type": "guest_profile_linked",
                    "_at": alias.updated_at,
                    "label": f"Linked source profile #{alias.pk}",
                    "actor": "MLADIS",
                    "timestamp": _datetime_label(alias.updated_at),
                    "note": alias.name or alias.email or "Additional real guest record",
                }
            )
        for booking in self._booking_inquiries():
            events.append(
                {
                    "type": "reservation_linked",
                    "_at": booking.created_at,
                    "label": f"Reservation {booking.request_key}",
                    "actor": booking.guest_name or self.display_name,
                    "timestamp": _datetime_label(booking.created_at),
                    "note": booking.get_status_display(),
                }
            )
        for feedback in CustomerFeedback.objects.filter(customer_profile_id__in=self.profile_ids).order_by("-created_at"):
            events.append(
                {
                    "type": "feedback_recorded",
                    "_at": feedback.created_at,
                    "label": "Feedback recorded",
                    "actor": feedback.guest_name or self.display_name,
                    "timestamp": _datetime_label(feedback.created_at),
                    "note": feedback.feedback_summary or feedback.feedback_text[:120],
                }
            )
        for profile in self.profiles:
            if profile.pk:
                for record in profile.airbnb_guest_records.all():
                    events.append({"label": "Airbnb record linked", "type": "airbnb_linked", "note": record.stay_dates,
                                   "timestamp": _datetime_label(record.created_at), "_at": record.created_at, "actor": "Staff"})
        for entry in LogEntry.objects.filter(
            content_type=ContentType.objects.get_for_model(CustomerProfile), object_id__in=list(map(str, self.profile_ids)),
            change_message__startswith="Guest ",
        ):
            events.append({"label": entry.change_message, "type": "staff_action", "note": "",
                           "timestamp": _datetime_label(entry.action_time), "_at": entry.action_time, "actor": "Staff"})
        events.sort(key=lambda item: item["_at"], reverse=True)
        for event in events:
            del event["_at"]
        return events

    def to_payload(self) -> dict[str, Any]:
        country, country_code = self.country()
        return {
            "id": self.id,
            "key": self.key,
            "identity": {
                "name": self.display_name,
                "initials": self.initials(),
                "country": country,
                "country_code": country_code,
                "preferred_language": self.profile.preferred_language or "en",
                "source": self._source_value(),
                "source_label": self._source_label(),
            },
            "contact": {
                "email": self._contact_email(),
                "phone": self._contact_phone(),
                "last_contact_at": self.last_contact_at().isoformat() if self.last_contact_at() else "",
                "last_contact_label": _date_label(self.last_contact_at()),
                "profile_admin_url": self._absolute_admin_url(),
                "full_profile_url": f"/ops/guests/?guest={self.id}",
            },
            "profile": self.profile_projection(),
            "status": _status_payload(self.status_value(), "Blocked" if self.status_value() == "blocked" else "Active"),
            "segment": _status_payload(self.segment_value(), self.segment_label()),
            "marketing": {
                "consent_status": self.profile.marketing_consent_status,
                "consent_label": self._marketing_consent_label(),
                "requested_at": self.profile.marketing_consent_requested_at.isoformat() if self.profile.marketing_consent_requested_at else "",
                "consent_at": self.profile.marketing_consent_at.isoformat() if self.profile.marketing_consent_at else "",
                "can_receive_promotions": self._can_receive_promotions(),
            },
            "tags": [tag.to_payload() for tag in self.tags()],
            "preferences": self.preferences(),
            "messages": self.message_projection(),
            "documents": self.documents_projection(),
            "stays": self.stays_projection(),
            "payments": self.payments_projection(),
            "deposits": self.deposits_projection(),
            "timeline": self.activity_projection(),
            "row": self.row_projection(),
            "source": "api",
            "source_profile_count": len(self.profile_ids),
            "source_profile_ids": self.profile_ids,
            "missing_fields": self._missing_fields(),
            "is_complete": not self._missing_fields(),
        }

    def _absolute_url(self, path: str) -> str:
        if not path:
            return ""
        return self.request.build_absolute_uri(path) if self.request else path

    def _absolute_admin_url(self) -> str:
        if not self.profile.pk:
            return ""
        return self._absolute_url(reverse("admin:bookings_customerprofile_change", args=[self.profile.pk]))

    @staticmethod
    def _tag_tone(value: str) -> str:
        return {
            "vip": "warning",
            "repeat": "success",
            "new": "info",
            "blacklisted": "danger",
            "favorite": "info",
        }.get(value, "neutral")

    @staticmethod
    def _booking_date_range(booking: BookingInquiry) -> str:
        if booking.check_in and booking.check_out:
            return f"{booking.check_in:%b %-d} - {booking.check_out:%b %-d, %Y}"
        return "Dates pending"

    def _primary_reservation(self) -> BookingInquiry | None:
        bookings = self._booking_inquiries()
        return bookings[0] if bookings else None

    def _booking_inquiries(self) -> list[BookingInquiry]:
        booking_by_id: dict[int, BookingInquiry] = {}
        if all(not p.pk or "booking_inquiries" in getattr(p, "_prefetched_objects_cache", {}) for p in self.profiles):
            for profile in self.profiles:
                if profile.pk:
                    booking_by_id.update((b.pk, b) for b in profile.booking_inquiries.all())
        elif self.profile_ids:
            for booking in (
                BookingInquiry.objects.filter(customer_profile_id__in=self.profile_ids)
                .select_related("item")
                .order_by("-check_in", "-updated_at")
            ):
                booking_by_id[booking.pk] = booking
        for booking in self.reservation_aliases:
            booking_by_id[booking.pk] = booking
        return sorted(
            booking_by_id.values(),
            key=lambda booking: (
                booking.check_in or date.min,
                booking.updated_at or timezone.now(),
                booking.pk or 0,
            ),
            reverse=True,
        )

    def _first_seen_at(self):
        values = [profile.created_at for profile in self.profiles if profile.created_at]
        values.extend(booking.created_at for booking in self._booking_inquiries() if booking.created_at)
        return min(values) if values else timezone.now()

    def _source_value(self) -> str:
        return self.profile.source or ContactSource.DIRECT

    def _source_label(self) -> str:
        return dict(ContactSource.choices).get(self._source_value(), self._source_value().replace("_", " ").title())

    def _marketing_consent_label(self) -> str:
        return dict(MarketingConsentStatus.choices).get(
            self.profile.marketing_consent_status,
            self.profile.marketing_consent_status.replace("_", " ").title(),
        )

    def _can_receive_promotions(self) -> bool:
        return self.profile.marketing_consent_status == MarketingConsentStatus.OPTED_IN and bool(self._contact_email())

    def _birthday(self) -> str:
        return ""

    def _travel_style(self) -> str:
        return "Not captured"

    def _contact_email(self) -> str:
        return next((profile.email for profile in self.profiles if profile.email), "") or next(
            (booking.email for booking in self.reservation_aliases if booking.email),
            "",
        )

    def _contact_emails(self) -> list[str]:
        emails: list[str] = []
        seen: set[str] = set()
        for profile in self.profiles:
            normalized = _normalized_email(profile.email)
            if normalized and normalized not in seen:
                emails.append(normalized)
                seen.add(normalized)
        for booking in self.reservation_aliases:
            normalized = _normalized_email(booking.email)
            if normalized and normalized not in seen:
                emails.append(normalized)
                seen.add(normalized)
        return emails

    def _contact_phone(self) -> str:
        return next((profile.phone for profile in self.profiles if profile.phone), "") or next(
            (booking.phone for booking in self.reservation_aliases if booking.phone),
            "",
        )

    def _profile_notes(self) -> str:
        for profile in self.profiles:
            if profile.notes:
                return profile.notes
        for booking in self.reservation_aliases:
            if booking.admin_notes:
                return booking.admin_notes
            if booking.message:
                return booking.message
        return "No notes captured yet."

    def _search_terms(self) -> list[str]:
        terms: list[str] = []
        for profile in self.profiles:
            terms.extend(
                [
                    profile.name,
                    profile.email,
                    profile.phone,
                    profile.notes,
                ]
            )
        for booking in self._booking_inquiries():
            terms.extend(
                [
                    booking.guest_name,
                    booking.email,
                    booking.phone,
                    booking.request_key,
                    booking.item.business_display_name if booking.item else "",
                ]
            )
        for record in (r for p in self.profiles if p.pk for r in p.airbnb_guest_records.all()):
            terms.extend(
                [
                    record.guest_name,
                    record.email,
                    record.phone,
                    record.listing_title,
                    record.source_email_subject,
                    f"AIRBNB-{record.pk}",
                    record.item.business_display_name if record.item else "",
                ]
            )
        return [term for term in terms if term]

    def _missing_fields(self) -> list[str]:
        fields = []
        if not self._contact_email():
            fields.append("contact.email")
        if not self._contact_phone():
            fields.append("contact.phone")
        if self.profile.marketing_consent_status == MarketingConsentStatus.UNKNOWN:
            fields.append("marketing.consent_status")
        return fields


class GuestAnalyticsService:
    def compute_segment(self, guest: Guest) -> dict[str, str]:
        if guest.status_value() == "blocked":
            return _status_payload("blacklisted", "Blocked", "danger")
        return _status_payload(guest.segment_value(), guest.segment_label())

    def workspace_metrics(self, guests: list[Guest]) -> list[dict[str, Any]]:
        total = len(guests)
        repeat = sum(1 for guest in guests if guest.past_confirmed() >= 2)
        vip = sum(1 for guest in guests if guest.segment_value() == "vip")
        blocked = sum(1 for guest in guests if guest.status_value() == "blocked")
        promo = sum(1 for guest in guests if guest._can_receive_promotions())
        spend = sum(guest.total_spend_cents() for guest in guests)
        return [
            {"label": "Guests", "value": total, "caption": "Relationship profiles", "tone": "blue"},
            {"label": "Repeat Guests", "value": repeat, "caption": "Two or more stays", "tone": "green"},
            {"label": "VIP", "value": vip, "caption": "High-touch profiles", "tone": "orange"},
            {"label": "Promo-ready", "value": promo, "caption": "Email consent verified", "tone": "teal"},
            {"label": "Total Spend", "value": _money_payload(spend)["display"], "caption": "Linked invoices/reservations", "tone": "violet"},
            {"label": "Blocked", "value": blocked, "caption": "Requires review", "tone": "red"},
        ]

    def segment_tabs(self, guests: list[Guest]) -> list[dict[str, Any]]:
        return [
            {"value": "all", "label": "All", "count": len(guests)},
            {"value": "repeat", "label": "Repeat Guests", "count": sum(1 for guest in guests if guest.past_confirmed() >= 2)},
            {"value": "vip", "label": "VIP", "count": sum(1 for guest in guests if guest.segment_value() == "vip")},
            {"value": "new", "label": "New", "count": sum(1 for guest in guests if guest.segment_value() == "new")},
            {"value": "blocked", "label": "Blocked", "count": sum(1 for guest in guests if guest.status_value() == "blocked")},
        ]


class GuestTimelineService:
    def events_for_guest(self, guest: Guest) -> list[dict[str, Any]]:
        return guest.activity_projection()


class GuestDataLakeService:
    def emit_event(self, event_type: str, profile: CustomerProfile, actor=None, metadata: dict[str, Any] | None = None, request=None) -> None:
        data = {"event_type": event_type, **(metadata or {})}
        if actor and getattr(actor, "is_authenticated", False):
            data["actor_id"] = actor.pk
        try:
            DataLakeObjectEventWriter.from_settings().write_model_event(
                event_name=event_type,
                instance=profile,
                request=request,
                data=data,
            )
        except Exception:
            # Data-lake emission should not block staff operations.
            return


class GuestQueryService:
    """Loads and filters CustomerProfile records for the Guest aggregate."""

    def queryset(self):
        return (
            CustomerProfile.objects.annotate(
                direct_reservations=Count("booking_inquiries", distinct=True),
                airbnb_reservations=Count("airbnb_guest_records", distinct=True),
                feedback_total=Count("feedback_entries", distinct=True),
                invoice_total=Count("invoices", distinct=True),
                total_spend_cents=Coalesce(Sum("invoices__total_cents"), 0),
            )
            .prefetch_related("booking_inquiries__item", "airbnb_guest_records__item", "feedback_entries", "invoices")
            .order_by("-updated_at", "name", "email")
        )

    def filtered_queryset(self, filters: dict[str, str] | None = None):
        filters = filters or {}
        qs = self.queryset()
        query = (filters.get("search") or filters.get("query") or "").strip()
        if query:
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(email__icontains=query)
                | Q(phone__icontains=query)
                | Q(booking_inquiries__guest_name__icontains=query)
                | Q(booking_inquiries__email__icontains=query)
                | Q(booking_inquiries__item__name__icontains=query)
                | Q(airbnb_guest_records__guest_name__icontains=query)
                | Q(airbnb_guest_records__listing_title__icontains=query)
            ).distinct()
        source = (filters.get("source") or "").strip()
        if source:
            qs = qs.filter(source=source)
        status = (filters.get("status") or "").strip()
        if status == "blocked":
            qs = qs.filter(segment=ClientSegment.BLACKLISTED)
        elif status == "active":
            qs = qs.exclude(segment=ClientSegment.BLACKLISTED)
        return qs

    def guests(self, request=None, filters: dict[str, str] | None = None) -> list[Guest]:
        guests = self.unique_guests(request=request)
        return [guest for guest in guests if self._matches_filters(guest, filters or {})]

    def unique_guests(self, request=None) -> list[Guest]:
        unlinked_reservations = list(
            BookingInquiry.objects.filter(customer_profile__isnull=True)
            .select_related("item")
            .order_by("-updated_at", "-created_at")
        )
        return self._profiles_to_guests(list(self.queryset()), reservations=unlinked_reservations, request=request)

    def _profiles_to_guests(
        self,
        profiles: list[CustomerProfile],
        reservations: list[BookingInquiry] | None = None,
        request=None,
    ) -> list[Guest]:
        grouped: dict[str, list[CustomerProfile]] = defaultdict(list)
        grouped_reservations: dict[str, list[BookingInquiry]] = defaultdict(list)
        parent: dict[str, str] = {}
        profile_roots: dict[int, str] = {}
        reservation_roots: dict[int, str] = {}

        def find(key: str) -> str:
            parent.setdefault(key, key)
            while parent[key] != key:
                parent[key] = parent[parent[key]]
                key = parent[key]
            return key

        def union(left: str, right: str) -> None:
            parent[find(right)] = find(left)

        for profile in profiles:
            keys = self._identity_keys(profile)
            for key in keys:
                parent.setdefault(key, key)
            for key in keys[1:]:
                union(keys[0], key)
            profile_roots[profile.pk] = keys[0]

        for reservation in reservations or []:
            keys = self._reservation_identity_keys(reservation)
            for key in keys:
                parent.setdefault(key, key)
            for key in keys[1:]:
                union(keys[0], key)
            reservation_roots[reservation.pk] = keys[0]

        for profile in profiles:
            grouped[find(profile_roots[profile.pk])].append(profile)
        for reservation in reservations or []:
            grouped_reservations[find(reservation_roots[reservation.pk])].append(reservation)

        from bookings.guest_intake import GuestCalendarEvidence
        evidence = GuestCalendarEvidence()
        guests: list[Guest] = []
        all_roots = set(grouped) | set(grouped_reservations)
        for root in all_roots:
            profile_group = grouped.get(root, [])
            reservation_group = grouped_reservations.get(root, [])
            if not profile_group and reservation_group:
                canonical_reservation = self._canonical_reservation(reservation_group)
                virtual_profile = self._reservation_profile(canonical_reservation)
                guests.append(
                    Guest(
                        virtual_profile,
                        request=request,
                        reservation_aliases=reservation_group,
                        virtual_id=f"reservation-guest-{canonical_reservation.pk}",
                    )
                )
                continue
            canonical = self._canonical_profile(profile_group)
            aliases = [profile for profile in profile_group if profile.pk != canonical.pk]
            guests.append(Guest(canonical, request=request, aliases=aliases, reservation_aliases=reservation_group,
                                calendar_evidence=evidence))
        return sorted(guests, key=lambda guest: (guest.last_contact_at() or timezone.now(), guest.display_name.lower()), reverse=True)

    @staticmethod
    def _identity_keys(profile: CustomerProfile) -> list[str]:
        keys = []
        email = _normalized_email(profile.email)
        phone = _normalized_phone(profile.phone)
        if email:
            keys.append(f"email:{email}")
        if phone:
            keys.append(f"phone:{phone}")
        return keys or [f"profile:{profile.pk}"]

    @staticmethod
    def _reservation_identity_keys(reservation: BookingInquiry) -> list[str]:
        keys = []
        email = _normalized_email(reservation.email)
        phone = _normalized_phone(reservation.phone)
        if email:
            keys.append(f"email:{email}")
        if phone:
            keys.append(f"phone:{phone}")
        return keys or [f"reservation:{reservation.pk}"]

    @staticmethod
    def _canonical_reservation(reservations: list[BookingInquiry]) -> BookingInquiry:
        return max(
            reservations,
            key=lambda booking: (
                bool(booking.email),
                bool(booking.phone),
                booking.updated_at or timezone.now(),
                booking.pk or 0,
            ),
        )

    @staticmethod
    def _reservation_profile(reservation: BookingInquiry) -> CustomerProfile:
        profile = CustomerProfile(
            name=reservation.guest_name,
            email=_normalized_email(reservation.email),
            phone=reservation.phone,
            segment=ClientSegment.AVERAGE,
            source=ContactSource.DIRECT,
            preferred_language="en",
            notes=reservation.admin_notes or reservation.message,
            marketing_consent_status=MarketingConsentStatus.UNKNOWN,
        )
        profile.created_at = reservation.created_at
        profile.updated_at = reservation.updated_at
        return profile

    @staticmethod
    def _canonical_profile(profiles: list[CustomerProfile]) -> CustomerProfile:
        def score(profile: CustomerProfile):
            relationship_total = (
                int(getattr(profile, "direct_reservations", 0) or 0)
                + int(getattr(profile, "airbnb_reservations", 0) or 0)
                + int(getattr(profile, "feedback_total", 0) or 0)
                + int(getattr(profile, "invoice_total", 0) or 0)
            )
            return (
                profile.is_blacklisted,
                profile.segment == ClientSegment.VIP,
                relationship_total,
                bool(profile.email),
                bool(profile.phone),
                profile.updated_at or timezone.now(),
                -(profile.pk or 0),
            )

        return max(profiles, key=score)

    @staticmethod
    def _matches_filters(guest: Guest, filters: dict[str, str]) -> bool:
        query = (filters.get("search") or filters.get("query") or "").strip().lower()
        if query and query not in " ".join(guest._search_terms()).lower():
            return False
        source = (filters.get("source") or "").strip()
        if source and guest._source_value() != source:
            return False
        status = (filters.get("status") or "").strip()
        if status == "blocked" and guest.status_value() != "blocked":
            return False
        if status == "active" and guest.status_value() == "blocked":
            return False
        return True


class GuestProjectionService:
    """Converts Guest objects into stable Guests workspace API payloads."""

    def __init__(self, analytics_service: GuestAnalyticsService | None = None):
        self.analytics_service = analytics_service or GuestAnalyticsService()

    def workspace_payload(
        self,
        guests: list[Guest],
        all_guests: list[Guest],
        request=None,
        filters: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        filters = filters or {}
        segment = filters.get("segment") or filters.get("tab") or "all"
        rows = [guest.to_payload() for guest in guests]
        return {
            "metrics": self.analytics_service.workspace_metrics(all_guests),
            "summary_cards": self.analytics_service.workspace_metrics(all_guests),
            "segment_options": self.analytics_service.segment_tabs(all_guests),
            "filter_options": self.filter_options(all_guests),
            "filters": {
                "search": (filters.get("search") or filters.get("query") or "").strip(),
                "segment": segment,
                "source": filters.get("source", ""),
                "country": filters.get("country", ""),
                "tags": filters.get("tags", ""),
                "status": filters.get("status", ""),
            },
            "rows": rows,
            "admin_url": reverse("admin:bookings_customerprofile_changelist"),
            "legacy_url": reverse("bookings:ops-customers"),
            "generated_at": timezone.now().isoformat(),
            "source": "api",
            "missing_fields": sorted({field for row in rows for field in row["missing_fields"]}),
            "is_complete": all(row["is_complete"] for row in rows),
        }

    def filter_options(self, guests: list[Guest]) -> dict[str, list[dict[str, Any]]]:
        sources: dict[str, dict[str, Any]] = {}
        statuses = {
            "active": {"value": "active", "label": "Active", "count": 0},
            "blocked": {"value": "blocked", "label": "Blocked", "count": 0},
        }
        for guest in guests:
            source_value = guest._source_value()
            source_label = guest._source_label()
            sources.setdefault(
                source_value,
                {"value": source_value, "label": source_label, "count": 0},
            )
            sources[source_value]["count"] += 1
            statuses[guest.status_value()]["count"] += 1
        return {
            "sources": sorted(sources.values(), key=lambda item: item["label"]),
            "statuses": list(statuses.values()),
        }

    def filter_by_segment(self, guests: list[Guest], segment: str = "all") -> list[Guest]:
        if segment in {"", "all"}:
            return guests
        if segment == "repeat":
            return [guest for guest in guests if guest.past_confirmed() >= 2]
        if segment == "blocked":
            return [guest for guest in guests if guest.status_value() == "blocked"]
        return [guest for guest in guests if guest.segment_value() == segment]


class GuestMessageService:
    def __init__(self, timeline_service: GuestTimelineService | None = None, data_lake_service: GuestDataLakeService | None = None):
        self.timeline_service = timeline_service or GuestTimelineService()
        self.data_lake_service = data_lake_service or GuestDataLakeService()

    @staticmethod
    def audit(profile, actor, label):
        if actor and actor.pk:
            LogEntry.objects.create(
                user=actor, content_type=ContentType.objects.get_for_model(profile),
                object_id=str(profile.pk), object_repr=f"Guest #{profile.pk}",
                action_flag=CHANGE, change_message=label,
            )

    @staticmethod
    def contact_block(guest):
        if not guest.profile.pk:
            return "Create a guest profile to contact this guest."
        if guest.status_value() == "blocked":
            return "Messaging is disabled for blocked guests."
        if len(guest.profile_ids) != 1:
            return "Review the linked profiles before contacting this guest."
        if guest.profile.source == ContactSource.AIRBNB or guest.profile.airbnb_guest_records.exists():
            return "Use Airbnb for this conversation."
        return ""

    @classmethod
    def unavailable_reason(cls, guest):
        if reason := cls.contact_block(guest):
            return reason
        try:
            validate_email(guest.profile.email)
        except ValidationError:
            return "A valid profile email is required."
        return ""

    @classmethod
    def mobile_target(cls, guest, actor):
        if not actor or not actor.is_active or not actor.is_staff or not actor.has_perm("bookings.change_customerprofile"):
            return ""
        if cls.contact_block(guest):
            return ""
        phone = re.sub(r"[ ().-]", "", guest.profile.phone)
        if not re.fullmatch(r"\+[1-9][0-9]{7,14}", phone):
            return ""
        others = CustomerProfile.objects.exclude(pk=guest.profile.pk).exclude(phone="").values_list("phone", flat=True)
        if any(_normalized_phone(other) == phone[1:] for other in others.iterator()):
            return ""
        return phone

    @staticmethod
    def delivery_channels():
        return [name for name in ("sms", "whatsapp") if GuestDelivery.binding(name)]

    @classmethod
    def mobile_context(cls, guest, actor):
        phone = cls.mobile_target(guest, actor)
        stays = []
        if guest.profile.pk and len(guest.profile_ids) == 1:
            stays = [{"id": stay.pk, "label": f"#{stay.pk} · {stay.item.business_display_name} · {stay.check_in}",
                      "binding": ConfirmationNotices.identity(stay, stay.phone)}
                     for stay in guest.profile.booking_inquiries.filter(
                         item__isnull=False, is_admin_test=False).select_related("item")]
        return {"mobile_target": phone, "delivery_channels": cls.delivery_channels(),
                "thread_stays": stays,
                "notice_options": ConfirmationNotices.options(guest.profile, phone)}

    @staticmethod
    def thread(profile, actor):
        if not profile.pk or not actor.has_perm("bookings.change_customerprofile"):
            return []
        rows = ReservationMessage.objects.filter(customer=profile, reservation__customer_profile=profile,
                                                 reservation__is_admin_test=False).select_related("notice")
        return [{"is_agent": True, "avatar": "ML", "reservation_id": row.reservation_id,
                 "author": f"MLADIS · {row.channel.upper()} · {row.notice.status if row.notice else row.outcome}",
                 "time": _datetime_label(row.created_at), "at": row.created_at, "body": row.body}
                for row in rows.order_by("-created_at")]

    def prepare_mobile(self, profile, payload, actor, request, stay):
        channel = payload["channel"]
        guest = GuestService().get_guest(profile.pk)
        phone = self.mobile_target(guest, actor)
        if not phone or guest.profile.pk != profile.pk or payload.get("version") != guest.profile.updated_at.isoformat():
            raise ValidationError("Review the current guest, permissions and unique international phone number.")
        if payload.get("confirmed") is not True or payload.get("consent") is not True:
            raise ValidationError("Confirm the guest agreed to this service message on this channel.")
        label = "SMS" if channel == "sms" else "WhatsApp"
        if payload.get("action") == "schedule":
            if stay and ConfirmationNotices.identity(stay, phone) != payload.get("reservation_binding"):
                raise ValidationError("Select the same reservation for scheduling.")
            ConfirmationNotices.schedule(profile, phone, payload, actor)
            self.audit(profile, actor, f"Guest {label} scheduled for confirmation; consent attested")
            self.data_lake_service.emit_event("guest_message_scheduled", profile, actor=actor, request=request,
                                              metadata={"channel": channel, "consent_attested": True})
            return {"status": "scheduled", "channel": channel, "timestamp": _datetime_label(timezone.now())}
        if payload.get("action") == "send":
            if not GuestDelivery.binding(channel):
                raise ValidationError("Customer delivery is disabled.")
            row = ReservationMessage.objects.create(customer=profile, reservation=stay, channel=channel,
                                                    body=payload["body"]) if stay else None
            try:
                outcome = GuestDelivery.submit(channel, phone, payload["body"], reservation_id=stay.pk if stay else None)
            except ValidationError:
                if row:
                    row.delete()
                raise
            if row:
                row.outcome = outcome
                row.save(update_fields=["outcome"])
            self.audit(profile, actor, f"Guest {label} provider submission: {outcome}")
            self.data_lake_service.emit_event("guest_message_submission", profile, actor=actor, request=request,
                                              metadata={"channel": channel, "consent_attested": True, "status": outcome})
            return {"status": outcome, "channel": channel, "timestamp": _datetime_label(timezone.now())}
        self.audit(profile, actor, f"Guest {label} handoff prepared; consent attested, delivery unverified")
        self.data_lake_service.emit_event("guest_message_prepared", profile, actor=actor, request=request,
                                          metadata={"channel": channel, "consent_attested": True})
        return {"status": "prepared", "channel": channel, "phone": phone, "timestamp": _datetime_label(timezone.now())}

    def send_message(self, profile: CustomerProfile, payload: dict[str, Any], actor=None, request=None) -> dict[str, Any]:
        body = payload.get("body") or payload.get("message") or ""
        if not isinstance(body, str) or not body.strip() or len(body) > 4000:
            raise ValidationError("Enter a message of up to 4,000 characters.")
        body = body.strip()
        stay = None
        if payload.get("thread"):
            stay = next((s for s in profile.booking_inquiries.filter(is_admin_test=False, item__isnull=False)
                         if ConfirmationNotices.identity(s, s.phone) == payload["thread"]), None)
            if not stay or not actor or not actor.has_perm("bookings.change_customerprofile"):
                raise ValidationError("Reopen the guest and review the reservation.")
        if payload.get("channel") in ("sms", "whatsapp"):
            return self.prepare_mobile(profile, {**payload, "body": body}, actor, request, stay)
        if "action" in payload:
            raise ValidationError("Choose a phone channel.")
        if payload.get("channel", "email") != "email" or not isinstance(payload.get("confirmed", False), bool):
            raise ValidationError("Only email with explicit confirmation is supported.")
        if "version" in payload and payload["version"] != profile.updated_at.isoformat():
            raise ValidationError("The guest record changed. Reopen the profile before continuing.")
        confirmed = payload.get("confirmed") is True
        draft_key = f"guest-draft:{profile.pk}"
        if confirmed:
            guest = GuestService().get_guest(profile.pk)
            reason = self.unavailable_reason(guest)
            if reason:
                raise ValidationError(reason)
            if profile.email != guest.profile.email or profile.updated_at != guest.profile.updated_at:
                raise ValidationError("The recipient changed. Review the profile again.")
            if settings.EMAIL_BACKEND in {
                "django.core.mail.backends.console.EmailBackend",
                "django.core.mail.backends.dummy.EmailBackend",
                "django.core.mail.backends.filebased.EmailBackend",
            }:
                raise ValidationError("Email delivery is not configured.")
            key = sha256(f"{profile.pk}:{profile.email}:{stay.pk if stay else ''}:{body}".encode()).hexdigest()
            if not cache.add(f"guest-mail:{key}", True, timeout=120):
                raise ValidationError("A matching message was just submitted. Check delivery before retrying.")
            row = ReservationMessage.objects.create(customer=profile, reservation=stay, channel="email",
                                                    body=body) if stay else None
            try:
                accepted = send_mail("Your MLADIS stay", body, settings.DEFAULT_FROM_EMAIL, [profile.email])
            except (SMTPException, OSError) as exc:
                raise ValidationError("Delivery could not be confirmed. Check before retrying.") from exc
            if row:
                row.outcome = "accepted" if accepted == 1 else "rejected"
                row.save(update_fields=["outcome"])
            if accepted != 1:
                raise ValidationError("Email was not accepted by the mail service.")
        if request is not None and hasattr(request, "session"):
            if confirmed:
                request.session.pop(draft_key, None)
            else:
                request.session[draft_key] = body
        self.audit(profile, actor, "Guest email accepted by mail service" if confirmed else "Guest draft saved in session")
        event_name = "guest_message_sent" if confirmed else "guest_message_drafted"
        self.data_lake_service.emit_event(
            event_name,
            profile,
            actor=actor,
            request=request,
            metadata={"channel": payload.get("channel") or "email", "confirmed": confirmed},
        )
        return {
            "id": f"{event_name}-{timezone.now().timestamp()}",
            "sender_label": getattr(actor, "get_full_name", lambda: "")() or getattr(actor, "username", "") or "Staff",
            "body": body,
            "status": "sent" if confirmed else "drafted",
            "timestamp": _datetime_label(timezone.now()),
            "from_staff": True,
            "requires_confirmation": not confirmed,
        }


class GuestService:
    def __init__(
        self,
        query_service: GuestQueryService | None = None,
        projection_service: GuestProjectionService | None = None,
        analytics_service: GuestAnalyticsService | None = None,
        message_service: GuestMessageService | None = None,
        timeline_service: GuestTimelineService | None = None,
        data_lake_service: GuestDataLakeService | None = None,
    ):
        self.analytics_service = analytics_service or GuestAnalyticsService()
        self.query_service = query_service or GuestQueryService()
        self.projection_service = projection_service or GuestProjectionService(self.analytics_service)
        self.timeline_service = timeline_service or GuestTimelineService()
        self.data_lake_service = data_lake_service or GuestDataLakeService()
        self.message_service = message_service or GuestMessageService(self.timeline_service, self.data_lake_service)

    def queryset(self):
        return self.query_service.queryset()

    def directory(self, request, filters):
        # Project details only for the selected guest, not every row on every page.
        guests = self.query_service.unique_guests(request=request)
        matches = [g for g in guests if self.query_service._matches_filters(g, filters)]
        return (
            self.filtered_guests(matches, filters.get("tab", "all")),
            self.analytics_service.segment_tabs(matches),
            self.projection_service.filter_options(guests),
        )

    def workspace_payload(self, request=None, filters: dict[str, str] | None = None) -> dict[str, Any]:
        filters = filters or {}
        all_guests = self.query_service.unique_guests(request=request)
        guests = [g for g in all_guests if self.query_service._matches_filters(g, filters)]
        segment = filters.get("segment") or filters.get("tab") or "all"
        filtered = self.projection_service.filter_by_segment(guests, segment=segment)
        return self.projection_service.workspace_payload(filtered, all_guests, request=request, filters=filters)

    @staticmethod
    def filtered_guests(guests: list[Guest], segment: str = "all") -> list[Guest]:
        return GuestProjectionService().filter_by_segment(guests, segment=segment)

    def get_guest(self, guest_id: int, request=None) -> Guest:
        profile = CustomerProfile.objects.get(pk=guest_id)
        for guest in self.query_service.unique_guests(request=request):
            if profile.pk in guest.profile_ids:
                return guest
        return Guest(profile, request=request)

    @staticmethod
    def _validate_profile(profile, payload):
        email = _normalized_email(payload.get("email", profile.email))
        phone = (payload.get("phone", profile.phone) or "").strip()
        if not email and not phone and not (
            profile.pk and profile.source == ContactSource.AIRBNB and not profile.email and not profile.phone
        ):
            raise ValidationError("Enter an email address or phone number.")
        if phone and not _normalized_phone(phone) and phone != profile.phone:
            raise ValidationError("Enter a phone number with at least seven digits.")
        if _normalized_phone(phone) and _normalized_phone(phone) != _normalized_phone(profile.phone):
            others = CustomerProfile.objects.exclude(pk=profile.pk).exclude(phone="").values_list("phone", flat=True)
            if any(_normalized_phone(other) == _normalized_phone(phone) for other in others):
                raise ValidationError("This phone already belongs to a guest. Review that profile first.")
        if profile.pk:
            if email != _normalized_email(profile.email) and (
                profile.user_id or profile.marketing_consent_status != MarketingConsentStatus.UNKNOWN
            ):
                raise ValidationError("Account and consent email addresses cannot be changed here.")
            if payload.get("source", profile.source) != profile.source:
                raise ValidationError("The original channel cannot be changed.")

    @transaction.atomic
    def create_guest(self, payload: dict[str, Any], actor=None, request=None) -> Guest:
        email = self.normalize_email(payload.get("email"))
        phone = self.normalize_phone(payload.get("phone"))
        allow_anonymous = bool(payload.get("allow_anonymous") or payload.get("is_manual_anonymous"))
        if not email and not phone and not allow_anonymous:
            raise ValidationError("Guest requires at least email or phone.")
        if email and CustomerProfile.objects.filter(email__iexact=email).exists():
            raise ValidationError("A guest with that email already exists.")
        if not allow_anonymous or phone or email:
            self._validate_profile(CustomerProfile(), payload)
        profile = CustomerProfile(
            name=(payload.get("name") or "").strip(),
            email=email,
            phone=phone,
            segment=payload.get("segment") or ClientSegment.AVERAGE,
            source=payload.get("source") or ContactSource.MANUAL,
            preferred_language=payload.get("preferred_language") or "en",
            notes=payload.get("notes") or "",
            marketing_consent_status=MarketingConsentStatus.UNKNOWN,
        )
        profile.full_clean()
        profile.save()
        self.message_service.audit(profile, actor, "Guest profile added")
        self.data_lake_service.emit_event("guest_created", profile, actor=actor, request=request, metadata={"source": profile.source})
        return Guest(profile, request=request)

    @transaction.atomic
    def update_guest(self, profile: CustomerProfile, payload: dict[str, Any], actor=None, request=None) -> Guest:
        self._validate_profile(profile, payload)
        allowed = {"name", "phone", "segment", "source", "preferred_language", "notes"}
        update_fields = []
        if "email" in payload:
            email = self.normalize_email(payload.get("email"))
            if email and CustomerProfile.objects.filter(email__iexact=email).exclude(pk=profile.pk).exists():
                raise ValidationError("A guest with that email already exists.")
            profile.email = email
            update_fields.append("email")
        for field in allowed:
            if field in payload:
                setattr(profile, field, (payload.get(field) or "").strip() if isinstance(payload.get(field), str) else payload.get(field))
                update_fields.append(field)
        if update_fields:
            profile.full_clean()
            profile.save(update_fields=sorted(set(update_fields + ["updated_at"])))
            self.message_service.audit(profile, actor, "Guest profile updated")
            self.data_lake_service.emit_event("guest_updated", profile, actor=actor, request=request, metadata={"fields": sorted(set(update_fields))})
        return Guest(profile, request=request)

    @transaction.atomic
    def sync_from_reservation(self, inquiry: BookingInquiry, actor=None, request=None) -> Guest | None:
        profile = CustomerProfile.find_or_create_for_email(
            inquiry.email,
            defaults={"name": inquiry.guest_name, "phone": inquiry.phone, "source": ContactSource.DIRECT},
        )
        if not profile:
            return None
        changed = []
        if inquiry.customer_profile_id != profile.pk:
            inquiry.customer_profile = profile
            changed.append("customer_profile")
        profile_updates = []
        if inquiry.guest_name and not profile.name:
            profile.name = inquiry.guest_name
            profile_updates.append("name")
        if inquiry.phone and not profile.phone:
            profile.phone = self.normalize_phone(inquiry.phone)
            profile_updates.append("phone")
        if profile.source == ContactSource.MANUAL:
            profile.source = ContactSource.DIRECT
            profile_updates.append("source")
        if profile_updates:
            profile.save(update_fields=sorted(set(profile_updates + ["updated_at"])))
        if changed:
            inquiry.save(update_fields=changed + ["updated_at"])
        self.data_lake_service.emit_event(
            "guest_synced_from_reservation",
            profile,
            actor=actor,
            request=request,
            metadata={"reservation_id": inquiry.pk},
        )
        return Guest(profile, request=request)

    @transaction.atomic
    def merge_guests(self, primary_profile: CustomerProfile, duplicate_profile: CustomerProfile, actor=None, request=None) -> Guest:
        if primary_profile.pk == duplicate_profile.pk:
            raise ValidationError("Cannot merge a guest into itself.")
        BookingInquiry.objects.filter(customer_profile=duplicate_profile).update(customer_profile=primary_profile)
        CustomerFeedback.objects.filter(customer_profile=duplicate_profile).update(customer_profile=primary_profile)
        AirbnbGuestRecord.objects.filter(customer_profile=duplicate_profile).update(customer_profile=primary_profile)
        Invoice.objects.filter(customer_profile=duplicate_profile).update(customer_profile=primary_profile)
        duplicate_profile.notes = (
            f"Merged into guest #{primary_profile.pk} on {timezone.now():%Y-%m-%d %H:%M}."
            f"\n\nPreserved duplicate evidence:\n{duplicate_profile.notes}"
        ).strip()
        duplicate_profile.save(update_fields=["notes", "updated_at"])
        self.data_lake_service.emit_event(
            "guest_merged",
            primary_profile,
            actor=actor,
            request=request,
            metadata={"duplicate_guest_id": duplicate_profile.pk},
        )
        return Guest(primary_profile, request=request)

    def add_tag(self, profile: CustomerProfile, tag: str, actor=None, request=None) -> Guest:
        tag = slugify(tag)
        if not tag or len(tag) > 40:
            raise ValidationError("Use a tag of 1 to 40 characters.")
        if "#" + tag not in profile.notes.split():
            self.update_guest(profile, {"notes": (profile.notes + " #" + tag).strip()}, actor, request)
        self.data_lake_service.emit_event("guest_tag_added", profile, actor=actor, request=request, metadata={"tag": tag})
        return Guest(profile, request=request)

    def remove_tag(self, profile: CustomerProfile, tag_slug: str, actor=None, request=None) -> Guest:
        notes = re.sub(r"(?<!\S)#" + re.escape(tag_slug) + r"(?!\S)", "", profile.notes).strip()
        if notes != profile.notes:
            self.update_guest(profile, {"notes": notes}, actor, request)
        self.data_lake_service.emit_event("guest_tag_removed", profile, actor=actor, request=request, metadata={"tag_slug": tag_slug})
        return Guest(profile, request=request)

    def record_preference(self, profile: CustomerProfile, payload: dict[str, Any], actor=None, request=None) -> dict[str, str]:
        key = slugify(payload.get("key") or payload.get("label") or "preference")
        value = str(payload.get("value") or "").strip()
        if not value:
            raise ValidationError("Preference value is required.")
        self.data_lake_service.emit_event("guest_preference_recorded", profile, actor=actor, request=request, metadata={"key": key, "value": value})
        return {"key": key, "label": key.replace("-", " ").title(), "value": value, "source": "staff"}

    def request_marketing_consent(self, profile: CustomerProfile, actor=None, request=None) -> Guest:
        profile.marketing_consent_status = MarketingConsentStatus.REQUESTED
        profile.marketing_consent_requested_at = timezone.now()
        profile.save(update_fields=["marketing_consent_status", "marketing_consent_requested_at", "updated_at"])
        self.data_lake_service.emit_event("guest_marketing_consent_requested", profile, actor=actor, request=request)
        return Guest(profile, request=request)

    def update_marketing_consent(self, profile: CustomerProfile, status: str, source: str = "", actor=None, request=None) -> Guest:
        if status not in dict(MarketingConsentStatus.choices):
            raise ValidationError("Unknown marketing consent status.")
        profile.marketing_consent_status = status
        profile.marketing_consent_source = source or "staff"
        if status in {MarketingConsentStatus.OPTED_IN, MarketingConsentStatus.OPTED_OUT}:
            profile.marketing_consent_at = timezone.now()
        profile.save(update_fields=["marketing_consent_status", "marketing_consent_source", "marketing_consent_at", "updated_at"])
        self.data_lake_service.emit_event("guest_marketing_consent_updated", profile, actor=actor, request=request, metadata={"status": status})
        return Guest(profile, request=request)

    @staticmethod
    def normalize_email(email: str | None) -> str:
        return (email or "").strip().lower()

    @staticmethod
    def normalize_phone(phone: str | None) -> str:
        return (phone or "").strip()
