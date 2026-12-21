from django.urls import path
from . import api_views

urlpatterns = [
    path("register/", api_views.RegisterAPIView.as_view(), name="api_register"),
    path("login/", api_views.LoginAPIView.as_view(), name="api_login"),
    path("logout/", api_views.LogoutAPIView.as_view(), name="api_logout"),
    path("profile/", api_views.ProfileAPIView.as_view(), name="api_profile"),
    path("wishlist/", api_views.WishlistListAPIView.as_view(), name="api_wishlist_list"),
    path("wishlist/toggle/<int:product_id>/", api_views.WishlistToggleAPIView.as_view(), name="api_wishlist_toggle"),
    path("newsletter/", api_views.NewsletterSubscribeAPIView.as_view(), name="api_newsletter"),
]
