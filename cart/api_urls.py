from django.urls import path
from . import api_views

urlpatterns = [
    path("", api_views.CartAPIView.as_view(), name="api_cart_detail"),
    path("items/", api_views.CartAddItemAPIView.as_view(), name="api_cart_add"),
    path("items/<int:item_id>/", api_views.CartItemUpdateDeleteAPIView.as_view(), name="api_cart_item"),
    path("clear/", api_views.CartClearAPIView.as_view(), name="api_cart_clear"),
]
