from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver
from allauth.account.signals import email_confirmed
from uuid import UUID, uuid5


LIVE_OBJECT_STATE_APP_LABELS = {"bookings", "operations", "auth", "account", "socialaccount"}
LIVE_OBJECT_STATE_EXCLUDED_MODELS = {
    "bookings.PageVisit",
    "bookings.ReservationMessage",
    "bookings.OperatorDevice", "bookings.OperatorPreferences", "bookings.OperatorRouting",
    "bookings.OperatorDelivery", "bookings.OperatorNotice", "bookings.ReservationNotice",
    # One-day hashed anti-abuse counters are operational, not audience records.
    "bookings.PublicOfferRateLimit",
    # Conversation text is written through the identity-free interaction lake
    # instead of the generic model-state serializer.
    "bookings.AgentConversation",
}


@receiver(user_logged_in)
def promote_known_admin_email(sender, request, user, **kwargs):
    from .services import AdminAccessService, CustomerAccountService

    AdminAccessService().apply_to_user(user)
    if CustomerAccountService.verified_email(user):
        CustomerAccountService().link_user(user)


@receiver(email_confirmed)
def connect_verified_account(sender, request, email_address, **kwargs):
    from .services import AdminAccessService, CustomerAccountService

    user = email_address.user
    CustomerAccountService().link_user(user)
    AdminAccessService().apply_to_user(user)


@receiver(m2m_changed, sender="bookings.BookableItem_physical_components")
def calendar_inventory_changed(sender, action, using, **kwargs):
    if action in {"post_add", "post_remove", "post_clear"}:
        from .calendar_mirror import CalendarMirror
        CalendarMirror.changed("bookings.bookableitem", using)
        from .property_sync import PropertyQueue
        PropertyQueue.changed(using)


@receiver(post_save)
def write_data_lake_object_state_on_save(sender, instance, created=False, raw=False, using=None, update_fields=None, **kwargs):
    if raw:
        return
    if _is_agent_conversation(instance) and created:
        _write_anonymous_interaction(instance)
    if not _should_write_object_state(instance):
        return
    _write_object_state(
        event_name="object.created" if created else "object.updated",
        instance=instance,
        created=created,
        using=using,
        update_fields=update_fields,
    )


@receiver(post_delete)
def write_data_lake_object_state_on_delete(sender, instance, using=None, **kwargs):
    if not _should_write_object_state(instance):
        return
    _write_object_state(
        event_name="object.deleted",
        instance=instance,
        created=False,
        using=using,
        update_fields=None,
    )


@receiver(post_save, sender="bookings.BookingInquiry")
@receiver(post_save, sender="bookings.MaintenanceEvent")
@receiver(post_save, sender="bookings.DamageDeposit")
def notify_operations(sender, instance, created=False, raw=False, using=None, **kwargs):
    if not raw and using in (None, "default"):
        from .operator_alerts import OperatorAlerts
        OperatorAlerts.schedule(instance, created)


@receiver(post_save, sender="bookings.BookingInquiry")
def record_attributed_reservation_confirmation(sender, instance, raw=False, **kwargs):
    if raw or instance.is_admin_test or instance.status != "confirmed":
        return
    attribution = instance.marketing_attribution or {}
    if not attribution.get("first_touch") and not attribution.get("last_non_direct_touch"):
        return
    try:
        anonymous_id = UUID(str(attribution.get("anonymous_id", "")))
    except (TypeError, ValueError, AttributeError):
        return

    def write_event():
        from .models import PageVisit

        PageVisit.objects.get_or_create(
            event_id=uuid5(anonymous_id, f"reservation-confirmed:{instance.pk}"),
            defaults={
                "path": "/reservation-confirmed/",
                "event_name": "reservation_confirmed",
                "anonymous_id": anonymous_id,
                "campaign_attribution": {
                    key: value for key, value in attribution.items() if key != "anonymous_id"
                },
            },
        )

    from django.db import transaction

    transaction.on_commit(write_event, using=kwargs.get("using"))


def _should_write_object_state(instance):
    meta = instance._meta
    if meta.app_label not in LIVE_OBJECT_STATE_APP_LABELS:
        return False
    if meta.label in LIVE_OBJECT_STATE_EXCLUDED_MODELS:
        return False
    return True


def _is_agent_conversation(instance):
    return instance._meta.label == "bookings.AgentConversation"


def _write_anonymous_interaction(instance):
    try:
        from .interaction_lake import AnonymousInteractionLakeWriter

        AnonymousInteractionLakeWriter.from_settings().write_agent_conversation(instance)
    except Exception:
        # Learning-lake persistence must never break the transactional app path.
        return


def _write_object_state(*, event_name, instance, created, using, update_fields):
    if instance._meta.label_lower in {"bookings.maintenanceevent", "bookings.maintenancephoto"}:
        from .maintenance_sync import MaintenanceQueue
        MaintenanceQueue.changed(getattr(instance, "event_id", instance.pk), using)
    if instance._meta.label_lower == "operations.operationsworkitem" and event_name != "object.deleted":
        from .maintenance_sync import MaintenanceQueue
        MaintenanceQueue.feature_changed(instance.pk, using)
    from .calendar_mirror import CalendarMirror
    CalendarMirror.changed(instance._meta.label_lower, using)
    if instance._meta.label_lower in {"bookings.bookableitem", "bookings.staygalleryimage"}:
        from .property_sync import PropertyQueue
        PropertyQueue.changed(using)
    try:
        from .data_lake import DataLakeObjectStateWriter

        DataLakeObjectStateWriter.from_settings().write_instance_state(
            event_name=event_name,
            instance=instance,
            created=created,
            using=using or "",
            update_fields=update_fields,
        )
    except Exception:
        # Data-lake writes must never break the transactional app path.
        return
