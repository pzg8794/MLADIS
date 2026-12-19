"""Versioned notification routing. Groups convey no account permissions."""
from datetime import timedelta
import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import OperatorNotice, OperatorRouting


TOPICS = ("reservations", "maintenance", "deposits", "system")
CHANNELS = ("inbox", "push", "sms", "whatsapp")


class Routing:
    @staticmethod
    def staff():
        return get_user_model().objects.filter(is_active=True, is_staff=True)

    @staticmethod
    def current(at=None):
        rows = OperatorRouting.objects.all()
        if at:
            rows = rows.filter(created_at__lte=at)
        row = rows.order_by("-version").first()
        return (row.version, row.policy) if row else (0, {
            "groups": {}, "routes": {topic: "" for topic in TOPICS}, "levels": [],
            "templates": {name: "{event}" if name == "inbox" else "MLADIS: {topic} alert" for name in CHANNELS},
        })

    @classmethod
    def save(cls, editor, version, policy):
        if type(version) is not int or version != cls.current()[0]:
            return False
        if not isinstance(policy, dict) or set(policy) != {"groups", "routes", "templates", "levels"}:
            raise ValueError
        groups, routes, templates, levels = (policy[k] for k in ("groups", "routes", "templates", "levels"))
        if not isinstance(groups, dict) or len(groups) > 20 or not isinstance(routes, dict) or set(routes) != set(TOPICS):
            raise ValueError
        members = set(cls.staff().values_list("pk", flat=True))
        for name, ids in groups.items():
            if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,39}", name) or name.strip() != name
                    or not isinstance(ids, list) or not ids or any(type(pk) is not int for pk in ids)
                    or len(set(ids)) != len(ids) or not set(ids) <= members):
                raise ValueError
        if any(name != "" and name not in groups for name in routes.values()):
            raise ValueError
        if not isinstance(templates, dict) or set(templates) != set(CHANNELS):
            raise ValueError
        for value in templates.values():
            if (not isinstance(value, str) or not value.strip() or len(value)>100 or not value.isprintable()
                    or not re.fullmatch(r"(?:[^{}]|\{topic\}|\{event\})+", value)):
                raise ValueError
        if not isinstance(levels, list) or len(levels)>3:
            raise ValueError
        last = 0
        for level in levels:
            if (not isinstance(level, dict) or set(level) != {"minutes", "group"} or level["group"] not in groups
                    or type(level["minutes"]) is not int or not last < level["minutes"] <= 1440):
                raise ValueError
            last = level["minutes"]
        try:
            with transaction.atomic():
                OperatorRouting.objects.create(version=version+1, policy=policy, editor=editor)
        except IntegrityError:
            return False
        return True

    @staticmethod
    def render(policy, channel, topic, label):
        text = policy["templates"][channel].replace("{topic}", topic).replace("{event}", label)
        return text[:140]

    @classmethod
    def escalate(cls):
        from .operator_alerts import OperatorAlerts
        now = timezone.now()
        if not OperatorRouting.objects.exists():
            return
        roots = OperatorNotice.objects.filter(created_at__gte=now-timedelta(days=2), visible=True,
                                               read_at=None, topic__in=TOPICS).exclude(
            event__regex=r"^(reminder|test|escalate):").values_list("event", flat=True).distinct().order_by()
        for event in roots:
            originals = OperatorNotice.objects.filter(event=event)
            first = originals.order_by("pk").first()
            if not first:
                continue
            _, policy = cls.current(first.created_at)
            for index, level in enumerate(policy["levels"]):
                if first.created_at + timedelta(minutes=level["minutes"]) > now:
                    break
                # One alert per event, level and eligible recipient, even after a rerun.
                prefix = f"escalate:{first.pk}:"
                previous = OperatorNotice.objects.filter(event__startswith=prefix)
                if originals.filter(read_at__isnull=False).exists() or previous.filter(read_at__isnull=False).exists():
                    break
                OperatorAlerts.publish(prefix+str(index), first.topic, f"Level {index+1}: {first.topic} unread",
                                       group=level["group"], policy=policy)
