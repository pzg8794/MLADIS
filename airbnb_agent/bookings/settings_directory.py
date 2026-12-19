"""Permission-aware indexes for the existing Settings editors."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.urls import reverse

from .models import AgentFAQ, AgentKnowledgeSource


class SettingsDirectory:
    page_size = 8
    collections = {
        "faqs": (AgentFAQ, "Guest FAQs"),
        "sources": (AgentKnowledgeSource, "Knowledge sources"),
    }

    def __init__(self, request):
        self.request = request

    def capabilities(self):
        result = {}
        for key, (model, label) in self.collections.items():
            if not admin.site.is_registered(model):
                continue
            editor = admin.site.get_model_admin(model)
            prefix = "admin:" + model._meta.label_lower.replace(".", "_")
            view = editor.has_view_or_change_permission(self.request)
            add = editor.has_add_permission(self.request)
            if view or add:
                result[key] = {
                    "label": label,
                    "list": reverse(prefix + "_changelist") if view else "",
                    "add": reverse(prefix + "_add") if add else "",
                }
        return result

    def page(self, key, search, status, page):
        if not self.capabilities().get(key, {}).get("list"):
            raise PermissionDenied
        model, _ = self.collections[key]
        editor = admin.site.get_model_admin(model)
        rows = editor.get_queryset(self.request)
        if status:
            rows = rows.filter(is_active=status == "active")
        if search:
            if key == "faqs":
                rows = rows.filter(Q(question__icontains=search) | Q(category__icontains=search)
                                   | Q(language__icontains=search) | Q(item__name__icontains=search))
            else:
                rows = rows.filter(title__icontains=search)
        if key == "faqs":
            rows = rows.select_related("item")
        result = Paginator(rows.order_by("-updated_at", "-pk"), self.page_size).get_page(page)
        return {"page": result.number, "pages": result.paginator.num_pages, "count": result.paginator.count,
                "items": [self.row(editor, obj) for obj in result]}

    def row(self, editor, obj):
        if isinstance(obj, AgentFAQ):
            detail = " / ".join(filter(None, (obj.get_category_display(), obj.language,
                                               obj.item.name if obj.item else "All stays")))
        else:
            detail = obj.get_source_type_display()
        prefix = "admin:" + obj._meta.label_lower.replace(".", "_")
        return {"id": obj.pk, "title": str(obj), "detail": detail,
                "status": "Active" if obj.is_active else "Inactive",
                "url": reverse(prefix + "_change", args=[obj.pk])
                if editor.has_view_or_change_permission(self.request, obj) else ""}
