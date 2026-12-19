from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from django.conf import settings

from .models import (
    AvailabilityBlock,
    BookableItem,
    BookingCategory,
    BookingInquiry,
    Coupon,
    CustomerProfile,
    DailyPriceOverride,
    DamageDeposit,
    DepositProvider,
    Donation,
    MaintenanceEvent,
    MaintenanceStatus,
    MissionCause,
    SiteSettings,
)


class AgentSettingsForm(forms.ModelForm):
    agent_question_limit = forms.IntegerField(min_value=0, max_value=32767, label="Question limit")

    class Meta:
        model = SiteSettings
        fields = ("agent_question_limit",)


class NotificationDefaultsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ("request_notifications_email",)


class BookingDefaultsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ("homepage_featured_stay", "request_notifications_email")


class GuestDocumentsForm(forms.ModelForm):
    property_rules_body = forms.CharField(label="Property rules")
    damage_terms_body = forms.CharField(label="Damage terms")

    class Meta:
        model = SiteSettings
        fields = ("property_rules_title", "property_rules_version", "property_rules_body",
                  "damage_terms_title", "damage_terms_version", "damage_terms_body")

    def clean(self):
        data = super().clean()
        for prefix in ("property_rules", "damage_terms"):
            version = prefix + "_version"
            changed = any(prefix + suffix in self.changed_data for suffix in ("_title", "_body"))
            if changed and version not in self.changed_data:
                self.add_error(version, "Use a new version for revised wording.")
            elif version in self.changed_data and data.get(version) and BookingInquiry.objects.filter(
                    **{"accepted_" + version: data[version]}).exists():
                self.add_error(version, "Guests already accepted this version. Choose another.")
        return data


class BusinessProfileForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ("site_name", "contact_email", "public_address_label")


class WorkOrderUploads(forms.FileInput):
    allow_multiple_selected = True


class EvidenceField(forms.FileField):
    widget = WorkOrderUploads

    def clean(self, data, initial=None):
        uploads = []
        for value in data or []:
            photo = super().clean(value)
            header = photo.read(12)
            photo.seek(0)
            suffix = photo.name.rsplit(".", 1)[-1].lower()
            if suffix in {"jpg", "jpeg"} and header.startswith(b"\xff\xd8\xff"):
                photo.content_type = "image/jpeg"
            elif suffix == "png" and header.startswith(b"\x89PNG\r\n\x1a\n"):
                photo.content_type = "image/png"
            elif suffix == "webp" and header.startswith(b"RIFF") and header[8:] == b"WEBP":
                photo.content_type = "image/webp"
            else:
                raise forms.ValidationError("Choose JPEG, PNG or WebP pictures.")
            if photo.size > 10 * 1024 * 1024 or len(uploads) >= 10:
                raise forms.ValidationError("Add up to 10 pictures per save, at most 10 MB each.")
            uploads.append(photo)
        return uploads


class WorkOrderForm(forms.ModelForm):
    version = forms.CharField(widget=forms.HiddenInput)
    priority = forms.ChoiceField(choices=[("", "Not set")] + [
        (label, label) for label in ("Low", "Medium", "High", "Urgent")
    ], required=False)
    photos = EvidenceField(required=False, label="Pictures",
                           widget=WorkOrderUploads(attrs={"accept": "image/jpeg,image/png,image/webp"}))

    class Meta:
        model = MaintenanceEvent
        fields = ("title", "item", "booking", "work_type", "status", "priority",
                  "cost_amount", "cost_currency", "reported_at", "started_at", "completed_at",
                  "vendor_name", "vendor_contact", "description", "admin_notes", "photos",
                  "payment_status", "invoice_number", "proof_of_payment_ref", "tax_category_code",
                  "use_ai_description")
        widgets = {
            **{key: forms.DateTimeInput(format="%Y-%m-%dT%H:%M:%S",
                                        attrs={"type": "datetime-local", "step": "1"})
               for key in ("reported_at", "started_at", "completed_at")},
            "cost_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "admin_notes": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {"item": "Property", "booking": "Reservation", "vendor_name": "Assigned to",
                  "cost_amount": "Cost", "cost_currency": "Currency",
                  "proof_of_payment_ref": "Receipt or payment reference", "admin_notes": "Internal notes"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        event = self.instance
        self.fields["item"].queryset = BookableItem.objects.filter(
            category=BookingCategory.STAY, is_active=True
        ) | BookableItem.objects.filter(pk=event.item_id)
        self.fields["item"].label_from_instance = lambda stay: stay.business_display_name
        bookings = BookingInquiry.objects.exclude(item=None).filter(is_admin_test=False).order_by("-check_in")
        self.fields["booking"].queryset = bookings
        self.fields["booking"].empty_label = "Property only"
        self.fields["booking"].label_from_instance = lambda row: f"{row.request_key} | {row.check_in} to {row.check_out}"
        self.booking_items = dict(bookings.values_list("pk", "item_id"))
        if not event.ai_description:
            del self.fields["use_ai_description"]

    def clean(self):
        values = super().clean()
        status = values.get("status")
        if status and status != MaintenanceStatus.DRAFT:
            if not values.get("photos") and not self.instance.photo_count and "photos" not in self.errors:
                self.add_error("photos", "Add a picture or save this work order as Draft.")
        if status in {MaintenanceStatus.COMPLETED, MaintenanceStatus.DOCUMENTED, MaintenanceStatus.BILLED}:
            if not values.get("description") and not self.instance.ai_description:
                self.add_error("description", "Describe the completed work.")
            if not values.get("completed_at"):
                values["completed_at"] = timezone.now()
        return values


class OpsPropertyForm(forms.ModelForm):
    version = forms.CharField(required=False, widget=forms.HiddenInput)
    cover = forms.ChoiceField(required=False, label="Cover photo")

    class Meta:
        model = BookableItem
        fields = ("name", "slug", "location_label", "short_description", "description",
                  "marketing_headline", "marketing_description", "bedrooms", "beds",
                  "bathrooms", "bathroom_label", "max_guests", "starting_price",
                  "image", "image_alt", "is_active", "is_featured")
        labels = {"slug": "Public URL identifier", "location_label": "Area",
                  "short_description": "Tagline", "starting_price": "Calendar base rate (USD)",
                  "image": "Cover image URL", "image_alt": "Cover image description",
                  "is_active": "Published", "is_featured": "Show on homepage"}
        widgets = {"description": forms.Textarea(attrs={"rows": 3}),
                   "marketing_description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        item = self.instance
        self.fields["is_active"].initial = False
        self.fields["starting_price"].help_text = "Blank uses Calendar policy where available. Quote rules are separate."
        if item.pk:
            self.fields["slug"].disabled = True
            self.initial["version"] = item.updated_at.isoformat()
            self.photos = {str(photo.pk): photo for photo in item.gallery_images.filter(is_demo=False)}
            self.fields["cover"].choices = [("", "Keep current cover")] + [
                (pk, f"{i}. {photo.alt_text}") for i, (pk, photo) in enumerate(self.photos.items(), 1)
                if len(photo.image_url) <= BookableItem._meta.get_field("image").max_length
            ]
            del self.fields["image"]
        else:
            del self.fields["cover"]
            self.initial["is_active"] = False

    def clean_version(self):
        value = self.cleaned_data["version"]
        if self.instance.pk and value != self.initial["version"]:
            raise forms.ValidationError("This property changed. Reopen the current listing before editing.")
        return value

    def clean_image(self):
        value = self.cleaned_data["image"]
        if value:
            forms.URLField().clean(value)
            if not value.startswith("https://"):
                raise forms.ValidationError("Use an HTTPS image URL.")
        return value

    def clean(self):
        values = super().clean()
        for key in ("max_guests", "beds", "starting_price"):
            if values.get(key) is not None and values[key] <= 0:
                self.add_error(key, "Enter a positive value.")
        if values.get("is_active") and not values.get("max_guests"):
            self.add_error("max_guests", "Set guest capacity before publishing.")
        if values.get("is_featured") and not values.get("is_active"):
            self.add_error("is_featured", "Only published properties can be featured.")
        if values.get("cover"):
            photo = self.photos[values["cover"]]
            self.instance.image = photo.image_url
            values["image_alt"] = photo.alt_text
        return values


class OpsGuestForm(forms.ModelForm):
    name = forms.CharField(max_length=160, label="Full name")
    version = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = CustomerProfile
        fields = ("name", "email", "phone", "preferred_language", "source", "segment", "notes")
        labels = {"source": "Channel", "notes": "Internal notes", "preferred_language": "Language code"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Notes and #tags"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["version"] = self.instance.updated_at.isoformat()
            self.fields["source"].disabled = True
            self.fields["email"].disabled = bool(self.instance.user_id or self.instance.marketing_consent_status != "unknown")

    def clean_version(self):
        value = self.cleaned_data["version"]
        if self.instance.pk and value != self.initial["version"]:
            raise forms.ValidationError("This guest changed. Reopen the profile before saving.")
        return value

    def clean(self):
        data = super().clean()
        if not data.get("email") and not data.get("phone") and not (
            self.instance.pk and self.instance.source == "airbnb" and not self.instance.phone and not self.instance.email
        ):
            raise forms.ValidationError("Enter an email address or phone number.")
        return data


class MLADISAuthenticationForm(AuthenticationForm):
    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "placeholder": _("Enter your email or username"),
                "autocomplete": "username",
            }
        )
        self.fields["password"].widget.attrs.update(
            {
                "placeholder": _("Enter your password"),
                "autocomplete": "current-password",
            }
        )


class BookingInquiryForm(forms.ModelForm):
    class Meta:
        model = BookingInquiry
        fields = [
            "item",
            "guest_name",
            "email",
            "phone",
            "check_in",
            "check_out",
            "guests",
            "coupon_code",
            "is_admin_test",
            "message",
        ]
        labels = {
            "item": _("Booking"),
            "guest_name": _("Name"),
            "check_in": _("Start date"),
            "check_out": _("End date"),
            "coupon_code": _("Coupon code"),
            "is_admin_test": _("Admin test reservation"),
        }
        widgets = {
            "check_in": forms.DateInput(attrs={"type": "date"}),
            "check_out": forms.DateInput(attrs={"type": "date"}),
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        self.coupon = None
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = BookableItem.objects.filter(is_active=True)
        self.fields["item"].empty_label = _("Flexible / help me choose")
        self.fields["email"].required = True
        self.fields["phone"].required = False
        self.fields["phone"].label = _("Phone number")
        self.fields["phone"].help_text = _("Optional now; required during the secure deposit/booking step.")
        self.fields["message"].required = False
        self.fields["coupon_code"].required = False
        self.fields["guests"].min_value = 1
        self.fields["guests"].widget.attrs["min"] = "1"
        if self.user and self.user.is_authenticated:
            full_name = self.user.get_full_name()
            self.fields["guest_name"].initial = self.fields["guest_name"].initial or full_name or self.user.username
            self.fields["email"].initial = self.fields["email"].initial or self.user.email
            profile = getattr(self.user, "customer_profile", None)
            if profile:
                self.fields["phone"].initial = self.fields["phone"].initial or profile.phone
        if not (self.user and self.user.is_staff):
            self.fields.pop("is_admin_test")
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
            field.widget.attrs.setdefault("data-field", field_name)

    def clean(self):
        cleaned = super().clean()
        check_in = cleaned.get("check_in")
        check_out = cleaned.get("check_out")
        today = timezone.localdate()

        if check_in and check_in < today:
            self.add_error("check_in", _("Choose a future date."))
        if check_in and check_out and check_out <= check_in:
            self.add_error("check_out", _("End date must be after start date."))

        item = cleaned.get("item")
        guests = cleaned.get("guests") or 1
        if item:
            from .services import ReservationPricingService

            policy = ReservationPricingService().policy_for_item(item)
            if guests > policy.max_guests:
                self.add_error(
                    "guests",
                    _("This stay allows up to %(max_guests)s guests.")
                    % {"max_guests": policy.max_guests},
                )
            if check_in and check_out and check_out > check_in and not cleaned.get("is_admin_test"):
                from .services import StayAvailabilityService

                if not StayAvailabilityService().is_available(item, check_in, check_out):
                    self.add_error(
                        "check_in",
                        _("Those dates are not available for this stay. Choose different dates or ask MLADIS for help."),
                    )

        coupon_code = (cleaned.get("coupon_code") or "").strip().upper()
        if coupon_code:
            coupon = Coupon.objects.filter(code__iexact=coupon_code).first()
            if not coupon or not coupon.is_valid():
                self.add_error("coupon_code", _("This coupon is not active or has expired."))
            else:
                from .public_guest_resources import validate_welcome_coupon
                try:
                    validate_welcome_coupon(coupon, cleaned.get("email"))
                except forms.ValidationError as error:
                    self.add_error("coupon_code", error)
                else:
                    self.coupon = coupon
                    cleaned["coupon_code"] = coupon.code

        return cleaned


class OpsReservationCreateForm(BookingInquiryForm):
    """Staff entry specializes the existing inquiry validation, not the model."""

    class Meta(BookingInquiryForm.Meta):
        labels = {
            **BookingInquiryForm.Meta.labels,
            "item": _("Property"),
            "guest_name": _("Guest name"),
            "check_in": _("Check-in"),
            "check_out": _("Check-out"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("guest_name", "email", "phone"):
            self.fields[name].initial = None
        self.fields["item"].queryset = self.fields["item"].queryset.filter(category=BookingCategory.STAY)
        self.fields["item"].required = True
        self.fields["item"].empty_label = _("Choose a property")

    def clean_guests(self):
        guests = self.cleaned_data["guests"]
        if guests < 1:
            raise forms.ValidationError(_("Enter at least one guest."))
        return guests

    def entry_payload(self):
        from .services import ReservationPricingService

        pricing = ReservationPricingService()
        properties = [
            {
                "id": str(item.pk),
                "name": item.business_display_name,
                "slug": item.slug,
                "max_guests": pricing.policy_for_item(item).max_guests,
                "bedrooms": item.bedrooms,
                "location": item.location_label,
            }
            for item in self.fields["item"].queryset.order_by("name", "pk")
        ]
        fields = {}
        for name, field in self.fields.items():
            value = self[name].value()
            if name == "is_admin_test":
                value = bool(value)
            else:
                value = value.isoformat() if hasattr(value, "isoformat") else str(value if value is not None else "")
            fields[name] = {
                "label": str(field.label),
                "required": field.required,
                "value": value,
                "errors": [str(error) for error in self[name].errors],
                "max_length": getattr(field, "max_length", None),
            }
        return {
            "fields": fields,
            "properties": properties,
            "errors": [str(error) for error in self.non_field_errors()],
            "min_date": timezone.localdate().isoformat(),
        }


class DamageDepositForm(forms.ModelForm):
    inquiry_id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    payment_provider = forms.ChoiceField(
        label=_("Payment method"),
        choices=DepositProvider.choices,
        required=False,
        initial=DepositProvider.STRIPE,
        widget=forms.RadioSelect,
    )

    class Meta:
        model = DamageDeposit
        fields = ["item", "guest_name", "email"]
        labels = {
            "item": _("Booking"),
            "guest_name": _("Name"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = BookableItem.objects.filter(is_active=True)
        self.fields["item"].empty_label = _("Flexible / not sure yet")
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
            field.widget.attrs.setdefault("data-field", f"deposit_{field_name}")
            field.widget.attrs.setdefault("id", f"id_deposit_{field_name}")
        self.fields["payment_provider"].widget.attrs.setdefault("data-field", "deposit_payment_provider")
        self.order_fields(["item", "guest_name", "email", "payment_provider", "inquiry_id"])

    def save(self, commit=True):
        deposit = super().save(commit=False)
        inquiry_id = self.cleaned_data.get("inquiry_id")
        if inquiry_id:
            inquiry = BookingInquiry.objects.filter(pk=inquiry_id).select_related("item").first()
            if inquiry:
                deposit.inquiry = inquiry
                deposit.item = deposit.item or inquiry.item
                deposit.guest_name = deposit.guest_name or inquiry.guest_name
                deposit.email = deposit.email or inquiry.email
        deposit.payment_provider = self.cleaned_data.get("payment_provider") or DepositProvider.STRIPE
        deposit.amount_cents = SiteSettings.current().default_deposit_cents
        deposit.currency = settings.DEPOSIT_CURRENCY
        if commit:
            deposit.save()
        return deposit


class DonationForm(forms.ModelForm):
    amount = forms.DecimalField(
        label=_("Donation amount"),
        min_value=5,
        max_digits=8,
        decimal_places=2,
        initial=25,
        help_text=_("Minimum donation is $5."),
    )

    class Meta:
        model = Donation
        fields = ["cause", "donor_name", "email"]
        labels = {
            "donor_name": _("Name"),
            "email": _("Email"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cause"].queryset = MissionCause.objects.filter(is_active=True)
        self.fields["cause"].empty_label = _("MLADIS mission fund")
        self.fields["donor_name"].required = False
        self.fields["email"].required = False
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
            field.widget.attrs.setdefault("data-field", f"donation_{field_name}")
            field.widget.attrs.setdefault("id", f"id_donation_{field_name}")
        self.fields["amount"].widget.attrs.setdefault("class", "form-control")
        self.fields["amount"].widget.attrs.setdefault("data-field", "donation_amount")
        self.fields["amount"].widget.attrs.setdefault("id", "id_donation_amount")
        self.order_fields(["cause", "amount", "donor_name", "email"])

    def save(self, commit=True):
        donation = super().save(commit=False)
        donation.amount_cents = int(self.cleaned_data["amount"] * 100)
        donation.currency = settings.DONATION_CURRENCY
        if commit:
            donation.save()
        return donation


class AvailabilityBlockForm(forms.ModelForm):
    class Meta:
        model = AvailabilityBlock
        fields = ["item", "start_date", "end_date", "reason", "notes"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = BookableItem.objects.filter(
            is_active=True,
            category=BookingCategory.STAY,
        )
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "vTextField")
            field.widget.attrs.setdefault("data-field", f"availability_block_{field_name}")


class DailyPriceOverrideForm(forms.ModelForm):
    class Meta:
        model = DailyPriceOverride
        fields = ["item", "start_date", "end_date", "nightly_price", "label", "notes"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "nightly_price": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = BookableItem.objects.filter(
            is_active=True,
            category=BookingCategory.STAY,
        )
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "vTextField")
            field.widget.attrs.setdefault("data-field", f"daily_price_override_{field_name}")


class AirbnbGuestImportForm(forms.Form):
    import_file = forms.FileField(
        label=_("Airbnb export file"),
        help_text=_("Upload a .json or .csv export from Airbnb/Gmail reservation messages."),
    )
    dry_run = forms.BooleanField(
        label=_("Dry run only"),
        required=False,
        initial=True,
        help_text=_("Preview how many records would be created or updated before writing anything."),
    )

    def clean_import_file(self):
        uploaded = self.cleaned_data["import_file"]
        filename = (uploaded.name or "").lower()
        if not filename.endswith((".json", ".csv")):
            raise forms.ValidationError(_("Upload a .json or .csv file."))
        if uploaded.size > 10 * 1024 * 1024:
            raise forms.ValidationError(_("Keep Airbnb import files under 10 MB."))
        return uploaded


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label=_("Email"))
    first_name = forms.CharField(label=_("First name"), max_length=150, required=False)
    last_name = forms.CharField(label=_("Last name"), max_length=150, required=False)
    phone = forms.CharField(label=_("Phone number"), max_length=40, required=False)

    class Meta:
        model = get_user_model()
        fields = ("username", "email", "first_name", "last_name", "phone", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
            field.widget.attrs.setdefault("data-field", field_name)

    def clean_email(self):
        from allauth.account.models import EmailAddress

        email = self.cleaned_data["email"].strip().lower()
        if (get_user_model().objects.filter(email__iexact=email).exists()
                or EmailAddress.objects.filter(email__iexact=email).exists()):
            raise forms.ValidationError(_("Unable to create an account with this email. Try signing in or recovering your account."))
        return email


class ReservationManageForm(forms.ModelForm):
    class Meta:
        model = BookingInquiry
        fields = ["phone", "check_in", "check_out", "guests", "message"]
        labels = {
            "check_in": _("Start date"),
            "check_out": _("End date"),
        }
        widgets = {
            "check_in": forms.DateInput(attrs={"type": "date"}),
            "check_out": forms.DateInput(attrs={"type": "date"}),
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True
        self.fields["message"].required = False
        self.fields["guests"].min_value = 1
        self.fields["guests"].widget.attrs["min"] = "1"
        if self.instance and self.instance.item_id:
            from .services import ReservationPricingService

            policy = ReservationPricingService().policy_for_item(self.instance.item)
            self.fields["guests"].max_value = policy.max_guests
            self.fields["guests"].widget.attrs["max"] = str(policy.max_guests)
        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault("class", "form-control")
            field.widget.attrs.setdefault("data-field", field_name)

    def clean(self):
        cleaned = super().clean()
        check_in = cleaned.get("check_in")
        check_out = cleaned.get("check_out")
        if check_in and check_out and check_out <= check_in:
            self.add_error("check_out", _("End date must be after start date."))
        item = self.instance.item if self.instance else None
        guests = cleaned.get("guests") or 1
        if item:
            from .services import ReservationPricingService

            policy = ReservationPricingService().policy_for_item(item)
            if guests > policy.max_guests:
                self.add_error(
                    "guests",
                    _("This stay allows up to %(max_guests)s guests.")
                    % {"max_guests": policy.max_guests},
                )
        return cleaned


class ReservationCancelForm(forms.Form):
    reason = forms.CharField(
        label=_("Cancellation reason"),
        required=False,
        widget=forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
    )
