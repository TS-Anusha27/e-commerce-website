from django.urls import path
from . import api_views

urlpatterns = [
    path("", api_views.OrderListCreateAPIView.as_view(), name="api_orders_list_create"),
    path("<str:order_number>/", api_views.OrderDetailAPIView.as_view(), name="api_order_detail"),
    path("<str:order_number>/track/", api_views.OrderTrackAPIView.as_view(), name="api_order_track"),
    path("<str:order_number>/cancel/", api_views.OrderCancelAPIView.as_view(), name="api_order_cancel"),
]
