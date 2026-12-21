from django.urls import path
from . import api_views

urlpatterns = [
    path("product/<int:product_id>/", api_views.ProductReviewsAPIView.as_view(), name="api_product_reviews"),
    path("<int:review_id>/", api_views.ReviewDetailAPIView.as_view(), name="api_review_detail"),
]
