from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils.translation import gettext as _


def ops_staff_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse_lazy("bookings:login"))
        if user.is_active and user.is_staff:
            return view(request, *args, **kwargs)
        if request.path_info.startswith("/api/ops/"):
            return JsonResponse({"error": _("Staff access required.")}, status=403)
        return render(request, "bookings/ops_access_denied.html", status=403)

    return wrapped
