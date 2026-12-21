from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from products.models import Product
from .models import Review
from .serializers import ReviewSerializer


class ProductReviewsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        reviews = product.reviews.select_related("user").order_by("-created_at")
        return Response(
            {
                "success": True,
                "average_rating": float(product.rating),
                "review_count": product.review_count,
                "reviews": ReviewSerializer(reviews, many=True).data,
            }
        )

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        data = request.data.copy()
        data["product"] = product.id
        existing = Review.objects.filter(user=request.user, product=product).first()
        if existing:
            serializer = ReviewSerializer(existing, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            product.refresh_from_db()
            return Response(
                {
                    "success": True,
                    "message": "Your review has been updated.",
                    "review": serializer.data,
                    "average_rating": float(product.rating),
                    "review_count": product.review_count,
                }
            )
        serializer = ReviewSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, product=product)
        product.refresh_from_db()
        return Response(
            {
                "success": True,
                "message": "Thank you for sharing your review!",
                "review": serializer.data,
                "average_rating": float(product.rating),
                "review_count": product.review_count,
            },
            status=status.HTTP_201_CREATED,
        )


class ReviewDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, review_id):
        review = get_object_or_404(Review, pk=review_id)
        if review.user != request.user and not request.user.is_admin_user:
            return Response(
                {"success": False, "message": "You cannot delete another user's review."},
                status=status.HTTP_403_FORBIDDEN,
            )
        product = review.product
        review.delete()
        product.refresh_from_db()
        return Response(
            {
                "success": True,
                "message": "Review deleted.",
                "average_rating": float(product.rating),
                "review_count": product.review_count,
            }
        )
