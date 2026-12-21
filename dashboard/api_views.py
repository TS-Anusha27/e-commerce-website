from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import UserSerializer
from config.permissions import IsAdminRole
from orders.models import Order
from orders.serializers import OrderSerializer
from orders.services import OrderError, update_order_status
from products.models import Product
from products.serializers import ProductSerializer
from .views import compute_dashboard_stats


class AdminStatsAPIView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response({"success": True, "stats": compute_dashboard_stats()})


class AdminUsersAPIView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        users = User.objects.annotate(order_count=Count("orders")).order_by("-date_joined")
        q = (request.query_params.get("q") or "").strip()
        if q:
            users = users.filter(Q(full_name__icontains=q) | Q(email__icontains=q))
        data = []
        for u in users:
            item = UserSerializer(u).data
            item["order_count"] = u.order_count
            data.append(item)
        return Response({"success": True, "users": data})


class AdminUserDetailAPIView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if "is_active" in request.data:
            if target == request.user and not request.data["is_active"]:
                return Response(
                    {"success": False, "message": "Cannot deactivate your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target.is_active = bool(request.data["is_active"])
        if "role" in request.data:
            new_role = request.data["role"]
            if target == request.user and new_role != User.Role.ADMIN:
                return Response(
                    {"success": False, "message": "Cannot remove your own admin privileges."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if new_role not in dict(User.Role.choices):
                return Response(
                    {"success": False, "message": "Invalid role."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target.role = new_role
        target.save()
        return Response({"success": True, "message": "User updated.", "user": UserSerializer(target).data})


class AdminOrdersAPIView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = Order.objects.select_related("user").prefetch_related("items", "status_history").order_by("-created_at")
        q = (request.query_params.get("q") or "").strip()
        status_filter = (request.query_params.get("status") or "").strip()
        if q:
            qs = qs.filter(Q(order_number__icontains=q) | Q(user__email__icontains=q) | Q(full_name__icontains=q))
        if status_filter in dict(Order.OrderStatus.choices):
            qs = qs.filter(order_status=status_filter)
        return Response({"success": True, "orders": OrderSerializer(qs[:100], many=True).data})


class AdminOrderStatusAPIView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number)
        new_status = request.data.get("order_status")
        payment_status = request.data.get("payment_status")
        note = request.data.get("note", "")
        try:
            updated = update_order_status(
                order, new_status=new_status, actor=request.user, note=note, payment_status=payment_status
            )
        except OrderError as exc:
            return Response({"success": False, "message": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "success": True,
                "message": f"Order {updated.order_number} updated to {updated.get_order_status_display()}.",
                "order": OrderSerializer(updated).data,
            }
        )


class AdminInventoryAPIView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        products = Product.objects.select_related("category").order_by("stock_quantity", "name")
        return Response(
            {"success": True, "products": ProductSerializer(products, many=True, context={"request": request}).data}
        )

    def patch(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        try:
            qty = int(request.data.get("stock_quantity"))
            if qty < 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "stock_quantity must be a non-negative integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        product.stock_quantity = qty
        product.save(update_fields=["stock_quantity"])
        return Response(
            {
                "success": True,
                "message": f"Stock updated for {product.name}.",
                "stock_quantity": product.stock_quantity,
                "stock_status_label": product.stock_status_label,
            }
        )
