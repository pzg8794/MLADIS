"""One Operations work item per feature; Git revisions are supporting evidence."""
import json
from urllib.parse import urlencode
from .maintenance_version import identity, projection, validate_catalogue

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify

from operations.models import OperationsWorkItem, WorkItemStatus
from operations.repositories import WorkItemRepository


class WebsiteHistory:
    REPO = "https://github.com/pzg8794/MLADIS"
    CATALOG = settings.BASE_DIR.parent / "docs/architecture/booking-neuron/ops.maintenance/feature-orders.json"

    def __init__(self):
        catalog = json.loads(self.CATALOG.read_bytes())
        try:
            validate_catalogue(catalog)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ValidationError("Invalid maintenance catalogue or manual estimate.") from exc
        self.rate = catalog["manual_rate_usd"]
        self.orders = {}
        self.ledger = catalog["ledger"]
        for row in catalog["orders"]:
            slug = row.get("existing_slug") or "mladis-feature-" + slugify(row["id"].replace(".", "-"))
            if slug in self.orders:
                raise ValidationError("Ambiguous feature slug.")
            self.orders[slug] = row

    def items(self):
        return {item.slug: item for item in WorkItemRepository().all_items().filter(slug__in=self.orders)}

    @transaction.atomic
    def register(self, apply=False):
        """Never infer Done, assign operators, or overwrite an existing work item."""
        items = self.items()
        missing = []
        for slug, row in self.orders.items():
            if slug in items:
                if not row.get("existing_slug") and items[slug].source_url != self.source(row):
                    raise ValidationError("Feature slug already belongs to another work item.")
                continue
            if row.get("existing_slug"):
                raise ValidationError("Existing linked work item missing.")
            item = OperationsWorkItem(slug=slug, title=row["title"], list_name="Website features",
                                      description=row["id"], source_url=self.source(row),
                                      github_url=self.REPO + "/commit/" + row["revisions"][0])
            item.full_clean()
            missing.append(item)
        if apply:
            for item in missing:
                item.save(force_insert=True)
        return len(missing)

    @classmethod
    def source(cls, row):
        return cls.REPO + "/search?" + urlencode({"q": row["id"], "type": "code"})

    identity = staticmethod(identity)

    def snapshot(self, item):
        row = self.orders[item.slug]
        if not row.get("existing_slug") and item.source_url != self.source(row):
            raise ValidationError("Unexpected work order source.")
        data = dict(maintenance_event_id=self.identity(row["id"]), work_type="website",
                    feature_id=row["id"], title=item.title, status=item.status, priority=item.priority,
                    updated_at=item.updated_at.isoformat(), due=item.due_date.isoformat() if item.due_date else None,
                    pictures=[])
        return projection(data, row, self.rate)

    def matching(self, filters, today):
        if filters.get("section") == "property" or filters.get("property") or filters.get("work_type"):
            return []
        result = []
        for slug, item in self.items().items():
            row = self.orders[slug]
            if filters.get("area") and row["id"] != filters["area"]:
                continue
            if filters.get("status") and filters["status"] != item.status:
                continue
            data = self.snapshot(item)
            fields = [row["id"], row["title"], item.title, item.get_status_display(), *row["covers"],
                      *row["revisions"], *(job["title"] for job in row["jobs"])]
            if filters.get("q", "").casefold() not in " ".join(fields).casefold():
                continue
            groups = {"all", "completed" if item.is_done else "open"}
            if item.status == WorkItemStatus.IN_PROGRESS:
                groups.add("progress")
            elif item.status in (WorkItemStatus.CAPTURED, WorkItemStatus.PLANNED):
                groups.add("pending")
            if not item.is_done and item.due_date and item.due_date < today:
                groups.add("overdue")
            low, high = (sum(job["hours"][i] for job in row["jobs"]) for i in (0, 1))
            result.append(dict(item=item, data=data, groups=groups, low=low, high=high,
                               estimate=f"${low*self.rate:,}–${high*self.rate:,}",
                               revisions=[(h[:9], f"{self.REPO}/commit/{h}") for h in row["revisions"]]))
        return sorted(result, key=lambda r: r["item"].title.casefold())
