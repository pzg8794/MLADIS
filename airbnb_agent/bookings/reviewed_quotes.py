from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import DEFAULT_DB_ALIAS, transaction
from django.urls import reverse
from django.utils import timezone

from .models import BookingCategory, BookingInquiry, BookingStatus, DailyPriceOverride, SiteSettings
from .services import BookingConfirmationService, BookingEmailService, ReservationPaymentHoldService, StayAvailabilityService


class ReviewedQuoteService:
    ISSUE_STATES = {BookingStatus.NEW, BookingStatus.REVIEWING, BookingStatus.QUOTED}
    TOKEN_SALT = "bookings.reviewed-quote"
    TOKEN_AGE = 14 * 24 * 60 * 60

    @staticmethod
    def stay(inquiry):
        return [inquiry.item_id, inquiry.check_in.isoformat(), inquiry.check_out.isoformat(), inquiry.guests]

    @staticmethod
    def calendar_price_context(inquiry):
        if not inquiry.item_id or inquiry.check_out <= inquiry.check_in:
            return []

        item_ids = [inquiry.item_id, *inquiry.item.physical_components.values_list("pk", flat=True)]
        # Calendar ranges are inclusive; checkout is not a stay night.
        last_night = inquiry.check_out - timedelta(days=1)
        overrides = DailyPriceOverride.objects.filter(
            item_id__in=item_ids, is_active=True,
            start_date__lte=last_night, end_date__gte=inquiry.check_in,
        ).select_related("item").order_by("start_date", "item_id", "pk")
        return [
            {
                "stay_name": override.item.business_display_name,
                "is_selected_product": override.item_id == inquiry.item_id,
                "first_night": max(override.start_date, inquiry.check_in),
                "last_night": min(override.end_date, last_night),
                "nightly_price": override.nightly_price,
                "label": override.label,
            }
            for override in overrides
        ]

    @staticmethod
    def terms(site):
        return {
            "rules": [site.property_rules_title, site.property_rules_version, site.property_rules_body],
            "deposit": [site.damage_terms_title, site.damage_terms_version, site.damage_terms_body],
        }

    @staticmethod
    def cancellation(inquiry):
        policy = inquiry.cancellation_policy
        return [policy.name, policy.description, policy.allow_guest_cancellation, policy.hours_before_check_in] if policy else None

    @classmethod
    def review_key(cls, inquiry, site):
        # Bind the staff form to the stay, recipient, quote revision and policies they saw.
        return signing.Signer(salt="bookings.quote-preview").signature(signing.b64_encode(
            signing.JSONSerializer().dumps([
                cls.stay(inquiry), inquiry.email, inquiry.reviewed_quote.get("revision"), cls.terms(site),
                cls.cancellation(inquiry), settings.DEPOSIT_AMOUNT_CENTS, settings.DEPOSIT_CURRENCY,
            ])
        ).decode())

    @staticmethod
    def _locked(pk):
        BookingConfirmationService._reserve_sqlite_writer(BookingInquiry(pk=pk), DEFAULT_DB_ALIAS)
        return BookingInquiry.objects.select_for_update().get(pk=pk)

    @classmethod
    def can_issue(cls, inquiry):
        return (
            inquiry.status in cls.ISSUE_STATES and not inquiry.is_admin_test
            and inquiry.reviewed_quote.get("checkout_in_progress_until", "") <= timezone.now().isoformat()
        )

    @staticmethod
    def _check_stay(inquiry):
        if not inquiry.item or inquiry.item.category != BookingCategory.STAY or not inquiry.item.is_active:
            raise ValidationError("Select an active stay before continuing.")
        if not inquiry.nights or inquiry.check_in < timezone.localdate():
            raise ValidationError("Select valid upcoming stay dates before continuing.")
        if not 1 <= inquiry.guests <= inquiry.item.max_guests:
            raise ValidationError("The guest count does not fit this stay.")
        if not StayAvailabilityService().is_available(
            inquiry.item, inquiry.check_in, inquiry.check_out, exclude_inquiry_id=inquiry.pk
        ):
            raise ValidationError("These dates are no longer available. Review the inquiry before continuing.")

    @classmethod
    @transaction.atomic
    def issue(cls, inquiry, *, user, stay_cents, note, review_key, request=None):
        if not (user.is_active and user.is_staff):
            raise ValidationError("Only staff can issue a quote.")
        inquiry = cls._locked(inquiry.pk)
        site = SiteSettings.current()
        if not cls.can_issue(inquiry):
            raise ValidationError("This inquiry cannot receive a new quote in its current state.")
        if review_key != cls.review_key(inquiry, site):
            raise ValidationError("The stay or terms changed. Reload and review them before sending.")
        cls._check_stay(inquiry)
        if stay_cents <= 0 or settings.DEPOSIT_AMOUNT_CENTS <= 0:
            raise ValidationError("A positive stay amount and configured deposit are required.")
        if any(not part.strip() for document in cls.terms(site).values() for part in document):
            raise ValidationError("Configure the property rules and deposit terms before sending.")
        payment = ReservationPaymentHoldService()
        if not payment.retire_reviewed_checkout_for_requote(inquiry, request):
            raise ValidationError("A checkout or authorization is still active or needs reconciliation. No new quote was issued.")
        inquiry.reviewed_quote = {
            "revision": uuid4().hex,
            "issued_at": timezone.now().isoformat(),
            "issued_by": user.pk,
            "stay": cls.stay(inquiry),
            "email": inquiry.email,
            "currency": settings.DEPOSIT_CURRENCY,
            "stay_cents": stay_cents,
            "deposit_cents": settings.DEPOSIT_AMOUNT_CENTS,
            "terms": cls.terms(site),
            "cancellation": cls.cancellation(inquiry),
            "note": note,
        }
        inquiry.status = BookingStatus.QUOTED
        # Downstream invoices and displays use the final reviewed stay price, not estimates.
        if inquiry.reservation_payment_cents != stay_cents:
            inquiry.subtotal_cents = stay_cents
            inquiry.discount_cents = 0
        inquiry.deposit_cents = settings.DEPOSIT_AMOUNT_CENTS
        inquiry.total_cents = stay_cents + inquiry.deposit_cents
        inquiry.currency = settings.DEPOSIT_CURRENCY
        inquiry.save(update_fields=[
            "reviewed_quote", "status", "subtotal_cents", "discount_cents",
            "deposit_cents", "total_cents", "currency", "updated_at",
        ])
        return inquiry

    @classmethod
    def is_current(cls, inquiry):
        quote = inquiry.reviewed_quote
        return (
            bool(quote) and inquiry.status == BookingStatus.QUOTED and not inquiry.is_admin_test
            and quote["stay"] == cls.stay(inquiry) and quote["email"] == inquiry.email
        )

    @classmethod
    def terms_are_current(cls, inquiry, site):
        quote = inquiry.reviewed_quote
        return quote["terms"] == cls.terms(site) and quote["cancellation"] == cls.cancellation(inquiry)

    @classmethod
    def validate_authorization(cls, inquiry, *, allow_confirmed=False):
        quote = inquiry.reviewed_quote
        statuses = {BookingStatus.QUOTED, BookingStatus.CONFIRMED} if allow_confirmed else {BookingStatus.QUOTED}
        if (not quote or inquiry.status not in statuses or inquiry.is_admin_test
                or quote["stay"] != cls.stay(inquiry) or quote["email"] != inquiry.email):
            raise ValidationError("This quote is no longer current.")
        if not cls.terms_are_current(inquiry, SiteSettings.current()):
            raise ValidationError("The terms changed. Contact MLADIS for an updated quote.")
        if (inquiry.reservation_payment_cents != quote["stay_cents"]
                or inquiry.deposit_cents != quote["deposit_cents"] or inquiry.currency != quote["currency"]):
            raise ValidationError("The amounts changed. Contact MLADIS for an updated quote.")
        if allow_confirmed and (
            not quote.get("checkout_started_at") or not inquiry.required_documents_accepted
            or inquiry.accepted_property_rules_version != quote["terms"]["rules"][1]
            or inquiry.accepted_damage_terms_version != quote["terms"]["deposit"][1]
        ):
            raise ValidationError("The current quote terms have not been accepted.")
        cls._check_stay(inquiry)

    @classmethod
    def send(cls, inquiry, request):
        token = signing.dumps([inquiry.pk, inquiry.reviewed_quote["revision"]], salt=cls.TOKEN_SALT)
        url = request.build_absolute_uri(reverse("bookings:reviewed-quote-link", args=[token]))
        return send_mail(
            BookingEmailService()._subject(f"{inquiry.request_key} | Your MLADIS quote is ready"),
            f"MLADIS reviewed your stay request. See the price, deposit and terms before deciding whether to pay.\n\n"
            f"{url}\n\nNothing has been charged or authorized. This link is private and expires in 14 days.",
            settings.DEFAULT_FROM_EMAIL, [inquiry.email],
        ) == 1

    @staticmethod
    def is_owner(request, inquiry):
        return request.user.is_authenticated and request.user.pk == inquiry.user_id

    @classmethod
    def grant_link_access(cls, request, token):
        pk, revision = signing.loads(token, salt=cls.TOKEN_SALT, max_age=cls.TOKEN_AGE)
        inquiry = BookingInquiry.objects.filter(pk=pk).first()
        if not inquiry or inquiry.reviewed_quote.get("revision") != revision or not cls.is_current(inquiry):
            raise signing.BadSignature("Quote is no longer current.")
        request.session["reviewed_quote_access"] = token
        return inquiry

    @classmethod
    def can_view(cls, request, inquiry):
        if cls.is_owner(request, inquiry):
            return True
        try:
            pk, revision = signing.loads(
                request.session.get("reviewed_quote_access", ""), salt=cls.TOKEN_SALT, max_age=cls.TOKEN_AGE
            )
        except signing.BadSignature:
            return False
        return [pk, revision] == [inquiry.pk, inquiry.reviewed_quote.get("revision")]

    @classmethod
    @transaction.atomic
    def accept_for_checkout(cls, inquiry, request):
        latest = cls._locked(inquiry.pk)
        quote = latest.reviewed_quote
        revision = quote.get("revision")
        if not cls.is_current(latest) or not cls.can_view(request, latest) or (
            request.session.get("reviewed_quote_seen") != [latest.pk, revision]
            or request.POST.get("quote_revision") != revision
        ):
            raise ValidationError("Open the current reviewed quote before starting checkout.")
        if request.POST.get("property_rules_accepted") != "1" or request.POST.get("damage_terms_accepted") != "1":
            raise ValidationError("Accept the reviewed quote, property rules and deposit terms before continuing.")
        cls.validate_authorization(latest)
        authorized = ReservationPaymentHoldService.AUTHORIZED_STATES
        if latest.payment_holds.filter(status__in=authorized).exists() or (
            latest.damage_deposits.filter(status__in=authorized).exists()
        ):
            raise ValidationError("An authorization already exists. Check your reservation or contact MLADIS.")
        if quote.get("checkout_kind", "combined") != "combined":
            raise ValidationError("A different checkout is already in progress. Contact MLADIS.")
        now = timezone.now()
        if quote.get("checkout_in_progress_until", "") > now.isoformat():
            raise ValidationError("Checkout is opening. Wait a moment and try again.")
        latest.reviewed_quote.setdefault("checkout_started_at", now.isoformat())
        latest.reviewed_quote["checkout_kind"] = "combined"
        latest.reviewed_quote["checkout_in_progress_until"] = (now + timedelta(minutes=2)).isoformat()
        latest.property_rules_accepted_at = now
        latest.damage_terms_accepted_at = now
        latest.accepted_property_rules_version = quote["terms"]["rules"][1]
        latest.accepted_damage_terms_version = quote["terms"]["deposit"][1]
        latest.save(update_fields=[
            "reviewed_quote", "property_rules_accepted_at", "damage_terms_accepted_at",
            "accepted_property_rules_version", "accepted_damage_terms_version", "updated_at",
        ])
        return latest

    @classmethod
    @transaction.atomic
    def release_checkout(cls, inquiry):
        latest = cls._locked(inquiry.pk)
        quote = latest.reviewed_quote
        if quote.get("checkout_in_progress_until") == inquiry.reviewed_quote["checkout_in_progress_until"]:
            quote.pop("checkout_in_progress_until", None)
            latest.save(update_fields=["reviewed_quote", "updated_at"])
