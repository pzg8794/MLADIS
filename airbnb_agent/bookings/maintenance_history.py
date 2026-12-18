"""One Operations work item per feature; Git revisions are supporting evidence."""
import json
import re
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.utils.text import slugify

from operations.models import OperationsWorkItem
from operations.repositories import WorkItemRepository


class WebsiteHistory:
    REPO = "https://github.com/pzg8794/MLADIS"
    CATALOG = settings.BASE_DIR.parent / "docs/architecture/booking-neuron/ops.maintenance/feature-orders.json"

    def __init__(self):
        catalog = json.loads(self.CATALOG.read_bytes())
        if catalog["schema"] != 1 or catalog["feature"] != "ops.maintenance.workspace":
            raise ValidationError("Unexpected feature catalogue.")
        self.orders = {}
        self.ledger = catalog["ledger"]
        covered = set()
        for row in catalog["orders"]:
            key = row["id"]
            slug = row.get("existing_slug") or "mladis-feature-" + slugify(key.replace(".", "-"))
            ids = [key, *row["covers"]]
            if (not re.fullmatch("[a-z0-9_.]+", key) or slug in self.orders or covered.intersection(ids)
                    or len(set(ids)) != len(ids) or not row["revisions"]
                    or not all(re.fullmatch("[0-9a-f]{40}", h) for h in [self.ledger, *row["revisions"]])):
                raise ValidationError("Ambiguous feature or invalid Git reference.")
            jobs = row.get("jobs")
            if (not isinstance(jobs, list) or not jobs
                    or any(not isinstance(job, str) or not job.strip() for job in jobs)
                    or len(set(jobs)) != len(jobs)):
                raise ValidationError("Feature order needs distinct named jobs.")
            covered.update(ids)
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

    def page(self, user, params):
        if not user.has_perm("operations.view_operationsworkitem"):
            raise PermissionDenied
        items = self.items()
        query = params.get("q", "").strip()[:120]
        selected = params.get("area", "")
        rows = []
        for slug, row in self.orders.items():
            if selected and row["id"] != selected:
                continue
            item = items.get(slug)
            fields = [row["title"], row["id"], *row["covers"], *row["jobs"], *row["revisions"]]
            if item:
                fields.extend([item.title, item.get_status_display()])
            if query.casefold() not in " ".join(fields).casefold():
                continue
            links = [(sha[:9], f"{self.REPO}/commit/{sha}") for sha in row["revisions"]]
            rows.append(dict(item=item, feature=row, revisions=links))
        rows.sort(key=lambda r: r["feature"]["title"])
        paginator = Paginator(rows, 12)
        page = paginator.get_page(params.get("page"))
        pages = [(i, "?" + urlencode(dict(section="website", q=query, area=selected, page=i)))
                 for i in paginator.page_range]
        return dict(rows=page.object_list, page=page, pages=pages, query=query, area=selected,
                    areas=sorted(self.orders.values(), key=lambda r: r["title"]),
                    count=len(items), missing=len(self.orders) - len(items))
