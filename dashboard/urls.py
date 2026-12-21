from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview_view, name="overview"),
    path("products/", views.products_list_view, name="products"),
    path("products/add/", views.product_create_view, name="product_create"),
    path("products/<int:pk>/edit/", views.product_edit_view, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete_view, name="product_delete"),
    path("categories/", views.categories_view, name="categories"),
    path("categories/<int:pk>/delete/", views.category_delete_view, name="category_delete"),
    path("orders/", views.orders_list_view, name="orders"),
    path("orders/<str:order_number>/", views.order_detail_view, name="order_detail"),
    path("users/", views.users_list_view, name="users"),
    path("users/<int:pk>/", views.user_detail_view, name="user_detail"),
    path("inventory/", views.inventory_view, name="inventory"),
]
