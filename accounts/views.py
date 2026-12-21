from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from cart.utils import merge_guest_cart_into_user_cart
from products.models import Product
from .forms import LoginForm, ProfileUpdateForm, RegistrationForm
from .models import NewsletterSubscriber, WishlistItem


def register_view(request):
    if request.user.is_authenticated:
        return redirect("products:home")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.save()
            login(request, user)
            if old_session_key:
                merge_guest_cart_into_user_cart(old_session_key, user)
            messages.success(request, f"Welcome to Novara, {user.full_name}! Your account is ready.")
            return redirect("products:home")
    else:
        form = RegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_admin_user:
            return redirect("dashboard:overview")
        return redirect("products:home")

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(60 * 60 * 24 * 14)
            if old_session_key:
                merge_guest_cart_into_user_cart(old_session_key, user)
            messages.success(request, f"Welcome back, {user.full_name}!")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            if user.is_admin_user:
                return redirect("dashboard:overview")
            return redirect("products:home")
    else:
        form = LoginForm(request=request)

    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out successfully.")
    return redirect("products:home")


@login_required
def profile_view(request):
    profile_form = ProfileUpdateForm(instance=request.user)
    password_form = PasswordChangeForm(user=request.user)
    for field in password_form.fields.values():
        field.widget.attrs["class"] = "form-control"

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            profile_form = ProfileUpdateForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Your profile details have been updated.")
                return redirect("accounts:profile")
        elif action == "change_password":
            password_form = PasswordChangeForm(user=request.user, data=request.POST)
            for field in password_form.fields.values():
                field.widget.attrs["class"] = "form-control"
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Your password has been updated securely.")
                return redirect("accounts:profile")

    recent_orders = request.user.orders.prefetch_related("items")[:5]
    return render(
        request,
        "accounts/profile.html",
        {
            "profile_form": profile_form,
            "password_form": password_form,
            "recent_orders": recent_orders,
        },
    )


@login_required
def wishlist_view(request):
    items = (
        WishlistItem.objects.filter(user=request.user)
        .select_related("product", "product__category")
    )
    return render(request, "accounts/wishlist.html", {"wishlist_items": items})


@login_required
@require_POST
def toggle_wishlist_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
        messages.info(request, f"Removed {product.name} from your wishlist.")
    else:
        messages.success(request, f"Saved {product.name} to your wishlist.")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/"
    return redirect(next_url)
