"""Permission-aware indexes for the existing Settings editors."""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.urls import reverse

from .models import AdminAccess, AgentFAQ, AgentKnowledgeSource


class SettingsDirectory:
    page_size = 8
    collections = {
        "faqs": (AgentFAQ, "Guest FAQs"),
        "sources": (AgentKnowledgeSource, "Knowledge sources"),
        "staff": (get_user_model(), "Staff accounts"),
        "groups": (Group, "Permission groups"),
        "access": (AdminAccess, "Access rules"),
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
        order = ("-updated_at", "-pk")
        if key == "staff":
            rows = rows.filter(is_staff=True)
            order = ("username", "pk")
        elif key == "groups":
            rows = rows.annotate(permission_count=Count("permissions"))
            order = ("name", "pk")
        if status and key != "groups":
            rows = rows.filter(is_active=status == "active")
        if search:
            if key == "faqs":
                rows = rows.filter(Q(question__icontains=search) | Q(category__icontains=search)
                                   | Q(language__icontains=search) | Q(item__name__icontains=search))
            elif key == "staff":
                rows = rows.filter(username__icontains=search)
            elif key in ("access", "groups"):
                rows = rows.filter(name__icontains=search)
            else:
                rows = rows.filter(title__icontains=search)
        if key == "faqs":
            rows = rows.select_related("item")
        result = Paginator(rows.order_by(*order), self.page_size).get_page(page)
        return {"page": result.number, "pages": result.paginator.num_pages, "count": result.paginator.count,
                "items": [self.row(editor, obj) for obj in result]}

    def row(self, editor, obj):
        title = str(obj)
        status = "Active" if getattr(obj, "is_active", False) else "Inactive"
        if isinstance(obj, AgentFAQ):
            detail = " / ".join(filter(None, (obj.get_category_display(), obj.language,
                                               obj.item.name if obj.item else "All stays")))
        elif isinstance(obj, Group):
            detail = f"{obj.permission_count} permissions"
            status = "Group"
        elif isinstance(obj, AdminAccess):
            title = obj.name
            detail = ("Superuser access" if obj.grant_superuser_access else
                      "Staff access" if obj.grant_staff_access else "No staff grant")
        elif isinstance(obj, get_user_model()):
            detail = "Superuser" if obj.is_superuser else "Staff"
        else:
            detail = obj.get_source_type_display()
        prefix = "admin:" + obj._meta.label_lower.replace(".", "_")
        return {"id": obj.pk, "title": title, "detail": detail, "status": status,
                "url": reverse(prefix + "_change", args=[obj.pk])
                if editor.has_view_or_change_permission(self.request, obj) else ""}
