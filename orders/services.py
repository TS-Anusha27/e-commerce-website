from django.conf import settings
from django.db import transaction
from django.utils import timezone
from products.models import Product
from .models import Order, OrderItem, OrderStatusHistory


class OrderError(Exception):
    """Domain exception for checkout and order state transition failures."""


def create_order_from_cart(user, cart, shipping_data, payment_method):
    """Atomically validate stock, snapshot purchase prices, create order, and decrement stock."""
    if payment_method == Order.PaymentMethod.ONLINE and not settings.PAYMENT_GATEWAY_ENABLED:
        raise OrderError(
            "Online payment gateway is not configured. Please choose Cash on Delivery."
        )

    with transaction.atomic():
        cart_items = list(cart.items.select_related("product").select_for_update())
        if not cart_items:
            raise OrderError("Your shopping cart is empty.")

        product_ids = [ci.product_id for ci in cart_items]
        products_map = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids)
        }

        for ci in cart_items:
            product = products_map.get(ci.product_id)
            if not product or not product.is_active:
                raise OrderError(f"{ci.product.name} is no longer available.")
            if ci.quantity < 1:
                raise OrderError(f"Invalid quantity for {product.name}.")
            if ci.quantity > product.stock_quantity:
                raise OrderError(
                    f"Insufficient stock for {product.name}. Only {product.stock_quantity} left."
                )

        totals = cart.get_totals()
        initial_payment_status = (
            Order.PaymentStatus.PENDING
            if payment_method == Order.PaymentMethod.COD
            else Order.PaymentStatus.PENDING_VERIFICATION
        )

        order = Order.objects.create(
            user=user,
            full_name=shipping_data["full_name"].strip(),
            phone=shipping_data["phone"].strip(),
            email=shipping_data["email"].strip().lower(),
            street_address=shipping_data["street_address"].strip(),
            city=shipping_data["city"].strip(),
            state=shipping_data["state"].strip(),
            postal_code=shipping_data["postal_code"].strip(),
            country=shipping_data.get("country", "India").strip() or "India",
            order_notes=shipping_data.get("order_notes", "").strip(),
            subtotal=totals["subtotal"],
            discount_amount=totals["discount_amount"],
            delivery_charge=totals["delivery_charge"],
            tax_amount=totals["tax_amount"],
            total_amount=totals["total"],
            payment_method=payment_method,
            payment_status=initial_payment_status,
            order_status=Order.OrderStatus.ORDER_PLACED,
        )

        for ci in cart_items:
            product = products_map[ci.product_id]
            image_url = product.image.url if product.image else ""
            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                product_image_url=image_url,
                quantity=ci.quantity,
                price_at_purchase=product.effective_price,
                original_price_at_purchase=product.price,
            )
            product.stock_quantity -= ci.quantity
            product.sales_count += ci.quantity
            product.save(update_fields=["stock_quantity", "sales_count"])

        OrderStatusHistory.objects.create(
            order=order,
            status=Order.OrderStatus.ORDER_PLACED,
            note="Order placed successfully and queued for confirmation.",
            updated_by=user,
        )

        # Clear cart after successful order creation
        cart.items.all().delete()

        # Save default shipping details on user profile if empty
        if not user.default_address:
            user.default_address = order.street_address
            user.default_city = order.city
            user.default_state = order.state
            user.default_postal_code = order.postal_code
            user.default_country = order.country
            if not user.phone:
                user.phone = order.phone
            user.save(
                update_fields=[
                    "default_address",
                    "default_city",
                    "default_state",
                    "default_postal_code",
                    "default_country",
                    "phone",
                ]
            )

        return order


def cancel_order(order, actor, reason="", allow_admin_override=False):
    """Cancel an order and atomically restore product stock quantities."""
    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        if locked.order_status == Order.OrderStatus.CANCELLED:
            raise OrderError("This order has already been cancelled.")
        if locked.order_status == Order.OrderStatus.DELIVERED:
            raise OrderError("Delivered orders cannot be cancelled.")
        if not allow_admin_override and not locked.can_cancel:
            raise OrderError(
                f"Orders in '{locked.get_order_status_display()}' status can no longer be cancelled."
            )

        for item in locked.items.select_related("product"):
            if item.product:
                prod = Product.objects.select_for_update().get(pk=item.product_id)
                prod.stock_quantity += item.quantity
                prod.sales_count = max(0, prod.sales_count - item.quantity)
                prod.save(update_fields=["stock_quantity", "sales_count"])

        locked.order_status = Order.OrderStatus.CANCELLED
        locked.cancellation_reason = reason.strip()
        locked.cancelled_at = timezone.now()
        if locked.payment_status == Order.PaymentStatus.PAID:
            locked.payment_status = Order.PaymentStatus.REFUNDED
        locked.save(update_fields=["order_status", "cancellation_reason", "cancelled_at", "payment_status", "updated_at"])

        OrderStatusHistory.objects.create(
            order=locked,
            status=Order.OrderStatus.CANCELLED,
            note=reason.strip() or f"Order cancelled by {'Admin' if actor.is_admin_user and actor != locked.user else 'Customer'}.",
            updated_by=actor,
        )
        return locked


def update_order_status(order, new_status, actor, note="", payment_status=None):
    """Update order status by Admin and record status history timeline entry."""
    valid_statuses = dict(Order.OrderStatus.choices)
    if new_status not in valid_statuses:
        raise OrderError("Invalid order status.")

    if new_status == Order.OrderStatus.CANCELLED:
        return cancel_order(order, actor=actor, reason=note, allow_admin_override=True)

    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        locked.order_status = new_status
        update_fields = ["order_status", "updated_at"]

        if payment_status and payment_status in dict(Order.PaymentStatus.choices):
            locked.payment_status = payment_status
            update_fields.append("payment_status")
        elif new_status == Order.OrderStatus.DELIVERED and locked.payment_method == Order.PaymentMethod.COD:
            locked.payment_status = Order.PaymentStatus.PAID
            update_fields.append("payment_status")

        locked.save(update_fields=update_fields)
        OrderStatusHistory.objects.create(
            order=locked,
            status=new_status,
            note=note.strip() or f"Order marked as {valid_statuses[new_status]}.",
            updated_by=actor,
        )
        return locked
