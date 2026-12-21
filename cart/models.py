from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.db import models
from products.models import Product


class Cart(models.Model):
    """Persistent shopping cart tied to a user (or guest session before login)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
        null=True,
        blank=True,
    )
    session_key = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "carts"

    def __str__(self):
        if self.user:
            return f"Cart ({self.user.email})"
        return f"Guest Cart ({self.session_key})"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    def get_totals(self):
        """Calculate authoritative server-side cart totals."""
        items = list(self.items.select_related("product", "product__category"))
        mrp_subtotal = Decimal("0.00")
        subtotal = Decimal("0.00")

        for item in items:
            mrp_subtotal += item.product.price * item.quantity
            subtotal += item.product.effective_price * item.quantity

        discount_amount = (mrp_subtotal - subtotal).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        if subtotal == Decimal("0.00"):
            delivery_charge = Decimal("0.00")
        elif subtotal >= settings.FREE_SHIPPING_THRESHOLD:
            delivery_charge = Decimal("0.00")
        else:
            delivery_charge = settings.FLAT_SHIPPING_FEE

        tax_rate = settings.TAX_RATE_PERCENT
        tax_amount = (subtotal * tax_rate / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        total = (subtotal + delivery_charge + tax_amount).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        free_shipping_remaining = max(
            Decimal("0.00"), settings.FREE_SHIPPING_THRESHOLD - subtotal
        )

        return {
            "mrp_subtotal": mrp_subtotal.quantize(Decimal("0.01")),
            "subtotal": subtotal.quantize(Decimal("0.01")),
            "discount_amount": discount_amount,
            "delivery_charge": delivery_charge.quantize(Decimal("0.01")),
            "tax_amount": tax_amount,
            "tax_rate": tax_rate,
            "total": total,
            "item_count": sum(i.quantity for i in items),
            "free_shipping_remaining": free_shipping_remaining.quantize(Decimal("0.01")),
        }


class CartItem(models.Model):
    """Line item inside a shopping cart."""

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="cart_items"
    )
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cart_items"
        unique_together = ("cart", "product")
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    @property
    def unit_price(self):
        return self.product.effective_price

    @property
    def line_total(self):
        return (self.product.effective_price * self.quantity).quantize(Decimal("0.01"))

    @property
    def line_mrp(self):
        return (self.product.price * self.quantity).quantize(Decimal("0.01"))

    @property
    def line_savings(self):
        return max(Decimal("0.00"), self.line_mrp - self.line_total)
