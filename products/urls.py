from django.urls import path
from . import views

app_name = "products"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("shop/", views.shop_view, name="shop"),
    path("categories/", views.categories_page_view, name="categories"),
    path("products/<slug:slug>/", views.product_detail_view, name="detail"),
    path("about/", views.info_page_view, {"page": "about"}, name="about"),
    path("contact/", views.info_page_view, {"page": "contact"}, name="contact"),
    path("privacy-policy/", views.info_page_view, {"page": "privacy"}, name="privacy"),
    path("terms/", views.info_page_view, {"page": "terms"}, name="terms"),
]
