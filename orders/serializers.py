from rest_framework import serializers
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product",
            "product_name",
            "product_image_url",
            "quantity",
            "price_at_purchase",
            "original_price_at_purchase",
            "line_total",
        )


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ("id", "status", "status_display", "note", "created_at")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    order_status_display = serializers.CharField(source="get_order_status_display", read_only=True)
    payment_status_display = serializers.CharField(source="get_payment_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    delivery_address = serializers.ReadOnlyField()
    can_cancel = serializers.ReadOnlyField()

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "user",
            "full_name",
            "phone",
            "email",
            "street_address",
            "city",
            "state",
            "postal_code",
            "country",
            "delivery_address",
            "order_notes",
            "subtotal",
            "discount_amount",
            "delivery_charge",
            "tax_amount",
            "total_amount",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "payment_status_display",
            "order_status",
            "order_status_display",
            "can_cancel",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "order_number",
            "user",
            "subtotal",
            "discount_amount",
            "delivery_charge",
            "tax_amount",
            "total_amount",
            "payment_status",
            "order_status",
            "created_at",
            "updated_at",
        )
