from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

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
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
