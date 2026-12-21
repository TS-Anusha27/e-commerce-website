from django.shortcuts import render
from .utils import get_or_create_cart


def cart_detail_view(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related("product", "product__category").all()
    totals = cart.get_totals()
    has_stock_issue = any(
        (not item.product.is_active) or (item.quantity > item.product.stock_quantity)
        for item in items
    )
    return render(
        request,
        "cart/cart.html",
        {
            "cart": cart,
            "items": items,
            "totals": totals,
            "has_stock_issue": has_stock_issue,
        },
    )
