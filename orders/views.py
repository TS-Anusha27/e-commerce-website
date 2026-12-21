from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cart.utils import get_or_create_cart
from .forms import CheckoutForm
from .models import Order
from .services import OrderError, cancel_order, create_order_from_cart


@login_required
def checkout_view(request):
    cart = get_or_create_cart(request)
    items = list(cart.items.select_related("product", "product__category"))
    if not items:
        messages.warning(request, "Your cart is empty. Add products before checking out.")
        return redirect("products:shop")

    totals = cart.get_totals()
    stock_errors = [
        f"Only {i.product.stock_quantity} unit(s) of {i.product.name} left in stock."
        for i in items
        if (not i.product.is_active) or (i.quantity > i.product.stock_quantity)
    ]

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if stock_errors:
            for err in stock_errors:
                messages.error(request, err)
        elif form.is_valid():
            try:
                order = create_order_from_cart(
                    user=request.user,
                    cart=cart,
                    shipping_data=form.cleaned_data,
                    payment_method=form.cleaned_data["payment_method"],
                )
                return redirect("orders:confirmation", order_number=order.order_number)
            except OrderError as exc:
                messages.error(request, str(exc))
    else:
        initial = {
            "full_name": request.user.full_name,
            "phone": request.user.phone,
            "email": request.user.email,
            "street_address": request.user.default_address,
            "city": request.user.default_city,
            "state": request.user.default_state,
            "postal_code": request.user.default_postal_code,
            "country": request.user.default_country or "India",
            "payment_method": Order.PaymentMethod.COD,
        }
        form = CheckoutForm(initial=initial)

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "items": items,
            "totals": totals,
            "stock_errors": stock_errors,
            "payment_gateway_enabled": settings.PAYMENT_GATEWAY_ENABLED,
            "payment_gateway_name": settings.PAYMENT_GATEWAY_NAME,
        },
    )


@login_required
def order_confirmation_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related("items", "status_history"),
        order_number=order_number,
        user=request.user,
    )
    return render(request, "orders/confirmation.html", {"order": order})


@login_required
def my_orders_view(request):
    status_filter = (request.GET.get("status") or "").strip()
    orders_qs = request.user.orders.prefetch_related("items", "status_history").order_by("-created_at")
    if status_filter and status_filter in dict(Order.OrderStatus.choices):
        orders_qs = orders_qs.filter(order_status=status_filter)

    return render(
        request,
        "orders/my_orders.html",
        {
            "orders": orders_qs,
            "status_filter": status_filter,
            "status_choices": Order.OrderStatus.choices,
        },
    )


@login_required
def order_detail_view(request, order_number):
    qs = Order.objects.prefetch_related("items__product", "status_history__updated_by")
    if request.user.is_admin_user:
        order = get_object_or_404(qs, order_number=order_number)
    else:
        order = get_object_or_404(qs, order_number=order_number, user=request.user)

    timeline = order.get_tracking_timeline()
    return render(
        request,
        "orders/order_detail.html",
        {"order": order, "timeline": timeline},
    )


@login_required
@require_POST
def cancel_order_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    reason = request.POST.get("reason", "").strip()
    try:
        cancel_order(order, actor=request.user, reason=reason, allow_admin_override=False)
        messages.success(request, f"Order {order.order_number} has been cancelled and stock restored.")
    except OrderError as exc:
        messages.error(request, str(exc))
    return redirect("orders:detail", order_number=order.order_number)
