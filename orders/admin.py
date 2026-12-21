from django.contrib import admin
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "quantity", "price_at_purchase", "original_price_at_purchase")


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "total_amount", "payment_method", "payment_status", "order_status", "created_at")
    list_filter = ("order_status", "payment_method", "payment_status")
    search_fields = ("order_number", "user__email", "full_name")
    inlines = [OrderItemInline, OrderStatusHistoryInline]
