from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .api_views import ProductViewSet

router = DefaultRouter()
router.register("", ProductViewSet, basename="api-products")

urlpatterns = [
    path("", include(router.urls)),
]
