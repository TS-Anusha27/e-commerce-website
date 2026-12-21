from django.conf import settings
from categories.models import Category


def store_context(request):
    """Provide global storefront metadata, categories, cart count, and wishlist count."""
    nav_categories = Category.objects.all().order_by("name")[:8]
    cart_item_count = 0
    wishlist_count = 0

    if request.user.is_authenticated:
        try:
            cart = request.user.cart
            cart_item_count = sum(item.quantity for item in cart.items.all())
        except Exception:
            cart_item_count = 0
        try:
            wishlist_count = request.user.wishlist_items.count()
        except Exception:
            wishlist_count = 0
    else:
        session_key = request.session.session_key
        if session_key:
            try:
                from cart.models import Cart
                cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
                if cart:
                    cart_item_count = sum(item.quantity for item in cart.items.all())
            except Exception:
                cart_item_count = 0

    return {
        "STORE_NAME": settings.STORE_NAME,
        "CURRENCY_SYMBOL": settings.CURRENCY_SYMBOL,
        "FREE_SHIPPING_THRESHOLD": settings.FREE_SHIPPING_THRESHOLD,
        "FLAT_SHIPPING_FEE": settings.FLAT_SHIPPING_FEE,
        "TAX_RATE_PERCENT": settings.TAX_RATE_PERCENT,
        "PAYMENT_GATEWAY_ENABLED": settings.PAYMENT_GATEWAY_ENABLED,
        "PAYMENT_GATEWAY_NAME": settings.PAYMENT_GATEWAY_NAME,
        "nav_categories": nav_categories,
        "cart_item_count": cart_item_count,
        "wishlist_count": wishlist_count,
    }
