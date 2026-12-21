from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from cart.utils import get_or_create_cart
from .forms import CheckoutForm
from .models import Order
from .serializers import OrderSerializer
from .services import OrderError, cancel_order, create_order_from_cart


class OrderListCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        orders = (
            Order.objects.filter(user=request.user)
            .prefetch_related("items", "status_history")
            .order_by("-created_at")
        )
        return Response({"success": True, "orders": OrderSerializer(orders, many=True).data})

    def post(self, request):
        form = CheckoutForm(data=request.data)
        if not form.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Please correct the checkout details.",
                    "errors": form.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        cart = get_or_create_cart(request)
        try:
            order = create_order_from_cart(
                user=request.user,
                cart=cart,
                shipping_data=form.cleaned_data,
                payment_method=form.cleaned_data["payment_method"],
            )
        except OrderError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "success": True,
                "message": f"Order {order.order_number} placed successfully!",
                "order": OrderSerializer(order).data,
            },
            status=status.HTTP_201_CREATED,
        )


class OrderDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_number):
        qs = Order.objects.prefetch_related("items", "status_history")
        if request.user.is_admin_user:
            order = get_object_or_404(qs, order_number=order_number)
        else:
            order = get_object_or_404(qs, order_number=order_number, user=request.user)
        return Response({"success": True, "order": OrderSerializer(order).data})


class OrderTrackAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_number):
        qs = Order.objects.prefetch_related("status_history")
        if request.user.is_admin_user:
            order = get_object_or_404(qs, order_number=order_number)
        else:
            order = get_object_or_404(qs, order_number=order_number, user=request.user)
        timeline = [
            {
                "code": s["code"],
                "label": s["label"],
                "completed": s["completed"],
                "current": s["current"],
                "timestamp": s["timestamp"].isoformat() if s["timestamp"] else None,
                "note": s["note"],
            }
            for s in order.get_tracking_timeline()
        ]
        return Response(
            {
                "success": True,
                "order_number": order.order_number,
                "order_status": order.order_status,
                "order_status_display": order.get_order_status_display(),
                "timeline": timeline,
            }
        )


class OrderCancelAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_number):
        qs = Order.objects.all()
        if request.user.is_admin_user:
            order = get_object_or_404(qs, order_number=order_number)
        else:
            order = get_object_or_404(qs, order_number=order_number, user=request.user)
        reason = request.data.get("reason", "")
        try:
            updated = cancel_order(
                order,
                actor=request.user,
                reason=reason,
                allow_admin_override=request.user.is_admin_user,
            )
        except OrderError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "success": True,
                "message": f"Order {updated.order_number} cancelled.",
                "order": OrderSerializer(updated).data,
            }
        )
