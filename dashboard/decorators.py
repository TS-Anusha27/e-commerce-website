from functools import wraps
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


def admin_required(view_func):
    """Restrict dashboard views strictly to authenticated Admin role users."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please sign in with an administrator account to access the Admin Dashboard.")
            return redirect(f"/accounts/login/?next={request.path}")
        if not request.user.is_active or not request.user.is_admin_user:
            messages.error(request, "Access denied. Administrator privileges are required.")
            return HttpResponseForbidden(
                "<div style='font-family:Inter,sans-serif;padding:60px;text-align:center;color:#172554;'>"
                "<h2>403 — Access Denied</h2>"
                "<p style='color:#64748B;'>You do not have permission to view the Admin Dashboard.</p>"
                "<a href='/' style='color:#2563EB;text-decoration:none;font-weight:600;'>Return to Storefront</a>"
                "</div>"
            )
        return view_func(request, *args, **kwargs)

    return _wrapped
