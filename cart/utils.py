from .models import Cart, CartItem


def get_or_create_cart(request):
    """Return persistent user cart if logged in, otherwise session-based guest cart."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user__isnull=True)
    return cart


def merge_guest_cart_into_user_cart(session_key, user):
    """Merge any items from a guest session cart into the authenticated user's cart."""
    if not session_key:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not guest_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for guest_item in guest_cart.items.select_related("product"):
        product = guest_item.product
        if not product.is_active or product.stock_quantity <= 0:
            continue
        existing = CartItem.objects.filter(cart=user_cart, product=product).first()
        if existing:
            new_qty = min(existing.quantity + guest_item.quantity, product.stock_quantity)
            existing.quantity = new_qty
            existing.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(
                cart=user_cart,
                product=product,
                quantity=min(guest_item.quantity, product.stock_quantity),
            )
    guest_cart.delete()
