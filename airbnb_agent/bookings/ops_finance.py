from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from math import ceil
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.crypto import salted_hmac
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import (
    BookingInquiry,
    BookingStatus,
    DamageDeposit,
    DepositProvider,
    DepositStatus,
    Invoice,
    InvoiceStatus,
    ReservationPaymentHold,
)


ACTIVE_HOLD_STATUSES = {
    DepositStatus.NEW,
    DepositStatus.REQUIRES_CONFIGURATION,
    DepositStatus.CHECKOUT_CREATED,
    DepositStatus.REQUIRES_CAPTURE,
}


def _hold_url(record, source):
    params = {"hold": DepositHoldProjection(record, source).key}
    if record.inquiry_id:
        params["search"] = record.inquiry.request_key
    return reverse("bookings:ops-deposits") + "?" + urlencode(params)


def _payment_quick_action(label, kind, url="", *, action="", icon="invoice", tone="blue", disabled_reason=""):
    payload = {
        "label": label,
        "kind": kind,
        "url": url,
        "icon": icon,
        "tone": tone,
    }
    if action:
        payload["action"] = action
    if disabled_reason:
        payload["disabled_reason"] = disabled_reason
    return payload


@dataclass(frozen=True)
class OpsFinanceMoney:
    amount_cents: int
    currency: str = "usd"

    @property
    def display(self) -> str:
        return f"${self.amount_cents / 100:,.2f}"

    @property
    def with_currency(self) -> str:
        return f"{self.display} {self.currency.upper()}"

    def to_payload(self):
        return {
            "amount_cents": self.amount_cents,
            "currency": self.currency.upper(),
            "display": self.display,
            "with_currency": self.with_currency,
        }


def _date_label(value, fallback=""):
    return value.strftime("%b %-d, %Y") if value else fallback


def _time_label(value, fallback=""):
    return value.strftime("%-I:%M %p") if value else fallback


def _datetime_label(value, fallback=""):
    return value.strftime("%b %-d, %Y %-I:%M %p") if value else fallback


def _guest_initials(name):
    parts = [part for part in (name or "").strip().split() if part]
    if not parts:
        return "G"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return f"{parts[0][0]}{parts[1][0]}".upper()


def _item_image_url(item):
    if item and item.image:
        image = str(item.image).strip()
        if image.startswith("/im/pictures/"):
            return f"https://a0.muscache.com{image}"
        if image.startswith(("http://", "https://", "/")):
            return image
        return static(image)
    return static("frontend/modern-dashboard/stays/stay-3br.jpg")


def _reservation_date_range(inquiry: BookingInquiry | None):
    if not inquiry or not inquiry.check_in or not inquiry.check_out:
        return "Dates pending"
    return f"{inquiry.check_in:%b %-d} - {inquiry.check_out:%b %-d, %Y}"


def _reservation_nights(inquiry: BookingInquiry | None):
    if not inquiry or not inquiry.check_in or not inquiry.check_out:
        return 0
    return max((inquiry.check_out - inquiry.check_in).days, 0)


def _status_tone(status):
    if status == DepositStatus.FAILED:
        return "failed"
    if status == DepositStatus.CANCELED:
        return "released"
    if status == DepositStatus.CAPTURED:
        return "approved"
    if status in {DepositStatus.REQUIRES_CONFIGURATION, DepositStatus.NEW, DepositStatus.CHECKOUT_CREATED, "authorization_unverified"}:
        return "review"
    return "on-hold"


def _test_checkout(record):
    # Positive test evidence only. An absent session is not evidence of live mode.
    return (record.payment_provider == DepositProvider.STRIPE
            and record.stripe_checkout_session_id.strip().startswith("cs_test_"))


def _payment_hold_status(record):
    if _test_checkout(record):
        return DEPOSIT_RECORD_STATES.get(f"test_{record.status}", ("Test: Unknown", "review"))[0]
    labels = {
        DepositStatus.NEW: "Pending",
        DepositStatus.REQUIRES_CONFIGURATION: "Action required",
        DepositStatus.CHECKOUT_CREATED: "Checkout started",
        DepositStatus.REQUIRES_CAPTURE: "Authorized",
        DepositStatus.CAPTURED: "Captured",
        DepositStatus.CANCELED: "Released",
        DepositStatus.FAILED: "Failed",
    }
    return labels.get(record.status, record.get_status_display())


def _payment_hold_tone(record):
    if _test_checkout(record):
        return "pending"
    tones = {
        DepositStatus.CAPTURED: "paid",
        DepositStatus.REQUIRES_CAPTURE: "settled",
        DepositStatus.CANCELED: "released",
        DepositStatus.FAILED: "failed",
    }
    return tones.get(record.status, "pending")


def _partial_authorization(hold, deposits):
    if not hold or hold.payment_provider != DepositProvider.STRIPE or not hold.stripe_checkout_session_id or _test_checkout(hold):
        return ""
    matches = [
        deposit for deposit in deposits
        if deposit.payment_provider == hold.payment_provider
        and deposit.stripe_checkout_session_id == hold.stripe_checkout_session_id
    ]
    if len(matches) != 1:
        return ""
    deposit = matches[0]
    complete = {DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED}
    outstanding = (ACTIVE_HOLD_STATUSES - complete) | {DepositStatus.FAILED}
    if not (
        (hold.status in complete and deposit.status in outstanding)
        or (deposit.status in complete and hold.status in outstanding)
    ):
        return ""
    return f"Stay payment: {_payment_hold_status(hold)}. Damage deposit: {_payment_hold_status(deposit)}."


def _payment_receipt(inquiry, holds, deposits, *, invoice=None):
    def unavailable(reason):
        return {"url": "", "unavailable_reason": reason}

    if not inquiry or inquiry.is_admin_test:
        return unavailable("No eligible reservation is linked to this transaction.")
    if invoice is not None and invoice.status != InvoiceStatus.PAID:
        return unavailable("This invoice is not marked paid.")
    if not holds:
        return unavailable("No stay payment record is linked to this transaction.")
    if len(holds) != 1 or len(deposits) > 1:
        return unavailable("A single payment attempt could not be verified.")
    hold = holds[0]
    if any(_test_checkout(record) for record in [hold, *deposits]):
        return unavailable("Test checkout. No financial statement is issued.")
    eligible = {DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED}
    if hold.status not in eligible:
        return unavailable("No stay payment authorization or capture is recorded.")
    for record, source in [(hold, "stay"), *((deposit, "damage") for deposit in deposits)]:
        if record.status == DepositStatus.REQUIRES_CAPTURE and not DepositHoldProjection(record, source).has_recorded_authorization:
            return unavailable("The provider authorization reference is missing or does not match the payment provider.")
    if invoice is not None and (
        hold.status != DepositStatus.CAPTURED
        or invoice.currency.upper() != hold.currency.upper()
        or invoice.total_cents != hold.amount_cents
        or inquiry.invoices.count() != 1
    ):
        return unavailable("The invoice cannot be matched to one captured stay payment.")
    if deposits:
        deposit = deposits[0]
        if (
            hold.payment_provider != DepositProvider.STRIPE
            or deposit.payment_provider != hold.payment_provider
            or not hold.stripe_checkout_session_id
            or deposit.stripe_checkout_session_id != hold.stripe_checkout_session_id
            or deposit.currency.upper() != hold.currency.upper()
        ):
            return unavailable("The two records do not establish a single checkout in one currency.")
    code = hold.currency.upper()
    if len(code) != 3 or not code.isascii() or not code.isalpha() or code == "XXX":
        return unavailable("The payment currency is unresolved.")
    transaction = f"invoice-{invoice.pk}" if invoice is not None else f"payment-hold-{hold.pk}"
    return {
        "url": reverse("bookings:ops-payment-receipt", args=[transaction]),
        "unavailable_reason": "",
        "records": (inquiry, hold, deposits[0] if deposits else None),
    }


def _risk_for_hold(record):
    if record.status in {DepositStatus.FAILED, DepositStatus.REQUIRES_CONFIGURATION}:
        return {"label": "Medium", "tone": "medium", "has_warning": True}
    if record.amount_cents > 25000:
        return {"label": "Medium", "tone": "medium", "has_warning": True}
    return {"label": "Low", "tone": "low", "has_warning": False}


DEPOSIT_RECORD_STATES = {
    DepositStatus.NEW: ("New", "review"),
    DepositStatus.REQUIRES_CONFIGURATION: ("Payment setup required", "review"),
    DepositStatus.CHECKOUT_CREATED: ("Checkout created", "review"),
    DepositStatus.REQUIRES_CAPTURE: ("Authorization recorded", "on-hold"),
    "authorization_unverified": ("Authorization unverified", "review"),
    DepositStatus.CAPTURED: ("Marked captured", "review"),
    DepositStatus.CANCELED: ("Canceled", "review"),
    DepositStatus.FAILED: ("Marked failed", "failed"),
}
DEPOSIT_RECORD_STATES.update({
    f"test_{key}": ("Test: Authorized" if key == DepositStatus.REQUIRES_CAPTURE else f"Test: {label}", "review")
    for key, (label, _) in DEPOSIT_RECORD_STATES.items()
})
HOLD_GUEST_MESSAGE = "Please sign in to MLADIS and review your reservation. Contact your host if you need help. Do not send payment information by email."


@dataclass(frozen=True)
class DepositHoldProjection:
    record: DamageDeposit | ReservationPaymentHold
    source: str

    @property
    def key(self):
        return f"{self.source}-{self.record.pk}"

    @property
    def kind(self):
        return "damage_deposit" if self.source == "damage" else "stay_payment_hold"

    @property
    def kind_label(self):
        return "Damage deposit hold" if self.source == "damage" else "Stay payment hold"

    @property
    def money(self):
        return OpsFinanceMoney(self.record.amount_cents, self.record.currency)

    @property
    def inquiry(self):
        return self.record.inquiry

    @property
    def profile(self):
        return self.inquiry.customer_profile if self.inquiry else None

    @property
    def item(self):
        return self.record.item or (self.inquiry.item if self.inquiry else None)

    @property
    def linked_invoice(self):
        invoices = list(self.inquiry.invoices.all()) if self.inquiry else []
        return invoices[0] if len(invoices) == 1 else None

    @property
    def payment_key(self):
        if self.linked_invoice:
            return f"invoice-{self.linked_invoice.pk}"
        if self.inquiry and list(self.inquiry.invoices.all()):
            return ""
        if self.source == "stay":
            return f"payment-hold-{self.record.pk}"
        holds = list(self.inquiry.payment_holds.all()) if self.inquiry else []
        return f"payment-hold-{holds[0].pk}" if len(holds) == 1 else ""

    @property
    def capture_due(self):
        # A scheduled stay capture is not a provider authorization expiry.
        if self.has_recorded_authorization and self.source == "stay" and self.record.payment_provider == DepositProvider.STRIPE and (
            not self.inquiry or self.inquiry.status not in {BookingStatus.CANCELED, BookingStatus.DECLINED}
        ):
            return self.record.capture_after
        return None

    @property
    def time_left(self):
        if not self.capture_due:
            return ""
        minutes = int((self.capture_due - timezone.now()).total_seconds() // 60)
        if minutes < 0:
            return "Past due"
        return f"{minutes // 60}h {minutes % 60}m"

    @property
    def status_label(self):
        return DEPOSIT_RECORD_STATES.get(self.status_key, ("Unknown", "review"))[0]

    @property
    def status_tone(self):
        return DEPOSIT_RECORD_STATES.get(self.status_key, ("Unknown", "review"))[1]

    @property
    def reviewed(self):
        return "[ops:reviewed]" in (self.record.notes or "")

    @property
    def followup_sent(self):
        return "[ops:guest-request]" in (self.record.notes or "")

    @property
    def version(self):
        fields = (self.key, self.record.updated_at, self.record.status, self.record.amount_cents,
                  self.record.currency, self.record.email, self.record.payment_provider,
                  self.record.stripe_checkout_session_id, self.record.stripe_payment_intent_id,
                  getattr(self.record, "paypal_authorization_id", ""),
                  self.record.inquiry_id, getattr(self.inquiry, "updated_at", None),
                  getattr(self.profile, "updated_at", None), getattr(self.profile, "email", None))
        return salted_hmac("ops.hold", repr(fields), algorithm="sha256").hexdigest()

    def action_options(self, actor):
        from .guest_services import GuestMessageService, Guest
        permitted = actor.has_perm(f"bookings.change_{self.record._meta.model_name}")
        release_reason = ""
        if not permitted:
            release_reason = "Hold change permission required."
        elif _test_checkout(self.record):
            release_reason = "Test checkout. No real funds to release."
        elif not self.has_recorded_authorization:
            release_reason = "No recorded authorization to release."
        elif "[ops:release-pending]" in self.record.notes:
            release_reason = "Check the previous release with the provider before retrying."
        elif not getattr(settings, "OPS_HOLD_RELEASE_ENABLED", False):
            release_reason = "Provider releases are on hold."
        elif self.source == "stay" and self.record.payment_provider != DepositProvider.STRIPE:
            release_reason = "Unsupported stay provider."

        guest_reason = ""
        if not permitted or not actor.has_perm("bookings.change_customerprofile"):
            guest_reason = "Hold and guest change permissions required."
        elif _test_checkout(self.record):
            guest_reason = "No guest contact for test checkouts."
        elif self.inquiry and self.inquiry.check_out and self.inquiry.check_out <= timezone.localdate():
            guest_reason = "Stay ended. Review history instead of requesting payment."
        elif self.status_key not in {DepositStatus.FAILED, DepositStatus.NEW, DepositStatus.CHECKOUT_CREATED}:
            guest_reason = "Guest action is not required in this state."
        elif "[ops:guest-pending]" in self.record.notes:
            guest_reason = "Verify the previous request before retrying."
        elif self.followup_sent:
            guest_reason = "A guest request was already sent."
        elif not self.profile or self.inquiry.status in {BookingStatus.CANCELED, BookingStatus.DECLINED}:
            guest_reason = "An active reservation and linked guest are required."
        elif not all(email.casefold() == self.profile.email.casefold() for email in (self.record.email, self.inquiry.email)):
            guest_reason = "Review the guest email mismatch first."
        else:
            guest_reason = GuestMessageService.unavailable_reason(Guest(self.profile))
        return {
            "can_approve": False, "can_review": permitted and not self.reviewed,
            "can_release": not release_reason, "release_reason": release_reason,
            "can_request_guest_action": not guest_reason, "guest_reason": guest_reason,
            "guest_message": HOLD_GUEST_MESSAGE if not guest_reason else "",
            "reviewed": self.reviewed,
        }

    @property
    def status_key(self):
        if _test_checkout(self.record):
            return f"test_{self.record.status}"
        if self.record.status == DepositStatus.REQUIRES_CAPTURE and not self.has_recorded_authorization:
            return "authorization_unverified"
        return self.record.status

    @property
    def has_recorded_authorization(self):
        return (self.record.status == DepositStatus.REQUIRES_CAPTURE
                and not _test_checkout(self.record) and self.has_authorization_reference)

    @property
    def has_authorization_reference(self):
        if self.record.payment_provider == DepositProvider.STRIPE:
            return bool(self.record.stripe_payment_intent_id.strip())
        if self.record.payment_provider == DepositProvider.PAYPAL:
            return bool(getattr(self.record, "paypal_authorization_id", "").strip())
        return False

    def timeline(self):
        items = [{
            "title": "Hold created", "timestamp": _datetime_label(timezone.localtime(self.record.created_at)),
            "note": self.kind_label, "tone": "blue",
        }, {
            "title": self.status_label, "timestamp": "Record updated " + _datetime_label(timezone.localtime(self.record.updated_at)),
            "note": ("Test checkout; excluded from cash totals and capture queue."
                     if _test_checkout(self.record) else "Recorded status, not a live provider check."),
            "tone": "red" if self.status_key in {DepositStatus.FAILED, "authorization_unverified"} else "blue",
        }]
        if self.capture_due:
            items.append({"title": "Scheduled capture", "timestamp": _datetime_label(timezone.localtime(self.capture_due)),
                          "note": "Schedule only, not proof of collection.", "tone": "orange"})
        return items

    def payment_attempts(self):
        provider = self.record.get_payment_provider_display()
        ref = self.record.stripe_payment_intent_id if self.record.payment_provider == DepositProvider.STRIPE else getattr(self.record, "paypal_authorization_id", "")
        key = self.payment_key
        return [{
            "provider": provider, "brand": provider, "method": self.kind_label,
            "status": self.status_label, "status_tone": self.status_tone,
            "auth_id": f"...{ref[-4:]}" if ref else "",
            "amount": self.money.to_payload(), "timestamp": _datetime_label(timezone.localtime(self.record.updated_at)),
            "payment_url": reverse("bookings:ops-payments") + ("?" + urlencode({"transaction": key, "from_hold": 1}) if key else ""),
            "can_open_payment": bool(key),
            "disabled_reason": "" if key else "No unique payment is linked to this hold.",
        }]

    def guest_projection(self):
        profile = self.profile
        return {
            "id": profile.pk if profile else None,
            "name": self.record.guest_name,
            "email": self.record.email,
            "phone": getattr(self.inquiry, "phone", "") if self.inquiry else "",
            "repeat_guest": False,
            "view_url": (
                reverse("admin:bookings_customerprofile_change", args=[profile.pk])
                if profile
                else ""
            ),
        }

    def receipt_projection(self):
        inquiry = self.inquiry
        receipt = _payment_receipt(
            inquiry, list(inquiry.payment_holds.all()), list(inquiry.damage_deposits.all()),
            invoice=self.linked_invoice,
        ) if inquiry and self.payment_key else {}
        url = receipt.get("url", "")
        return {
            "view_url": url, "download_url": url + "?download=1" if url else "",
            "can_generate": bool(url),
            "disabled_reason": receipt.get("unavailable_reason", "" if url else "No unique stay payment is linked."),
        }

    def to_row_payload(self, request):
        risk = _risk_for_hold(self.record)
        due = timezone.localtime(self.capture_due) if self.capture_due else None
        requested = timezone.localtime(self.record.created_at)
        amount = f"{Decimal(self.record.amount_cents).scaleb(-2):,.2f}"
        code = self.record.currency.upper()
        money = dict(self.money.to_payload(), display=amount, with_currency=f"{amount} {code}")
        inquiry = self.inquiry
        item = self.item
        reservation_key = inquiry.request_key if inquiry else self.key
        stay_name = item.business_display_name if item else "Flexible MLADIS stay"
        admin_url = request.build_absolute_uri(
            reverse(
                "admin:bookings_damagedeposit_change"
                if self.source == "damage"
                else "admin:bookings_reservationpaymenthold_change",
                args=[self.record.pk],
            )
        )
        inquiry_admin_url = (
            request.build_absolute_uri(reverse("admin:bookings_bookinginquiry_change", args=[inquiry.pk]))
            if inquiry
            else ""
        )
        return {
            "id": self.key,
            "record_id": self.record.pk,
            "source": self.source,
            "kind": self.kind,
            "kind_label": self.kind_label,
            "hold_number": reservation_key,
            "guest_name": self.record.guest_name,
            "email": self.record.email,
            "initials": _guest_initials(self.record.guest_name),
            "phone": getattr(inquiry, "phone", "") if inquiry else "",
            "repeat_guest": False,
            "guest": self.guest_projection(),
            "stay_name": stay_name,
            "listing": stay_name,
            "reservation": {
                "id": inquiry.pk if inquiry else None,
                "key": reservation_key,
                "request_key": reservation_key,
                "number": inquiry.request_key if inquiry else "Unlinked",
                "listing": stay_name,
                "date_range": _reservation_date_range(inquiry),
                "nights": _reservation_nights(inquiry),
                "guests": inquiry.guests if inquiry else 0,
                "admin_url": inquiry_admin_url,
                "selectable_url": (
                    f"{reverse('bookings:ops-reservations')}?"
                    f"{urlencode({'reservation': inquiry.pk, 'selected': inquiry.request_key, 'search': inquiry.request_key})}"
                    if inquiry
                    else ""
                ),
                "image_url": _item_image_url(item),
            },
            "amount": money["with_currency"], "money": money,
            "amount_cents": self.record.amount_cents, "currency": code,
            "provider": self.record.get_payment_provider_display(),
            "status": self.record.status, "status_key": self.status_key,
            "status_label": self.status_label, "status_tone": self.status_tone,
            "checkout_url": "", "notes": "", "admin_url": admin_url, "inquiry_admin_url": inquiry_admin_url,
            "created_at": requested.isoformat(), "created_label": _date_label(requested),
            "requested": {"date": _date_label(requested), "time": _time_label(requested), "label": _datetime_label(requested)},
            "expires_at": "", "expiration": {"date": "", "time": "", "label": "", "time_left": ""},
            "scheduled_capture": {"date": _date_label(due), "time": _time_label(due),
                                  "label": _datetime_label(due), "time_left": self.time_left},
            "risk": risk["label"],
            "risk_tone": risk["tone"],
            "has_warning": risk["has_warning"],
            "updated_at": self.record.updated_at.isoformat(), "version": self.version,
            "timeline": self.timeline(),
            "payment_attempts": self.payment_attempts(),
            "receipt": self.receipt_projection(),
            "actions": self.action_options(request.user),
        }


@dataclass(frozen=True)
class PaymentTransactionProjection:
    invoice: Invoice
    deposits: list[DamageDeposit]
    holds: list[ReservationPaymentHold]

    @property
    def key(self):
        return f"invoice-{self.invoice.pk}"

    @property
    def money(self):
        return OpsFinanceMoney(self.invoice.total_cents, self.invoice.currency)

    @property
    def inquiry(self):
        return self.invoice.inquiry

    @property
    def transaction_number(self):
        return self.invoice.invoice_number

    @property
    def channel(self):
        return "Direct Website" if self.inquiry else "Manual Invoice"

    @property
    def method(self):
        payment_record = self.holds[0] if self.holds else (self.deposits[0] if self.deposits else None)
        if not payment_record:
            return "Direct invoice"
        if payment_record.payment_provider == DepositProvider.PAYPAL:
            return "PayPal"
        if isinstance(payment_record, ReservationPaymentHold):
            return "Card hold"
        return "Card on file"

    @property
    def invoice_status_label(self):
        if self.invoice.status == InvoiceStatus.PAID:
            return "Paid"
        if self.invoice.status == InvoiceStatus.CANCELED:
            return "Canceled"
        return "Pending"

    @property
    def invoice_status_tone(self):
        if self.invoice.status == InvoiceStatus.PAID:
            return "paid"
        if self.invoice.status == InvoiceStatus.CANCELED:
            return "canceled"
        return "pending"

    @property
    def status_context(self):
        if self.invoice.status in {InvoiceStatus.DRAFT, InvoiceStatus.SENT} and self.holds:
            return _partial_authorization(self.holds[0], self.deposits)
        return ""

    @property
    def status_label(self):
        return "Partially authorized" if self.status_context else self.invoice_status_label

    @property
    def status_tone(self):
        return "pending" if self.status_context else self.invoice_status_tone

    def to_row_payload(self):
        inquiry = self.inquiry
        return {
            "id": self.key,
            "transaction_id": self.transaction_number,
            "type": "stay_payment",
            "guest": self.invoice.recipient_name,
            "reservation": inquiry.request_key if inquiry else "-",
            "listing": inquiry.item.business_display_name if inquiry and inquiry.item else "Manual invoice",
            "channel": self.channel,
            "method": self.method,
            "date_label": _date_label(self.invoice.issue_date, "-"),
            "time_label": _time_label(self.invoice.created_at, "-"),
            "amount": self.invoice.display_total,
            "amount_label": "Invoice total",
            "status": self.status_label,
            "status_context": self.status_context,
            "status_cls": self.status_tone,
            "invoice_icon": "↗",
            "invoice_url": reverse("bookings:invoice-print", args=[self.invoice.public_token]),
            "is_mock": False,
        }

    @property
    def inquiry_id(self):
        return self.invoice.inquiry_id

    def invoice_projection(self):
        view_url = reverse("bookings:invoice-print", args=[self.invoice.public_token])
        download_url = view_url + "?download=1"
        return {
            "id": self.invoice.pk,
            "number": self.invoice.invoice_number,
            "status": self.invoice.get_status_display(),
            "status_tone": self.invoice_status_tone,
            "issue_date": _date_label(self.invoice.issue_date, "-"),
            "due_date": _date_label(self.invoice.due_date, "-"),
            "amount_due": self.invoice.display_total,
            "view_url": view_url,
            "download_url": download_url,
            "can_download": True,
            "disabled_reason": "",
            "delivery": self.invoice.get_email_status_display(),
            "recipient": self.invoice.recipient_email,
        }

    def reservation_projection(self):
        inquiry = self.inquiry
        if not inquiry:
            return {
                "id": None,
                "request_key": "-",
                "listing": "-",
                "guest": self.invoice.recipient_name,
                "date_range": "Dates pending",
                "view_url": "",
                "selectable_url": "",
            }
        view_url = reverse("admin:bookings_bookinginquiry_change", args=[inquiry.pk])
        selectable_url = f"{reverse('bookings:ops-reservations')}?{urlencode({'reservation': inquiry.pk, 'selected': inquiry.request_key, 'search': inquiry.request_key})}"
        return {
            "id": inquiry.pk,
            "request_key": inquiry.request_key,
            "listing": inquiry.item.business_display_name if inquiry.item else "-",
            "guest": inquiry.guest_name,
            "date_range": _reservation_date_range(inquiry),
            "view_url": view_url,
            "selectable_url": selectable_url,
        }

    def guest_projection(self):
        inquiry = self.inquiry
        profile = self.invoice.customer_profile or (inquiry.customer_profile if inquiry else None)
        name = profile.name if profile and profile.name else self.invoice.recipient_name
        email = profile.email if profile and profile.email else self.invoice.recipient_email
        phone = profile.phone if profile else (inquiry.phone if inquiry else "")
        view_url = reverse("admin:bookings_customerprofile_change", args=[profile.pk]) if profile else ""
        return {
            "id": profile.pk if profile else None,
            "name": name,
            "email": email,
            "phone": phone,
            "view_url": view_url,
        }

    def deposit_history_projection(self):
        history = []
        for deposit in self.deposits:
            history.append(
                {
                    "id": deposit.pk,
                    "type": "damage_deposit",
                    "label": "Damage deposit hold",
                    "amount": deposit.display_amount,
                    "status": _payment_hold_status(deposit),
                    "status_cls": _payment_hold_tone(deposit),
                    "meta": _date_label(deposit.created_at, "-"),
                    "view_url": _hold_url(deposit, "damage"),
                }
            )
        for hold in self.holds:
            history.append(
                {
                    "id": hold.pk,
                    "type": "stay_payment_hold",
                    "label": "Stay payment hold",
                    "amount": hold.display_amount,
                    "status": _payment_hold_status(hold),
                    "status_cls": _payment_hold_tone(hold),
                    "meta": _date_label(hold.created_at, "-"),
                    "view_url": _hold_url(hold, "stay"),
                }
            )
        return history or [
            {
                "id": None,
                "type": "none",
                "label": "No linked deposit records",
                "amount": "-",
                "status": "Waiting",
                "status_cls": "pending",
                "meta": "No deposit hold is linked to this invoice.",
                "view_url": "",
            }
        ]

    def quick_actions(self):
        invoice_open = self.invoice.status in {InvoiceStatus.DRAFT, InvoiceStatus.SENT}
        reservation = self.reservation_projection()

        return [
            _payment_quick_action(
                "Send invoice",
                "post" if invoice_open else "disabled",
                reverse("bookings:ops-payment-action-api", args=[self.key, "send-invoice"]) if invoice_open else "",
                action="send-invoice" if invoice_open else "",
                icon="invoice",
                tone="blue",
                disabled_reason="" if invoice_open else "Only draft or sent invoices can be sent.",
            ),
            _payment_quick_action(
                "Mark as paid",
                "post" if invoice_open else "disabled",
                reverse("bookings:ops-payment-action-api", args=[self.key, "mark-paid"]) if invoice_open else "",
                action="mark-paid" if invoice_open else "",
                icon="paid",
                tone="green",
                disabled_reason="" if invoice_open else "Only draft or sent invoices can be marked paid.",
            ),
            _payment_quick_action(
                "Download invoice",
                "link",
                self.invoice_projection()["download_url"],
                icon="receipt",
                tone="slate",
            ),
            _payment_quick_action(
                "Issue refund",
                "disabled",
                icon="refund",
                tone="cyan",
                disabled_reason="Refund workflow will be implemented in a dedicated refund-actions pass.",
            ),
            _payment_quick_action(
                "Open reservation",
                "link" if reservation["selectable_url"] else "disabled",
                reservation["selectable_url"],
                icon="reservation",
                tone="blue",
                disabled_reason="" if reservation["selectable_url"] else "This transaction is not linked to a reservation.",
            ),
        ]

    def receipt_projection(self):
        return _payment_receipt(self.inquiry, self.holds, self.deposits, invoice=self.invoice)

    def detail_payload(self):
        row = self.to_row_payload()
        invoice = self.invoice_projection()
        reservation = self.reservation_projection()
        guest = self.guest_projection()
        timeline = [
            {
                "label": "Invoice created",
                "meta": _datetime_label(self.invoice.created_at, "-"),
                "tone": "complete",
                "action_label": "View invoice",
                "action_url": invoice["view_url"],
            }
        ]
        if self.holds:
            timeline.append(
                {
                    "label": "Stay payment hold linked",
                    "meta": _datetime_label(self.holds[0].created_at, "-"),
                    "tone": "active",
                }
            )
        if self.deposits:
            timeline.append(
                {
                    "label": "Damage deposit hold linked",
                    "meta": _datetime_label(self.deposits[0].created_at, "-"),
                    "tone": "active",
                }
            )
        timeline.append(
            {
                "label": f"Invoice {self.invoice.get_status_display().lower()}",
                "meta": _datetime_label(self.invoice.updated_at, "-"),
                "tone": "complete" if self.invoice.status == InvoiceStatus.PAID else "pending",
            }
        )
        return {
            **row,
            "invoice_number": invoice["number"],
            "invoice_url": invoice["view_url"],
            "issue_date": invoice["issue_date"],
            "due_date": invoice["due_date"],
            "amount_due": invoice["amount_due"],
            "invoice": invoice,
            "reservation": reservation,
            "linked_reservation": {
                **reservation,
                "url": reservation["selectable_url"],
            },
            "guest_detail": guest,
            "deposit_history": self.deposit_history_projection(),
            "timeline": timeline,
            "notes": self.invoice.notes
            or "Invoice, stay-payment hold, and deposit-hold records remain linked across Payments and Deposits.",
            "quick_actions": self.quick_actions(),
            "receipt": {key: value for key, value in self.receipt_projection().items() if key != "records"},
        }

    def to_payload(self):
        return {
            "id": self.key,
            "transaction_number": self.transaction_number,
            "type": "stay_payment",
            "status": self.invoice.status,
            "status_label": self.status_label,
            "status_tone": self.status_tone,
            "status_context": self.status_context,
            "channel": self.channel,
            "method": self.method,
            "amount": self.money.to_payload(),
            "guest": self.invoice.recipient_name,
            "reservation_key": self.inquiry.request_key if self.inquiry else "",
            "listing": self.inquiry.item.business_display_name if self.inquiry and self.inquiry.item else "Manual invoice",
            "invoice_url": reverse("bookings:invoice-print", args=[self.invoice.public_token]),
            "invoice": self.invoice_projection(),
            "reservation": self.reservation_projection(),
            "guest_detail": self.guest_projection(),
            "row": self.to_row_payload(),
            "detail": self.detail_payload(),
        }


@dataclass(frozen=True)
class PaymentHoldTransactionProjection:
    """Real payment transaction backed by a reservation authorization hold."""

    hold: ReservationPaymentHold
    deposits: list[DamageDeposit]

    @property
    def key(self):
        return f"payment-hold-{self.hold.pk}"

    @property
    def inquiry(self):
        return self.hold.inquiry

    @property
    def transaction_number(self):
        return f"PAY-{self.hold.created_at:%Y}-{self.hold.pk:06d}"

    @property
    def money(self):
        return OpsFinanceMoney(self.hold.amount_cents, self.hold.currency)

    @property
    def method(self):
        provider = self.hold.get_payment_provider_display()
        return f"{provider} authorization"

    @property
    def status_label(self):
        return "Partially authorized" if self.status_context else _payment_hold_status(self.hold)

    @property
    def status_tone(self):
        return "pending" if self.status_context else _payment_hold_tone(self.hold)

    @property
    def status_context(self):
        return _partial_authorization(self.hold, self.deposits)

    @property
    def amount_label(self):
        if _test_checkout(self.hold):
            return "Test amount"
        return {
            DepositStatus.REQUIRES_CAPTURE: "Authorized amount",
            DepositStatus.CAPTURED: "Captured amount",
            DepositStatus.CANCELED: "Released amount",
        }.get(self.hold.status, "Requested amount")

    def reservation_projection(self):
        inquiry = self.inquiry
        if not inquiry:
            return {
                "id": None,
                "request_key": "-",
                "listing": self.hold.item.business_display_name if self.hold.item else "Unlinked payment hold",
                "guest": self.hold.guest_name,
                "date_range": "Dates unavailable",
                "view_url": "",
                "selectable_url": "",
            }
        selectable_url = f"{reverse('bookings:ops-reservations')}?{urlencode({'reservation': inquiry.pk, 'selected': inquiry.request_key, 'search': inquiry.request_key})}"
        return {
            "id": inquiry.pk,
            "request_key": inquiry.request_key,
            "listing": inquiry.item.business_display_name if inquiry.item else "-",
            "guest": inquiry.guest_name,
            "date_range": _reservation_date_range(inquiry),
            "view_url": selectable_url,
            "selectable_url": selectable_url,
        }

    def guest_projection(self):
        inquiry = self.inquiry
        profile = inquiry.customer_profile if inquiry else None
        view_url = (
            f"{reverse('bookings:ops-guests')}?{urlencode({'guest': profile.pk})}"
            if profile
            else ""
        )
        return {
            "id": profile.pk if profile else None,
            "name": profile.name if profile and profile.name else self.hold.guest_name,
            "email": profile.email if profile and profile.email else self.hold.email,
            "phone": profile.phone if profile else (inquiry.phone if inquiry else ""),
            "view_url": view_url,
        }

    def invoice_projection(self):
        return {
            "id": None,
            "number": "Not generated",
            "status": "Not generated",
            "issue_date": "-",
            "due_date": "-",
            "amount_due": self.money.with_currency,
            "view_url": "",
            "download_url": "",
            "can_download": False,
            "disabled_reason": "Generate an invoice for this reservation before downloading it.",
        }

    def deposit_history_projection(self):
        return [
            {
                "id": deposit.pk,
                "type": "damage_deposit",
                "label": "Damage deposit hold",
                "amount": deposit.display_amount,
                "status": _payment_hold_status(deposit),
                "status_cls": _payment_hold_tone(deposit),
                "meta": _date_label(deposit.created_at, "-"),
                "view_url": _hold_url(deposit, "damage"),
            }
            for deposit in self.deposits
        ]

    def quick_actions(self):
        reservation = self.reservation_projection()
        invoice_reason = "No invoice has been generated for this payment authorization."
        return [
            _payment_quick_action("Send invoice", "disabled", icon="invoice", tone="blue", disabled_reason=invoice_reason),
            _payment_quick_action(
                "Mark as paid",
                "disabled",
                icon="paid",
                tone="green",
                disabled_reason="Authorization holds cannot be marked paid from the Payments workspace.",
            ),
            _payment_quick_action(
                "Download invoice",
                "disabled",
                icon="receipt",
                tone="slate",
                disabled_reason="Generate an invoice for this reservation before downloading it.",
            ),
            _payment_quick_action(
                "Issue refund",
                "disabled",
                icon="refund",
                tone="cyan",
                disabled_reason="Refund workflow will be implemented in a dedicated refund-actions pass.",
            ),
            _payment_quick_action(
                "Open reservation",
                "link" if reservation["selectable_url"] else "disabled",
                reservation["selectable_url"],
                icon="reservation",
                tone="blue",
                disabled_reason="" if reservation["selectable_url"] else "This payment hold is not linked to a reservation.",
            ),
        ]

    def receipt_projection(self):
        if not self.inquiry:
            return _payment_receipt(None, [], [])
        return _payment_receipt(self.inquiry, list(self.inquiry.payment_holds.all()), self.deposits)

    def to_row_payload(self):
        inquiry = self.inquiry
        item = self.hold.item or (inquiry.item if inquiry else None)
        return {
            "id": self.key,
            "transaction_id": self.transaction_number,
            "type": "stay_payment_hold",
            "guest": self.hold.guest_name,
            "reservation": inquiry.request_key if inquiry else "-",
            "listing": item.business_display_name if item else "Unlinked payment hold",
            "channel": "Direct Website" if inquiry else "Direct payment",
            "method": self.method,
            "date_label": _date_label(self.hold.created_at, "-"),
            "time_label": _time_label(self.hold.created_at, "-"),
            "amount": self.money.with_currency,
            "amount_label": self.amount_label,
            "status": self.status_label,
            "status_context": self.status_context,
            "status_cls": self.status_tone,
            "invoice_icon": "",
            "invoice_url": "",
            "is_mock": False,
        }

    def detail_payload(self):
        row = self.to_row_payload()
        invoice = self.invoice_projection()
        reservation = self.reservation_projection()
        status_tone = "complete" if self.hold.status in {DepositStatus.CAPTURED, DepositStatus.CANCELED} else "active"
        timeline = [
            {
                "label": "Payment hold record created",
                "meta": _datetime_label(self.hold.created_at, "-"),
                "tone": "complete",
            },
            {
                "label": f"Stay payment: {_payment_hold_status(self.hold)}",
                "meta": _datetime_label(self.hold.updated_at, "-"),
                "tone": status_tone,
            },
        ]
        return {
            **row,
            "invoice_number": invoice["number"],
            "invoice_url": "",
            "issue_date": invoice["issue_date"],
            "due_date": invoice["due_date"],
            "amount_due": invoice["amount_due"],
            "invoice": invoice,
            "reservation": reservation,
            "linked_reservation": {**reservation, "url": reservation["selectable_url"]},
            "guest_detail": self.guest_projection(),
            "deposit_history": self.deposit_history_projection(),
            "timeline": timeline,
            "notes": self.hold.notes or "Real reservation payment authorization. No invoice has been generated yet.",
            "quick_actions": self.quick_actions(),
            "receipt": {key: value for key, value in self.receipt_projection().items() if key != "records"},
        }

    def to_payload(self):
        reservation = self.reservation_projection()
        return {
            "id": self.key,
            "transaction_number": self.transaction_number,
            "type": "stay_payment_hold",
            "status": self.hold.status,
            "status_label": self.status_label,
            "status_tone": self.status_tone,
            "status_context": self.status_context,
            "channel": "Direct Website" if self.inquiry else "Direct payment",
            "method": self.method,
            "amount": self.money.to_payload(),
            "guest": self.hold.guest_name,
            "reservation_key": reservation["request_key"],
            "listing": reservation["listing"],
            "invoice_url": "",
            "invoice": self.invoice_projection(),
            "reservation": reservation,
            "guest_detail": self.guest_projection(),
            "row": self.to_row_payload(),
            "detail": self.detail_payload(),
        }


@dataclass(frozen=True)
class PaymentTransactionFilters:
    search: str = ""
    status: str = ""
    channel: str = ""
    method: str = ""
    date_from: date | None = None
    date_to: date | None = None
    payment_type: str = ""

    @classmethod
    def from_params(cls, params):
        if isinstance(params, PaymentTransactionFilters):
            return params

        def value(name):
            raw = params.get(name, "") if params is not None else ""
            if isinstance(raw, (list, tuple)):
                raw = raw[0] if raw else ""
            return str(raw or "").strip()

        def read_date(key):
            raw = value(key)
            if not raw:
                return None
            try:
                parsed = parse_date(raw)
            except ValueError:
                parsed = None
            if not parsed:
                raise ValidationError("Use a valid date for each boundary.")
            return parsed

        start, end = read_date("date_from"), read_date("date_to")
        if start and end and start > end:
            raise ValidationError("The start date must be on or before the end date.")
        return cls(
            search=value("search"),
            status=value("status"),
            channel=value("channel"),
            method=value("method"),
            date_from=start,
            date_to=end,
            payment_type=value("payment_type") or value("type"),
        )

    def to_payload(self):
        return {
            "search": self.search,
            "status": self.status,
            "channel": self.channel,
            "method": self.method,
            "date_from": self.date_from.isoformat() if self.date_from else "",
            "date_to": self.date_to.isoformat() if self.date_to else "",
            "payment_type": self.payment_type,
        }


class PaymentTransactionQueryService:
    def filter_transactions(self, transactions, filters: PaymentTransactionFilters):
        return [transaction for transaction in transactions if self._transaction_matches(transaction, filters)]

    def filter_rows(self, rows, filters: PaymentTransactionFilters):
        return [row for row in rows if self._row_matches(row, filters)]

    def _transaction_matches(self, transaction, filters: PaymentTransactionFilters):
        return self._row_matches(transaction.to_row_payload(), filters)

    def _row_matches(self, row, filters: PaymentTransactionFilters):
        haystack = " ".join(
            str(row.get(key, ""))
            for key in (
                "id",
                "transaction_id",
                "guest",
                "reservation",
                "listing",
                "channel",
                "method",
                "status",
                "type",
            )
        ).lower()
        if filters.search and filters.search.lower() not in haystack:
            return False
        if filters.status and row.get("status", "").lower() != filters.status.lower():
            return False
        if filters.channel and row.get("channel", "").lower() != filters.channel.lower():
            return False
        if filters.method and row.get("method", "").lower() != filters.method.lower():
            return False
        if filters.payment_type and row.get("type", "").lower() != filters.payment_type.lower():
            return False
        row_date = self._row_date(row)
        if (filters.date_from or filters.date_to) and not row_date:
            return False
        if filters.date_from and row_date < filters.date_from:
            return False
        if filters.date_to and row_date > filters.date_to:
            return False
        return True

    @staticmethod
    def _row_date(row):
        value = row.get("date_label")
        if not value or value == "-":
            return None
        try:
            return datetime.strptime(value, "%b %d, %Y").date()
        except ValueError:
            return None


class PaymentTransactionSummaryService:
    def filter_options(self, rows):
        return {
            "statuses": self._option_group(rows, "status"),
            "channels": self._option_group(rows, "channel"),
            "methods": self._option_group(rows, "method"),
            "payment_types": self._option_group(rows, "type"),
        }

    def date_range_label(self, filters: PaymentTransactionFilters, rows):
        if filters.date_from or filters.date_to:
            start = filters.date_from.strftime("%b %-d, %Y") if filters.date_from else "Start"
            end = filters.date_to.strftime("%b %-d, %Y") if filters.date_to else "Today"
            return f"{start} - {end}"
        dates = [
            PaymentTransactionQueryService._row_date(row)
            for row in rows
            if PaymentTransactionQueryService._row_date(row)
        ]
        if dates:
            start = min(dates)
            end = max(dates)
            if start == end:
                return start.strftime("%b %-d, %Y")
            if start.year == end.year:
                return f"{start:%b %-d} - {end:%b %-d, %Y}"
            return f"{start:%b %-d, %Y} - {end:%b %-d, %Y}"
        return "Live ledger"

    @staticmethod
    def _option_group(rows, key):
        counts = {}
        for row in rows:
            value = str(row.get(key, "") or "").strip()
            if value:
                counts[value] = counts.get(value, 0) + 1
        return [
            {"value": value, "label": value.replace("_", " ").title() if key == "type" else value, "count": count}
            for value, count in sorted(counts.items(), key=lambda item: item[0].lower())
        ]


class PaymentTransactionActionService:
    def run(self, transaction_key, action, request=None):
        if not transaction_key.startswith("invoice-"):
            raise ValidationError("Only invoice-backed payment transactions can be updated from this workspace.")
        identifier = transaction_key.removeprefix("invoice-")
        if not identifier.isascii() or not identifier.isdigit() or len(identifier) > 18:
            raise ValidationError("Invalid invoice reference.")
        invoice = get_object_or_404(Invoice.objects.exclude(inquiry__is_admin_test=True), pk=identifier)
        if action == "mark-paid":
            if invoice.status not in {InvoiceStatus.DRAFT, InvoiceStatus.SENT}:
                raise ValidationError("Only draft or sent invoices can be marked paid.")
            # Record an offline settlement only. Never infer delivery or capture a hold.
            changed = Invoice.objects.filter(pk=invoice.pk, status=invoice.status, updated_at=invoice.updated_at).update(
                status=InvoiceStatus.PAID, updated_at=timezone.now()
            )
            if not changed:
                raise ValidationError("Invoice changed. Refresh before recording payment.")
            invoice.refresh_from_db()
        elif action == "send-invoice":
            if invoice.status not in {InvoiceStatus.DRAFT, InvoiceStatus.SENT}:
                raise ValidationError("Only draft or sent invoices can be sent.")
            from .services import InvoiceEmailService

            if not InvoiceEmailService().send_invoice(invoice, request=request):
                raise ValidationError("Invoice email delivery failed. Check delivery status before retrying.")
        else:
            raise ValidationError("Unsupported payment transaction action.")
        return invoice


class PaymentsTransactionsService:
    """PaymentTransaction aggregate service for the operations payments page."""

    def page_payload(self, selected_id="", filters=None, page=1, page_size=10, request=None):
        filter_error = ""
        try:
            parsed_filters = PaymentTransactionFilters.from_params(filters)
        except ValidationError as error:
            filter_error = error.messages[0]
            parsed_filters = PaymentTransactionFilters.from_params({
                key: filters.get(key) for key in ("search", "status", "channel", "method", "payment_type")
            })
        query_service = PaymentTransactionQueryService()
        summary_service = PaymentTransactionSummaryService()
        transactions = self.live_transactions()
        all_rows = [transaction.to_row_payload() for transaction in transactions]
        filtered_transactions = [] if filter_error else query_service.filter_transactions(transactions, parsed_filters)
        filtered_rows = [transaction.to_row_payload() for transaction in filtered_transactions]

        page = self._positive_int(page, 1)
        page_size = min(self._positive_int(page_size, 10), 100)
        total_results = len(filtered_rows)
        total_pages = max(ceil(total_results / page_size), 1)
        page = min(page, total_pages)
        if selected_id and filters and filters.get("from_hold") == "1":
            index = next((i for i, row in enumerate(filtered_transactions) if row.key == selected_id), None)
            if index is not None:
                page = index // page_size + 1
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        page_transactions = filtered_transactions[start_index:end_index]
        selected = next((item for item in page_transactions if item.key == selected_id), None) if selected_id else None
        detail = selected.detail_payload() if selected else None
        selected_key = selected.key if selected else ""
        rows = [transaction.to_row_payload() for transaction in page_transactions]
        payment_transactions = [transaction.to_payload() for transaction in page_transactions]
        pagination = self._pagination_payload(page, page_size, total_results, parsed_filters.to_payload() if request else None)
        if request:
            rows = [self._with_toggle_url(row, page_size, parsed_filters, page, selected_key) for row in rows]

        return {
            "filter_error": filter_error,
            "close_url": self._with_toggle_url({"id": ""}, page_size, parsed_filters, page, "")["toggle_url"],
            "summary_cards": self.summary_cards(filtered_transactions),
            "rows": rows,
            "detail": detail,
            "selected_transaction_id": selected_key,
            "total_results": total_results,
            "total_results_display": f"{total_results:,}",
            "generated_at": timezone.now(),
            "date_range_label": summary_service.date_range_label(parsed_filters, filtered_rows),
            "filters": parsed_filters.to_payload(),
            "filter_options": summary_service.filter_options(all_rows),
            "pagination": pagination,
            "payment_transactions": payment_transactions,
            "source": "api",
        }

    def payout_report(self, user, params):
        """Read the same owner-only history as Calendar. Never create invoice rows."""
        from .calendar_mirror import CalendarAnalytics
        from .payment_settlements import AirbnbSettlements

        if not CalendarAnalytics.can_view_payouts(user):
            return None
        try:
            data = AirbnbSettlements.project()
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            return {"available": False}
        query = params.get("payout_search", "").strip()
        try:
            dates = PaymentTransactionFilters.from_params(params)
        except ValidationError as error:
            return {"available": True, "filter_error": error.messages[0], "query": query, "as_of": data["as_of"]}
        payments = []
        for entry in data["entries"]:
            if dates.date_from and entry["sent"] < dates.date_from.isoformat():
                continue
            if dates.date_to and entry["sent"] > dates.date_to.isoformat():
                continue
            if query.casefold() in f"{entry['listing']} {entry['sent']} {entry['amount']}".casefold():
                payments.append(entry)
        total = sum(p["cents"] for p in payments)
        size = self._positive_int(params.get("page_size"), 10)
        if size not in (10, 25, 50, 100):
            size = 10
        page = min(self._positive_int(params.get("page"), 1), max(1, ceil(len(payments) / size)))
        page_filters = {"source": "airbnb", "payout_search": query, **dates.to_payload()}
        pagination = self._pagination_payload(page, size, len(payments), page_filters)
        # Downloads resolve against all filtered entries, not just the visible slice.
        return {"available": True, "as_of": data["as_of"], "rows": payments, "query": query, "dates": dates.to_payload(),
                "visible": payments[(page - 1) * size:page * size], "pagination": pagination,
                "total": f"{Decimal(total).scaleb(-2):,.2f} USD",
                "statements": sum("reference" in row for row in payments)}

    def live_transactions(self):
        invoices = list(
            Invoice.objects.select_related("inquiry__item", "customer_profile")
            .exclude(inquiry__is_admin_test=True)
            .order_by("-issue_date", "-created_at")
        )
        inquiry_ids = [invoice.inquiry_id for invoice in invoices if invoice.inquiry_id]
        deposits = list(
            DamageDeposit.objects.select_related("inquiry", "item")
            .filter(inquiry_id__in=inquiry_ids)
            .order_by("-created_at")
        )
        linked_holds = list(
            ReservationPaymentHold.objects.select_related("inquiry", "item")
            .filter(inquiry_id__in=inquiry_ids)
            .order_by("-created_at")
        )
        standalone_holds = list(
            ReservationPaymentHold.objects.select_related(
                "inquiry__item",
                "inquiry__customer_profile",
                "item",
            )
            .exclude(inquiry__is_admin_test=True)
            .filter(Q(inquiry_id__isnull=True) | ~Q(inquiry_id__in=inquiry_ids))
            .order_by("-created_at")
        )
        standalone_inquiry_ids = [hold.inquiry_id for hold in standalone_holds if hold.inquiry_id]
        standalone_deposits = list(
            DamageDeposit.objects.select_related("inquiry", "item")
            .filter(inquiry_id__in=standalone_inquiry_ids)
            .order_by("-created_at")
        )
        deposits_by_inquiry = {}
        for deposit in deposits:
            deposits_by_inquiry.setdefault(deposit.inquiry_id, []).append(deposit)
        holds_by_inquiry = {}
        for hold in linked_holds:
            holds_by_inquiry.setdefault(hold.inquiry_id, []).append(hold)
        standalone_deposits_by_inquiry = {}
        for deposit in standalone_deposits:
            standalone_deposits_by_inquiry.setdefault(deposit.inquiry_id, []).append(deposit)
        transactions = [
            PaymentTransactionProjection(
                invoice=invoice,
                deposits=deposits_by_inquiry.get(invoice.inquiry_id, []),
                holds=holds_by_inquiry.get(invoice.inquiry_id, []),
            )
            for invoice in invoices
        ]
        transactions.extend(
            PaymentHoldTransactionProjection(
                hold=hold,
                deposits=standalone_deposits_by_inquiry.get(hold.inquiry_id, []),
            )
            for hold in standalone_holds
        )
        return sorted(
            transactions,
            key=lambda transaction: transaction.invoice.created_at
            if isinstance(transaction, PaymentTransactionProjection)
            else transaction.hold.created_at,
            reverse=True,
        )

    def summary_cards(self, transactions=None):
        # Count each projected invoice or standalone stay hold once. A hold
        # linked to multiple invoices is still a single authorization.
        collected, pending, released, authorized = [], [], [], {}
        currencies = set()
        for item in self.live_transactions() if transactions is None else transactions:
            currencies.add((item.money.currency or "").strip().upper())
            if isinstance(item, PaymentTransactionProjection):
                invoice = item.invoice
                if invoice.status == InvoiceStatus.PAID:
                    collected.append((invoice.currency, invoice.total_cents))
                elif invoice.status in {InvoiceStatus.DRAFT, InvoiceStatus.SENT}:
                    pending.append((invoice.currency, invoice.total_cents))
                holds = item.holds
            else:
                hold = item.hold
                if _test_checkout(hold):
                    continue
                holds = [hold]
                amount = (hold.currency, hold.amount_cents)
                if hold.status == DepositStatus.CAPTURED:
                    collected.append(amount)
                elif hold.status == DepositStatus.CANCELED:
                    released.append(amount)
                elif hold.status in {DepositStatus.NEW, DepositStatus.REQUIRES_CONFIGURATION, DepositStatus.CHECKOUT_CREATED}:
                    pending.append(amount)
            for hold in holds:
                if hold.status == DepositStatus.REQUIRES_CAPTURE and not _test_checkout(hold):
                    authorized[hold.pk] = (hold.currency, hold.amount_cents)
        return [
            self._currency_summary_card("Direct collections", "completed records", "green", collected,
                                        zero_currencies=currencies),
            self._currency_summary_card("Pending Payments", "open records", "blue", pending),
            self._currency_summary_card("Released Holds", "released authorizations", "orange", released),
            self._currency_summary_card("Authorized Holds", "awaiting capture", "violet", authorized.values()),
        ]

    @staticmethod
    def _currency_summary_card(label, record_label, tone, sources, *, zero_currencies=()):
        def valid(code):
            return len(code) == 3 and code.isascii() and code.isalpha() and code != "XXX"

        totals = {}
        count = unknown_count = 0
        for currency, cents in sources:
            count += 1
            code = (currency or "").strip().upper()
            if not valid(code):
                unknown_count += 1
                continue
            totals[code] = totals.get(code, 0) + cents

        trend = f"{count} {record_label}"
        # Only show a zero balance for known currencies in the filtered ledger.
        if not count and zero_currencies:
            if all(valid(code) for code in zero_currencies):
                totals = dict.fromkeys(zero_currencies, 0)
            else:
                return dict(label=label, value="Currency unresolved", trend=trend, tone=tone)
            trend = "0 completed direct payments"
        value = ", ".join(f"{Decimal(cents).scaleb(-2):,.2f} {code}" for code, cents in sorted(totals.items()))
        if unknown_count:
            trend += f"; currency unresolved on {unknown_count}"
        return {
            "label": label,
            "value": value or ("Currency unresolved" if unknown_count else "No records"),
            "trend": trend,
            "tone": tone,
        }

    def action(self, transaction_key, action, request=None):
        PaymentTransactionActionService().run(transaction_key, action, request=request)
        return next((item for item in self.live_transactions() if item.key == transaction_key), None)

    def receipt(self, transaction_key):
        kind, _, identifier = transaction_key.rpartition("-")
        if not identifier.isascii() or not identifier.isdigit() or len(identifier) > 18:
            return None
        if kind == "invoice":
            record = Invoice.objects.select_related("inquiry__item").filter(pk=identifier).first()
            if not record or not record.inquiry:
                return None
            inquiry = record.inquiry
            return _payment_receipt(inquiry, list(inquiry.payment_holds.all()), list(inquiry.damage_deposits.all()), invoice=record)
        if kind == "payment-hold":
            record = ReservationPaymentHold.objects.select_related("inquiry__item").filter(pk=identifier).first()
            if not record or not record.inquiry or record.inquiry.invoices.exists():
                return None
            inquiry = record.inquiry
            holds = list(inquiry.payment_holds.all())
            if len(holds) != 1 or holds[0].pk != record.pk:
                return None
            return _payment_receipt(inquiry, holds, list(inquiry.damage_deposits.all()))
        return None

    def _with_toggle_url(self, row, page_size, filters, page, selected_key):
        params = filters.to_payload()
        params["page_size"] = page_size
        params["page"] = page
        if row["id"] != selected_key:
            params["transaction"] = row["id"]
        params = {key: value for key, value in params.items() if value}
        row = {**row}
        query = urlencode(params)
        row["toggle_url"] = f"{reverse('bookings:ops-payments')}?{query}" if query else reverse("bookings:ops-payments")
        return row

    def _pagination_payload(self, page, page_size, total_results, filters):
        total_pages = max(ceil(total_results / page_size), 1)
        start = ((page - 1) * page_size) + 1 if total_results else 0
        end = min(page * page_size, total_results)

        def page_url(number):
            if filters is None:
                return ""
            params = dict(filters)
            params["page_size"] = page_size
            params["page"] = number
            params = {key: value for key, value in params.items() if value}
            query = urlencode(params)
            return f"{reverse('bookings:ops-payments')}?{query}" if query else reverse("bookings:ops-payments")

        return {
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "total_results": total_results,
            "total_results_display": f"{total_results:,}",
            "start": start,
            "end": end,
            "has_previous": page > 1,
            "has_next": page < total_pages,
            "previous_page": page - 1 if page > 1 else None,
            "next_page": page + 1 if page < total_pages else None,
            "first_url": page_url(1),
            "last_url": page_url(total_pages),
            "previous_url": page_url(page - 1) if page > 1 else "",
            "next_url": page_url(page + 1) if page < total_pages else "",
            "pages": [
                {"number": number, "is_current": number == page, "url": page_url(number)}
                for number in self._page_window(page, total_pages)
            ],
        }

    @staticmethod
    def _page_window(page, total_pages):
        if total_pages <= 5:
            return range(1, total_pages + 1)
        start = max(page - 2, 1)
        end = min(start + 4, total_pages)
        start = max(end - 4, 1)
        return range(start, end + 1)

    @staticmethod
    def _positive_int(value, fallback):
        try:
            number = int(value)
        except (TypeError, ValueError):
            return fallback
        return number if number > 0 else fallback

    @staticmethod
    def _money(cents):
        return f"${(cents or 0) / 100:,.2f}"

class DepositHoldOperationsService:
    """DepositHold aggregate service for the operations deposits page."""

    sources = {"damage": DamageDeposit, "stay": ReservationPaymentHold}

    def queryset(self, source):
        return self.sources[source].objects.exclude(inquiry__is_admin_test=True).select_related(
            "item", "inquiry__item", "inquiry__customer_profile",
        ).prefetch_related("inquiry__invoices", "inquiry__payment_holds", "inquiry__damage_deposits")

    def dashboard_deposits(self):
        # The dashboard summarizes damage deposits only, never stay payments.
        records = self.queryset("damage").prefetch_related(None).order_by("-created_at", "-pk")
        return [DepositHoldProjection(row, "damage") for row in records if not _test_checkout(row)]

    def projections(self):
        holds = (DepositHoldProjection(record, source) for source in self.sources for record in self.queryset(source))
        return sorted(holds, key=lambda item: (item.record.created_at, item.key), reverse=True)

    def snapshot_payload(self, request):
        holds = self.projections()
        rows = [hold.to_row_payload(request) for hold in holds]
        business = [hold for hold in holds if not _test_checkout(hold.record)]
        test_count = len(holds) - len(business)
        active = [hold for hold in business if hold.has_recorded_authorization]
        now = timezone.now()
        due = sorted((h for h in active if h.capture_due and h.capture_due <= now + timedelta(hours=48)),
                     key=lambda h: h.capture_due)
        canceled = sum(h.record.status == DepositStatus.CANCELED and
                       now - timedelta(days=7) <= h.record.updated_at <= now for h in business)
        failed = sum(h.record.status == DepositStatus.FAILED for h in business)
        balance = PaymentsTransactionsService._currency_summary_card(
            "Authorized", "records", "green", ((h.record.currency, h.record.amount_cents) for h in active)
        )
        return {
            "summary_cards": [
                self._metric("Recorded holds", len(active), balance["value"] if active else (
                    f"{test_count} test rows excluded" if test_count else "No authorizations"
                ), "green"),
                self._metric("Capture due", len(due), "Overdue or within 48 hours", "orange"),
                self._metric("Canceled", canceled, "Updated in the past 7 days", "blue"),
                self._metric("Failed holds", failed, "Review required", "red"),
            ],
            "status_options": self.status_options(rows), "rows": rows,
            "expiring_holds": [],  # No verified provider expiration timestamps.
            "scheduled_captures": [
                {"id": h.key, "guest": h.record.guest_name, "listing": h.item.business_display_name if h.item else "Unlinked",
                 "time_left": h.time_left} for h in due
            ],
            "admin_url": reverse("admin:bookings_damagedeposit_changelist"),
            "generated_at": now.isoformat(),
        }

    def status_options(self, rows):
        counts = {}
        for row in rows:
            key = row["status_key"]
            counts[key] = counts.get(key, 0) + 1
        labels = {key: state[0] for key, state in DEPOSIT_RECORD_STATES.items()}
        for key in counts:
            labels.setdefault(key, "Unknown")
        return [{"value": "", "label": "All", "count": len(rows)}, *[
            {"value": key, "label": label, "count": counts[key]}
            for key, label in labels.items() if key in counts
        ]]

    def get_projection(self, hold_key):
        source, _, raw_id = hold_key.partition("-")
        if source not in self.sources or not raw_id.isascii() or not raw_id.isdigit() or len(raw_id) > 18:
            raise ValidationError("Unknown deposit hold record.")
        return DepositHoldProjection(get_object_or_404(self.queryset(source), pk=raw_id), source)

    def apply_action(self, hold_key, action, actor, payload, request):
        from .guest_services import GuestMessageService
        from .services import DamageDepositService, PayPalDamageDepositService, ReservationPaymentHoldService

        projection = self.get_projection(hold_key)
        record = projection.record
        if not actor.has_perm(f"bookings.change_{record._meta.model_name}"):
            raise PermissionDenied
        if not isinstance(payload, dict) or payload.get("confirm") != action or payload.get("version") != projection.version:
            raise ValidationError("Confirm the current record. Refresh if it has changed.")
        options = projection.action_options(actor)
        if action == "review" and options["can_review"]:
            marker = "[ops:reviewed]"
        elif action == "release" and options["can_release"]:
            marker = "[ops:release-pending]"
        elif action == "request-guest-action" and options["can_request_guest_action"]:
            marker = "[ops:guest-pending]"
        else:
            raise ValidationError("Action unavailable for this hold.")

        # Claim a single revision before any external side effect. Ambiguous outcomes
        # leave the pending marker in place for reconciliation, never automatic retry.
        with transaction.atomic():
            updated = type(record).objects.filter(
                pk=record.pk, updated_at=record.updated_at, status=record.status, notes=record.notes,
            ).update(notes=f"{record.notes}\n{marker}".strip(), updated_at=timezone.now())
            if not updated:
                raise ValidationError("This hold changed. Refresh before continuing.")
            LogEntry.objects.create(user=actor, content_type=ContentType.objects.get_for_model(record),
                                    object_id=str(record.pk), object_repr=hold_key, action_flag=CHANGE,
                                    change_message=f"Deposit hold: {action} confirmed")
        record.refresh_from_db()
        if action == "release":
            if projection.source == "stay":
                ReservationPaymentHoldService().release_hold(record)
            elif record.payment_provider == DepositProvider.PAYPAL:
                PayPalDamageDepositService().release_deposit(record)
            else:
                DamageDepositService().release_deposit(record)
        elif action == "request-guest-action":
            GuestMessageService().send_message(projection.profile, {
                "body": options["guest_message"],
                "confirmed": True, "version": projection.profile.updated_at.isoformat(),
            }, actor=actor, request=request)
            type(record).objects.filter(pk=record.pk, notes=record.notes).update(
                notes=record.notes.replace(marker, "[ops:guest-request]"), updated_at=timezone.now(),
            )
        return self.get_projection(hold_key)

    @staticmethod
    def _metric(label, value, trend, tone, points=""):
        return {
            "label": label,
            "value": str(value),
            "caption": trend,
            "trend": trend,
            "tone": tone,
            "points": points,
        }
