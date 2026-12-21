import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone
from products.models import Product


class Order(models.Model):
    """Customer purchase order with full address, payment, and tracking status."""

    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on Delivery"
        ONLINE = "online", "Online Payment"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PENDING_VERIFICATION = "pending_verification", "Pending Verification"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    class OrderStatus(models.TextChoices):
        ORDER_PLACED = "order_placed", "Order Placed"
        ORDER_CONFIRMED = "order_confirmed", "Order Confirmed"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    STATUS_FLOW = [
        OrderStatus.ORDER_PLACED,
        OrderStatus.ORDER_CONFIRMED,
        OrderStatus.PROCESSING,
        OrderStatus.SHIPPED,
        OrderStatus.OUT_FOR_DELIVERY,
        OrderStatus.DELIVERED,
    ]

    CANCELLABLE_STATUSES = {
        OrderStatus.ORDER_PLACED,
        OrderStatus.ORDER_CONFIRMED,
        OrderStatus.PROCESSING,
    }

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders"
    )

    # Delivery information snapshot
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=25)
    email = models.EmailField(max_length=255)
    street_address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default="India")
    order_notes = models.TextField(blank=True, default="")

    # Monetary amounts (immutable snapshots at checkout)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    # Payment & status
    payment_method = models.CharField(
        max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.COD
    )
    payment_status = models.CharField(
        max_length=25, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    payment_reference = models.CharField(max_length=120, blank=True, default="")
    order_status = models.CharField(
        max_length=25, choices=OrderStatus.choices, default=OrderStatus.ORDER_PLACED
    )
    cancellation_reason = models.TextField(blank=True, default="")
    cancelled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "orders"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.order_number} ({self.user.email})"

    def save(self, *args, **kwargs):
        if not self.order_number:
            stamp = timezone.now().strftime("%Y%m%d")
            suffix = uuid.uuid4().hex[:6].upper()
            self.order_number = f"NVR-{stamp}-{suffix}"
        super().save(*args, **kwargs)

    @property
    def delivery_address(self):
        parts = [
            self.street_address,
            f"{self.city}, {self.state} {self.postal_code}".strip(),
            self.country,
        ]
        return ", ".join(p for p in parts if p)

    @property
    def can_cancel(self):
        return self.order_status in self.CANCELLABLE_STATUSES

    @property
    def status_step_index(self):
        if self.order_status == self.OrderStatus.CANCELLED:
            return -1
        try:
            return self.STATUS_FLOW.index(self.order_status)
        except ValueError:
            return 0

    @property
    def status_badge_class(self):
        mapping = {
            self.OrderStatus.ORDER_PLACED: "badge-soft-blue",
            self.OrderStatus.ORDER_CONFIRMED: "badge-soft-blue",
            self.OrderStatus.PROCESSING: "badge-soft-amber",
            self.OrderStatus.SHIPPED: "badge-soft-indigo",
            self.OrderStatus.OUT_FOR_DELIVERY: "badge-soft-indigo",
            self.OrderStatus.DELIVERED: "badge-soft-green",
            self.OrderStatus.CANCELLED: "badge-soft-red",
        }
        return mapping.get(self.order_status, "badge-soft-slate")

    @property
    def payment_badge_class(self):
        mapping = {
            self.PaymentStatus.PAID: "badge-soft-green",
            self.PaymentStatus.PENDING: "badge-soft-amber",
            self.PaymentStatus.PENDING_VERIFICATION: "badge-soft-amber",
            self.PaymentStatus.FAILED: "badge-soft-red",
            self.PaymentStatus.REFUNDED: "badge-soft-slate",
        }
        return mapping.get(self.payment_status, "badge-soft-slate")

    def get_tracking_timeline(self):
        history_map = {h.status: h for h in self.status_history.all().order_by("created_at")}
        current_idx = self.status_step_index
        labels = dict(self.OrderStatus.choices)
        icons = {
            self.OrderStatus.ORDER_PLACED: "bi-bag-check",
            self.OrderStatus.ORDER_CONFIRMED: "bi-patch-check",
            self.OrderStatus.PROCESSING: "bi-box-seam",
            self.OrderStatus.SHIPPED: "bi-truck",
            self.OrderStatus.OUT_FOR_DELIVERY: "bi-geo-alt",
            self.OrderStatus.DELIVERED: "bi-house-check",
        }
        steps = []
        for idx, code in enumerate(self.STATUS_FLOW):
            entry = history_map.get(code)
            completed = current_idx >= idx if current_idx >= 0 else (entry is not None)
            is_current = (current_idx == idx)
            steps.append(
                {
                    "code": code,
                    "label": labels[code],
                    "icon": icons[code],
                    "completed": completed,
                    "current": is_current,
                    "timestamp": entry.created_at if entry else None,
                    "note": entry.note if entry else "",
                }
            )
        return steps


class OrderItem(models.Model):
    """Immutable snapshot of a purchased product inside an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="order_items"
    )
    product_name = models.CharField(max_length=200)
    product_image_url = models.CharField(max_length=500, blank=True, default="")
    quantity = models.PositiveIntegerField()
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
    original_price_at_purchase = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    class Meta:
        db_table = "order_items"

    def __str__(self):
        return f"{self.product_name} x {self.quantity} ({self.order.order_number})"

    @property
    def line_total(self):
        return (self.price_at_purchase * self.quantity).quantize(Decimal("0.01"))


class OrderStatusHistory(models.Model):
    """Audit trail of every order status update for real database-backed tracking."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    status = models.CharField(max_length=25, choices=Order.OrderStatus.choices)
    note = models.CharField(max_length=255, blank=True, default="")
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_updates",
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "order_status_history"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order.order_number} -> {self.get_status_display()}"
