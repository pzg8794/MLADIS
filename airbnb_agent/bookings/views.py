import csv
import json
import os
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from uuid import uuid4

from django.contrib import messages
from django import forms
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin
from django.conf import settings
from django.contrib.sites.models import Site
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, OperationalError, transaction
from django.db.models import Count, Q, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, FormView, TemplateView, UpdateView
import requests
import stripe

from .calendar_import import AirbnbICalSyncService
from .calendar_mirror import CalendarAnalytics
from .maintenance_history import WebsiteHistory
from .branding import BrandConflict, BrandForm, SiteBrand
from .forms import (
    BookingDefaultsForm,
    NotificationDefaultsForm,
    BusinessProfileForm,
    AgentSettingsForm,
    GuestDocumentsForm,
    WorkOrderForm,
    OpsGuestForm,
    OpsPropertyForm,
    AvailabilityBlockForm,
    BookingInquiryForm,
    OpsReservationCreateForm,
    DailyPriceOverrideForm,
    DamageDepositForm,
    DonationForm,
    ReservationCancelForm,
    ReservationManageForm,
    SignUpForm,
)
from .models import (
    AgentConversation,
    AgentFAQ,
    AdminAccess,
    AirbnbGuestRecord,
    AvailabilityBlock,
    BookableItem,
    BookingCategory,
    BookingInquiry,
    BookingStatus,
    CalendarFeed,
    ClientSegment,
    CustomerFeedback,
    CustomerProfile,
    DailyPriceOverride,
    DamageDeposit,
    DepositStatus,
    HOMEPAGE_STAY_FILTER,
    Invoice,
    MarketingConsentStatus,
    MaintenanceEvent,
    MaintenancePaymentStatus,
    MaintenanceStatus,
    MaintenanceWorkType,
    MissionCause,
    PageVisit,
    ReservationPaymentHold,
    SiteSettings,
)
from .ops_finance import DepositHoldOperationsService, DepositHoldProjection, PaymentsTransactionsService
from .reviewed_quotes import ReviewedQuoteService
from .guest_services import GuestMessageService, GuestService
from .guest_intake import ReviewedGuestImport
from .guest_gmail import GuestMailbox
from .services import (
    AgentAccessContext,
    AgentIntelligenceOperationsService,
    BookingCalendarService,
    BookingConfirmationService,
    CustomerAccountService,
    CustomersCRMService,
    DamageDepositService,
    MaintenanceOperationsService,
    MaintenanceService,
    PayPalAPIError,
    OpsReservationProjection,
    OpsReservationStatusService,
    ReservationPricingService,
    ReservationPaymentHoldService,
    StayAvailabilityService,
    StayListingService,
    StaffReservationRequestService,
    TransactionDocumentService,
)
from .social_auth import SOCIAL_LOGIN_PROVIDER_SPECS, get_social_login_providers
from .social_auth import get_provider_spec, provider_auth_origin, request_origin


ops_staff_required = user_passes_test(
    lambda user: user.is_active and user.is_staff,
    login_url=reverse_lazy("bookings:login"),
)


def _build_openai_client(api_key):
    from openai import OpenAI

    return OpenAI(api_key=api_key)


def _accept_payment_documents(request, inquiry):
    if not inquiry:
        return None
    wants_json = (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or "application/json" in request.headers.get("accept", "")
    )
    if request.POST.get("property_rules_accepted") != "1" or request.POST.get("damage_terms_accepted") != "1":
        if wants_json:
            return JsonResponse(
                {
                    "ok": False,
                    "message": "Please accept the property rules and damage deposit terms before continuing.",
                },
                status=400,
            )
        messages.error(request, "Please accept the property rules and damage deposit terms before continuing.")
        return redirect(reverse("bookings:home") + "#booking")

    site_settings = SiteSettings.current()
    now = timezone.now()
    update_fields = ["updated_at"]
    if not inquiry.property_rules_accepted_at:
        inquiry.property_rules_accepted_at = now
        update_fields.append("property_rules_accepted_at")
    if not inquiry.damage_terms_accepted_at:
        inquiry.damage_terms_accepted_at = now
        update_fields.append("damage_terms_accepted_at")
    inquiry.accepted_property_rules_version = site_settings.property_rules_version
    inquiry.accepted_damage_terms_version = site_settings.damage_terms_version
    update_fields.extend(["accepted_property_rules_version", "accepted_damage_terms_version"])
    inquiry.save(update_fields=update_fields)
    return None


class HomePageView(TemplateView):
    template_name = "bookings/home.html"

    @staticmethod
    def booking_context(request, form=None, deposit_form=None):
        selected_item_id = request.GET.get("item", "")
        deposit_inquiry = None
        deposit_for_id = request.GET.get("deposit_for", "")
        if deposit_for_id.isdigit():
            deposit_inquiry = (
                BookingInquiry.objects.filter(pk=deposit_for_id, is_admin_test=False)
                .select_related("item")
                .first()
            )
        if form is None and selected_item_id:
            form = BookingInquiryForm(initial={"item": selected_item_id}, user=request.user)
        featured_items = (
            BookableItem.objects.filter(is_active=True, is_featured=True)
            .prefetch_related("gallery_images", "review_themes")
        )
        deposit_initial = {"item": selected_item_id} if selected_item_id else None
        if deposit_inquiry:
            deposit_initial = {
                "inquiry_id": deposit_inquiry.id,
                "item": deposit_inquiry.item_id,
                "guest_name": deposit_inquiry.guest_name,
                "email": deposit_inquiry.email,
            }
        return {
            "booking_form": form or BookingInquiryForm(user=request.user),
            "deposit_form": deposit_form or DamageDepositForm(initial=deposit_initial),
            "donation_form": DonationForm(),
            "deposit_amount": SiteSettings.current().default_deposit_cents / 100,
            "deposit_currency": settings.DEPOSIT_CURRENCY.upper(),
            "deposit_inquiry": deposit_inquiry,
            "show_deposit": bool(deposit_inquiry or request.GET.get("deposit") == "1"),
            "area_tiles": [
                {
                    "title": "Santo Domingo Norte",
                    "caption": "City base near the Jacobo Majluta corridor.",
                    "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e3/SantoDomingoedit.JPG",
                    "class_name": "is-city",
                },
                {
                    "title": "Malls and restaurants",
                    "caption": "Easy city plans near Embassy-area errands.",
                    "image_url": "https://sambil.do/wp-content/uploads/2024/08/LY2A0949.jpg",
                    "class_name": "is-mall",
                },
                {
                    "title": "Juan Dolio beaches",
                    "caption": "A calmer beach-day escape east of Santo Domingo.",
                    "image_url": "https://upload.wikimedia.org/wikipedia/commons/6/62/Juan_Dolio_Beach_1.jpg",
                    "class_name": "is-beach",
                },
                {
                    "title": "Nightlife and family nights",
                    "caption": "Food, music, and warm evenings close to the city.",
                    "image_url": "https://sambil.do/wp-content/uploads/2024/08/LY2A0977.jpg",
                    "class_name": "is-hosted",
                },
            ],
            "featured_items": featured_items,
            "hero_item": featured_items.filter(airbnb_listing_id="588632365342578374").first()
            or featured_items.first(),
            "service_items": BookableItem.objects.filter(
                is_active=True,
                category__in=[
                    BookingCategory.SERVICE,
                    BookingCategory.EXPERIENCE,
                    BookingCategory.TRANSPORT,
                ],
            ),
            "active_items": BookableItem.objects.filter(is_active=True),
            "mission_causes": MissionCause.objects.filter(is_active=True),
            "selected_item_id": selected_item_id,
            "submitted": request.GET.get("submitted") == "1",
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.booking_context(self.request))
        return context


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ModernSiteView(TemplateView):
    template_name = "bookings/modern_site.html"


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ModernAccountView(LoginRequiredMixin, TemplateView):
    template_name = "bookings/modern_site.html"


@method_decorator(never_cache, name="dispatch")
class PublicSiteSummaryAPIView(View):
    def get(self, request):
        settings_obj = SiteSettings.current()
        logo_url = settings_obj.logo_display_url or static("bookings/brand/mladis-connected-intelligence.png")
        if settings_obj.logo:
            try:
                if not settings_obj.logo.storage.exists(settings_obj.logo.name):
                    logo_url = settings_obj.logo_url or static("bookings/brand/mladis-connected-intelligence.png")
            except OSError:
                logo_url = settings_obj.logo_url or static("bookings/brand/mladis-connected-intelligence.png")
        if logo_url and logo_url.startswith("/"):
            logo_url = request.build_absolute_uri(logo_url)

        stays = list(
            BookableItem.objects.filter(**HOMEPAGE_STAY_FILTER)
            .prefetch_related("gallery_images", "house_rules")
            .order_by("-is_featured", "name")
        )
        featured_stay = settings_obj.resolve_homepage_featured_stay(stays)
        data = {
            "site_name": settings_obj.site_name,
            "logo_url": logo_url,
            "contact_email": settings_obj.contact_email,
            "public_address_label": settings_obj.public_address_label,
            "homepage_featured_stay_id": featured_stay.pk if featured_stay else None,
            "deposit_policy_label": ReservationPricingService().display_money(settings_obj.default_deposit_cents),
            "stays": [self._stay_payload(request, stay) for stay in stays],
            "area_tiles": self._area_tiles(),
            "mission_causes": [
                {"title": cause.name, "description": cause.description}
                for cause in MissionCause.objects.filter(is_active=True).order_by("sort_order", "name")[:3]
            ],
            "social_providers": [
                {
                    "id": provider["id"],
                    "label": provider["label"],
                    "login_url": provider["login_url"],
                    "is_configured": provider["is_configured"],
                    "is_launchable": provider["is_launchable"],
                    "disabled_reason": provider["disabled_reason"],
                    "help_text": provider["help_text"],
                }
                for provider in get_social_login_providers(request)
            ],
            "agent": AgentAccessContext.from_request(request).to_public_payload(),
            "chatkit": self._chatkit_payload(request),
            "generated_at": timezone.now().isoformat(),
        }
        return JsonResponse(data)

    @staticmethod
    def _area_tiles():
        return [
            {
                "title": "Santo Domingo Norte",
                "caption": "A practical base near Colinas del Arroyo II, Los Guaricanos, and Jacobo Majluta.",
                "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e3/SantoDomingoedit.JPG",
            },
            {
                "title": "Malls and restaurants",
                "caption": "Shopping, dinner plans, and Embassy-corridor errands within the city rhythm.",
                "image_url": "https://sambil.do/wp-content/uploads/2024/08/LY2A0949.jpg",
            },
            {
                "title": "Juan Dolio beach days",
                "caption": "A prettier beach-day escape east of Santo Domingo when guests want island time.",
                "image_url": "https://upload.wikimedia.org/wikipedia/commons/6/62/Juan_Dolio_Beach_1.jpg",
            },
            {
                "title": "Hosted city nights",
                "caption": "Food, music, family plans, and direct host support before and during the stay.",
                "image_url": "https://sambil.do/wp-content/uploads/2024/08/LY2A0977.jpg",
            },
        ]

    def _stay_payload(self, request, stay):
        gallery = list(stay.gallery_images.all())
        image_url = stay.image or (gallery[0].image_url if gallery else "")
        if image_url and image_url.startswith("/"):
            image_url = request.build_absolute_uri(image_url)
        detail_url = request.build_absolute_uri(stay.get_absolute_url())
        return {
            "id": stay.id,
            "name": stay.name,
            "slug": stay.slug,
            "headline": stay.marketing_headline or stay.short_description,
            "description": stay.marketing_description or stay.description or stay.short_description,
            "location": stay.location_label,
            "image_url": image_url,
            **self._rating_payload(stay),
            "price_label": stay.headline_price,
            "stat_list": stay.stat_list,
            "detail_url": detail_url,
            "airbnb_url": stay.airbnb_embed_url,
            "pricing": {"max_guests": ReservationPricingService().policy_for_item(stay).max_guests},
            "gallery": [
                {
                    "image_url": image.image_url,
                    "alt_text": f"{stay.name} property photo",
                    "caption": "",
                }
                for image in gallery[:8]
            ],
            # Stored highlights have no publication approval flag. Never use
            # seeded paraphrases or private guest feedback as public reviews.
            "highlights": [],
            "rules": [
                {
                    "title": rule.title,
                    "description": rule.description,
                }
                for rule in stay.house_rules.filter(is_active=True)[:6]
                if "pool" not in f"{rule.title} {rule.description}".lower()
            ],
        }

    @staticmethod
    def _rating_payload(stay):
        # Use only this listing's stored scores; do not pool component units.
        def valid_score(score):
            return score is not None and score.is_finite() and 1 <= score <= 5

        if not (stay.airbnb_listing_id.strip().isdecimal() and valid_score(stay.airbnb_rating)
                and stay.review_count and stay.review_count > 0):
            return {"rating": "", "review_count": None, "review_label": "", "rating_breakdown": {}}

        return {
            "rating": f"{stay.airbnb_rating:.2f}",
            "review_count": stay.review_count,
            "review_label": stay.review_label,
            "rating_breakdown": {
                label.lower().replace("-", "_"): f"{score:.2f}"
                for label, score in stay.rating_breakdown
                if valid_score(score)
            },
        }

    @staticmethod
    def _chatkit_payload(request):
        if settings.OPENAI_CHATKIT_WORKFLOW_ID and settings.OPENAI_API_KEY:
            return {
                "mode": "managed",
                "session_url": request.build_absolute_uri(reverse("bookings:chatkit-session-api")),
            }
        if settings.OPENAI_CHATKIT_API_URL and settings.OPENAI_CHATKIT_DOMAIN_KEY:
            return {
                "mode": "custom",
                "api_url": settings.OPENAI_CHATKIT_API_URL,
                "domain_key": settings.OPENAI_CHATKIT_DOMAIN_KEY,
            }
        return None


class PublicStayAvailabilityAPIView(View):
    def get(self, request):
        slug = (request.GET.get("slug") or "").strip()
        item = get_object_or_404(
            BookableItem,
            slug=slug,
            is_active=True,
            category=BookingCategory.STAY,
        )
        try:
            check_in = date.fromisoformat(request.GET.get("check_in", ""))
            check_out = date.fromisoformat(request.GET.get("check_out", ""))
            guests = int(request.GET.get("guests", "1"))
        except (TypeError, ValueError):
            return JsonResponse({"ok": False, "message": "Choose valid dates and guest count."}, status=400)
        policy = ReservationPricingService().policy_for_item(item)
        if check_out <= check_in or check_in < timezone.localdate() or guests < 1 or guests > policy.max_guests:
            return JsonResponse({"ok": False, "message": "Choose valid future dates and a guest count this stay allows."}, status=400)
        no_known_conflict = StayAvailabilityService().is_available(item, check_in, check_out)
        return JsonResponse({
            "ok": True,
            "availability_status": "confirmation_required" if no_known_conflict else "unavailable",
            "message": (
                "No conflict appears in MLADIS records. Confirm against the current booking-channel calendar before booking."
                if no_known_conflict
                else "These dates overlap a booking or calendar block in MLADIS records."
            ),
            "quote_required": True,
        })


class PublicMarketingEventAPIView(View):
    ALLOWED_EVENTS = {"landing_visit", "inquiry_start"}

    def post(self, request):
        from .marketing import record_marketing_event, request_json

        payload = request_json(request)
        if payload is None:
            return JsonResponse({"ok": False}, status=400)
        allowed_keys = {"event_name", "item_slug", "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_id"}
        if set(payload) - allowed_keys:
            return JsonResponse({"ok": False}, status=400)
        event_name = payload.get("event_name")
        if event_name not in self.ALLOWED_EVENTS:
            return JsonResponse({"ok": False}, status=400)
        item_slug = str(payload.get("item_slug") or "").strip()
        if item_slug and not BookableItem.objects.filter(
            slug=item_slug, is_active=True, category=BookingCategory.STAY
        ).exists():
            return JsonResponse({"ok": False}, status=400)
        if event_name == "inquiry_start" and not BookableItem.objects.filter(
            slug=item_slug, is_active=True, category=BookingCategory.STAY
        ).exists():
            return JsonResponse({"ok": False}, status=400)
        path = f"/stays/{item_slug}/" if item_slug else "/"
        record_marketing_event(
            request,
            event_name,
            path=path,
            item_slug=item_slug,
            utm_payload=payload,
        )
        return JsonResponse({"ok": True})


@method_decorator(never_cache, name="dispatch")
class ChatKitSessionAPIView(View):
    @staticmethod
    def _chatkit_user(request):
        if request.user.is_authenticated:
            return f"user:{request.user.pk}"

        if request.session.session_key is None:
            request.session.save()
        return f"anon:{request.session.session_key}"

    def post(self, request):
        access = AgentAccessContext.from_request(request)
        if not access.can_ask:
            return JsonResponse(access.denial_payload(), status=access.denial_status)

        if not settings.OPENAI_CHATKIT_WORKFLOW_ID or not settings.OPENAI_API_KEY:
            return JsonResponse({"error": "ChatKit managed sessions are not configured."}, status=503)

        workflow = {"id": settings.OPENAI_CHATKIT_WORKFLOW_ID}
        if settings.OPENAI_CHATKIT_WORKFLOW_VERSION:
            workflow["version"] = settings.OPENAI_CHATKIT_WORKFLOW_VERSION

        session = _build_openai_client(settings.OPENAI_API_KEY).beta.chatkit.sessions.create(
            user=self._chatkit_user(request),
            workflow=workflow,
        )
        return JsonResponse(
            {
                "client_secret": session.client_secret,
                "expires_at": session.expires_at,
                "session_id": session.id,
            }
        )


@method_decorator(never_cache, name="dispatch")
class AccountSummaryAPIView(View):
    def get(self, request):
        agent_access = AgentAccessContext.from_request(request)
        if not request.user.is_authenticated:
            return JsonResponse(
                {
                    "profile": None,
                    "authenticated": False,
                    "agent": agent_access.to_public_payload(),
                    "generated_at": timezone.now().isoformat(),
                },
                status=200,
            )
        reservations = (
            CustomerAccountService().reservations_for(request.user)
            .select_related("item", "coupon", "cancellation_policy")
            .prefetch_related("damage_deposits", "payment_holds")
            .order_by("-created_at")
        )
        invoices = (
            CustomerAccountService().invoices_for(request.user)
            .select_related("inquiry", "customer_profile")
            .order_by("-created_at")
        )
        reservations = list(reservations)
        invoices = list(invoices)
        transaction_documents = TransactionDocumentService().for_account(request, reservations, invoices)
        profile = getattr(request.user, "customer_profile", None)
        return JsonResponse(
            {
                "profile": {
                    "name": request.user.get_full_name() or request.user.username or request.user.email,
                    "email": request.user.email,
                    "phone": profile.phone if profile else "",
                    "is_staff": request.user.is_staff or request.user.is_superuser,
                    "is_superuser": request.user.is_superuser,
                    "email_verified": bool(CustomerAccountService.verified_email(request.user)),
                },
                "authenticated": True,
                "is_staff": request.user.is_staff or request.user.is_superuser,
                "is_superuser": request.user.is_superuser,
                "agent": agent_access.to_public_payload(),
                "reservations": [self._reservation_payload(request, reservation) for reservation in reservations],
                "invoices": [self._invoice_payload(request, invoice) for invoice in invoices],
                "transaction_documents": transaction_documents,
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _reservation_payload(request, reservation):
        item = reservation.item
        # A failed retry must not hide an authorization that is still on record.
        deposit = max(
            reservation.damage_deposits.all(),
            key=lambda record: (record.status == DepositStatus.REQUIRES_CAPTURE, record.updated_at, record.pk),
            default=None,
        )
        return {
            "id": reservation.id,
            "request_key": reservation.request_key,
            "item_id": reservation.item_id,
            "guest_name": reservation.guest_name,
            "stay_name": item.business_display_name if item else "Flexible stay",
            "check_in": reservation.check_in.isoformat(),
            "check_out": reservation.check_out.isoformat(),
            "guests": reservation.guests,
            "phone": reservation.phone,
            "status": reservation.get_status_display(),
            "status_code": reservation.status,
            "deposit_status_code": deposit.status if deposit else None,
            "can_edit": reservation.status in {BookingStatus.NEW, BookingStatus.REVIEWING, BookingStatus.QUOTED}
            and not reservation.reviewed_quote.get("checkout_started_at"),
            "can_cancel": reservation.can_customer_cancel,
            "display_subtotal": reservation.display_subtotal,
            "display_discount": reservation.display_discount,
            "display_reservation_payment": reservation.display_reservation_payment,
            "display_total": reservation.display_total,
            "display_deposit": reservation._display_money(reservation.deposit_cents),
            "reservation_payment_cents": reservation.reservation_payment_cents,
            "pricing": ReservationPricingService().preview_payload(item),
            "coupon_code": reservation.coupon_code,
            "message": reservation.message,
            "detail_url": request.build_absolute_uri(reverse("bookings:reservation-detail", kwargs={"pk": reservation.pk})),
            "reviewed_quote_url": reverse("bookings:reviewed-quote", args=[reservation.pk])
            if ReviewedQuoteService.is_owner(request, reservation) and ReviewedQuoteService.is_current(reservation)
            else "",
            "edit_url": request.build_absolute_uri(reverse("bookings:reservation-edit", kwargs={"pk": reservation.pk})),
            "cancel_url": request.build_absolute_uri(reverse("bookings:reservation-cancel", kwargs={"pk": reservation.pk})),
            "airbnb_url": item.airbnb_embed_url if item else "",
            "created_at": reservation.created_at.isoformat(),
        }

    @staticmethod
    def _invoice_payload(request, invoice):
        return {
            "id": invoice.id,
            "title": f"Invoice {invoice.invoice_number}",
            "status": invoice.get_status_display(),
            "display_total": invoice.display_total,
            "reservation_id": invoice.inquiry_id,
            "print_url": request.build_absolute_uri(reverse("bookings:invoice-print", kwargs={"token": invoice.public_token})),
            "created_at": invoice.created_at.isoformat(),
        }


class StayDetailView(DetailView):
    model = BookableItem
    template_name = "bookings/stay_detail.html"
    context_object_name = "stay"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return (
            BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY)
            .prefetch_related("gallery_images", "review_themes", "guest_review_highlights", "house_rules")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "booking_form": BookingInquiryForm(initial={"item": self.object.id}, user=self.request.user),
                "deposit_form": DamageDepositForm(initial={"item": self.object.id}),
                "deposit_amount": SiteSettings.current().default_deposit_cents / 100,
                "deposit_currency": settings.DEPOSIT_CURRENCY.upper(),
                "other_stays": BookableItem.objects.filter(
                    is_active=True,
                    is_featured=True,
                    category=BookingCategory.STAY,
                )
                .exclude(id=self.object.id)
                .prefetch_related("gallery_images"),
                "active_items": BookableItem.objects.filter(is_active=True),
            }
        )
        return context


class AboutPageView(TemplateView):
    template_name = "bookings/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "donation_form": DonationForm(),
                "mission_causes": MissionCause.objects.filter(is_active=True),
                "featured_items": BookableItem.objects.filter(is_active=True, is_featured=True),
                "active_items": BookableItem.objects.filter(is_active=True),
                "gallery_tiles": [
                    {
                        "title": "Santo Domingo Norte",
                        "text": "A practical home base near Colinas del Arroyo II, Los Guaricanos, and the Jacobo Majluta corridor.",
                        "class_name": "is-city",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e3/SantoDomingoedit.JPG",
                    },
                    {
                        "title": "Embassy and malls corridor",
                        "text": "Easy positioning for Embassy-area errands, shopping, restaurants, and family plans in the city.",
                        "class_name": "is-mall",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e3/SantoDomingoedit.JPG",
                    },
                    {
                        "title": "Juan Dolio day trips",
                        "text": "A beach-day option east of Santo Domingo for guests who want more island in the itinerary.",
                        "class_name": "is-beach",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/6/62/Juan_Dolio_Beach_1.jpg",
                    },
                    {
                        "title": "Hosted with care",
                        "text": "Direct support before, during, and after your stay.",
                        "class_name": "is-hosted",
                        "image_url": "https://a0.muscache.com/im/pictures/miso/Hosting-582161420407543691/original/c097c0de-d8eb-45da-be8a-644065f20ab8.jpeg?im_w=1200&quality=80&auto=webp",
                    },
                ],
            }
        )
        return context


class PrivacyPolicyPageView(TemplateView):
    template_name = "bookings/privacy_policy.html"


class BusinessPageView(TemplateView):
    template_name = "bookings/business.html"


class TermsPageView(TemplateView):
    template_name = "bookings/terms.html"


class DataDeletionPageView(TemplateView):
    template_name = "bookings/data_deletion.html"


@method_decorator(csrf_exempt, name="dispatch")
class DataDeletionCallbackView(View):
    def get(self, request):
        return JsonResponse(
            {
                "instructions_url": request.build_absolute_uri(reverse("bookings:data-deletion")),
                "message": "Send Meta data deletion callbacks to this endpoint with POST.",
            }
        )

    def post(self, request):
        confirmation_code = uuid4().hex
        return JsonResponse(
            {
                "url": request.build_absolute_uri(reverse("bookings:data-deletion")),
                "confirmation_code": confirmation_code,
            }
        )


class BookingInquiryCreateView(View):
    def post(self, request):
        form = BookingInquiryForm(request.POST, user=request.user)
        if form.is_valid():
            from .services import BookingEmailService, ReservationRequestService

            try:
                inquiry = ReservationRequestService().create_from_form(form, request)
            except ValidationError as error:
                form.add_error(None, error.messages[0] if error.messages else str(error))
            else:
                request.session["payment_inquiry_id"] = inquiry.id
                BookingEmailService().send_inquiry_notifications(inquiry, request=request)
                messages.success(request, "Your request was received. MLADIS will confirm availability and the complete quote.")
                if self._wants_json(request):
                    return JsonResponse(
                        {
                            "ok": True,
                            "message": "Request received. MLADIS will confirm availability, fees, deposit treatment, and the complete quote before booking.",
                            "inquiry": self._inquiry_payload(request, inquiry),
                        },
                        status=201,
                    )
                if inquiry.is_admin_test:
                    return redirect(reverse("bookings:dashboard"))
                return redirect(reverse("bookings:home") + "?submitted=1#booking")

        if self._wants_json(request):
            return JsonResponse({"ok": False, "errors": form.errors}, status=400)
        return render(
            request,
            "bookings/home.html",
            HomePageView.booking_context(request, form=form),
            status=400,
        )

    @staticmethod
    def _wants_json(request):
        return (
            request.headers.get("x-requested-with") == "XMLHttpRequest"
            or "application/json" in request.headers.get("accept", "")
        )

    @staticmethod
    def _inquiry_payload(request, inquiry):
        site_settings = SiteSettings.current()
        item = inquiry.item
        return {
            "id": inquiry.id,
            "request_key": inquiry.request_key,
            "guest_name": inquiry.guest_name,
            "email": inquiry.email,
            "phone": inquiry.phone,
            "item_id": inquiry.item_id,
            "stay_name": item.business_display_name if item else "Flexible / help me choose",
            "check_in": inquiry.check_in.isoformat(),
            "check_out": inquiry.check_out.isoformat(),
            "nights": inquiry.nights,
            "guests": inquiry.guests,
            "coupon_code": inquiry.coupon_code,
            "display_subtotal": inquiry.display_subtotal,
            "display_discount": inquiry.display_discount,
            "display_deposit": inquiry._display_money(inquiry.deposit_cents),
            "display_reservation_payment": inquiry.display_reservation_payment,
            "display_total": inquiry.display_total,
            "reservation_payment_cents": inquiry.reservation_payment_cents,
            "deposit_checkout_url": request.build_absolute_uri(reverse("bookings:deposit-checkout")),
            "reservation_payment_checkout_url": request.build_absolute_uri(
                reverse("bookings:reservation-payment-checkout")
            ),
            "payment_confirmation_url": request.build_absolute_uri(
                reverse("bookings:payment-confirmation", kwargs={"token": inquiry.payment_confirmation_token})
            ),
            "property_rules_url": request.build_absolute_uri(reverse("bookings:property-rules")),
            "damage_terms_url": request.build_absolute_uri(reverse("bookings:damage-deposit-terms")),
            "documents_accepted": inquiry.required_documents_accepted,
            "property_rules_title": site_settings.property_rules_title,
            "property_rules_version": site_settings.property_rules_version,
            "property_rules_body": site_settings.property_rules_body,
            "damage_terms_title": site_settings.damage_terms_title,
            "damage_terms_version": site_settings.damage_terms_version,
            "damage_terms_body": site_settings.damage_terms_body,
            "admin_test": inquiry.is_admin_test,
            "quote_state": "requested",
        }


class PolicyDocumentView(View):
    document_kind = "property_rules"
    template_name = "bookings/policy_document.html"

    def get(self, request):
        site_settings = SiteSettings.current()
        if self.document_kind == "damage_terms":
            title = site_settings.damage_terms_title
            body = site_settings.damage_terms_body
            version = site_settings.damage_terms_version
        else:
            title = site_settings.property_rules_title
            body = site_settings.property_rules_body
            version = site_settings.property_rules_version
        return render(
            request,
            self.template_name,
            {
                "title": title,
                "body": body,
                "version": version,
                "document_kind": self.document_kind,
                "site_settings": site_settings,
            },
        )


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("bookings:dashboard")

    def form_valid(self, form):
        from allauth.account.models import EmailAddress

        with transaction.atomic():
            response = super().form_valid(form)
            email_address = EmailAddress.objects.create(
                user=self.object, email=self.object.email, primary=True, verified=False,
            )
            CustomerAccountService().link_user(self.object, phone=form.cleaned_data.get("phone", ""))
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        try:
            email_address.send_confirmation(self.request, signup=True)
        except Exception:
            messages.warning(self.request, "Your account was created, but the verification email could not be sent. You can retry in email settings.")
        else:
            messages.success(self.request, "Your account was created. Check your email to verify ownership and connect existing reservations.")
        return response


class CustomerDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "bookings/account_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "reservations": self._reservation_queryset(),
                "invoices": CustomerAccountService().invoices_for(self.request.user).select_related("inquiry", "customer_profile"),
            }
        )
        return context

    def _reservation_queryset(self):
        return CustomerAccountService().reservations_for(self.request.user).select_related("item", "coupon", "cancellation_policy")


class OwnedReservationMixin(LoginRequiredMixin):
    model = BookingInquiry
    context_object_name = "reservation"

    def get_queryset(self):
        return CustomerAccountService().reservations_for(self.request.user).select_related("item", "coupon", "cancellation_policy")


class ReservationDetailView(OwnedReservationMixin, DetailView):
    template_name = "bookings/reservation_detail.html"


@method_decorator(never_cache, name="dispatch")
class ModernReservationDetailView(OwnedReservationMixin, TemplateView):
    template_name = "bookings/modern_site.html"

    def get(self, request, pk):
        get_object_or_404(self.get_queryset(), pk=pk)
        notices = list(messages.get_messages(request))
        cancellation_feedback = []
        for notice in notices:
            tag = notice.extra_tags or ""
            if tag == ReservationCancelView.feedback_tag(pk):
                cancellation_feedback.append({"level": notice.level_tag, "text": str(notice)})
            elif tag.startswith(ReservationCancelView.feedback_prefix):
                messages.add_message(request, notice.level, notice.message, extra_tags=tag)
        return super().get(
            request, pk=pk, reservation_edit_feedback=True,
            messages=notices, reservation_cancel_feedback=cancellation_feedback,
        )


class ReservationUpdateView(OwnedReservationMixin, UpdateView):
    form_class = ReservationManageForm
    template_name = "bookings/reservation_form.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        reservation = self.get_object()
        if (reservation.status not in {BookingStatus.NEW, BookingStatus.REVIEWING, BookingStatus.QUOTED}
                or reservation.reviewed_quote.get("checkout_started_at")):
            messages.warning(request, "This reservation can no longer be edited. Please contact MLADIS.")
            return redirect(reverse("bookings:reservation-detail", kwargs={"pk": reservation.pk}))
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse("bookings:reservation-detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        from .services import ReservationRequestService

        self.object = form.save(commit=False)
        ReservationRequestService().prepare(self.object, coupon=self.object.coupon, redeem_coupon=False)
        self.object.save()
        messages.success(
            self.request, "Reservation request updated with the latest price.", extra_tags="reservation-edit",
        )
        return redirect(self.get_success_url())


@method_decorator(never_cache, name="dispatch")
class ModernReservationUpdateView(ReservationUpdateView):
    template_name = "bookings/modern_site.html"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return render(request, self.template_name)

    def form_invalid(self, form):
        # The account API describes the saved request, not the rejected draft.
        state = {
            "values": {field.name: str(field.value() or "") for field in form},
            "errors": {name: list(errors) for name, errors in form.errors.items()},
        }
        return self.render_to_response(
            self.get_context_data(form=form, reservation_edit_state=state), status=422,
        )


class ReservationCancelView(OwnedReservationMixin, View):
    template_name = "bookings/reservation_cancel.html"
    feedback_prefix = "reservation-cancel-"

    @classmethod
    def feedback_tag(cls, pk):
        return f"{cls.feedback_prefix}{pk}"

    def get(self, request, pk):
        reservation = get_object_or_404(self.get_queryset(), pk=pk)
        return render(request, self.template_name, {"reservation": reservation, "form": ReservationCancelForm()})

    def post(self, request, pk):
        reservation = get_object_or_404(self.get_queryset(), pk=pk)
        detail_url = reverse("bookings:reservation-detail", kwargs={"pk": reservation.pk})
        feedback_tag = self.feedback_tag(reservation.pk)
        form = ReservationCancelForm(request.POST)
        if not reservation.can_customer_cancel:
            messages.error(request, "This reservation is outside the current cancellation window.", extra_tags=feedback_tag)
            return redirect(detail_url)
        if form.is_valid():
            reservation.cancel(reason=form.cleaned_data.get("reason", ""), by_user=request.user)
            hold_result = ReservationPaymentHoldService().process_lifecycle(inquiry=reservation)
            deposit_result = DamageDepositService().process_lifecycle(inquiry=reservation)
            lifecycle_errors = [*hold_result["errors"], *deposit_result["errors"]]
            if lifecycle_errors:
                messages.warning(
                    request,
                    "Your reservation was canceled. MLADIS will finish releasing any open authorization hold.",
                    extra_tags=feedback_tag,
                )
            messages.success(request, "Your cancellation request was recorded.", extra_tags=feedback_tag)
            return redirect(detail_url)
        return render(request, self.template_name, {"reservation": reservation, "form": form}, status=400)


class ModernReservationCancelView(ReservationCancelView):
    template_name = "bookings/modern_site.html"

    def get(self, request, pk):
        get_object_or_404(self.get_queryset(), pk=pk)
        return render(request, self.template_name)


class InvoicePrintView(DetailView):
    model = Invoice
    template_name = "bookings/invoice_print.html"
    context_object_name = "invoice"
    slug_field = "public_token"
    slug_url_kwarg = "token"

    def get_queryset(self):
        return Invoice.objects.prefetch_related("line_items").select_related("inquiry", "customer_profile")

    def render_to_response(self, context, **response_kwargs):
        if self.request.GET.get("download") == "1":
            if not self.request.user.is_active or not self.request.user.is_staff:
                raise PermissionDenied
            context["download"] = True
            response_kwargs["headers"] = {
                "Content-Disposition": f'attachment; filename="invoice-{self.object.pk}.html"',
                "Cache-Control": "private, no-store",
            }
        return super().render_to_response(context, **response_kwargs)


class DamageDepositCheckoutView(View):
    def post(self, request):
        form = DamageDepositForm(request.POST)
        if not form.is_valid():
            if self._wants_json(request):
                return JsonResponse(
                    {
                        "ok": False,
                        "message": "Please add your name, email, and stay before starting the deposit hold.",
                        "errors": form.errors,
                    },
                    status=400,
                )
            messages.error(request, "Please add your name, email, and listing before starting the deposit hold.")
            context = HomePageView.booking_context(request, deposit_form=form)
            context["show_deposit"] = True
            return render(request, "bookings/home.html", context, status=400)

        deposit = form.save(commit=False)
        if form.cleaned_data.get("inquiry_id"):
            return JsonResponse({"ok": False, "message": "Use the reviewed quote to authorize an inquiry deposit."}, status=409)
        deposit.save()
        from .services import get_damage_deposit_service

        service = get_damage_deposit_service(form.cleaned_data.get("payment_provider"))
        result = service.create_checkout_session(deposit, request)
        if result.success:
            if deposit.inquiry_id:
                request.session["payment_inquiry_id"] = deposit.inquiry_id
            if self._wants_json(request):
                return JsonResponse(
                    {
                        "ok": True,
                        "message": result.message,
                        "checkout_url": result.checkout_url,
                        "deposit_id": deposit.id,
                        "provider": deposit.payment_provider,
                        "status": deposit.status,
                    },
                    status=201,
                )
            return redirect(result.checkout_url)

        if self._wants_json(request):
            return JsonResponse(
                {
                    "ok": False,
                    "message": result.message,
                    "deposit_id": deposit.id,
                    "provider": deposit.payment_provider,
                    "status": deposit.status,
                },
                status=400,
            )
        messages.warning(request, result.message)
        deposit_for = f"?deposit_for={deposit.inquiry_id}" if deposit.inquiry_id else "?deposit=1"
        return redirect(reverse("bookings:home") + f"{deposit_for}#deposit")

    @staticmethod
    def _wants_json(request):
        return (
            request.headers.get("x-requested-with") == "XMLHttpRequest"
            or "application/json" in request.headers.get("accept", "")
        )


class DonationCheckoutView(View):
    def post(self, request):
        from .services import DonationService

        form = DonationForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please choose a valid donation amount and mission cause.")
            context = AboutPageView().get_context_data()
            context["donation_form"] = form
            return render(request, "bookings/about.html", context, status=400)

        donation = form.save()
        result = DonationService().create_checkout_session(donation, request)
        if result.success:
            return redirect(result.checkout_url)

        messages.warning(request, result.message)
        return redirect(reverse("bookings:about") + "#mission")


class DonationSuccessView(View):
    def get(self, request):
        from .services import DonationService

        session_id = request.GET.get("session_id", "")
        donation = None
        if session_id:
            try:
                donation = DonationService().sync_checkout_session(session_id)
            except stripe.StripeError:
                donation = None

        if donation:
            messages.success(request, f"Thank you for your {donation.display_amount} donation.")
        else:
            messages.success(request, "Thank you. Your donation checkout was completed.")
        return redirect(reverse("bookings:about") + "#mission")


class DamageDepositSuccessView(View):
    def get(self, request):
        from .services import DamageDepositService

        session_id = request.GET.get("session_id", "")
        deposit = None
        if session_id:
            try:
                deposit = DamageDepositService().sync_checkout_session(session_id, request=request)
            except stripe.StripeError:
                deposit = None

        if deposit and deposit.status in ReservationPaymentHoldService.AUTHORIZED_STATES:
            messages.success(
                request,
                f"Your {deposit.display_amount} damage deposit authorization is recorded.",
            )
            if deposit.inquiry_id:
                request.session["payment_inquiry_id"] = deposit.inquiry_id
                return redirect(
                    reverse(
                        "bookings:payment-confirmation",
                        kwargs={"token": deposit.inquiry.payment_confirmation_token},
                    )
                )
        else:
            messages.warning(request, "No deposit authorization could be verified yet. Contact MLADIS for help.")
        return redirect(reverse("bookings:home") + "#deposit")


class ReservationPaymentContextAPIView(View):
    def get(self, request):
        inquiry = self._inquiry(request)
        if not inquiry:
            return JsonResponse({"ok": False, "message": "Reservation request not found."}, status=404)
        if not self._can_access(request, inquiry):
            return JsonResponse({"ok": False, "message": "This payment window is not available."}, status=403)

        from .services import ReservationRequestService

        request.session["payment_inquiry_id"] = inquiry.id
        payload = BookingInquiryCreateView._inquiry_payload(request, inquiry)
        if ReviewedQuoteService.can_view(request, inquiry) and ReviewedQuoteService.is_current(inquiry):
            payload["quote_state"] = "reviewed"
            payload["reviewed_quote_url"] = reverse("bookings:reviewed-quote", args=[inquiry.pk])
        return JsonResponse({"ok": True, "inquiry": payload})

    def _inquiry(self, request):
        inquiry_id = request.GET.get("inquiry_id") or request.session.get("payment_inquiry_id")
        if not inquiry_id:
            return None
        return (
            BookingInquiry.objects.select_related("item", "coupon", "customer_profile", "user")
            .filter(pk=inquiry_id)
            .first()
        )

    @staticmethod
    def _can_access(request, inquiry):
        if request.session.get("payment_inquiry_id") == inquiry.id:
            return True
        if request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                return True
            return CustomerAccountService().reservations_for(request.user).filter(pk=inquiry.pk).exists()
        return False


class PrivateQuoteView(View):
    referrer_policy = "no-referrer"

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        response["Referrer-Policy"] = self.referrer_policy
        response["X-Robots-Tag"] = "noindex"
        return response


class ReviewedQuoteLinkView(PrivateQuoteView):
    def get(self, request, token):
        try:
            inquiry = ReviewedQuoteService.grant_link_access(request, token)
        except signing.BadSignature:
            return HttpResponse("This private quote link is expired or no longer current. Contact MLADIS for a new link.", status=404)
        return redirect("bookings:reviewed-quote", pk=inquiry.pk)


class ReviewedQuoteView(PrivateQuoteView):
    referrer_policy = "same-origin"

    def get(self, request, pk):
        inquiry = get_object_or_404(BookingInquiry.objects.select_related("item"), pk=pk)
        if not ReviewedQuoteService.can_view(request, inquiry):
            raise Http404
        if ReviewedQuoteService.is_current(inquiry):
            request.session["reviewed_quote_seen"] = [inquiry.pk, inquiry.reviewed_quote["revision"]]
        return self.render_quote(request, inquiry)

    @staticmethod
    def render_quote(request, inquiry, *, error="", status=200):
        current = ReviewedQuoteService.is_current(inquiry)
        quote = inquiry.reviewed_quote if current else {}
        checkout_allowed = current and not (
            inquiry.payment_holds.filter(status__in=[DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED]).exists()
            or inquiry.damage_deposits.filter(status__in=[DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED]).exists()
        )
        response = render(request, "bookings/reviewed_quote.html", {
            "inquiry": inquiry,
            "quote": quote,
            "error": error,
            "checkout_allowed": checkout_allowed,
            "stay_amount": Decimal(quote.get("stay_cents", 0)) / 100,
            "deposit_amount": Decimal(quote.get("deposit_cents", 0)) / 100,
            "authorization_total": Decimal(quote.get("stay_cents", 0) + quote.get("deposit_cents", 0)) / 100,
        }, status=status)
        response["Referrer-Policy"] = ReviewedQuoteView.referrer_policy
        response["Cache-Control"] = "no-store, private"
        return response


class ReviewedQuoteForm(forms.Form):
    review_key = forms.CharField(widget=forms.HiddenInput)
    stay_amount = forms.DecimalField(
        label="Final stay amount (including fees and discounts)", min_value=Decimal("0.01"),
        max_digits=8, decimal_places=2, widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    note = forms.CharField(
        label="Guest-facing fee breakdown or notes", max_length=1200,
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
    )


@method_decorator(ops_staff_required, name="dispatch")
class SendReviewedQuoteView(PrivateQuoteView):
    referrer_policy = "same-origin"

    def get(self, request, pk):
        inquiry = self._inquiry(pk)
        site = SiteSettings.current()
        return self._render(request, inquiry, site, ReviewedQuoteForm(initial={
            "review_key": ReviewedQuoteService.review_key(inquiry, site),
            "stay_amount": Decimal(inquiry.reservation_payment_cents) / 100,
            "note": inquiry.reviewed_quote.get("note", ""),
        }))

    def post(self, request, pk):
        inquiry = self._inquiry(pk)
        form = ReviewedQuoteForm(request.POST)
        if form.is_valid():
            try:
                inquiry = ReviewedQuoteService.issue(
                    inquiry, user=request.user, stay_cents=int(form.cleaned_data["stay_amount"] * 100),
                    note=form.cleaned_data["note"], review_key=form.cleaned_data["review_key"], request=request,
                )
            except ValidationError as error:
                form.add_error(None, error)
            except OperationalError as error:
                from .services import BookingConfirmationService

                if not BookingConfirmationService._is_sqlite_busy(error):
                    raise
                form.add_error(None, "The inquiry is busy. Reload and review it before trying again.")
            else:
                try:
                    sent = ReviewedQuoteService.send(inquiry, request)
                except Exception:
                    sent = False
                if sent:
                    messages.success(request, "Reviewed quote sent to the guest.")
                else:
                    messages.error(request, "Quote saved, but the email was not sent. Open this quote and send it again.")
                return redirect("bookings:ops-reservation-quote", pk=pk)
        return self._render(request, inquiry, SiteSettings.current(), form, status=422)

    @staticmethod
    def _inquiry(pk):
        return get_object_or_404(BookingInquiry.objects.select_related("item", "cancellation_policy"), pk=pk)

    @staticmethod
    def _render(request, inquiry, site, form, *, status=200):
        return render(request, "bookings/send_reviewed_quote.html", {
            "inquiry": inquiry, "form": form, "can_issue": ReviewedQuoteService.can_issue(inquiry),
            "calendar_rates": ReviewedQuoteService.calendar_price_context(inquiry),
            "terms": ReviewedQuoteService.terms(site), "cancellation": ReviewedQuoteService.cancellation(inquiry),
            "currency": settings.DEPOSIT_CURRENCY, "deposit_amount": Decimal(site.default_deposit_cents) / 100,
        }, status=status)


class ReservationPaymentCheckoutView(View):
    def post(self, request):
        inquiry = self._inquiry(request)
        if not inquiry:
            return JsonResponse({"ok": False, "message": "Reservation request not found."}, status=404)
        if not ReviewedQuoteService.can_view(request, inquiry):
            return JsonResponse({"ok": False, "message": "This payment hold is not available."}, status=403)

        if request.POST.get("payment_choice") != "combined":
            return self._rejected(request, inquiry, "Use the reviewed quote checkout for both the stay and deposit.")
        try:
            inquiry = ReviewedQuoteService.accept_for_checkout(inquiry, request)
        except ValidationError as error:
            return self._rejected(request, inquiry, error.messages[0])
        except OperationalError as error:
            from .services import BookingConfirmationService

            if not BookingConfirmationService._is_sqlite_busy(error):
                raise
            return self._rejected(request, inquiry, "Checkout is busy. Please try again.")
        try:
            service = ReservationPaymentHoldService()
            result = service.create_combined_checkout_for_inquiry(inquiry, request, reviewed_quote=inquiry.reviewed_quote)
        finally:
            try:
                ReviewedQuoteService.release_checkout(inquiry)
            except OperationalError:
                # The short checkout lease expires even if SQLite is busy during cleanup.
                pass
        request.session["payment_inquiry_id"] = inquiry.id
        hold = inquiry.payment_holds.order_by("-created_at").first()
        if result.success:
            if not BookingInquiryCreateView._wants_json(request):
                response = redirect(result.checkout_url)
                response["Referrer-Policy"] = "no-referrer"
                return response
            return JsonResponse(
                {
                    "ok": True,
                    "message": result.message,
                    "checkout_url": result.checkout_url,
                    "payment_hold_id": hold.id if hold else None,
                    "status": hold.status if hold else "",
                },
                status=201,
            )
        if not BookingInquiryCreateView._wants_json(request):
            return self._rejected(request, inquiry, "Checkout could not be opened. Try again or contact MLADIS.")
        return JsonResponse(
            {
                "ok": False,
                "message": result.message,
                "payment_hold_id": hold.id if hold else None,
                "status": hold.status if hold else "",
            },
            status=400,
        )

    @staticmethod
    def _rejected(request, inquiry, message):
        if BookingInquiryCreateView._wants_json(request):
            return JsonResponse({"ok": False, "message": message}, status=409)
        return ReviewedQuoteView.render_quote(request, inquiry, error=message, status=409)

    @staticmethod
    def _inquiry(request):
        inquiry_id = request.POST.get("inquiry_id") or request.session.get("payment_inquiry_id")
        if not inquiry_id:
            return None
        return (
            BookingInquiry.objects.select_related("item", "coupon", "customer_profile", "user")
            .filter(pk=inquiry_id)
            .first()
        )


class ReservationPaymentSuccessView(View):
    def get(self, request):
        from .services import ReservationPaymentHoldService

        session_id = request.GET.get("session_id", "")
        hold = None
        if session_id:
            try:
                hold = ReservationPaymentHoldService().sync_checkout_session(session_id, request=request)
            except stripe.StripeError:
                hold = None

        if hold and hold.status in ReservationPaymentHoldService.AUTHORIZED_STATES:
            messages.success(
                request,
                f"Your {hold.display_amount} reservation payment authorization is recorded.",
            )
            if hold.inquiry_id:
                request.session["payment_inquiry_id"] = hold.inquiry_id
                return redirect(
                    reverse(
                        "bookings:payment-confirmation",
                        kwargs={"token": hold.inquiry.payment_confirmation_token},
                    )
                )
        messages.warning(request, "No payment authorization could be verified yet. Check your reservation or contact MLADIS.")
        return redirect(reverse("bookings:home") + "#booking")


class CombinedPaymentCheckoutView(PrivateQuoteView):
    def get(self, request, token):
        inquiry = get_object_or_404(
            BookingInquiry.objects.select_related("item"),
            payment_confirmation_token=token,
        )
        if inquiry.status not in {BookingStatus.CANCELED, BookingStatus.DECLINED}:
            if not inquiry.reviewed_quote or ReviewedQuoteService.can_view(request, inquiry):
                authorized = {DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED}
                if inquiry.payment_holds.filter(status__in=authorized).exists() and (
                    inquiry.damage_deposits.filter(status__in=authorized).exists()
                    or inquiry.reviewed_quote.get("checkout_kind") == "stay"
                ):
                    return redirect("bookings:payment-confirmation", token=token)
            if ReviewedQuoteService.can_view(request, inquiry) and ReviewedQuoteService.is_current(inquiry):
                try:
                    ReviewedQuoteService.validate_authorization(inquiry)
                except ValidationError:
                    pass
                else:
                    return redirect("bookings:reviewed-quote", pk=inquiry.pk)
        messages.error(request, "There is no existing checkout to reopen. Use the reviewed quote or contact MLADIS.")
        return redirect(reverse("bookings:home") + "#booking")


class CombinedPaymentSuccessView(View):
    def get(self, request):
        from .services import ReservationPaymentHoldService

        session_id = request.GET.get("session_id", "")
        setup_intent_id = request.GET.get("setup_intent", "")
        deposit = None
        hold = None
        service = ReservationPaymentHoldService()
        if session_id:
            try:
                deposit, hold = service.finalize_combined_checkout_session(session_id, request=request)
            except (stripe.StripeError, OperationalError):
                messages.error(request, "Checkout could not finish. Try again or contact MLADIS.")
        elif setup_intent_id:
            try:
                deposit, hold = service.finalize_combined_setup_intent(setup_intent_id, request=request)
            except (stripe.StripeError, OperationalError):
                messages.error(request, "Checkout could not finish. Try again or contact MLADIS.")

        record = hold or deposit
        if record and record.inquiry_id:
            request.session["payment_inquiry_id"] = record.inquiry_id
            messages.success(request, "Your stay and deposit authorizations are recorded. See your reservation status below.")
            return redirect(
                reverse(
                    "bookings:payment-confirmation",
                    kwargs={"token": record.inquiry.payment_confirmation_token},
                )
            )
        messages.error(request, "We could not confirm the combined payment authorization. Please contact MLADIS.")
        return redirect(reverse("bookings:home") + "#booking")


class PaymentConfirmationView(View):
    template_name = "bookings/payment_confirmation.html"

    @method_decorator(never_cache)
    def get(self, request, token):
        inquiry = get_object_or_404(
            BookingInquiry.objects.select_related("item").prefetch_related("damage_deposits", "payment_holds"),
            payment_confirmation_token=token,
        )
        return self._render_confirmation(request, self._context(request, inquiry))

    def _render_confirmation(self, request, context):
        if request.GET.get("download") == "1":
            response = HttpResponse(self._download_body(context), content_type="text/plain; charset=utf-8")
            response["Content-Disposition"] = (
                f'attachment; filename="{context["inquiry"].request_key.lower()}-payment-confirmation.txt"'
            )
            return response
        return render(request, self.template_name, context)

    def _context(self, request, inquiry):
        deposit = self._preferred_record(inquiry.damage_deposits.all())
        hold = self._preferred_record(inquiry.payment_holds.all())
        booking_status, booking_detail = self._guest_booking_status(inquiry)
        transactions = [
            ("Stay payment", DepositHoldProjection(hold, "stay") if hold else None),
            ("Damage deposit", DepositHoldProjection(deposit, "damage") if deposit else None),
        ]
        totals = []
        for status, label in (
            (DepositStatus.REQUIRES_CAPTURE, "Total currently authorized"),
            (DepositStatus.CAPTURED, "Total recorded as captured"),
        ):
            amounts = {}
            for _, transaction in transactions:
                if not transaction or transaction.record.status != status:
                    continue
                if status == DepositStatus.REQUIRES_CAPTURE and not transaction.has_recorded_authorization:
                    continue
                record = transaction.record
                currency = record.currency.upper()
                amounts[currency] = amounts.get(currency, 0) + record.amount_cents
            totals.extend(
                {"label": label, "amount": f"${Decimal(cents).scaleb(-2):,.2f} {currency}"}
                for currency, cents in sorted(amounts.items())
            )
        confirmation_url = request.build_absolute_uri(
            reverse("bookings:payment-confirmation", kwargs={"token": inquiry.payment_confirmation_token})
        )
        share_text = (
            f"{inquiry.request_key} payment statement for "
            f"{inquiry.item.business_display_name if inquiry.item else 'MLADIS reservation'}: {confirmation_url}"
        )
        return {
            "inquiry": inquiry,
            "booking_status": booking_status,
            "booking_detail": booking_detail,
            "booking_confirmed": inquiry.status == BookingStatus.CONFIRMED,
            "transaction_lines": [self._guest_transaction_line(*line) for line in transactions],
            "transaction_totals": totals,
            "confirmation_url": confirmation_url,
            "download_url": f"{confirmation_url}?download=1",
            "mailto_url": "mailto:?" + urlencode(
                {
                    "subject": f"{inquiry.request_key} MLADIS payment statement",
                    "body": share_text,
                }
            ),
            "whatsapp_url": "https://wa.me/?" + urlencode({"text": share_text}),
            "sms_url": "sms:?" + urlencode({"body": share_text}),
            "site_settings": SiteSettings.current(),
        }

    @staticmethod
    def _guest_booking_status(inquiry):
        if inquiry.status == BookingStatus.CONFIRMED:
            return "Reservation confirmed", "MLADIS has confirmed your reservation."
        if inquiry.status == BookingStatus.CANCELED:
            return "Reservation canceled", "See the recorded stay payment and damage deposit statuses below."
        if inquiry.status == BookingStatus.DECLINED:
            return "Reservation declined", "This request did not become a confirmed reservation."
        return (
            "Reservation pending confirmation",
            "MLADIS has not confirmed your reservation. Payment authorization does not reserve the dates.",
        )

    @staticmethod
    def _guest_transaction_line(label, transaction):
        if not transaction:
            return {"label": label, "status": "Not recorded", "amount": ""}
        record = transaction.record
        status = {
            DepositStatus.REQUIRES_CAPTURE: "Authorized (hold open)",
            DepositStatus.CAPTURED: "Captured",
            DepositStatus.CHECKOUT_CREATED: "Authorization pending",
            DepositStatus.REQUIRES_CONFIGURATION: "Payment unavailable",
            DepositStatus.FAILED: "Authorization failed",
            DepositStatus.NEW: "Not authorized",
        }.get(record.status, record.get_status_display())
        if transaction.status_key == "authorization_unverified":
            status = transaction.status_label
        elif record.status == DepositStatus.CANCELED:
            status = (
                "Authorization canceled or released"
                if transaction.has_authorization_reference else "Canceled (no authorization recorded)"
            )
        return {"label": label, "status": status, "amount": record.display_amount}

    @staticmethod
    def _preferred_record(records):
        return TransactionDocumentService.preferred_payment_record(records)

    @staticmethod
    def _download_body(context):
        inquiry = context["inquiry"]
        if context.get("ops_receipt"):
            deposit = context["deposit"]
            hold = context["hold"]
            return "\n".join([
                "MLADIS payment confirmation", context["payment_heading"], "",
                f"Reference: {inquiry.request_key}",
                f"Reservation status: {inquiry.get_status_display()}",
                f"Reservation payment hold: {hold.display_amount}",
                f"Reservation payment status: {hold.get_status_display()}",
                f"Damage deposit hold: {deposit.display_amount if deposit else 'Not recorded'}",
                f"Damage deposit status: {deposit.get_status_display() if deposit else 'Not recorded'}",
                f"Total authorized or captured: {context['authorization_total']}",
                "",
            ])
        lines = [
            "MLADIS payment statement",
            "",
            f"Reference: {inquiry.request_key}",
            f"Reservation status: {context['booking_status']}",
            context["booking_detail"],
            f"Guest: {inquiry.guest_name}",
            f"Email: {inquiry.email}",
            f"Stay: {inquiry.item.business_display_name if inquiry.item else 'Flexible / help me choose'}",
            f"Dates: {inquiry.check_in} to {inquiry.check_out}",
            f"Guests: {inquiry.guests}",
            *(
                f"{line['label']}: {line['status']}"
                + (f" | {line['amount']}" if line["amount"] else "")
                for line in context["transaction_lines"]
            ),
            *(f"{total['label']}: {total['amount']}" for total in context["transaction_totals"]),
            "",
            f"Statement URL: {context['confirmation_url']}",
        ]
        return "\n".join(lines)


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsPaymentReceiptView(PaymentConfirmationView):
    def get(self, request, transaction_key):
        selection = PaymentsTransactionsService().receipt(transaction_key)
        if not selection or not selection.get("records"):
            raise Http404("No payment confirmation is available for this transaction.")
        inquiry, hold, deposit = selection["records"]
        authorized = {DepositStatus.REQUIRES_CAPTURE, DepositStatus.CAPTURED}
        records = [record for record in (hold, deposit) if record and record.status in authorized]
        if deposit and deposit.status not in authorized:
            heading = "Stay payment recorded; damage deposit not authorized"
        elif all(record.status == DepositStatus.CAPTURED for record in records):
            heading = "Payment captured"
        else:
            heading = "Payment authorization recorded"
        total = Decimal(sum(record.amount_cents for record in records)).scaleb(-2)
        response = self._render_confirmation(request, {
            "inquiry": inquiry, "hold": hold, "deposit": deposit, "ops_receipt": True, "has_payment": True,
            "payment_heading": heading, "authorization_total": f"${total:,.2f} {hold.currency.upper()}",
            "download_url": selection["url"] + "?download=1", "site_settings": SiteSettings.current(),
        })
        response["Referrer-Policy"] = "no-referrer"
        return response


class PayPalDamageDepositSuccessView(View):
    def get(self, request):
        from .services import PayPalAPIError, PayPalDamageDepositService

        order_id = request.GET.get("token", "")
        deposit = None
        if order_id:
            try:
                deposit = PayPalDamageDepositService().authorize_order(order_id, request=request)
            except (PayPalAPIError, requests.RequestException):
                deposit = None

        if deposit and deposit.status == DepositStatus.CANCELED:
            messages.info(request, "This PayPal damage deposit was canceled.")
        elif deposit and deposit.status == DepositStatus.CAPTURED:
            messages.info(request, "This PayPal damage deposit was already captured.")
        elif deposit and deposit.status == DepositStatus.REQUIRES_CAPTURE and deposit.paypal_authorization_id:
            messages.success(
                request,
                f"Your {deposit.display_amount} damage deposit authorization is recorded.",
            )
            if deposit.inquiry_id:
                request.session["payment_inquiry_id"] = deposit.inquiry_id
                return redirect(
                    reverse(
                        "bookings:payment-confirmation",
                        kwargs={"token": deposit.inquiry.payment_confirmation_token},
                    )
                )
        else:
            messages.warning(
                request,
                "We could not confirm the PayPal deposit authorization. Please try again.",
            )
        return redirect(reverse("bookings:home") + "#deposit")


class PayPalDamageDepositCancelView(View):
    def get(self, request):
        from .services import PayPalDamageDepositService

        order_id = request.GET.get("token", "")
        PayPalDamageDepositService().cancel_order(order_id)
        messages.warning(request, "The PayPal deposit authorization was canceled.")
        return redirect(reverse("bookings:home") + "#deposit")


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookView(View):
    def post(self, request):
        secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", None)
        if not isinstance(secret, str) or not secret.strip():
            return HttpResponse(status=503)

        from .services import DamageDepositService, DonationService, ReservationPaymentHoldService

        try:
            event = stripe.Webhook.construct_event(
                request.body,
                request.headers.get("Stripe-Signature", ""),
                secret,
            )
        except (ValueError, stripe.SignatureVerificationError):
            return HttpResponse(status=400)

        try:
            DamageDepositService().handle_event(event)
            ReservationPaymentHoldService().handle_event(event)
        except stripe.StripeError:
            return HttpResponse(status=503)
        except OperationalError as error:
            from .services import BookingConfirmationService

            if not BookingConfirmationService._is_sqlite_busy(error):
                raise
            return HttpResponse(status=503)
        DonationService().handle_event(event)
        return HttpResponse(status=200)


@method_decorator(ops_staff_required, name="dispatch")
class CalendarOpsView(TemplateView):
    template_name = "bookings/ops_calendar.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "calendar_feeds": CalendarFeed.objects.select_related("item"),
                "stays": BookableItem.objects.filter(
                    is_active=True,
                    category=BookingCategory.STAY,
                ).select_related("calendar_feed"),
            }
        )
        return context


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsCalendarView(TemplateView):
    template_name = "bookings/modern_dashboard.html"


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class ModernOpsStaysView(TemplateView):
    """Manage listing projections without changing rating, channel or inventory bindings."""

    template_name = "bookings/modern_ops_stays.html"

    def _editor(self, *, lock=False):
        mode = self.request.GET.get("editor")
        if mode not in ("new", "edit"):
            raise Http404
        permission = "add" if mode == "new" else "change"
        if not self.request.user.has_perm(f"bookings.{permission}_bookableitem"):
            raise PermissionDenied
        if mode == "new":
            return BookableItem(category=BookingCategory.STAY, is_active=False)
        items = BookableItem.objects.filter(category=BookingCategory.STAY)
        if lock:
            items = items.select_for_update()
        return get_object_or_404(items, slug=self.request.GET.get("stay", ""))

    def post(self, request):
        try:
            with transaction.atomic():
                item = self._editor(lock=True)
                editor = OpsPropertyForm(request.POST, instance=item)
                if editor.is_valid():
                    saved = editor.save()
                    messages.success(request, "Property saved.")
                    return redirect(f"{request.path}?{urlencode({'stay': saved.slug})}")
        except (IntegrityError, OperationalError) as error:
            if isinstance(error, OperationalError) and not BookingConfirmationService._is_sqlite_busy(error):
                raise
            return HttpResponse("Property not saved. Reload the listing and try again.", status=409)
        return self.render_to_response(self.get_context_data(editor=editor), status=422)

    def get_context_data(self, **kwargs):
        from django.core.paginator import Paginator

        ctx = super().get_context_data(**kwargs)
        service = StayListingService()
        query = self.request.GET
        tab = query.get("tab", "all")
        if tab not in service.TABS:
            tab = "all"
        search = query.get("search", "").strip()
        matches = service.get_stays(tab=tab, search=search).prefetch_related("gallery_images", "physical_components")
        page = Paginator(matches, 12).get_page(query.get("page"))
        compare = query.getlist("compare")
        ctx["comparison"] = [service.snapshot(item) for item in page if item.slug in compare]
        selected = matches.filter(slug=query["stay"]).first() if query.get("stay") else None
        counts = service.get_tab_counts(search)
        params = {"tab": tab, "search": search, "page": page.number}
        detail = service.detail_payload(selected) if selected else None
        if query.get("editor") and "editor" not in ctx:
            ctx["editor"] = OpsPropertyForm(instance=self._editor())
        if detail:
            params["stay"] = selected.slug
            gallery = Paginator(detail["gallery"], 1).get_page(query.get("photo"))
            ctx["photo"] = gallery
            if query.get("panel") == "reservations":
                ctx["linked"] = Paginator(service.linked_stays(selected), 10).get_page(query.get("linked"))
        ctx.update(
            page_title="Properties", page_heading="Properties",
            page_subtitle="Manage listings, photos, rates and availability.",
            can_add=self.request.user.has_perm("bookings.add_bookableitem"),
            can_edit=self.request.user.has_perm("bookings.change_bookableitem"),
            tab=tab, search=search, page=page, detail=detail,
            tabs=[(key, label, counts[key]) for key, label in service.TABS.items()],
            cards=[service.card_payload(stay) for stay in page],
            selection=urlencode(params), listing=urlencode({k: v for k, v in params.items() if k != "stay"}),
            filters=urlencode({"tab": tab, "search": search}),
            selected_slug=selected.slug if selected else "",
            site_settings=self._site_settings(),
        )
        return ctx

    @staticmethod
    def _site_settings():
        try:
            return SiteSettings.objects.first()
        except Exception:
            return None


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsCalendarAPIView(View):
    VALID_VIEWS = {"week", "month", "list"}

    def get(self, request):
        stays = list(
            BookableItem.objects.filter(
                is_active=True,
                category=BookingCategory.STAY,
            )
            .select_related("calendar_feed")
            .prefetch_related("physical_components")
            .order_by("name")
        )
        selected_item = self._selected_item(request, stays)
        focus_date = self._focus_date(request.GET.get("date"))
        view_mode = request.GET.get("view", "week")
        if view_mode not in self.VALID_VIEWS:
            view_mode = "week"

        calendar_service = BookingCalendarService()
        calendar_rows = []
        calendar_data = {"weeks": [], "reservations": [], "blocks": [], "price_overrides": []}
        for stay in stays:
            stay_calendar_data = calendar_service.build_month(stay, focus_date.replace(day=1))
            calendar_rows.append(self._stay_row_payload(request, stay, stay_calendar_data, focus_date))
            if selected_item and stay.pk == selected_item.pk:
                calendar_data = stay_calendar_data
        week_days = self._focused_week(calendar_data["weeks"], focus_date)
        visible_days = [cell for week in calendar_data["weeks"] for cell in week]
        visible_start = visible_days[0]["date"] if visible_days else focus_date
        visible_end = visible_days[-1]["date"] if visible_days else focus_date

        return JsonResponse(
            {
                "view": view_mode,
                "focus_date": focus_date.isoformat(),
                "month_label": focus_date.strftime("%B %Y"),
                "visible_start": visible_start.isoformat(),
                "visible_end": visible_end.isoformat(),
                "previous_date": self._previous_date(focus_date, view_mode).isoformat(),
                "next_date": self._next_date(focus_date, view_mode).isoformat(),
                "selected_item_id": selected_item.pk if selected_item else None,
                "stays": [self._stay_payload(stay) for stay in stays],
                "summary_cards": self._summary_cards(selected_item, calendar_data),
                "weeks": [[self._day_payload(cell) for cell in week] for week in calendar_data["weeks"]],
                "week_days": [self._day_payload(cell) for cell in week_days],
                "stay_rows": calendar_rows,
                "analytics": CalendarAnalytics.project(stays, owner=CalendarAnalytics.can_view_payouts(request.user)),
                "can_import_airbnb": AirbnbICalSyncService.allowed(request.user),
                "events": self._events_payload(request, calendar_data),
                "agenda": self._agenda_payload(request, calendar_data),
                "permissions": {
                    "create_reservation": request.user.has_perm("bookings.add_bookinginquiry"),
                    "add_block": request.user.has_perm("bookings.add_availabilityblock"),
                    "delete_block": request.user.has_perm("bookings.delete_availabilityblock"),
                    "add_price": request.user.has_perm("bookings.add_dailypriceoverride"),
                    "delete_price": request.user.has_perm("bookings.delete_dailypriceoverride"),
                },
                "admin_records_url": (
                    reverse("admin:bookings_bookableitem_changelist")
                    if request.user.has_perm("bookings.view_bookableitem")
                    or request.user.has_perm("bookings.change_bookableitem")
                    else ""
                ),
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _selected_item(request, stays):
        selected_id = request.GET.get("item")
        if selected_id and str(selected_id).isdigit():
            selected_pk = int(selected_id)
            for stay in stays:
                if stay.pk == selected_pk:
                    return stay
        return stays[0] if stays else None

    @staticmethod
    def _focus_date(value):
        if value:
            try:
                return date.fromisoformat(value)
            except ValueError:
                if len(value) == 7:
                    try:
                        return date.fromisoformat(f"{value}-01")
                    except ValueError:
                        pass
        return timezone.localdate()

    @staticmethod
    def _focused_week(weeks, focus_date):
        for week in weeks:
            if any(cell["date"] == focus_date for cell in week):
                return week
        return weeks[0] if weeks else []

    def _previous_date(self, focus_date, view_mode):
        if view_mode == "month":
            return self._shift_month(focus_date.replace(day=1), -1)
        if view_mode == "list":
            return focus_date - timedelta(days=1)
        return focus_date - timedelta(days=7)

    def _next_date(self, focus_date, view_mode):
        if view_mode == "month":
            return self._shift_month(focus_date.replace(day=1), 1)
        if view_mode == "list":
            return focus_date + timedelta(days=1)
        return focus_date + timedelta(days=7)

    @staticmethod
    def _shift_month(month_start, delta):
        month_index = (month_start.year * 12 + month_start.month - 1) + delta
        year, month_zero_index = divmod(month_index, 12)
        return date(year, month_zero_index + 1, 1)

    @staticmethod
    def _stay_payload(stay):
        feed = getattr(stay, "calendar_feed", None)
        price = BookingCalendarService.default_price(stay)
        return {
            "id": stay.pk,
            "name": stay.name,
            "slug": stay.slug,
            "subtitle": stay.short_description,
            "default_price": f"${price:,.2f}" if price is not None else "Not set",
            "is_configured": bool(feed and feed.is_active and feed.is_configured),
            "feed_label": feed.google_calendar_name if feed and feed.google_calendar_name else "Airbnb iCal",
            "feed_status": (
                "Needs setup" if not (feed and feed.is_active and feed.is_configured)
                else "Airbnb imported" if feed.last_checked_at else "Configured (sync not verified)"
            ),
            "last_checked_at": feed.last_checked_at.isoformat() if feed and feed.last_checked_at else "",
        }

    def _stay_row_payload(self, request, stay, calendar_data, focus_date):
        return {
            "stay": self._stay_payload(stay),
            "week_days": [self._day_payload(cell) for cell in self._focused_week(calendar_data["weeks"], focus_date)],
            "weeks": [[self._day_payload(cell) for cell in week] for week in calendar_data["weeks"]],
            "events": self._events_payload(request, calendar_data),
        }

    @staticmethod
    def _summary_cards(selected_item, calendar_data):
        reservations = calendar_data["reservations"]
        blocks = calendar_data["blocks"]
        price_overrides = calendar_data["price_overrides"]
        active_nights = sum(max((row.check_out - row.check_in).days, 0) for row in reservations)
        feed = getattr(selected_item, "calendar_feed", None) if selected_item else None
        return [
            {
                "label": "Visible reservations",
                "value": len(reservations),
                "caption": f"{active_nights} booked nights in this calendar window.",
            },
            {
                "label": "Manual blocks",
                "value": len(blocks),
                "caption": "Owner stays, maintenance, and offline dates.",
            },
            {
                "label": "Price overrides",
                "value": len(price_overrides),
                "caption": "Nightly prices that differ from the stay default.",
            },
            {
                "label": "Calendar feed",
                "value": "Configured (sync not verified)" if feed and feed.is_active and feed.is_configured else "Needs setup",
                "caption": "Feed configuration does not verify channel synchronization.",
            },
        ]

    @staticmethod
    def _day_payload(cell):
        return {
            "date": cell["date"].isoformat(),
            "day": cell["date"].day,
            "weekday": cell["date"].strftime("%a"),
            "label": cell["date"].strftime("%b %-d"),
            "in_month": cell["in_month"],
            "is_today": cell["is_today"],
            "status": cell["status"],
            "reservation_count": len(cell["reservations"]),
            "block_count": len(cell["blocks"]),
            "has_price_override": bool(cell["price_override"]),
            "price_display": cell["price_display"],
            "price_source": cell["price_source"],
            "price_label": cell["price_label"],
        }

    def _events_payload(self, request, calendar_data):
        events = []
        for reservation in calendar_data["reservations"]:
            events.append(
                {
                    "id": f"reservation-{reservation.pk}",
                    "record_id": reservation.pk,
                    "type": "reservation",
                    "title": reservation.guest_name or "Guest reservation",
                    "subtitle": reservation.get_status_display(),
                    "item_id": reservation.item_id,
                    "item_name": reservation.item.name if reservation.item else "Flexible MLADIS stay",
                    "start": reservation.check_in.isoformat(),
                    "end": reservation.check_out.isoformat(),
                    "range_label": self._range_label(reservation.check_in, reservation.check_out),
                    "status": reservation.status,
                    "guest_label": f"{reservation.guests} guests" if reservation.guests else "Guest count pending",
                    "amount": reservation.display_total,
                    "admin_url": request.build_absolute_uri(reverse("admin:bookings_bookinginquiry_change", args=[reservation.pk])),
                }
            )
        for block in calendar_data["blocks"]:
            events.append(
                {
                    "id": f"block-{block.pk}",
                    "record_id": block.pk,
                    "type": "block",
                    "title": block.reason or "Manual block",
                    "subtitle": "Airbnb iCal" if AirbnbICalSyncService.managed(block) else "Availability blocked",
                    "item_id": block.item_id,
                    "item_name": block.item.name,
                    "start": block.start_date.isoformat(),
                    "end": block.end_date.isoformat(),
                    "range_label": self._range_label(block.start_date, block.end_date),
                    "status": "blocked",
                    "guest_label": "" if AirbnbICalSyncService.managed(block) else block.notes[:80],
                    "amount": "",
                    "admin_url": request.build_absolute_uri(reverse("admin:bookings_availabilityblock_change", args=[block.pk])),
                }
            )
        for override in calendar_data["price_overrides"]:
            events.append(
                {
                    "id": f"price-{override.pk}",
                    "record_id": override.pk,
                    "type": "price",
                    "title": override.label or f"${override.nightly_price:,.2f} nightly",
                    "subtitle": "Price override",
                    "item_id": override.item_id,
                    "item_name": override.item.name,
                    "start": override.start_date.isoformat(),
                    "end": override.end_date.isoformat(),
                    "range_label": self._range_label(override.start_date, override.end_date),
                    "status": "priced",
                    "guest_label": override.notes[:80],
                    "amount": f"${override.nightly_price:,.2f}",
                    "admin_url": request.build_absolute_uri(reverse("admin:bookings_dailypriceoverride_change", args=[override.pk])),
                }
            )
        return sorted(events, key=lambda item: (item["start"], item["type"], item["title"]))

    def _agenda_payload(self, request, calendar_data):
        return self._events_payload(request, calendar_data)[:12]

    @staticmethod
    def _range_label(start, end):
        if start == end:
            return start.strftime("%b %-d, %Y")
        return f"{start.strftime('%b %-d')} - {end.strftime('%b %-d, %Y')}"


class OpsCalendarMutationMixin:
    @staticmethod
    def _payload(request):
        if request.content_type == "application/json":
            try:
                payload = json.loads(request.body.decode("utf-8") or "{}")
            except (ValueError, RecursionError):
                return None
            if not isinstance(payload, dict) or any(
                value is not None and (isinstance(value, bool) or not isinstance(value, (str, int, float)))
                for value in payload.values()
            ):
                return None
            # Django form fields expect text input, including JSON dates and IDs.
            return {key: str(value) if value is not None else None for key, value in payload.items()}
        return request.POST

    @staticmethod
    def _record_id(payload):
        value = payload.get("id")
        if not isinstance(value, str) or not value.isascii() or not value.isdecimal() or len(value) > 19:
            return None
        record_id = int(value)
        return record_id if 0 < record_id <= 9223372036854775807 else None

    @staticmethod
    def _form_errors(form):
        return {field: [str(error) for error in errors] for field, errors in form.errors.items()}

    @staticmethod
    def _form_error_message(form):
        messages = []
        for name, errors in form.errors.items():
            label = f"{form.fields[name].label or name}: " if name in form.fields else ""
            messages.append(label + "; ".join(str(error) for error in errors))
        return " ".join(messages)


@method_decorator(ops_staff_required, name="dispatch")
class OpsAirbnbCalendarAPIView(OpsCalendarMutationMixin, View):
    def post(self, request):
        if not AirbnbICalSyncService.allowed(request.user):
            return JsonResponse({"error": "Permission denied."}, status=403)
        data = self._payload(request)
        item_id = self._record_id(data or {})
        if not item_id:
            return JsonResponse({"error": "Select a stay."}, status=400)
        feed = CalendarFeed.objects.select_related("item").filter(
            item_id=item_id, item__category=BookingCategory.STAY, item__is_active=True,
        ).first()
        if not feed:
            return JsonResponse({"error": "Set up this property's calendar feed in admin first."}, status=400)
        try:
            count = AirbnbICalSyncService.sync(feed, data.get("link") or "")
        except ValidationError as exc:
            return JsonResponse({"error": exc.messages[0]}, status=400)
        except OperationalError:
            return JsonResponse({"error": "Calendar busy. Refresh and try again."}, status=409)
        return JsonResponse({"count": count})


@method_decorator(ops_staff_required, name="dispatch")
class OpsCalendarBlockAPIView(OpsCalendarMutationMixin, View):
    def post(self, request):
        if not request.user.has_perm("bookings.add_availabilityblock"):
            return JsonResponse({"error": "Permission denied."}, status=403)
        payload = self._payload(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON."}, status=400)
        form = AvailabilityBlockForm(data=payload)
        if not form.is_valid():
            return JsonResponse({"error": self._form_error_message(form), "errors": self._form_errors(form)}, status=400)
        if form.cleaned_data["notes"].startswith("airbnb:v1:"):
            return JsonResponse({"error": "Reserved calendar source."}, status=400)
        block = form.save()
        return JsonResponse(
            {
                "ok": True,
                "id": block.pk,
                "message": f"Blocked {block.start_date} to {block.end_date}.",
            },
            status=201,
        )

    def delete(self, request):
        if not request.user.has_perm("bookings.delete_availabilityblock"):
            return JsonResponse({"error": "Permission denied."}, status=403)
        payload = self._payload(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON."}, status=400)
        record_id = self._record_id(payload)
        if record_id is None:
            return JsonResponse({"error": "Invalid block ID."}, status=400)
        block = AvailabilityBlock.objects.filter(pk=record_id).first()
        if not block:
            return JsonResponse({"error": "Block not found."}, status=404)
        if AirbnbICalSyncService.managed(block):
            return JsonResponse({"error": "Refresh the Airbnb calendar to change imported dates."}, status=409)
        block.delete()
        return JsonResponse({"ok": True, "message": "Manual block removed."})


@method_decorator(ops_staff_required, name="dispatch")
class OpsCalendarPriceAPIView(OpsCalendarMutationMixin, View):
    def post(self, request):
        if not request.user.has_perm("bookings.add_dailypriceoverride"):
            return JsonResponse({"error": "Permission denied."}, status=403)
        payload = self._payload(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON."}, status=400)
        form = DailyPriceOverrideForm(data=payload)
        if not form.is_valid():
            return JsonResponse({"error": self._form_error_message(form), "errors": self._form_errors(form)}, status=400)
        override = form.save()
        return JsonResponse(
            {
                "ok": True,
                "id": override.pk,
                "message": f"Saved ${override.nightly_price:,.2f} nightly override.",
            },
            status=201,
        )

    def delete(self, request):
        if not request.user.has_perm("bookings.delete_dailypriceoverride"):
            return JsonResponse({"error": "Permission denied."}, status=403)
        payload = self._payload(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON."}, status=400)
        record_id = self._record_id(payload)
        if record_id is None:
            return JsonResponse({"error": "Invalid price override ID."}, status=400)
        override = DailyPriceOverride.objects.filter(pk=record_id).first()
        if not override:
            return JsonResponse({"error": "Price override not found."}, status=404)
        override.delete()
        return JsonResponse({"ok": True, "message": "Price override removed."})


@method_decorator(ops_staff_required, name="dispatch")
class OAuthDiagnosticsView(TemplateView):
    template_name = "bookings/oauth_diagnostics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fallback_origin = getattr(settings, "SOCIAL_AUTH_CANONICAL_ORIGIN", "") or self.request.build_absolute_uri("/")[:-1]
        callback_rows = []
        provider_status = {provider["id"]: provider for provider in get_social_login_providers(self.request)}
        for provider in SOCIAL_LOGIN_PROVIDER_SPECS:
            origin = provider_auth_origin(provider["id"], self.request)
            callback_name = f"{provider['id']}_callback"
            callback_path = reverse(callback_name)
            callback_rows.append(
                {
                    "id": provider["id"],
                    "label": provider["label"],
                    "callback_url": f"{origin}{callback_path}",
                    "login_url": f"{origin}{reverse(provider['url_name'])}",
                    "is_configured": provider_status.get(provider["id"], {}).get("is_configured", False),
                }
            )
        context.update(
            {
                "origin": fallback_origin,
                "site": Site.objects.get(pk=settings.SITE_ID),
                "callback_rows": callback_rows,
                "account_protocol": settings.ACCOUNT_DEFAULT_HTTP_PROTOCOL,
            }
        )
        return context


class SocialProviderLaunchView(View):
    """Moves the browser to the provider's configured origin before posting to allauth."""

    template_name = "registration/social_launch.html"

    def get(self, request, provider_id):
        provider = get_provider_spec(provider_id)
        if provider is None:
            messages.warning(request, "That social sign-in provider is not supported yet.")
            return redirect("bookings:login")

        status = {
            item["id"]: item for item in get_social_login_providers(request)
        }.get(provider_id)
        if not status or not status.get("is_launchable"):
            messages.warning(
                request,
                f"{provider['label']} sign-in still needs OAuth credentials or callback setup.",
            )
            return redirect("bookings:login")

        target_origin = provider_auth_origin(provider_id, request)
        current_origin = request_origin(request)
        if request.get_host() != "testserver" and target_origin and current_origin != target_origin:
            query_string = request.GET.urlencode()
            launch_path = reverse("bookings:social-provider-launch", kwargs={"provider_id": provider_id})
            separator = "?" if query_string else ""
            return redirect(f"{target_origin}{launch_path}{separator}{query_string}")

        login_url = reverse(provider["url_name"])
        next_url = request.GET.get("next", "")
        if next_url.startswith("/"):
            login_url = f"{login_url}?{urlencode({'next': next_url})}"
        return render(
            request,
            self.template_name,
            {
                "provider": provider,
                "login_url": login_url,
            },
        )


@method_decorator(ops_staff_required, name="dispatch")
class OpsReservationsView(TemplateView):
    template_name = "bookings/ops_reservations.html"

    def get(self, request, *args, **kwargs):
        if request.GET.get("format") == "csv":
            return self._csv_response(self._reservation_customer_rows())
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rows = self._reservation_customer_rows()
        context.update(
            {
                "reservation_customer_rows": rows,
                "segment_options": self._segment_options(rows),
                "selected_segment": self._selected_segment(),
                "summary_cards": self._summary_cards(rows),
                "airbnb_records_admin_url": reverse("admin:bookings_airbnbguestrecord_changelist"),
                "customer_profiles_admin_url": reverse("admin:bookings_customerprofile_changelist"),
                "booking_inquiries_admin_url": reverse("admin:bookings_bookinginquiry_changelist"),
                "export_url": self._export_url(),
            }
        )
        return context

    def _reservation_customer_rows(self, apply_filter=True):
        rows = []
        records = (
            BookingInquiry.objects.select_related("customer_profile", "item", "coupon", "cancellation_policy")
            .prefetch_related("damage_deposits", "payment_holds")
            .order_by("-check_in", "guest_name", "-updated_at")
        )
        for record in records:
            profile = record.customer_profile
            email = record.email or (profile.email if profile else "")
            phone = record.phone or (profile.phone if profile else "")
            consent_status = (
                profile.get_marketing_consent_status_display()
                if profile
                else MarketingConsentStatus.UNKNOWN.label
            )
            stay_dates = ""
            if record.check_in and record.check_out:
                stay_dates = f"{record.check_in} – {record.check_out}"
            rows.append(
                {
                    "name": record.guest_name or (profile.name if profile else "Guest"),
                    "email": email,
                    "phone": phone,
                    "contact_path": self._contact_path(email, phone, ""),
                    "profile": profile,
                    "profile_admin_url": reverse("admin:bookings_customerprofile_change", args=[profile.pk])
                    if profile
                    else "",
                    "record": record,
                    "record_admin_url": reverse("admin:bookings_bookinginquiry_change", args=[record.pk]),
                    "record_type": "direct",
                    "feedback_admin_url": "",
                    "item": record.item,
                    "listing": record.item.name if record.item else "Flexible stay",
                    "listing_id": "",
                    "stay_dates": stay_dates,
                    "guests": record.guests,
                    "rating": "",
                    "feedback": record.message or "",
                    "source_subject": record.get_status_display(),
                    "thread_url": "",
                    "consent_status": consent_status,
                    "segment": profile.get_segment_display() if profile else "",
                    "segment_value": profile.segment if profile else "",
                    "updated_at": record.updated_at,
                }
            )
        airbnb_records = (
            AirbnbGuestRecord.objects.select_related("customer_profile", "item")
            .order_by("-check_in", "guest_name", "-updated_at")
        )
        for record in airbnb_records:
            profile = record.customer_profile
            email = record.email or (profile.email if profile else "")
            phone = record.phone or (profile.phone if profile else "")
            consent_status = (
                profile.get_marketing_consent_status_display()
                if profile
                else MarketingConsentStatus.UNKNOWN.label
            )
            feedback = getattr(record, "customer_feedback", None)
            if feedback is None:
                feedback = CustomerFeedback.objects.filter(airbnb_guest_record=record).first()
            rows.append(
                {
                    "name": record.guest_name or (profile.name if profile else "Airbnb guest"),
                    "email": email,
                    "phone": phone,
                    "contact_path": self._contact_path(email, phone, record.airbnb_thread_url),
                    "profile": profile,
                    "profile_admin_url": reverse("admin:bookings_customerprofile_change", args=[profile.pk])
                    if profile
                    else "",
                    "record": record,
                    "record_admin_url": reverse("admin:bookings_airbnbguestrecord_change", args=[record.pk]),
                    "record_type": "airbnb",
                    "feedback_admin_url": reverse("admin:bookings_customerfeedback_change", args=[feedback.pk])
                    if feedback
                    else "",
                    "item": record.item,
                    "listing": record.listing_title or (record.item.name if record.item else "Airbnb stay"),
                    "listing_id": record.airbnb_listing_id,
                    "stay_dates": record.stay_dates,
                    "guests": record.guests,
                    "rating": record.rating or "",
                    "feedback": record.feedback_summary or record.message_excerpt or "",
                    "source_subject": record.source_email_subject or "Airbnb import",
                    "thread_url": record.airbnb_thread_url,
                    "consent_status": consent_status,
                    "segment": profile.get_segment_display() if profile else "",
                    "segment_value": profile.segment if profile else "",
                    "updated_at": record.updated_at,
                }
            )
        rows.sort(
            key=lambda row: (
                getattr(row["record"], "check_in", None) or date.min,
                row["updated_at"] or timezone.datetime.min,
                row["record"].pk,
            ),
            reverse=True,
        )
        selected_segment = self._selected_segment() if apply_filter else ""
        if apply_filter and selected_segment:
            rows = [row for row in rows if row["profile"] and row["profile"].segment == selected_segment]
        return rows

    def _summary_cards(self, rows):
        with_email = sum(1 for row in rows if row["email"])
        with_phone = sum(1 for row in rows if row["phone"])
        with_feedback = sum(1 for row in rows if row["feedback"] or row["rating"])
        opted_in = sum(1 for row in rows if row["consent_status"] == MarketingConsentStatus.OPTED_IN.label)
        return [
            {"label": "Guests", "value": len(rows), "caption": "Imported + direct stays."},
            {"label": "Email", "value": with_email, "caption": "Captured emails."},
            {"label": "Phone", "value": with_phone, "caption": "Captured phones."},
            {"label": "Feedback", "value": with_feedback, "caption": "Reviews + notes."},
            {"label": "Promo-ready", "value": opted_in, "caption": "Opted-in guests."},
        ]

    def _segment_options(self, rows):
        base_url = reverse("bookings:ops-reservations")
        all_rows = self._reservation_customer_rows(apply_filter=False)
        options = [{"value": "", "label": "All", "count": len(all_rows), "url": base_url}]
        for value, label in ClientSegment.choices:
            count = sum(1 for row in all_rows if row["profile"] and row["profile"].segment == value)
            options.append({"value": value, "label": label, "count": count, "url": f"{base_url}?segment={value}"})
        return options

    def _selected_segment(self):
        value = self.request.GET.get("segment", "")
        return value if value in ClientSegment.values else ""

    def _export_url(self):
        base_url = reverse("bookings:ops-reservations")
        selected_segment = self._selected_segment()
        if selected_segment:
            return f"{base_url}?segment={selected_segment}&format=csv"
        return f"{base_url}?format=csv"

    def _csv_response(self, rows):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="mladis-airbnb-customers.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "guest_name",
                "email",
                "phone",
                "contact_path",
                "listing",
                "airbnb_listing_id",
                "stay_dates",
                "guests",
                "rating",
                "feedback",
                "airbnb_thread_url",
                "marketing_consent_status",
                "client_segment",
                "source_email_subject",
                "updated_at",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row["name"],
                    row["email"],
                    row["phone"],
                    row["contact_path"],
                    row["listing"],
                    row["listing_id"],
                    row["stay_dates"],
                    row["guests"] or "",
                    row["rating"] or "",
                    row["feedback"],
                    row["thread_url"],
                    row["consent_status"],
                    row["segment"],
                    row["source_subject"],
                    row["updated_at"].isoformat(),
                ]
            )
        return response

    @staticmethod
    def _contact_path(email, phone, thread_url):
        if email:
            return "Email"
        if phone:
            return "Phone"
        if thread_url:
            return "Airbnb thread"
        return "Needs contact"


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsReservationsView(OpsReservationsView):
    template_name = "bookings/modern_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reservation_notice"] = " ".join(
            str(message) for message in messages.get_messages(self.request)
            if "reservation-created" in message.tags
        )
        return context


@method_decorator(never_cache, name="dispatch")
@method_decorator(ops_staff_required, name="dispatch")
class OpsReservationCreateView(FormView):
    template_name = "bookings/modern_dashboard.html"
    form_class = OpsReservationCreateForm

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("bookings.add_bookinginquiry"):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.request.user}

    def get_initial(self):
        initial = super().get_initial()
        item_id = self.request.GET.get("item", "")
        if item_id.isascii() and item_id.isdecimal() and len(item_id) <= 19:
            item = BookableItem.objects.filter(
                pk=int(item_id), is_active=True, category=BookingCategory.STAY,
            ).first()
            if item:
                initial["item"] = item.pk
        for field in ("check_in", "check_out"):
            value = self.request.GET.get(field, "")
            try:
                parsed = date.fromisoformat(value)
            except ValueError:
                continue
            if parsed.isoformat() == value:
                initial[field] = parsed
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reservation_entry"] = {
            **context["form"].entry_payload(),
            "submit_url": reverse("bookings:ops-reservation-create"),
            "cancel_url": reverse("bookings:ops-reservations"),
            "availability_url": reverse("bookings:public-stay-availability"),
        }
        return context

    def form_valid(self, form):
        try:
            inquiry = StaffReservationRequestService().create_from_form(form, self.request)
        except ValidationError as error:
            form.add_error(None, error)
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"{inquiry.request_key} created as a new request. No payment, deposit hold or guest notification was initiated.",
            extra_tags="reservation-created",
        )
        query = urlencode({"search": inquiry.request_key, "selected": f"direct-{inquiry.pk}"})
        return redirect(f"{reverse('bookings:ops-reservations')}?{query}")

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form), status=422)


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsDashboardView(TemplateView):
    template_name = "bookings/modern_dashboard.html"


@method_decorator(ops_staff_required, name="dispatch")
class OpsReservationsAPIView(View):
    def get(self, request):
        view = OpsReservationsView()
        view.setup(request)
        rows = view._reservation_customer_rows()
        all_rows = view._reservation_customer_rows(apply_filter=False)
        reservations = [
            OpsReservationProjection(row, index, request=request).to_payload()
            for index, row in enumerate(rows)
        ]
        direct_count = sum(1 for row in all_rows if row["record_type"] == "direct")
        airbnb_count = sum(1 for row in all_rows if row["record_type"] == "airbnb")
        return JsonResponse(
            {
                "summary_cards": [
                    *view._summary_cards(rows),
                    {
                        "label": "Direct",
                        "value": direct_count,
                        "caption": "Website requests.",
                    },
                    {
                        "label": "Imported",
                        "value": airbnb_count,
                        "caption": "Airbnb stays.",
                    },
                ],
                "segment_options": view._segment_options(rows),
                "selected_segment": view._selected_segment(),
                "export_url": view._export_url(),
                "legacy_url": reverse("bookings:ops-reservations"),
                "rows": [self._row_payload(request, row) for row in rows],
                "reservations": reservations,
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _row_payload(request, row):
        updated_at = row["updated_at"]
        return {
            "id": row["record"].pk,
            "record_type": row["record_type"],
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
            "contact_path": row["contact_path"],
            "listing": row["listing"],
            "listing_id": row["listing_id"],
            "stay_dates": row["stay_dates"],
            "guests": row["guests"] or "",
            "rating": str(row["rating"] or ""),
            "feedback": row["feedback"],
            "source_subject": row["source_subject"],
            "thread_url": row["thread_url"],
            "consent_status": row["consent_status"],
            "segment": row["segment"],
            "segment_value": row["segment_value"],
            "record_admin_url": request.build_absolute_uri(row["record_admin_url"]),
            "profile_admin_url": request.build_absolute_uri(row["profile_admin_url"]) if row["profile_admin_url"] else "",
            "feedback_admin_url": request.build_absolute_uri(row["feedback_admin_url"]) if row["feedback_admin_url"] else "",
            "updated_at": updated_at.isoformat() if updated_at else "",
        }


@method_decorator(ops_staff_required, name="dispatch")
class OpsReservationStatusAPIView(View):
    STATUS_MAP = {
        "new": BookingStatus.NEW,
        "reviewing": BookingStatus.REVIEWING,
        "quoted": BookingStatus.QUOTED,
        "confirmed": BookingStatus.CONFIRMED,
        "cancelled": BookingStatus.CANCELED,
        "canceled": BookingStatus.CANCELED,
        "declined": BookingStatus.DECLINED,
    }

    def post(self, request, pk):
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid JSON."}, status=400)

        if not isinstance(payload, dict):
            return JsonResponse({"error": "Expected a JSON object."}, status=400)
        next_status = self.STATUS_MAP.get(str(payload.get("status", "")).strip().lower())
        if not next_status:
            return JsonResponse({"error": "Unknown reservation status."}, status=400)

        reservation = get_object_or_404(BookingInquiry, pk=pk)
        if next_status == BookingStatus.QUOTED:
            return JsonResponse({"error": "Send a reviewed quote to mark this inquiry as quoted."}, status=409)
        try:
            reservation = OpsReservationStatusService().update(
                reservation, next_status, expected_status=payload.get("expected_status"),
            )
        except ValidationError as error:
            return JsonResponse(
                {"error": error.messages[0] if error.messages else str(error)},
                status=409,
            )

        view = OpsReservationsView()
        view.setup(request)
        rows = view._reservation_customer_rows(apply_filter=False)
        selected_row = next(
            (
                row
                for row in rows
                if row["record_type"] == "direct" and row["record"].pk == reservation.pk
            ),
            None,
        )
        normalized = OpsReservationProjection(selected_row, 0, request=request).to_payload() if selected_row else None
        return JsonResponse(
            {
                "ok": True,
                "status": reservation.get_status_display(),
                "reservation": normalized,
            }
        )


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class ModernOpsCustomersView(TemplateView):
    template_name = "bookings/modern_ops_customers.html"

    def render_to_response(self, context, **kwargs):
        response = super().render_to_response(context, **kwargs)
        if context.get("guest_google_client") and "editor" not in context:
            # Keep the user-initiated Google chooser connected to this staff page.
            response["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
        return response

    COUNTRY_FLAGS = {
        "DO": "🇩🇴",
        "US": "🇺🇸",
        "CA": "🇨🇦",
        "FR": "🇫🇷",
        "ES": "🇪🇸",
        "MX": "🇲🇽",
        "CO": "🇨🇴",
    }

    LANGUAGE_LABELS = {
        "EN": "English",
        "ES": "Spanish",
        "FR": "French",
    }

    def get(self, request, *args, **kwargs):
        if request.GET.get("export") == "csv":
            return self._export_csv(request)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_import"] = self.request.user.has_perms(ReviewedGuestImport.required)
        if ctx["can_import"]:
            # Only the public browser client ID. Mail access is not a login scope.
            ctx["guest_google_client"] = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
            ctx["guest_google_icon"] = {"id": "google"}
            from .gmail_pipeline import configured
            ctx["guest_pipeline"] = configured() and CalendarAnalytics.can_view_payouts(self.request.user)
        if self.request.GET.get("editor") == "airbnb":
            if not ctx["can_import"]:
                raise PermissionDenied
            ctx.update(importing=True, page_title="Load Airbnb guests", cancel_url=self._url_with(editor=""))
            return ctx
        if self.request.GET.get("editor") in {"add", "edit"}:
            if "editor" not in ctx:
                instance = self._editable_profile()
                initial = {}
                if not instance:
                    initial["source"] = "manual"
                    ref = self.request.GET.get("from_stay")
                    if ref:
                        virtual = next((g for g in GuestService().query_service.unique_guests()
                                        if not g.profile.pk and g.id == ref), None)
                        if not virtual:
                            raise Http404
                        initial.update(name=virtual.display_name, email=virtual.profile.email, phone=virtual.profile.phone)
                ctx["editor"] = OpsGuestForm(instance=instance, initial=initial)
            ctx.update(cancel_url=self._url_with(editor="", from_stay=""), page_title="Guest profile")
            return ctx
        guests, segments, options = GuestService().directory(self.request, self.request.GET)
        tab = self.request.GET.get("tab", "all")
        search = self.request.GET.get("search", "").strip()
        source = self.request.GET.get("source", "").strip()
        status = self.request.GET.get("status", "").strip()
        selected_id = (self.request.GET.get("customer") or self.request.GET.get("guest") or "").strip()
        page_size = self._positive_int(self.request.GET.get("page_size"), default=10, minimum=1, maximum=50)
        requested_page = self._positive_int(self.request.GET.get("page"), default=1, minimum=1, maximum=9999)
        total_results = len(guests)
        if selected_id:
            for index, guest in enumerate(guests):
                if selected_id == guest.id or selected_id in map(str, guest.profile_ids):
                    requested_page = index // page_size + 1
                    selected_id = guest.id
                    break
        page_count = max((total_results + page_size - 1) // page_size, 1)
        page = min(requested_page, page_count)
        start_index = (page - 1) * page_size
        visible = guests[start_index : start_index + page_size]
        selected = next((guest for guest in visible if guest.id == selected_id), None)
        selected_customer_id = selected.id if selected else ""
        rows = [self._table_row(guest.row_projection(), page, selected_customer_id) for guest in visible]
        detail = self._detail_payload(selected.to_payload()) if selected else None
        if selected:
            detail.update(
                edit_url=self._url_with(editor="edit", customer=selected.id, guest="") if selected.profile.pk else "",
                create_url=self._url_with(editor="add", from_stay=selected.id),
                message_block=GuestMessageService.unavailable_reason(selected),
                mobile_target=GuestMessageService.mobile_target(selected, self.request.user),
                draft=self.request.session.get(f"guest-draft:{selected.id}", ""),
                version=selected.profile.updated_at.isoformat() if selected.profile.pk else "",
            )
        pagination = self._pagination(page, page_size, total_results, selected_id="")
        ctx.update(
            {
                "page_title": "Guests",
                "page_heading": "Guests",
                "page_subtitle": "Manage guest relationships, profiles, travel details, and communication history.",
                "tab": tab,
                "search": search,
                "source": source,
                "status": status,
                "rows": rows,
                "detail": detail,
                "selected_customer_id": selected_customer_id,
                "total_results": total_results,
                "total_results_display": f"{total_results:,}",
                "page_count": page_count,
                "page_count_display": f"{page_count:,}",
                "pagination": pagination,
                "filter_options": options,
                "guest_tabs": [dict(option, url=self._url_with(tab=option["value"], page="", customer="", guest=""))
                               for option in segments],
                "export_url": self._url_with(export="csv", page="", customer="", guest="", selected=""),
                "site_settings": SiteSettings.current(),
            }
        )
        return ctx

    def _import_guests(self, request):
        context = self.get_context_data()
        intake = ReviewedGuestImport()
        salt = f"ops.guest-intake:{request.user.pk}"
        if request.POST.get("action") in {"pipeline", "status", "pipeline-preview"}:
            if not context.get("guest_pipeline"):
                raise PermissionDenied
            if request.POST["action"] != "pipeline-preview":
                return _gmail_refresh(request)
            from .gmail_pipeline import snapshot
            try:
                data, batch = snapshot()
                raw = json.dumps(batch["rows"])
                if batch["rows"]:
                    preview = intake.preview(raw)
                    token = {"pipeline": data["mined"], "digest": preview["digest"]}
                    context.update(records=raw, preview=preview, review=signing.dumps(token, salt=salt),
                                   gmail_scanned=len(batch["rows"]), gmail_skipped=0)
                else:
                    context["pipeline_empty"] = True
                return self.render_to_response(context)
            except (KeyError, ValueError, TypeError, OSError, ValidationError):
                context["import_error"] = "Gmail preview unavailable. No guests loaded."
                return self.render_to_response(context, status=422)
        if request.POST.get("action") == "gmail":
            data = None
            try:
                data = json.loads(request.POST["scan"])
                result = GuestMailbox().step(data, request.user.pk)
                if data["step"] != "finish":
                    return JsonResponse(result)
                preview = result["preview"]
                review = {"digest": preview["digest"], "checkpoint": result["checkpoint"]} if preview else None
                context.update(gmail_result=result, records=json.dumps(result["rows"]), preview=preview,
                               review=signing.dumps(review, salt=salt) if review else "")
                return self.render_to_response(context)
            except (KeyError, ValueError, TypeError, OSError, ValidationError, OperationalError) as error:
                message = error.messages[0] if isinstance(error, ValidationError) else "Checkpoint unavailable. No guests loaded."
                if isinstance(data, dict) and data.get("step") == "finish":
                    context["import_error"] = message
                    return self.render_to_response(context, status=422)
                return JsonResponse({"error": message}, status=409)
        try:
            raw = request.POST.get("records", "")
            upload = request.FILES.get("upload")
            if upload:
                if raw.strip() or upload.size > intake.max_bytes:
                    raise ValidationError("Use one file up to 1 MB or paste rows, not both.")
                raw = upload.read().decode("utf-8-sig")
            context["records"] = raw
            if request.POST.get("action") == "apply":
                expected = signing.loads(request.POST.get("review", ""), salt=salt, max_age=900)
                if isinstance(expected, dict) and "pipeline" in expected:
                    if not context.get("guest_pipeline"):
                        raise PermissionDenied
                    from .gmail_pipeline import snapshot
                    try:
                        data, batch = snapshot()
                        if data["mined"] != expected["pipeline"] or json.loads(raw) != batch["rows"]:
                            raise ValueError
                    except (KeyError, ValueError, TypeError, OSError):
                        raise ValidationError("Gmail changed. Reload the preview before importing.") from None
                    count = intake.apply(raw, expected["digest"])
                elif isinstance(expected, dict):
                    count = GuestMailbox().apply(request.user.pk, raw, expected)
                else:
                    count = intake.apply(raw, expected)
                messages.success(request, f"Loaded {count} Airbnb guest record(s).")
                return redirect(f"{request.path}?source=airbnb")
            preview = intake.preview(raw)
            scanned = request.POST.get("gmail_scanned", "")
            if scanned.isdecimal() and len(scanned) <= 4 and len(preview["rows"]) <= int(scanned) <= 1000:
                context.update(gmail_scanned=int(scanned), gmail_skipped=int(scanned) - len(preview["rows"]))
            context.update(preview=preview, review=signing.dumps(preview["digest"], salt=salt))
        except ValidationError as error:
            context["import_error"] = "; ".join(error.messages)
        except (UnicodeError, signing.BadSignature, IntegrityError, OperationalError):
            context["import_error"] = "Check the file and refresh the preview. No rows were applied."
        return self.render_to_response(context, status=422 if "import_error" in context else 200)

    def _editable_profile(self):
        adding = self.request.GET.get("editor") == "add"
        if not self.request.user.has_perm("bookings.add_customerprofile" if adding else "bookings.change_customerprofile"):
            raise PermissionDenied
        if adding:
            return None
        pk = self.request.GET.get("customer", "")
        if not pk.isdecimal():
            raise Http404
        return get_object_or_404(CustomerProfile, pk=pk)

    def post(self, request):
        if request.GET.get("editor") == "airbnb":
            return self._import_guests(request)
        if request.GET.get("editor") not in {"add", "edit"}:
            raise Http404
        instance = self._editable_profile()
        form = OpsGuestForm(request.POST, instance=instance)
        if form.is_valid():
            service = GuestService()
            try:
                with transaction.atomic():
                    if instance:
                        current = get_object_or_404(CustomerProfile.objects.select_for_update(), pk=instance.pk)
                        if current.updated_at.isoformat() != form.cleaned_data["version"]:
                            raise ValidationError("This guest changed. Reopen the profile before saving.")
                        guest = service.update_guest(current, form.cleaned_data, request.user, request)
                    else:
                        guest = service.create_guest(form.cleaned_data, request.user, request)
            except ValidationError as error:
                form.add_error(None, "; ".join(error.messages))
            else:
                messages.success(request, "Guest updated." if instance else "Guest added.")
                return redirect(f"{request.path}?customer={guest.id}#guest-details")
        return self.render_to_response(self.get_context_data(editor=form), status=422)

    def _export_csv(self, request):
        guests, _, _ = GuestService().directory(request, request.GET)
        selection = set(request.GET.getlist("selected"))
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="mladis-guests.csv"'
        writer = csv.writer(response)
        writer.writerow(["Guest", "Email", "Phone", "Source", "Past confirmed", "Paid invoices", "Status", "Updated"])
        for guest in guests:
            if selection and guest.id not in selection:
                continue
            row = guest.row_projection()
            cells = [row["name"], row["email"], row["phone"], row["source"], row["past_confirmed"],
                     row["paid_invoices"], row["segment"]["label"], row["last_contact_label"]]
            writer.writerow("'" + str(v) if str(v).lstrip().startswith(("=", "+", "-", "@")) else v for v in cells)
        return response

    def _table_row(self, row, page: int, selected_id: str) -> dict:
        country_code = (row.get("country_code") or "").upper()
        status = row["segment"]
        row_id = str(row["id"])
        return {
            "id": row_id,
            "name": row["name"],
            "email": row["email"],
            "phone": row["phone"],
            "avatar": row["initials"],
            "avatar_cls": status["value"],
            "country": row["country"],
            "country_flag": self.COUNTRY_FLAGS.get(country_code, ""),
            "channel": row["source"],
            "channel_cls": row["source_value"],
            "past_stays": row["past_confirmed"],
            "total_spend": row["paid_invoices"],
            "status": status["label"],
            "status_cls": status["value"],
            "last_contact_label": row["last_contact_label"],
            "contact_icon": "✉" if row["email"] else "☎" if row["phone"] else "",
            "toggle_url": self._url_with(customer="" if row_id == selected_id else row_id, guest="", page=page),
        }

    def _detail_payload(self, guest_payload) -> dict:
        identity = guest_payload["identity"]
        contact = guest_payload["contact"]
        row = guest_payload["row"]
        profile = guest_payload["profile"]
        country_code = (identity.get("country_code") or "").upper()
        messages_payload = guest_payload["messages"]["items"]
        stays = guest_payload["stays"]
        linked_reservations = [self._stay_detail_payload(stay) for stay in stays]
        upcoming = next((item for item in reversed(stays) if item.get("upcoming")), None)
        upcoming = self._stay_detail_payload(upcoming) if upcoming else None
        missing_rows = [
            {"label": self._missing_label(field), "button": "Review", "tone": "warning"}
            for field in guest_payload["missing_fields"]
        ]
        first_name = identity["name"].split()[0] if identity.get("name") else "Guest"
        return {
            "id": guest_payload["id"],
            "display_name": identity["name"],
            "first_name": first_name,
            "avatar": identity["initials"],
            "status_label": guest_payload["segment"]["label"],
            "status_cls": guest_payload["segment"]["value"],
            "country": identity["country"],
            "country_code": country_code,
            "country_flag": self.COUNTRY_FLAGS.get(country_code, ""),
            "email": contact["email"] or "No email captured",
            "phone": contact["phone"] or "No phone captured",
            "preferred_language_display": self.LANGUAGE_LABELS.get((identity.get("preferred_language") or "").upper(), (identity.get("preferred_language") or "en").upper()),
            "birthday": profile["birthday"] or "Not captured",
            "travel_style": profile["travel_style"] or "Not captured",
            "guest_since": profile["guest_since"] or "Not captured",
            "tags": [tag["label"] for tag in guest_payload["tags"]],
            "notes": profile["notes"],
            "documents": guest_payload["documents"],
            "payments": guest_payload["payments"]["items"],
            "deposits": guest_payload["deposits"]["items"],
            "activity": guest_payload["timeline"],
            "consent": row["marketing_consent"],
            "messages": [self._message_detail_payload(message, identity["initials"]) for message in messages_payload],
            "last_stays": [self._stay_detail_payload(stay) for stay in stays if stay.get("past")],
            "upcoming_stay": upcoming,
            "linked_reservations": linked_reservations,
            "missing_information_rows": missing_rows,
            "risk_badge": "Review" if missing_rows else "Complete",
            "risk_rows": [
                {"label": "Real guest source records only", "level": "success"},
                {"label": f"{row['past_stays']} linked reservation/stay record(s)", "level": "success"},
                {"label": "No synthetic guest rows in this workspace", "level": "success"},
            ],
            "suggested_reply": self._suggested_reply(first_name, upcoming),
        }

    @staticmethod
    def _message_detail_payload(message, initials: str) -> dict:
        return {
            "author": message.get("sender_label") or "Guest",
            "time": message.get("timestamp") or "",
            "body": message.get("body") or "",
            "is_agent": bool(message.get("from_staff")),
            "avatar": "ML" if message.get("from_staff") else initials,
            "read_state": message.get("status", "").title() if message.get("from_staff") else "",
        }

    @staticmethod
    def _stay_detail_payload(stay: dict) -> dict:
        status_value = stay.get("status_value") or "confirmed"
        return {
            "request_key": stay["reservation_key"],
            "label": stay["listing_name"],
            "date_range": stay["date_range"],
            "amount": stay["total"]["with_currency"] if stay["total"]["amount_cents"] else "Not recorded",
            "status": stay["status"],
            "status_cls": status_value,
            "url": stay.get("reservation_url") or "",
        }

    @staticmethod
    def _suggested_reply(first_name: str, upcoming: dict | None) -> str:
        if upcoming:
            return f"Hi {first_name}, we have your reservation for {upcoming['label']} on {upcoming['date_range']} on file. Let us know if you need any arrival support."
        return f"Hi {first_name}, we have your guest profile open and can help with your reservation details."

    @staticmethod
    def _missing_label(field: str) -> str:
        return {
            "contact.email": "Email missing",
            "contact.phone": "Phone missing",
            "marketing.consent_status": "Marketing consent not captured",
        }.get(field, field.replace(".", " ").title())

    @staticmethod
    def _positive_int(value, default: int, minimum: int, maximum: int) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            parsed = default
        return max(minimum, min(parsed, maximum))

    def _pagination(self, page: int, page_size: int, total_results: int, selected_id: str = "") -> dict:
        page_count = max((total_results + page_size - 1) // page_size, 1)
        start = ((page - 1) * page_size) + 1 if total_results else 0
        end = min(page * page_size, total_results)
        pages = []
        if page_count <= 7:
            page_numbers = list(range(1, page_count + 1))
        else:
            page_numbers = sorted({1, page_count, page - 1, page, page + 1} & set(range(1, page_count + 1)))
        previous = None
        for number in page_numbers:
            if previous is not None and number - previous > 1:
                pages.append({"ellipsis": True})
            pages.append({"number": number, "is_current": number == page, "url": self._url_with(page=number, customer=selected_id)})
            previous = number
        return {
            "page": page,
            "page_size": page_size,
            "total_pages": page_count,
            "total_results": total_results,
            "start": start,
            "end": end,
            "has_previous": page > 1,
            "has_next": page < page_count,
            "previous_url": self._url_with(page=page - 1, customer=selected_id) if page > 1 else "",
            "next_url": self._url_with(page=page + 1, customer=selected_id) if page < page_count else "",
            "pages": pages,
        }

    def _url_with(self, **overrides) -> str:
        params = self.request.GET.copy()
        for key, value in overrides.items():
            if value in ("", None):
                params.pop(key, None)
            else:
                params[key] = str(value)
        encoded = params.urlencode()
        return f"?{encoded}" if encoded else "?"


def _gmail_refresh(request):
    import subprocess
    from .gmail_pipeline import refresh
    try:
        return JsonResponse(refresh(request.POST["action"] == "pipeline"))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return JsonResponse({"error": "Gmail sync unavailable. Retry the load."}, status=409)


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class ModernOpsPaymentsView(TemplateView):
    template_name = "bookings/modern_ops_payments.html"

    def post(self, request):
        if request.GET.get("source") != "notices" or not CalendarAnalytics.can_view_payouts(request.user):
            raise PermissionDenied
        if request.POST.get("action") in {"pipeline", "status"}:
            return _gmail_refresh(request)
        from .payment_inbox import PayoutInbox
        try:
            data = json.loads(request.POST["scan"])
            return JsonResponse(PayoutInbox().scan(data["mailbox"], data.get("batch")))
        except (KeyError, ValueError, TypeError, OSError, AttributeError):
            return JsonResponse({"error": "Gmail checkpoint unavailable. Retry the load."}, status=409)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        payload = PaymentsTransactionsService().page_payload(
            selected_id=self.request.GET.get("transaction", "").strip(),
            filters=self.request.GET,
            page=self.request.GET.get("page", 1),
            page_size=self.request.GET.get("page_size", 10),
            request=self.request,
        )
        ctx.update(payload)
        ctx["site_settings"] = SiteSettings.current()
        ctx["can_import"] = self.request.user.has_perms(ReviewedGuestImport.required)
        ctx["page_sizes"] = sorted({10, 25, 50, 100, payload["pagination"]["page_size"]})
        ctx["can_view_payouts"] = CalendarAnalytics.can_view_payouts(self.request.user)
        if self.request.GET.get("source") == "notices":
            if not ctx["can_view_payouts"]:
                raise PermissionDenied
            from .payment_inbox import PayoutInbox
            try:
                from .gmail_pipeline import configured
                ctx["gmail_pipeline"] = configured()
                ctx["inbox"] = PayoutInbox().report()
                if ctx["inbox"]["worker_checked"]:
                    ctx["worker_timestamp"] = int(ctx["inbox"]["worker_checked"].timestamp())
                ctx["gmail_client"] = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
            except (OSError, ValueError, KeyError, TypeError):
                ctx["inbox"] = {"error": True}
            return ctx
        show_paid = self.request.GET.get("source") == "airbnb"
        if show_paid and not ctx["can_view_payouts"]:
            raise PermissionDenied
        if ctx["can_view_payouts"]:
            dates = {key: self.request.GET.get(key, "") for key in ("date_from", "date_to")}
            report = PaymentsTransactionsService().payout_report(
                self.request.user, self.request.GET if show_paid else dates
            )
            if not report:
                raise PermissionDenied
            if show_paid:
                ctx["payouts"] = report
            else:
                ctx["channel_summary"] = report
            ctx["channel_dates"] = urlencode({key: value for key, value in dates.items() if value})
        return ctx

    def render_to_response(self, context, **response_kwargs):
        if "statement" not in self.request.GET:
            response = super().render_to_response(context, **response_kwargs)
            if context.get("gmail_client"):
                response["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
            return response
        reference = self.request.GET["statement"]
        report = context.get("payouts", {})
        row = next((entry for entry in report.get("rows", []) if entry.get("reference") == reference), None)
        if not row:
            raise Http404
        response = render(self.request, "bookings/airbnb_settlement.html", {
            "row": row, "as_of": report["as_of"],
        })
        response["Content-Disposition"] = f'attachment; filename="MLADIS-settlement-{reference[:16]}.html"'
        return response


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsPaymentsAPIView(View):
    def get(self, request):
        payload = PaymentsTransactionsService().page_payload(
            selected_id=request.GET.get("transaction", "").strip(),
            filters=request.GET,
            page=request.GET.get("page", 1),
            page_size=request.GET.get("page_size", 10),
        )
        if payload["filter_error"]:
            return JsonResponse({"ok": False, "error": payload["filter_error"]}, status=400)
        return JsonResponse(
            {
                "summary_cards": payload["summary_cards"],
                "rows": payload["rows"],
                "detail": payload["detail"],
                "transactions": payload["payment_transactions"],
                "selected_transaction_id": payload["selected_transaction_id"],
                "total_results": payload["total_results"],
                "generated_at": payload["generated_at"].isoformat(),
                "date_range_label": payload["date_range_label"],
                "filters": payload["filters"],
                "filter_options": payload["filter_options"],
                "pagination": payload["pagination"],
                "source": payload["source"],
            }
        )


@method_decorator(ops_staff_required, name="dispatch")
class OpsPaymentTransactionActionAPIView(View):
    def post(self, request, transaction_key, action):
        if not request.user.has_perm("bookings.change_invoice"):
            raise PermissionDenied
        as_json = "application/json" in request.headers.get("accept", "")
        page = reverse("bookings:ops-payments")
        destination = request.POST.get("return_to", "")
        if not destination.startswith(page + "?"):
            destination = f"{page}?{urlencode({'transaction': transaction_key})}"
        try:
            if not as_json and request.POST.get("confirm") != action:
                raise ValidationError("Confirm the invoice action first.")
            result = PaymentsTransactionsService().action(transaction_key, action, request=request)
        except ValidationError as error:
            if as_json:
                return JsonResponse({"ok": False, "errors": OpsMaintenanceAPIView._validation_errors(error)}, status=400)
            messages.error(request, error.messages[0], extra_tags="payment")
        else:
            if as_json:
                return JsonResponse({"ok": True, "transaction": result.to_payload() if result else None})
            notice = "Invoice email accepted for delivery." if action == "send-invoice" else "Invoice marked paid. No funds moved."
            messages.success(request, notice, extra_tags="payment")
        return redirect(destination)


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsDepositsView(TemplateView):
    template_name = "bookings/modern_dashboard.html"


@method_decorator(ops_staff_required, name="dispatch")
class ModernOpsAgentView(TemplateView):
    template_name = "bookings/modern_ops_agent.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(AgentIntelligenceOperationsService().page_payload())
        ctx["site_settings"] = SiteSettings.current()
        return ctx


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class ModernOpsMaintenanceView(TemplateView):
    template_name = "bookings/modern_ops_maintenance.html"
    signing_salt = "ops.maintenance.workspace"

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.service = MaintenanceOperationsService(request.GET)

    def selected(self):
        if key := self.request.GET.get("work_order"):
            try:
                return get_object_or_404(self.service.orders(), pk=key)
            except ValidationError:
                raise Http404
        return None

    def get(self, request):
        self.history = WebsiteHistory() if request.user.has_perm("operations.view_operationsworkitem") else None
        if not self.history and (request.GET.get("section") == "website" or request.GET.get("feature")
                                 or request.GET.get("area")):
            raise PermissionDenied
        if "export" in request.GET:
            return self.export()
        event = self.selected()
        if "photo" in request.GET:
            if not event:
                raise Http404
            try:
                photo = get_object_or_404(event.photos, pk=request.GET["photo"])
                response = FileResponse(photo.image.open("rb"), content_type=photo.mime_type)
            except (ValidationError, FileNotFoundError, ValueError):
                raise Http404
            if photo.mime_type not in ("image/jpeg", "image/png", "image/webp"):
                response["Content-Disposition"] = "attachment"
            response["X-Content-Type-Options"] = "nosniff"
            response["Content-Security-Policy"] = "default-src 'none'; sandbox"
            return response
        if "report" in request.GET:
            if not event:
                raise Http404
            detail = self.service.detail(event)
            if not detail["report"]["ready"]:
                return HttpResponse("A picture and work description are required.", status=409)
            return self.render_to_response({"detail": detail, "report_mode": True, "site_settings": SiteSettings.current()})
        if "editor" in request.GET:
            return self.editor(event)
        try:
            context = self.service.page_payload(event, self.history, request.GET.get("feature"))
        except ValidationError as exc:
            raise Http404 from exc
        if request.GET.get("panel") == "1":
            if not context["detail"]:
                raise Http404
            return render(request, "bookings/maintenance_order_detail.html", context)
        return self.render_to_response({**context, "site_settings": SiteSettings.current()})

    def post(self, request):
        return self.editor(self.selected())

    def editor(self, event):
        request = self.request
        action = "change" if event else "add"
        if not request.user.has_perm(f"bookings.{action}_maintenanceevent"):
            raise PermissionDenied
        if request.GET.get("editor") != ("edit" if event else "new"):
            raise Http404
        if event and request.method == "POST" and request.GET.get("preview"):
            try:
                result = self.service.preview_saved(event)
            except ValidationError as error:
                return JsonResponse({"error": " ".join(error.messages)}, status=400)
            except Exception:
                return JsonResponse({"error": "Description unavailable. Enter work notes manually."}, status=502)
            return JsonResponse({"description": result.description})
        initial = {"priority": self.service.priorities([event]).get(str(event.pk), "")} if event else {
            "item": request.GET.get("item"), "status": MaintenanceStatus.DRAFT,
        }
        posting = request.method == "POST"
        if posting:
            try:
                claim = signing.loads(request.POST.get("version", ""), salt=self.signing_salt, max_age=86400)
            except signing.BadSignature:
                return HttpResponse("Editor expired. Reopen the work order.", status=409)
            if claim[:2] != [request.user.pk, action]:
                raise PermissionDenied
            if not event and MaintenanceEvent.objects.filter(pk=claim[2]).exists():
                return redirect(self.service.url(work_order=claim[2]) + "#order-detail")
        instance = event or MaintenanceEvent(pk=claim[2] if posting else uuid4())
        initial["version"] = signing.dumps([request.user.pk, action, str(instance.pk),
                                             event.updated_at.isoformat() if event else ""], salt=self.signing_salt)
        with timezone.override(self.service.ZONE):
            form = WorkOrderForm(request.POST if posting else None, request.FILES if posting else None,
                                 instance=instance, initial=initial)
            status = 200
            if posting:
                status = 422
                if event and claim[2:] != [str(event.pk), event.updated_at.isoformat()]:
                    form.add_error(None, "This work order changed. Reopen it to see the latest version.")
                    status = 409
                elif form.is_valid():
                    try:
                        saved = self.service.save_order(form, request)
                    except ValidationError as error:
                        form.add_error(None, error)
                    except (IntegrityError, OperationalError):
                        form.add_error(None, "Could not save. Reopen the work order and check the latest version.")
                        status = 409
                    else:
                        return redirect(self.service.url(work_order=saved.pk) + "#order-detail")
            return render(request, self.template_name, {
                "form": form, "editing": event, "site_settings": SiteSettings.current(),
                "back_url": self.service.url(work_order=event.pk) + "#order-detail" if event else self.service.url(),
            }, status=status)

    def export(self):
        events = self.service.group(self.service.filtered())
        chosen = set(self.request.GET.getlist("chosen"))
        if chosen:
            try:
                events = events.filter(pk__in=[v for v in chosen if not v.startswith("feature:")])
            except ValidationError:
                raise Http404
        priorities = self.service.priorities(events)
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="maintenance.csv"'
        writer = csv.writer(response)

        def write(cells):
            writer.writerow(["'" + cell if cell.lstrip().startswith(("=", "+", "-", "@")) else cell for cell in cells])

        writer.writerow(["ID", "Work order", "Title", "Property", "Reservation", "Assigned to", "Priority",
                         "Type", "Cost", "Currency", "Reported", "Status", "Payment", "Manual hours low",
                         "Manual hours high", "Assumed USD/hour", "Estimated USD low", "Estimated USD high"])
        for event in events:
            order = self.service.project(event, priorities.get(str(event.pk)))
            cells = [str(event.pk), order.number, order.title, order.property_name, order.reservation_key,
                     order.assignee_name, order.priority, event.get_work_type_display(), str(event.cost_amount),
                     event.cost_currency, event.reported_at.isoformat(), order.status, event.get_payment_status_display()]
            write(cells + [""] * 5)
        if self.history:
            tab = self.service.filters.get("tab", "all")
            for feature in self.history.matching(self.service.filters, self.service.now.date()):
                row = self.service.feature_row(feature)
                if tab not in feature["groups"] or (chosen and row["id"] not in chosen):
                    continue
                low, high, rate = feature["low"], feature["high"], self.history.rate
                write([feature["data"]["feature_id"], row["work_order_id"], row["title"], "", "",
                       row["assigned_to"], row["priority"], "Website", "", "", feature["data"]["updated_at"],
                       row["status"], "", str(low), str(high), str(rate), str(low * rate), str(high * rate)])
        return response


@method_decorator(ops_staff_required, name="dispatch")
class OpsMaintenanceAPIView(View):
    def get(self, request):
        events = (
            MaintenanceEvent.objects.select_related("item", "booking", "created_by", "approved_by")
            .prefetch_related("photos")
            .order_by("-reported_at", "-created_at")
        )
        rows = [self._event_payload(request, event) for event in events]
        totals = {}
        for event in events:
            totals[event.cost_currency] = totals.get(event.cost_currency, Decimal(0)) + event.cost_amount
        total_cost = " / ".join(f"{key} {value:,.2f}" for key, value in sorted(totals.items())) or "0.00"
        tax_ready = sum(1 for event in events if event.is_tax_ready)
        reservations = BookingInquiry.objects.select_related("item").order_by("-check_in", "-created_at")[:300]
        open_statuses = MaintenanceOperationsService.OPEN_STATUSES
        recent = timezone.now() - timedelta(days=30)
        return JsonResponse(
            {
                "summary_cards": [
                    self._metric("Events", events.count(), "Maintenance records."),
                    self._metric("Open", events.filter(status__in=open_statuses).count(), "Needs action."),
                    self._metric("Tax-ready", tax_ready, "Documented."),
                    self._metric("Photos", sum(event.photo_count for event in events), "Evidence files."),
                    self._metric("30 days", events.filter(reported_at__gte=recent).count(), "Recent work."),
                    self._metric("Total cost", total_cost, "All records."),
                ],
                "work_type_options": self._choice_options(MaintenanceWorkType.choices, rows, "work_type"),
                "status_options": self._choice_options(MaintenanceStatus.choices, rows, "status"),
                "payment_status_options": self._choice_options(MaintenancePaymentStatus.choices, rows, "payment_status"),
                "stays": [self._stay_payload(stay) for stay in BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY).order_by("name")],
                "reservations": [self._booking_payload(booking) for booking in reservations],
                "rows": rows,
                "admin_url": reverse("admin:bookings_maintenanceevent_changelist"),
                "add_admin_url": reverse("admin:bookings_maintenanceevent_add"),
                "generated_at": timezone.now().isoformat(),
            }
        )

    def post(self, request):
        try:
            event = MaintenanceService().create_event(
                user=request.user,
                data=request.POST,
                files=request.FILES,
                request=request,
            )
        except ValidationError as error:
            return JsonResponse({"errors": self._validation_errors(error)}, status=400)
        except Exception as error:
            return JsonResponse({"error": str(error) or "Could not create maintenance event."}, status=400)

        event = (
            MaintenanceEvent.objects.select_related("item", "booking", "created_by", "approved_by")
            .prefetch_related("photos")
            .get(pk=event.pk)
        )
        return JsonResponse(
            {
                "ok": True,
                "message": "Maintenance event saved.",
                "event": self._event_payload(request, event),
            },
            status=201,
        )

    @staticmethod
    def _metric(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    @staticmethod
    def _stay_payload(stay):
        return {
            "id": stay.pk,
            "name": stay.business_display_name,
            "slug": stay.slug,
            "subtitle": stay.short_description,
            "max_guests": stay.max_guests or 0,
        }

    @staticmethod
    def _booking_payload(booking):
        item_name = booking.item.business_display_name if booking.item else "Unassigned stay"
        date_range = f"{booking.check_in:%b %-d, %Y} to {booking.check_out:%b %-d, %Y}"
        return {
            "id": booking.pk,
            "request_key": booking.request_key,
            "label": f"{booking.request_key} · {booking.guest_name} · {item_name}",
            "guest_name": booking.guest_name,
            "item_id": booking.item_id,
            "item_name": item_name,
            "check_in": booking.check_in.isoformat() if booking.check_in else "",
            "check_out": booking.check_out.isoformat() if booking.check_out else "",
            "date_range": date_range,
            "guests": booking.guests or 0,
            "status": booking.status,
            "status_label": booking.get_status_display(),
            "display_total": booking.display_total,
            "admin_url": reverse("admin:bookings_bookinginquiry_change", args=[booking.pk]),
        }

    @staticmethod
    def _choice_options(choices, rows, field):
        counts = {}
        for row in rows:
            value = row.get(field, "")
            counts[value] = counts.get(value, 0) + 1
        return [
            {"value": "", "label": "All", "count": len(rows)},
            *[
                {"value": value, "label": label, "count": counts.get(value, 0)}
                for value, label in choices
            ],
        ]

    def _event_payload(self, request, event):
        photos = list(event.photos.all())
        cover = next((photo for photo in photos if photo.is_cover), photos[0] if photos else None)
        booking = event.booking
        return {
            "id": str(event.pk),
            "title": event.title,
            "item_id": event.item_id,
            "item_name": event.item.business_display_name if event.item else "",
            "booking_id": event.booking_id,
            "booking_request_key": booking.request_key if booking else "",
            "booking_label": f"{booking.guest_name} · {booking.check_in:%b %-d} to {booking.check_out:%b %-d}" if booking else "",
            "booking_guest_name": booking.guest_name if booking else "",
            "booking_date_range": f"{booking.check_in:%Y-%m-%d} to {booking.check_out:%Y-%m-%d}" if booking else "",
            "booking_admin_url": request.build_absolute_uri(reverse("admin:bookings_bookinginquiry_change", args=[booking.pk])) if booking else "",
            "work_type": event.work_type,
            "work_type_label": event.get_work_type_display(),
            "status": event.status,
            "status_label": event.get_status_display(),
            "payment_status": event.payment_status,
            "payment_status_label": event.get_payment_status_display(),
            "display_cost": event.display_cost,
            "cost_amount": str(event.cost_amount),
            "cost_currency": event.cost_currency,
            "reported_at": event.reported_at.isoformat() if event.reported_at else "",
            "reported_label": self._date_label(event.reported_at),
            "started_at": event.started_at.isoformat() if event.started_at else "",
            "completed_at": event.completed_at.isoformat() if event.completed_at else "",
            "duration_minutes": event.duration_minutes,
            "vendor_name": event.vendor_name,
            "vendor_contact": event.vendor_contact,
            "invoice_number": event.invoice_number,
            "proof_of_payment_ref": event.proof_of_payment_ref,
            "tax_category_code": event.tax_category_code,
            "description": event.description,
            "ai_description": event.ai_description,
            "ai_description_generated_at": event.ai_description_generated_at.isoformat()
            if event.ai_description_generated_at
            else "",
            "ai_description_model": event.ai_description_model,
            "ai_description_metadata": event.ai_description_metadata,
            "use_ai_description": event.use_ai_description,
            "admin_notes": event.admin_notes,
            "photo_count": len(photos),
            "first_photo_url": request.build_absolute_uri(cover.image_url) if cover and cover.image_url else "",
            "is_tax_ready": event.is_tax_ready,
            "created_by": event.created_by.get_full_name() or event.created_by.get_username(),
            "admin_url": request.build_absolute_uri(reverse("admin:bookings_maintenanceevent_change", args=[event.pk])),
            "agent_payload_url": request.build_absolute_uri(reverse("bookings:ops-maintenance-agent-payload-api", args=[event.pk])),
            "ai_description_url": request.build_absolute_uri(reverse("bookings:ops-maintenance-ai-description-api", args=[event.pk])),
            "photos": [self._photo_payload(request, photo) for photo in photos],
            "created_at": event.created_at.isoformat() if event.created_at else "",
            "updated_at": event.updated_at.isoformat() if event.updated_at else "",
        }

    @staticmethod
    def _date_label(value):
        return value.strftime("%b %-d, %Y") if value else ""

    @staticmethod
    def _photo_payload(request, photo):
        return {
            "id": str(photo.pk),
            "url": request.build_absolute_uri(photo.image_url) if photo.image_url else "",
            "caption": photo.caption,
            "sort_order": photo.sort_order,
            "is_cover": photo.is_cover,
            "mime_type": photo.mime_type,
            "file_size_bytes": photo.file_size_bytes,
            "checksum_sha256": photo.checksum_sha256,
            "uploaded_at": photo.uploaded_at.isoformat() if photo.uploaded_at else "",
        }

    @staticmethod
    def _validation_errors(error):
        if hasattr(error, "message_dict"):
            return {field: [str(item) for item in messages] for field, messages in error.message_dict.items()}
        return {"__all__": [str(message) for message in getattr(error, "messages", [str(error)])]}


@method_decorator(ops_staff_required, name="dispatch")
class OpsMaintenanceAgentPayloadAPIView(View):
    def get(self, request, pk):
        event = get_object_or_404(
            MaintenanceEvent.objects.select_related("item", "booking", "created_by", "approved_by").prefetch_related("photos"),
            pk=pk,
        )
        return JsonResponse(MaintenanceService().agent_payload(event))


@method_decorator(ops_staff_required, name="dispatch")
class OpsMaintenanceAIDescriptionAPIView(View):
    def post(self, request, pk):
        event = get_object_or_404(
            MaintenanceEvent.objects.select_related("item", "booking", "created_by", "approved_by").prefetch_related("photos"),
            pk=pk,
        )
        try:
            event = MaintenanceService().generate_ai_description(event, request=request)
        except ValidationError as error:
            return JsonResponse({"errors": OpsMaintenanceAPIView._validation_errors(error)}, status=400)
        except Exception as error:
            return JsonResponse({"error": str(error) or "Could not generate maintenance description."}, status=502)

        event = (
            MaintenanceEvent.objects.select_related("item", "booking", "created_by", "approved_by")
            .prefetch_related("photos")
            .get(pk=event.pk)
        )
        return JsonResponse(
            {
                "ok": True,
                "message": "AI work description generated.",
                "event": OpsMaintenanceAPIView()._event_payload(request, event),
            }
        )


@method_decorator(ops_staff_required, name="dispatch")
class OpsMaintenanceDraftAIDescriptionAPIView(View):
    def post(self, request):
        try:
            result = MaintenanceService().preview_ai_description(data=request.POST, files=request.FILES)
        except ValidationError as error:
            return JsonResponse({"errors": OpsMaintenanceAPIView._validation_errors(error)}, status=400)
        except Exception as error:
            return JsonResponse({"error": str(error) or "Could not generate maintenance description."}, status=502)

        return JsonResponse(
            {
                "ok": True,
                "message": "AI work description generated.",
                "description": result.description,
                "observations": result.observations,
                "confidence": result.confidence,
                "model": result.model,
            }
        )


@method_decorator(ops_staff_required, name="dispatch")
class OpsCustomersAPIView(View):
    def get(self, request):
        return JsonResponse(GuestService().workspace_payload(request=request, filters=request.GET))

    @staticmethod
    def _metric(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    def _customer_payload(self, request, profile):
        last_direct = profile.booking_inquiries.order_by("-check_in", "-updated_at").first()
        last_airbnb = profile.airbnb_guest_records.order_by("-check_in", "-updated_at").first()
        last_stay = self._latest_stay(last_direct, last_airbnb)
        return {
            "id": profile.pk,
            "name": profile.name or profile.email or f"Customer {profile.pk}",
            "email": profile.email,
            "phone": profile.phone,
            "segment": profile.get_segment_display(),
            "segment_value": profile.segment,
            "source": profile.get_source_display(),
            "marketing_consent": profile.get_marketing_consent_status_display(),
            "can_receive_promotions": profile.can_receive_promotions,
            "direct_reservations": profile.direct_reservations,
            "airbnb_reservations": profile.airbnb_reservations,
            "feedback_count": profile.feedback_total,
            "invoice_count": profile.invoice_total,
            "last_stay": last_stay["label"],
            "last_stay_sort": last_stay["sort"],
            "notes": profile.notes[:180],
            "admin_url": request.build_absolute_uri(reverse("admin:bookings_customerprofile_change", args=[profile.pk])),
            "updated_at": profile.updated_at.isoformat(),
        }

    @staticmethod
    def _latest_stay(last_direct, last_airbnb):
        candidates = []
        if last_direct:
            label = last_direct.item.name if last_direct.item else "Direct MLADIS reservation"
            date_label = f"{last_direct.check_in} to {last_direct.check_out}" if last_direct.check_in and last_direct.check_out else ""
            candidates.append((last_direct.check_in or date.min, f"{label} · {date_label}".strip(" ·")))
        if last_airbnb:
            label = last_airbnb.listing_title or (last_airbnb.item.name if last_airbnb.item else "Airbnb stay")
            candidates.append((last_airbnb.check_in or date.min, f"{label} · {last_airbnb.stay_dates}".strip(" ·")))
        if not candidates:
            return {"label": "No stay linked yet", "sort": ""}
        sort_date, label = max(candidates, key=lambda item: item[0])
        return {"label": label, "sort": sort_date.isoformat() if sort_date else ""}


def _guest_json_payload(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError as error:
        raise ValidationError("Invalid JSON payload.") from error


def _guest_validation_response(error, status=400):
    return JsonResponse({"ok": False, "errors": OpsMaintenanceAPIView._validation_errors(error)}, status=status)


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestsAPIView(View):
    service_class = GuestService

    def get(self, request):
        return JsonResponse(self.service_class().workspace_payload(request=request, filters=request.GET))

    def post(self, request):
        try:
            if not request.user.has_perm("bookings.add_customerprofile"):
                raise PermissionDenied
            guest = self.service_class().create_guest(_guest_json_payload(request), actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "guest": guest.to_payload()}, status=201)


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestDetailAPIView(View):
    service_class = GuestService

    def get(self, request, pk):
        get_object_or_404(CustomerProfile, pk=pk)
        guest = self.service_class().get_guest(pk, request=request)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})

    def patch(self, request, pk):
        profile = get_object_or_404(CustomerProfile, pk=pk)
        try:
            if not request.user.has_perm("bookings.change_customerprofile"):
                raise PermissionDenied
            guest = self.service_class().update_guest(profile, _guest_json_payload(request), actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestMergeAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        primary = get_object_or_404(CustomerProfile, pk=pk)
        try:
            payload = _guest_json_payload(request)
            duplicate = get_object_or_404(CustomerProfile, pk=payload.get("duplicate_guest_id") or payload.get("source_guest_id"))
            guest = self.service_class().merge_guests(primary, duplicate, actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestTagsAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        if not request.user.has_perm("bookings.change_customerprofile"):
            raise PermissionDenied
        profile = get_object_or_404(CustomerProfile, pk=pk)
        try:
            payload = _guest_json_payload(request)
            guest = self.service_class().add_tag(profile, payload.get("tag") or payload.get("label") or "", actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestTagDetailAPIView(View):
    service_class = GuestService

    def delete(self, request, pk, slug):
        if not request.user.has_perm("bookings.change_customerprofile"):
            raise PermissionDenied
        profile = get_object_or_404(CustomerProfile, pk=pk)
        guest = self.service_class().remove_tag(profile, slug, actor=request.user, request=request)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestPreferencesAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        profile = get_object_or_404(CustomerProfile, pk=pk)
        try:
            preference = self.service_class().record_preference(profile, _guest_json_payload(request), actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "preference": preference})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestMessagesAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        profile = get_object_or_404(CustomerProfile, pk=pk)
        try:
            message = self.service_class().message_service.send_message(profile, _guest_json_payload(request), actor=request.user, request=request)
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "message": message})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestMarketingConsentRequestAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        profile = get_object_or_404(CustomerProfile, pk=pk)
        guest = self.service_class().request_marketing_consent(profile, actor=request.user, request=request)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestMarketingConsentUpdateAPIView(View):
    service_class = GuestService

    def post(self, request, pk):
        profile = get_object_or_404(CustomerProfile, pk=pk)
        try:
            payload = _guest_json_payload(request)
            guest = self.service_class().update_marketing_consent(
                profile,
                payload.get("status") or "",
                source=payload.get("source") or "staff",
                actor=request.user,
                request=request,
            )
        except ValidationError as error:
            return _guest_validation_response(error)
        return JsonResponse({"ok": True, "guest": guest.to_payload()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestReservationsAPIView(View):
    service_class = GuestService

    def get(self, request, pk):
        guest = self.service_class().get_guest(pk, request=request)
        return JsonResponse({"ok": True, "reservations": guest.stays_projection()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestPaymentsAPIView(View):
    service_class = GuestService

    def get(self, request, pk):
        guest = self.service_class().get_guest(pk, request=request)
        return JsonResponse({"ok": True, "payments": guest.payments_projection()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestDepositsAPIView(View):
    service_class = GuestService

    def get(self, request, pk):
        guest = self.service_class().get_guest(pk, request=request)
        return JsonResponse({"ok": True, "deposits": guest.deposits_projection()})


@method_decorator(ops_staff_required, name="dispatch")
class OpsGuestTimelineAPIView(View):
    service_class = GuestService

    def get(self, request, pk):
        guest = self.service_class().get_guest(pk, request=request)
        return JsonResponse({"ok": True, "timeline": guest.activity_projection()})


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsDepositsAPIView(View):
    def get(self, request):
        return JsonResponse(DepositHoldOperationsService().snapshot_payload(request))

@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsDepositHoldActionAPIView(View):
    def post(self, request, hold_key, action):
        service = DepositHoldOperationsService()
        try:
            hold = service.apply_action(hold_key, action, request.user, _guest_json_payload(request), request)
        except ValidationError as error:
            return JsonResponse({"ok": False, "error": error.messages[0]}, status=400)
        except (OperationalError, PayPalAPIError, stripe.StripeError, ValueError, OSError, requests.RequestException):
            return JsonResponse({"ok": False, "error": "Outcome uncertain. Refresh and verify before retrying."}, status=409)
        return JsonResponse(
            {
                "ok": True,
                "hold": hold.to_row_payload(request),
                "snapshot": service.snapshot_payload(request),
            }
        )


@method_decorator(ops_staff_required, name="dispatch")
class OpsAgentAPIView(View):
    def get(self, request):
        conversations = AgentIntelligenceOperationsService.conversations()
        faqs = AgentFAQ.objects.select_related("item").order_by("-priority", "category", "question")
        counts = AgentIntelligenceOperationsService.counts(conversations)
        coverage = f'{round(100 * counts["faq"] / counts["total"])}%' if counts["total"] else "N/A"
        topic_rows = list(
            conversations.values("question_topic")
            .annotate(total=Count("id"))
            .order_by("-total", "question_topic")[:12]
        )
        max_topic_total = max([row["total"] for row in topic_rows] or [0])
        return JsonResponse(
            {
                "summary_cards": [
                    self._metric("Conversations", counts["total"], "Website chats."),
                    self._metric("FAQ coverage", coverage, "FAQ-first answers."),
                    self._metric("OpenAI assists", counts["model"], "Model-routed."),
                    self._metric("Fallback/guardrail", counts["held"], "Needs review."),
                    self._metric("Active FAQs", faqs.filter(is_active=True).count(), "Live answers."),
                    self._metric("Inactive FAQs", faqs.filter(is_active=False).count(), "Draft or disabled answers."),
                ],
                "topics": [
                    {
                        "label": (row["question_topic"] or "general").replace("_", " ").title(),
                        "value": row["question_topic"] or "general",
                        "total": row["total"],
                        "width": int((row["total"] / max_topic_total) * 100) if max_topic_total else 0,
                    }
                    for row in topic_rows
                ],
                "conversations": [self._conversation_payload(request, row) for row in conversations[:30]],
                "faqs": [self._faq_payload(request, row) for row in faqs[:80]],
                "faq_admin_url": reverse("admin:bookings_agentfaq_changelist"),
                "conversation_admin_url": reverse("admin:bookings_agentconversation_changelist"),
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _metric(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    _mode = staticmethod(AgentIntelligenceOperationsService.mode)

    def _conversation_payload(self, request, row):
        return {
            "id": row.pk,
            "topic": row.question_topic or "general",
            "mode": self._mode(row),
            "item": row.item.name if row.item else "General MLADIS",
            "visitor": row.visitor_name or row.visitor_email or "Website visitor",
            "last_question": row.last_user_message[:220],
            "last_reply": row.last_agent_reply[:220],
            "language": row.language,
            "admin_url": request.build_absolute_uri(reverse("admin:bookings_agentconversation_change", args=[row.pk])),
            "updated_at": row.updated_at.isoformat(),
        }

    @staticmethod
    def _faq_payload(request, row):
        return {
            "id": row.pk,
            "question": row.question,
            "answer": row.answer[:260],
            "category": row.get_category_display(),
            "keywords": row.keywords,
            "item": row.item.name if row.item else "All stays",
            "language": row.language,
            "min_score": str(row.min_score),
            "priority": row.priority,
            "is_active": row.is_active,
            "admin_url": request.build_absolute_uri(reverse("admin:bookings_agentfaq_change", args=[row.pk])),
            "updated_at": row.updated_at.isoformat(),
        }


@method_decorator(ops_staff_required, name="dispatch")
class OpsAdminAPIView(View):
    def get(self, request):
        User = get_user_model()
        users = list(User.objects.order_by("-is_superuser", "-is_staff", "username")[:100])
        access_records = {
            access.email.lower(): access
            for access in AdminAccess.objects.order_by("email")
            if access.email
        }
        rows = [self._user_payload(request, user, access_records.get((user.email or "").lower())) for user in users]
        role_counts = {
            "owner": sum(1 for row in rows if row["role_value"] == "owner"),
            "staff": sum(1 for row in rows if row["role_value"] == "staff"),
            "active": sum(1 for row in rows if row["status_value"] == "active"),
            "invited": sum(1 for row in rows if row["access_status_value"] == "invited"),
        }
        return JsonResponse(
            {
                "summary_cards": [
                    self._metric("Admin users", len(rows), "Django accounts."),
                    self._metric("Staff", role_counts["staff"] + role_counts["owner"], "Can enter ops."),
                    self._metric("Owners", role_counts["owner"], "Superuser access."),
                    self._metric("Active", role_counts["active"], "Enabled accounts."),
                    self._metric("Access records", AdminAccess.objects.count(), "Provisioning rules."),
                    self._metric("Invited", role_counts["invited"], "Access waiting on account."),
                ],
                "role_options": [
                    {"value": "", "label": "All", "count": len(rows)},
                    {"value": "owner", "label": "Owners", "count": role_counts["owner"]},
                    {"value": "staff", "label": "Staff", "count": role_counts["staff"]},
                    {"value": "guest", "label": "Guests", "count": sum(1 for row in rows if row["role_value"] == "guest")},
                    {"value": "inactive", "label": "Inactive", "count": sum(1 for row in rows if row["status_value"] == "inactive")},
                ],
                "rows": rows,
                "admin_url": reverse("admin:auth_user_changelist"),
                "access_admin_url": reverse("admin:bookings_adminaccess_changelist"),
                "transaction_documents": TransactionDocumentService().latest_for_admin(request),
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _metric(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    def _user_payload(self, request, user, access):
        role_value = "owner" if user.is_superuser else "staff" if user.is_staff else "guest"
        role_label = "Owner" if role_value == "owner" else "Staff" if role_value == "staff" else "Guest"
        access_active = bool(access and access.is_active)
        access_status_value = "protected" if user.is_staff and access_active else "invited" if access_active else "standard"
        access_status = "Protected" if access_status_value == "protected" else "Invited" if access_status_value == "invited" else "Standard"
        full_name = user.get_full_name().strip()
        display_name = full_name or user.username or user.email or f"User {user.pk}"
        return {
            "id": user.pk,
            "name": display_name,
            "username": user.username,
            "email": user.email,
            "phone": access.phone if access else "",
            "role": role_label,
            "role_value": role_value,
            "status": "Active" if user.is_active else "Inactive",
            "status_value": "active" if user.is_active else "inactive",
            "access_status": access_status,
            "access_status_value": access_status_value,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
            "last_login": self._date_label(user.last_login),
            "joined": self._date_label(user.date_joined),
            "notes": (access.notes if access else "")[:220],
            "admin_url": request.build_absolute_uri(reverse("admin:auth_user_change", args=[user.pk])),
            "access_admin_url": request.build_absolute_uri(reverse("admin:bookings_adminaccess_change", args=[access.pk])) if access else reverse("admin:bookings_adminaccess_add"),
        }

    @staticmethod
    def _date_label(value):
        return timezone.localtime(value).strftime("%b %-d, %Y %-I:%M %p") if value else "Never"


@method_decorator(ops_staff_required, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class OpsSettingsAPIView(View):
    permission = "bookings.change_sitesettings"

    def post(self, request):
        from .finance_settings import DepositDefaultsForm

        if not request.user.has_perm(self.permission):
            return JsonResponse({"error": "Site settings permission required."}, status=403)
        if request.content_type == "multipart/form-data":
            form = BrandForm(request.POST, request.FILES)
            if set(request.POST) - form.fields.keys() or set(request.FILES) - set(form.assets):
                return JsonResponse({"error": "Unexpected branding fields."}, status=400)
            if not form.is_valid():
                return JsonResponse({"error": str(next(iter(form.errors.values()))[0])}, status=400)
            if form.cleaned_data["revision"] != SiteSettings.current().updated_at.isoformat():
                return JsonResponse({"error": "Settings changed. Reload before saving."}, status=409)
            try:
                SiteBrand.save(request.user, form.cleaned_data)
            except BrandConflict:
                return JsonResponse({"error": "Branding changed. Reload before saving."}, status=409)
            return self.get(request)
        try:
            payload = json.loads(request.body)
        except (ValueError, UnicodeError):
            payload = None
        if isinstance(payload, dict) and payload.get("section") == "finance":
            if not DepositDefaultsForm.editable(request.user):
                return JsonResponse({"error": "Deposit permission required."}, status=403)
            form = DepositDefaultsForm(payload)
            if (set(payload) != {"section", *form.fields} or not all(isinstance(v, str) for v in payload.values())
                    or not form.is_valid()):
                return JsonResponse({"error": "Enter a positive amount with up to two decimal places."}, status=400)
            if not form.save(request.user, SiteSettings.current()):
                return JsonResponse({"error": "Settings changed. Reload before saving."}, status=409)
            return self.get(request)
        form_class = BusinessProfileForm
        if isinstance(payload, dict) and payload.get("section") == "agent":
            payload.pop("section")
            form_class = AgentSettingsForm
        elif isinstance(payload, dict) and payload.get("section") == "documents":
            payload.pop("section")
            form_class = GuestDocumentsForm
        elif isinstance(payload, dict) and payload.get("section") in ("booking", "notifications"):
            form_class = BookingDefaultsForm if payload.pop("section") == "booking" else NotificationDefaultsForm
            if payload.get("request_notifications_email") not in ("true", "false"):
                return JsonResponse({"error": "Select an email preference."}, status=400)
        fields = form_class.Meta.fields
        if (not isinstance(payload, dict) or set(payload) != {"revision", *fields}
                or not all(isinstance(value, str) for value in payload.values())):
            return JsonResponse({"error": "Expected complete settings for this section."}, status=400)

        site = SiteSettings.current()
        conflict = JsonResponse({"error": "Settings changed. Reload before saving again."}, status=409)
        if payload["revision"] != site.updated_at.isoformat():
            return conflict
        form = form_class(payload, instance=site)
        if not form.is_valid():
            errors = [f"{form.fields[key].label}: {error}" for key in form.errors for error in form.errors[key]]
            return JsonResponse({"error": " ".join(errors)}, status=400)
        if form.changed_data:
            from django.contrib.admin.models import CHANGE, LogEntry
            from django.contrib.contenttypes.models import ContentType

            # Compare and write in one statement, even on SQLite.
            with transaction.atomic():
                if not SiteSettings.objects.filter(pk=site.pk, updated_at=site.updated_at).update(
                    **form.cleaned_data, updated_at=timezone.now()
                ):
                    return conflict
                LogEntry.objects.create(
                    user=request.user, content_type=ContentType.objects.get_for_model(site),
                    object_id=str(site.pk), object_repr=str(site), action_flag=CHANGE,
                    change_message=json.dumps([{"changed": {"fields": form.changed_data}}]),
                )
        return self.get(request)

    def get(self, request):
        import csv
        from django.http import HttpResponse
        from .finance_settings import DepositDefaultsForm, FinancePeriod
        from .settings_directory import SettingsDirectory
        from .gmail_pipeline import configured as gmail_configured

        directory = SettingsDirectory(request)
        if request.method == "GET" and "directory" in request.GET:
            search = request.GET.get("search", "").strip()
            status = request.GET.get("status", "")
            page = request.GET.get("page", "1")
            if (status not in ("", "active", "inactive") or len(search) > 120
                    or not page.isdecimal() or len(page) > 8 or int(page) < 1):
                return JsonResponse({"error": "Invalid directory filter."}, status=400)
            return JsonResponse(directory.page(request.GET["directory"], search, status, int(page)))

        if request.method == "GET" and "finance" in request.GET:
            period = request.GET["finance"]
            if period not in ("month", "quarter", "year"):
                return JsonResponse({"error": "Invalid finance period."}, status=400)
            report = FinancePeriod(period)
            if request.GET.get("download") == "csv":
                response = HttpResponse(content_type="text/csv")
                response["Content-Disposition"] = f'attachment; filename="direct-{report.start}-{report.end}.csv"'
                writer = csv.writer(response)
                fields = ("id", "date_label", "type", "status", "amount")
                writer.writerow(fields)
                for entry in report.rows:
                    row = entry.to_row_payload()
                    writer.writerow([row[key] for key in fields])
                return response
            return JsonResponse(report.summary(request.user))
        site_settings = SiteSettings.current()
        property_rules = self._body_lines(site_settings.property_rules_body)
        damage_terms = self._body_lines(site_settings.damage_terms_body)
        notification_enabled = site_settings.request_notifications_email
        provider_flags = self._provider_flags()
        intelligence = AgentIntelligenceOperationsService
        can_manage = request.user.has_perm(self.permission)
        can_payout = CalendarAnalytics.can_view_payouts(request.user)
        feeds = CalendarFeed.objects.filter(is_active=True)
        can_view_site = can_manage or request.user.has_perm("bookings.view_sitesettings")
        capabilities = directory.capabilities()
        return JsonResponse(
            {
                "profile": {
                    "editable": can_manage,
                    "integrations": {
                        "gmail": gmail_configured(),
                        "airbnb": feeds.exclude(airbnb_ical_url="").count(),
                        "google": feeds.exclude(google_calendar_name="").count(),
                        "lastCheck": feeds.exclude(last_checked_at=None).order_by("-last_checked_at")
                            .values_list("last_checked_at", flat=True).first(),
                    },
                    "directories": capabilities,
                    "agent": {
                        "limit": site_settings.agent_question_limit,
                        "model": settings.OPENAI_AGENT_MODEL,
                        "configured": provider_flags["openai"],
                        "counts": intelligence.counts(intelligence.conversations()),
                    },
                    "branding": SiteBrand().snapshot(site_settings),
                    "booking": self._booking_defaults(request, site_settings),
                    "notifications": self._notification_activity(),
                    "finance": {"editable": DepositDefaultsForm.editable(request.user),
                                "amount": f"{site_settings.default_deposit_cents / 100:.2f}"},
                    "revision": site_settings.updated_at.isoformat(),
                    "logo": site_settings.logo_display_url,
                    "language": settings.LANGUAGE_CODE,
                    "timezone": settings.TIME_ZONE,
                    "history": reverse("admin:bookings_sitesettings_history", args=[site_settings.pk]) if can_view_site else "",
                },
                "summary_cards": [
                    self._metric("Site profile", site_settings.site_name, "Public brand object."),
                    self._metric("Notifications", "On" if notification_enabled else "Off", "Request emails."),
                    self._metric("House rules", len(property_rules), f"Version {site_settings.property_rules_version}."),
                    self._metric("Damage terms", len(damage_terms), f"Version {site_settings.damage_terms_version}."),
                    self._metric("Agent limit", site_settings.agent_question_limit or "Unlimited", "Questions per user."),
                    self._metric("Providers", f"{sum(provider_flags.values())}/{len(provider_flags)}", "Configuration present, not tested."),
                ],
                "sections": [
                    {
                        "id": "business",
                        "label": "Business Profile",
                        "description": "Public business information",
                        "status": "Public",
                        "status_tone": "blue",
                        "fields": [
                            self._field("site_name", "Business name", site_settings.site_name, "text"),
                            self._field("contact_email", "Business email", site_settings.contact_email, "email"),
                            self._field("public_address_label", "Public address", site_settings.public_address_label, "text"),
                        ],
                    },
                    {
                        "id": "brand",
                        "label": "Branding",
                        "status": "Ready",
                        "status_tone": "green",
                        "description": "Customer-facing identity and contact information from SiteSettings.",
                        "fields": [
                            self._field("site_name", "Site name", site_settings.site_name, "text"),
                            self._field("contact_email", "Contact email", site_settings.contact_email, "email"),
                            self._field("public_address_label", "Public address label", site_settings.public_address_label, "text"),
                            self._field("logo_url", "Logo URL", site_settings.logo_url, "url"),
                        ],
                    },
                    {
                        "id": "booking",
                        "label": "Booking Defaults",
                        "description": "Reservation workflow and active policies",
                        "status": "Settings",
                        "status_tone": "blue",
                        "fields": [],
                    },
                    {
                        "id": "finance", "label": "Finance & Deposits", "status": "Settings",
                        "status_tone": "blue", "description": "Deposit policy and payment records", "fields": [],
                    },
                    {
                        "id": "documents",
                        "label": "Rules & Guest Documents",
                        "status": "Published",
                        "status_tone": "blue",
                        "description": "Property rules and damage-hold terms that gate checkout.",
                        "fields": [
                            self._field("property_rules_title", "Property rules title", site_settings.property_rules_title, "text"),
                            self._field("property_rules_version", "Property rules version", site_settings.property_rules_version, "text"),
                            self._field("property_rules_body", "Property rules body", site_settings.property_rules_body, "textarea"),
                            self._field("damage_terms_title", "Damage terms title", site_settings.damage_terms_title, "text"),
                            self._field("damage_terms_version", "Damage terms version", site_settings.damage_terms_version, "text"),
                            self._field("damage_terms_body", "Damage terms body", site_settings.damage_terms_body, "textarea"),
                        ],
                    },
                    {
                        "id": "notifications",
                        "label": "Notifications",
                        "status": "Email enabled" if notification_enabled else "Email disabled",
                        "status_tone": "green" if notification_enabled else "orange",
                        "description": "Booking request emails and personal staff alerts.",
                        "fields": [
                            self._field("request_notifications_email", "Email notifications", site_settings.request_notifications_email, "boolean"),
                            self._field("request_notifications_sms", "SMS notifications", site_settings.request_notifications_sms, "boolean"),
                            self._field("request_notifications_whatsapp", "WhatsApp notifications", site_settings.request_notifications_whatsapp, "boolean"),
                        ],
                    },
                    {
                        "id": "agent", "label": "FairAgent", "status": "Settings",
                        "status_tone": "blue", "description": "Guest questions and response activity.", "fields": [],
                    },
                    {
                        "id": "knowledge", "label": "Knowledge Base", "status": "Settings",
                        "status_tone": "blue", "description": "FAQs and knowledge sources.", "fields": [],
                    },
                    {
                        "id": "access", "label": "Roles & Access", "status": "Settings",
                        "status_tone": "blue", "description": "Staff, groups and access rules.", "fields": [],
                    },
                    {
                        "id": "integrations", "label": "Integrations", "status": "Configuration",
                        "status_tone": "blue", "description": "Calendar, guest and payout connections.", "fields": [],
                    },
                    {
                        "id": "providers",
                        "label": "Providers & Access",
                        "status": "Configuration",
                        "status_tone": "violet",
                        "description": "Local settings only. Credentials, delivery and live access have not been tested.",
                        "fields": [
                            *[self._field(key, label, "Present" if provider_flags[key] else "Missing", "text")
                              for key, label in (("stripe", "Stripe key (test or live)"),
                                                 ("paypal", "PayPal client ID and secret"),
                                                 ("email", "SMTP backend and host"),
                                                 ("openai", "OpenAI key"))],
                        ],
                    },
                ],
                "admin_urls": {
                    "agent": reverse("bookings:ops-agent"),
                    "site_settings": reverse("admin:bookings_sitesettings_changelist") if can_view_site else "",
                    "feeds": reverse("admin:bookings_calendarfeed_changelist") if (
                        request.user.has_perm("bookings.change_calendarfeed")
                        or request.user.has_perm("bookings.view_calendarfeed")) else "",
                    "guests": reverse("bookings:ops-customers"),
                    "payouts": reverse("bookings:ops-payments") + "?source=airbnb" if can_payout else "",
                    "notices": reverse("bookings:ops-payments") + "?source=notices" if can_payout else "",
                    "oauth": reverse("bookings:oauth-diagnostics"),
                    "agent_faq": capabilities.get("faqs", {}).get("list", ""),
                    "users": reverse("bookings:ops-admin"),
                },
                "generated_at": timezone.now().isoformat(),
            }
        )

    @staticmethod
    def _metric(label, value, caption):
        return {"label": label, "value": value, "caption": caption}

    @staticmethod
    def _field(key, label, value, field_type):
        return {"key": key, "label": label, "value": value, "type": field_type}

    @staticmethod
    def _notification_activity():
        from .models import EmailDeliveryStatus

        requests = BookingInquiry.objects.filter(is_admin_test=False, created_at__gte=timezone.now() - timedelta(days=7))
        counts = dict(requests.order_by().values_list("email_delivery_status").annotate(total=Count("id")))
        return {
            "staffCount": len(settings.BOOKING_INQUIRY_RECIPIENTS),
            "transport": {"django.core.mail.backends.smtp.EmailBackend": "SMTP",
                          "django.core.mail.backends.locmem.EmailBackend": "In memory",
                          "django.core.mail.backends.console.EmailBackend": "Console",
                          "django.core.mail.backends.dummy.EmailBackend": "Disabled"}.get(settings.EMAIL_BACKEND, "Custom"),
            "outcomes": [{"label": label, "count": counts.get(key, 0)} for key, label in EmailDeliveryStatus.choices],
            "recent": [{"created": row.created_at, "status": row.get_email_delivery_status_display()}
                       for row in requests.only("created_at", "email_delivery_status").order_by("-created_at", "-pk")[:4]],
        }

    @staticmethod
    def _booking_defaults(request, site):
        from .models import CancellationPolicy

        pricing = ReservationPricingService()
        stays = list(BookableItem.objects.filter(**HOMEPAGE_STAY_FILTER))
        selected = site.resolve_homepage_featured_stay(stays)
        policy = CancellationPolicy.default()
        today = timezone.localdate()
        return {
            "featured": str(site.homepage_featured_stay_id or ""),
            "effective": str(selected) if selected else "",
            "notify": site.request_notifications_email,
            "stays": [
                {"id": str(item.pk), "name": str(item), "capacity": pricing.policy_for_item(item).max_guests}
                for item in stays
            ],
            "policy": {"name": policy.name, "hours": policy.hours_before_check_in,
                       "allowed": policy.allow_guest_cancellation} if policy else None,
            "policyUrl": reverse("admin:bookings_cancellationpolicy_changelist")
            if request.user.has_perm("bookings.change_cancellationpolicy") else "",
            "rules": site.property_rules_body,
            "deposit": pricing.display_money(site.default_deposit_cents),
            "currency": settings.DEPOSIT_CURRENCY.upper(),
            "blocks": AvailabilityBlock.objects.filter(is_active=True, end_date__gte=today).count(),
            "overrides": DailyPriceOverride.objects.filter(is_active=True, end_date__gte=today).count(),
            "urls": {name: reverse("bookings:" + name) for name in (
                "calendar-ops", "ops-reservations", "ops-deposits", "ops-properties", "property-rules",
                "damage-deposit-terms",
            )},
        }

    @staticmethod
    def _body_lines(body):
        return [line.strip() for line in (body or "").splitlines() if line.strip()]

    @staticmethod
    def _provider_flags():
        def present(name):
            return bool((getattr(settings, name, "") or "").strip())

        return {
            "stripe": any(present(k) for k in ("STRIPE_SECRET_KEY", "STRIPE_TEST_SECRET_KEY", "STRIPE_LIVE_SECRET_KEY")),
            "paypal": present("PAYPAL_CLIENT_ID") and present("PAYPAL_CLIENT_SECRET"),
            "email": settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend" and present("EMAIL_HOST"),
            "openai": present("OPENAI_API_KEY"),
        }


@method_decorator(ops_staff_required, name="dispatch")
class OpsSummaryAPIView(View):
    def get(self, request):
        now = timezone.now()
        since = now - timedelta(days=30)
        reservations = BookingInquiry.objects.filter(is_admin_test=False).select_related("item", "customer_profile")
        deposits = DepositHoldOperationsService().dashboard_deposits()
        conversations = AgentIntelligenceOperationsService.conversations()
        customers = CustomerProfile.objects.all()
        visits = PageVisit.objects.filter(created_at__gte=since)

        active = [hold for hold in deposits if hold.has_recorded_authorization]
        balance = PaymentsTransactionsService._currency_summary_card(
            "Authorized", "records", "green", ((h.record.currency, h.record.amount_cents) for h in active)
        )
        faq_total = conversations.filter(metadata__agent_mode="faq").count()
        conversation_total = conversations.count()
        agent_coverage = round((faq_total / conversation_total) * 100) if conversation_total else 0

        data = {
            "metrics": [
                self._metric(
                    "reservations",
                    "Reservations",
                    str(reservations.count()),
                    "Open requests",
                    progress=min(reservations.filter(created_at__gte=since).count() * 8, 100),
                    trend_label=f"+{reservations.filter(created_at__gte=since).count()} in 30 days",
                    accent="teal",
                ),
                self._metric(
                    "deposits",
                    "Recorded holds",
                    balance["value"] if active else "0",
                    "Recorded damage authorizations",
                    progress=min(len(active) * 12, 100),
                    trend_label=f"{len(active)} recorded holds",
                    accent="blue",
                ),
                self._metric(
                    "customers",
                    "Guest CRM",
                    str(customers.count()),
                    "Guest profiles",
                    progress=min(customers.count(), 100),
                    trend_label=f"{customers.filter(updated_at__gte=since).count()} updated",
                    accent="amber",
                ),
                self._metric(
                    "agent",
                    "Agent coverage",
                    f"{agent_coverage}%" if conversation_total else "N/A",
                    "FAQ-handled questions",
                    progress=agent_coverage,
                    trend_label="FAQ layer active" if agent_coverage else "Needs more FAQ data",
                    accent="violet",
                ),
            ],
            "reservations": [self._reservation(row) for row in reservations.order_by("-created_at")[:8]],
            "deposits": [self._deposit(row) for row in deposits[:6]],
            "agent_questions": [self._agent_question(row) for row in conversations.order_by("-updated_at")[:6]],
            "calendar_alerts": self._calendar_alerts(),
            "stays": self._stays(),
            "generated_at": now.isoformat(),
            "signals": {
                "visits_30_days": visits.count(),
                "cancellations": reservations.filter(status=BookingStatus.CANCELED).count(),
                "inquiries": reservations.filter(status=BookingStatus.NEW).count(),
            },
        }
        return JsonResponse(data)

    @staticmethod
    def _metric(id_, label, value, caption, *, progress, trend_label, accent):
        return {
            "id": id_,
            "label": label,
            "value": value,
            "caption": caption,
            "trend": "up" if progress else "neutral",
            "trend_label": trend_label,
            "accent": accent,
            "progress": progress,
        }

    @staticmethod
    def _money(cents):
        return f"${(cents or 0) / 100:,.0f}"

    @staticmethod
    def _date_label(value):
        return value.strftime("%b %-d") if value else ""

    def _reservation(self, row):
        return {
            "id": row.pk,
            "guest_name": row.guest_name,
            "stay_name": row.item.name if row.item else "Flexible MLADIS stay",
            "check_in": self._date_label(row.check_in),
            "check_out": self._date_label(row.check_out),
            "guests": row.guests,
            "status": self._reservation_status(row.status),
            "admin_url": reverse("admin:bookings_bookinginquiry_change", args=[row.pk]),
            "action_required": row.status in {BookingStatus.NEW, BookingStatus.REVIEWING, BookingStatus.QUOTED}
            or row.is_blacklist_flagged
            or row.email_delivery_status == "failed",
        }

    @staticmethod
    def _reservation_status(status):
        if status == BookingStatus.CONFIRMED:
            return "confirmed"
        if status in {BookingStatus.CANCELED, BookingStatus.DECLINED}:
            return "cancelled"
        if status in {BookingStatus.REVIEWING, BookingStatus.QUOTED}:
            return "reviewing"
        return "new"

    def _deposit(self, hold):
        row = hold.record
        return {
            "id": row.pk,
            "guest_name": row.guest_name,
            "stay_name": row.item.name if row.item else "Flexible MLADIS stay",
            "amount_cents": row.amount_cents,
            "currency": row.currency.upper(),
            "provider": "PayPal" if row.payment_provider == "paypal" else "Stripe",
            "status": self._deposit_status(hold.status_key),
        }

    @staticmethod
    def _deposit_status(status):
        if status == DepositStatus.REQUIRES_CAPTURE:
            return "authorized"
        if status == DepositStatus.CAPTURED:
            return "captured"
        if status == DepositStatus.CANCELED:
            return "released"
        if status == DepositStatus.FAILED:
            return "failed"
        return "pending"

    @staticmethod
    def _agent_question(row):
        mode = AgentIntelligenceOperationsService.mode(row)
        return {
            "id": row.pk,
            "topic": row.question_topic or "general",
            "last_question": row.last_user_message[:140],
            "mode": mode,
            "created_at": row.updated_at.isoformat(),
        }

    def _calendar_alerts(self):
        alerts = []
        today = timezone.localdate()
        blocks = (
            AvailabilityBlock.objects.filter(is_active=True, end_date__gte=today)
            .select_related("item")
            .order_by("start_date")[:4]
        )
        for block in blocks:
            alerts.append(
                {
                    "id": f"block-{block.pk}",
                    "label": block.reason or "Manual block active",
                    "stay_name": block.item.name,
                    "date_range": self._range_label(block.start_date, block.end_date),
                    "severity": "warning",
                }
            )
        overrides = (
            DailyPriceOverride.objects.filter(is_active=True, end_date__gte=today)
            .select_related("item")
            .order_by("start_date")[:4]
        )
        for override in overrides:
            alerts.append(
                {
                    "id": f"price-{override.pk}",
                    "label": override.label or f"${override.nightly_price:,.0f} nightly override",
                    "stay_name": override.item.name,
                    "date_range": self._range_label(override.start_date, override.end_date),
                    "severity": "info",
                }
            )
        if not alerts:
            needs_setup = BookableItem.objects.filter(
                is_active=True,
                category=BookingCategory.STAY,
            ).filter(Q(calendar_feed__isnull=True) | Q(calendar_feed__airbnb_ical_url=""))
            for stay in needs_setup[:3]:
                alerts.append(
                    {
                        "id": f"feed-{stay.pk}",
                        "label": "Calendar feed needs setup",
                        "stay_name": stay.name,
                        "date_range": "Airbnb iCal not connected",
                        "severity": "danger",
                    }
                )
        return alerts[:6]

    def _stays(self):
        rows = []
        today = timezone.localdate()
        for stay in (
            BookableItem.objects.filter(is_active=True, category=BookingCategory.STAY)
            .prefetch_related("gallery_images")
            .order_by("-is_featured", "name")[:6]
        ):
            reservations = BookingInquiry.objects.filter(
                item=stay,
                status__in=[BookingStatus.CONFIRMED, BookingStatus.REVIEWING, BookingStatus.QUOTED],
                check_out__gte=today,
            )
            booked_nights = sum(min((row.check_out - row.check_in).days, 30) for row in reservations[:20])
            occupancy = min(round((booked_nights / 30) * 100), 100)
            revenue_cents = reservations.aggregate(total=Sum("total_cents"))["total"] or 0
            rows.append(
                {
                    "id": stay.slug,
                    "name": stay.name,
                    "subtitle": stay.short_description,
                    "image_url": self._stay_image_url(stay),
                    "rating": str(stay.airbnb_rating or ""),
                    "occupancy_label": f"{occupancy}% occupied",
                    "revenue_label": self._money(revenue_cents),
            "status": "review" if not getattr(stay, "calendar_feed", None) else "live",
            "detail_url": reverse("bookings:stay-detail", args=[stay.slug]),
        }
            )
        return rows

    @staticmethod
    def _stay_image_url(stay):
        gallery_image = stay.gallery_images.first()
        if gallery_image:
            return gallery_image.image_url
        if stay.image:
            return stay.image
        return (
            "https://a0.muscache.com/im/pictures/miso/Hosting-582161420407543691/"
            "original/c097c0de-d8eb-45da-be8a-644065f20ab8.jpeg?im_w=1200&quality=80&auto=webp"
        )

    def _range_label(self, start, end):
        if start == end:
            return self._date_label(start)
        return f"{self._date_label(start)} - {self._date_label(end)}"


@method_decorator(ops_staff_required, name="dispatch")
class LegacyOpsDashboardView(TemplateView):
    template_name = "bookings/ops_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        reservations = BookingInquiry.objects.all()
        visits = PageVisit.objects.filter(created_at__gte=thirty_days_ago)
        context.update(
            {
                "reservation_count": reservations.count(),
                "cancellation_count": reservations.filter(status=BookingStatus.CANCELED).count(),
                "inquiry_count": reservations.filter(status=BookingStatus.NEW).count(),
                "visit_count": visits.count(),
                "recent_reservations": reservations.select_related("item", "customer_profile")[:8],
                "top_questions": AgentConversation.objects.values("question_topic")
                .annotate(total=Count("id"))
                .order_by("-total", "question_topic")[:8],
                "popular_pages": visits.values("path").annotate(total=Count("id")).order_by("-total", "path")[:8],
            }
        )
        return context


@method_decorator(never_cache, name="dispatch")
class AgentAPIView(View):
    def post(self, request):
        from .services import AgentRequest, BookingAgentService

        access = AgentAccessContext.from_request(request)
        if not access.can_ask:
            return JsonResponse(access.denial_payload(), status=access.denial_status)

        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON."}, status=400)

        message = str(payload.get("message", "")).strip()
        if not message:
            return JsonResponse({"error": "No message provided."}, status=400)

        session_id = str(payload.get("session_id") or uuid4())
        item_id = payload.get("item_id") or None

        agent_request = AgentRequest(
            message=message,
            session_id=session_id,
            item_id=item_id,
            user_id=request.user.pk,
            visitor_name=str(payload.get("visitor_name", "")).strip()
            or request.user.get_full_name()
            or request.user.get_username(),
            visitor_email=str(payload.get("visitor_email", "")).strip() or request.user.email,
        )
        response = BookingAgentService().reply(agent_request)
        return JsonResponse(
            {
                "reply": response.reply,
                "session_id": session_id,
                "conversation_id": response.conversation_id,
                "agent": AgentAccessContext.from_request(request).to_public_payload(),
            }
        )
