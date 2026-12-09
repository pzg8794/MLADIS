"""Server-side classification for booking-agent learning inputs."""

from django.contrib.auth import get_user_model
from django.db.models import Count, Q


class AgentInteractionEligibility:
    QA_GROUP = "MLADIS Synthetic Agent QA"
    METADATA_KEY = "interaction_origin"
    GUEST = "guest"
    SYNTHETIC = "synthetic_qa"
    UNRESOLVED = "unresolved"

    @classmethod
    def for_user(cls, user_id, *, using):
        if user_id is None:
            return cls.GUEST
        membership = (
            get_user_model()._default_manager.using(using)
            .filter(pk=user_id)
            .annotate(qa_groups=Count("groups", filter=Q(groups__name=cls.QA_GROUP)))
            .values_list("qa_groups", flat=True)
            .first()
        )
        if membership is None:
            return cls.UNRESOLVED
        return cls.SYNTHETIC if membership else cls.GUEST

    @classmethod
    def allows_learning(cls, conversation):
        metadata = conversation.metadata
        if not isinstance(metadata, dict):
            return False
        if cls.METADATA_KEY in metadata:
            return metadata[cls.METADATA_KEY] == cls.GUEST
        # Legacy rows lack a snapshot. Use known membership without rewriting history.
        return cls.for_user(conversation.user_id, using=conversation._state.db) == cls.GUEST
