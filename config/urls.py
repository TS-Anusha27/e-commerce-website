import os
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path, re_path
from django.utils._os import safe_join
from django.views.static import serve


def serve_media_with_static_fallback(request, path):
    """Serve uploaded media files, falling back to static/images/ for seeded demo assets on Vercel."""
    try:
        full_media = safe_join(str(settings.MEDIA_ROOT), path)
    except ValueError:
        raise Http404("Invalid media path.")
    if os.path.isfile(full_media):
        return serve(request, path, document_root=settings.MEDIA_ROOT)

    # Seeded product images live under static/images/products/<filename>
    try:
        static_fallback = safe_join(str(settings.BASE_DIR / "static" / "images"), path)
    except ValueError:
        raise Http404("Invalid media path.")
    if os.path.isfile(static_fallback):
        return FileResponse(open(static_fallback, "rb"))

    raise Http404("Media file not found.")


urlpatterns = [
    path("django-admin/", admin.site.urls),
    # Storefront & page routes
    path("", include("products.urls")),
    path("accounts/", include("accounts.urls")),
    path("cart/", include("cart.urls")),
    path("orders/", include("orders.urls")),
    path("admin-dashboard/", include("dashboard.urls")),
    # REST API routes
    path("api/auth/", include("accounts.api_urls")),
    path("api/categories/", include("categories.api_urls")),
    path("api/products/", include("products.api_urls")),
    path("api/reviews/", include("reviews.api_urls")),
    path("api/cart/", include("cart.api_urls")),
    path("api/orders/", include("orders.api_urls")),
    path("api/admin/", include("dashboard.api_urls")),
    # Serve media (with seeded static fallback on serverless environments)
    re_path(r"^media/(?P<path>.*)$", serve_media_with_static_fallback),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
