from django.urls import path
from . import api_views

urlpatterns = [
    path("stats/", api_views.AdminStatsAPIView.as_view(), name="api_admin_stats"),
    path("users/", api_views.AdminUsersAPIView.as_view(), name="api_admin_users"),
    path("users/<int:pk>/", api_views.AdminUserDetailAPIView.as_view(), name="api_admin_user_detail"),
    path("orders/", api_views.AdminOrdersAPIView.as_view(), name="api_admin_orders"),
    path("orders/<str:order_number>/status/", api_views.AdminOrderStatusAPIView.as_view(), name="api_admin_order_status"),
    path("inventory/", api_views.AdminInventoryAPIView.as_view(), name="api_admin_inventory"),
    path("inventory/<int:pk>/", api_views.AdminInventoryAPIView.as_view(), name="api_admin_inventory_update"),
]
