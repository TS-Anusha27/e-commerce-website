from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .api_views import CategoryViewSet

router = DefaultRouter()
router.register("", CategoryViewSet, basename="api-categories")

urlpatterns = [
    path("", include(router.urls)),
]
