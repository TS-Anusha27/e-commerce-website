from django.contrib.auth import login, logout
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from cart.utils import merge_guest_cart_into_user_cart
from products.models import Product
from .models import NewsletterSubscriber, WishlistItem
from .serializers import (
    LoginSerializer,
    NewsletterSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        old_session_key = request.session.session_key
        user = serializer.save()
        login(request, user)
        if old_session_key:
            merge_guest_cart_into_user_cart(old_session_key, user)
        return Response(
            {
                "success": True,
                "message": "Account created successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        old_session_key = request.session.session_key
        user = serializer.validated_data["user"]
        login(request, user)
        if not serializer.validated_data.get("remember_me", True):
            request.session.set_expiry(0)
        if old_session_key:
            merge_guest_cart_into_user_cart(old_session_key, user)
        return Response(
            {
                "success": True,
                "message": "Logged in successfully.",
                "user": UserSerializer(user).data,
            }
        )


class LogoutAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"success": True, "message": "Logged out successfully."})


class ProfileAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"success": True, "user": UserSerializer(request.user).data})

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {
                "success": True,
                "message": "Profile updated.",
                "user": serializer.data,
            }
        )


class WishlistToggleAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
        if not created:
            item.delete()
            in_wishlist = False
            message = "Removed from wishlist."
        else:
            in_wishlist = True
            message = "Added to wishlist."
        count = WishlistItem.objects.filter(user=request.user).count()
        return Response(
            {
                "success": True,
                "message": message,
                "in_wishlist": in_wishlist,
                "wishlist_count": count,
            }
        )


class WishlistListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        product_ids = list(
            WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True)
        )
        return Response({"success": True, "product_ids": product_ids, "count": len(product_ids)})


class NewsletterSubscribeAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = NewsletterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        subscriber, created = NewsletterSubscriber.objects.get_or_create(
            email=email, defaults={"is_active": True}
        )
        if not created and not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=["is_active"])
            return Response(
                {"success": True, "message": "Welcome back! You have been re-subscribed to updates."}
            )
        if not created:
            return Response(
                {"success": True, "message": "You are already subscribed to our newsletter."}
            )
        return Response(
            {"success": True, "message": "Thank you for subscribing to Novara updates & offers!"},
            status=status.HTTP_201_CREATED,
        )
