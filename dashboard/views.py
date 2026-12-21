import json
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from categories.models import Category
from orders.models import Order
from orders.services import OrderError, update_order_status
from products.models import Product, ProductImage
from .decorators import admin_required
from .forms import CategoryForm, ProductForm


def compute_dashboard_stats():
    """Aggregate real database statistics and chart datasets for the Admin Dashboard."""
    now = timezone.now()
    active_orders_qs = Order.objects.exclude(order_status=Order.OrderStatus.CANCELLED)

    total_products = Product.objects.count()
    total_users = User.objects.filter(role=User.Role.CUSTOMER).count()
    total_orders = Order.objects.count()
    total_revenue = active_orders_qs.aggregate(total=Sum("total_amount"))["total"] or 0
    pending_orders = Order.objects.filter(
        order_status__in=[
            Order.OrderStatus.ORDER_PLACED,
            Order.OrderStatus.ORDER_CONFIRMED,
            Order.OrderStatus.PROCESSING,
        ]
    ).count()
    low_stock_products = Product.objects.filter(
        stock_quantity__lte=settings.LOW_STOCK_THRESHOLD, is_active=True
    ).count()

    # Build last 6 months series
    six_months_ago = (now.replace(day=1) - timedelta(days=150)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_qs = (
        active_orders_qs.filter(created_at__gte=six_months_ago)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(order_count=Count("id"), revenue=Sum("total_amount"))
        .order_by("month")
    )
    monthly_map = {}
    for row in monthly_qs:
        key = row["month"].strftime("%Y-%m")
        monthly_map[key] = {
            "orders": row["order_count"],
            "revenue": float(row["revenue"] or 0),
        }

    month_labels = []
    monthly_sales = []
    monthly_revenue = []
    cursor = now.replace(day=1)
    months_list = []
    for _ in range(6):
        months_list.append(cursor)
        prev = (cursor - timedelta(days=1)).replace(day=1)
        cursor = prev
    months_list.reverse()

    for m in months_list:
        key = m.strftime("%Y-%m")
        month_labels.append(m.strftime("%b %Y"))
        entry = monthly_map.get(key, {"orders": 0, "revenue": 0.0})
        monthly_sales.append(entry["orders"])
        monthly_revenue.append(round(entry["revenue"], 2))

    # Order status distribution
    status_counts = (
        Order.objects.values("order_status")
        .annotate(count=Count("id"))
    )
    status_map = {r["order_status"]: r["count"] for r in status_counts}
    order_status_labels = []
    order_status_data = []
    for code, label in Order.OrderStatus.choices:
        cnt = status_map.get(code, 0)
        if cnt > 0:
            order_status_labels.append(label)
            order_status_data.append(cnt)

    # Best-selling products
    top_products = list(
        Product.objects.filter(sales_count__gt=0)
        .order_by("-sales_count")[:6]
        .values("name", "sales_count")
    )
    best_seller_labels = [p["name"][:22] for p in top_products]
    best_seller_data = [p["sales_count"] for p in top_products]

    return {
        "total_products": total_products,
        "total_users": total_users,
        "total_orders": total_orders,
        "total_revenue": float(total_revenue),
        "pending_orders": pending_orders,
        "low_stock_products": low_stock_products,
        "charts": {
            "month_labels": month_labels,
            "monthly_sales": monthly_sales,
            "monthly_revenue": monthly_revenue,
            "order_status_labels": order_status_labels or ["No Orders Yet"],
            "order_status_data": order_status_data or [1],
            "best_seller_labels": best_seller_labels or ["No Sales Yet"],
            "best_seller_data": best_seller_data or [0],
        },
    }


@admin_required
def overview_view(request):
    stats = compute_dashboard_stats()
    recent_orders = Order.objects.select_related("user").order_by("-created_at")[:6]
    low_stock_items = (
        Product.objects.select_related("category")
        .filter(stock_quantity__lte=settings.LOW_STOCK_THRESHOLD, is_active=True)
        .order_by("stock_quantity")[:5]
    )
    return render(
        request,
        "dashboard/overview.html",
        {
            "stats": stats,
            "charts_json": json.dumps(stats["charts"]),
            "recent_orders": recent_orders,
            "low_stock_items": low_stock_items,
            "active_nav": "overview",
        },
    )


# ---------------- Product Management ----------------
@admin_required
def products_list_view(request):
    qs = Product.objects.select_related("category").order_by("-created_at")
    q = (request.GET.get("q") or "").strip()
    cat_id = (request.GET.get("category") or "").strip()
    stock = (request.GET.get("stock") or "").strip()

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__name__icontains=q))
    if cat_id.isdigit():
        qs = qs.filter(category_id=int(cat_id))
    if stock == "low":
        qs = qs.filter(stock_quantity__gt=0, stock_quantity__lte=settings.LOW_STOCK_THRESHOLD)
    elif stock == "out":
        qs = qs.filter(stock_quantity=0)
    elif stock == "in":
        qs = qs.filter(stock_quantity__gt=settings.LOW_STOCK_THRESHOLD)

    page_obj = Paginator(qs, 12).get_page(request.GET.get("page", 1))
    categories = Category.objects.order_by("name")
    return render(
        request,
        "dashboard/products.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "q": q,
            "selected_category": cat_id,
            "selected_stock": stock,
            "low_stock_threshold": settings.LOW_STOCK_THRESHOLD,
            "active_nav": "products",
        },
    )


@admin_required
def product_create_view(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            for img in request.FILES.getlist("gallery_images"):
                ProductImage.objects.create(product=product, image=img, alt_text=product.name)
            messages.success(request, f"Product '{product.name}' created successfully.")
            return redirect("dashboard:products")
    else:
        form = ProductForm()
    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "is_edit": False, "active_nav": "products"},
    )


@admin_required
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            for img in request.FILES.getlist("gallery_images"):
                ProductImage.objects.create(product=product, image=img, alt_text=product.name)
            messages.success(request, f"Product '{product.name}' updated successfully.")
            return redirect("dashboard:products")
    else:
        form = ProductForm(instance=product)
    return render(
        request,
        "dashboard/product_form.html",
        {
            "form": form,
            "product": product,
            "is_edit": True,
            "active_nav": "products",
        },
    )


@admin_required
@require_POST
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.success(request, f"Product '{name}' deleted.")
    return redirect("dashboard:products")


# ---------------- Category Management ----------------
@admin_required
def categories_view(request):
    edit_id = request.GET.get("edit")
    editing_cat = Category.objects.filter(pk=edit_id).first() if edit_id and edit_id.isdigit() else None

    if request.method == "POST":
        cat_pk = request.POST.get("category_id")
        instance = get_object_or_404(Category, pk=cat_pk) if cat_pk else None
        form = CategoryForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.name}' saved successfully.")
            return redirect("dashboard:categories")
    else:
        form = CategoryForm(instance=editing_cat)

    categories = Category.objects.annotate(
        product_count=Count("products")
    ).order_by("name")
    return render(
        request,
        "dashboard/categories.html",
        {
            "categories": categories,
            "form": form,
            "editing_cat": editing_cat,
            "active_nav": "categories",
        },
    )


@admin_required
@require_POST
def category_delete_view(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    try:
        name = cat.name
        cat.delete()
        messages.success(request, f"Category '{name}' deleted.")
    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{cat.name}' because products are still assigned to it.",
        )
    return redirect("dashboard:categories")


# ---------------- Order Management ----------------
@admin_required
def orders_list_view(request):
    qs = Order.objects.select_related("user").prefetch_related("items").order_by("-created_at")
    q = (request.GET.get("q") or "").strip()
    status_filter = (request.GET.get("status") or "").strip()
    date_from = (request.GET.get("date_from") or "").strip()
    date_to = (request.GET.get("date_to") or "").strip()

    if q:
        qs = qs.filter(
            Q(order_number__icontains=q)
            | Q(user__email__icontains=q)
            | Q(full_name__icontains=q)
        )
    if status_filter in dict(Order.OrderStatus.choices):
        qs = qs.filter(order_status=status_filter)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page", 1))
    return render(
        request,
        "dashboard/orders.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status_filter": status_filter,
            "date_from": date_from,
            "date_to": date_to,
            "status_choices": Order.OrderStatus.choices,
            "active_nav": "orders",
        },
    )


@admin_required
def order_detail_view(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related("user").prefetch_related("items__product", "status_history__updated_by"),
        order_number=order_number,
    )
    if request.method == "POST":
        new_status = request.POST.get("order_status")
        payment_status = request.POST.get("payment_status")
        note = request.POST.get("note", "")
        try:
            update_order_status(order, new_status, actor=request.user, note=note, payment_status=payment_status)
            messages.success(request, f"Order {order.order_number} updated successfully.")
            return redirect("dashboard:order_detail", order_number=order.order_number)
        except OrderError as exc:
            messages.error(request, str(exc))

    return render(
        request,
        "dashboard/order_detail.html",
        {
            "order": order,
            "timeline": order.get_tracking_timeline(),
            "status_choices": Order.OrderStatus.choices,
            "payment_status_choices": Order.PaymentStatus.choices,
            "active_nav": "orders",
        },
    )


# ---------------- User Management ----------------
@admin_required
def users_list_view(request):
    qs = User.objects.annotate(
        orders_count=Count("orders"),
        total_spent=Sum("orders__total_amount", filter=~Q(orders__order_status=Order.OrderStatus.CANCELLED)),
    ).order_by("-date_joined")
    q = (request.GET.get("q") or "").strip()
    role = (request.GET.get("role") or "").strip()

    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
    if role in dict(User.Role.choices):
        qs = qs.filter(role=role)

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page", 1))
    return render(
        request,
        "dashboard/users.html",
        {
            "page_obj": page_obj,
            "q": q,
            "role_filter": role,
            "role_choices": User.Role.choices,
            "active_nav": "users",
        },
    )


@admin_required
def user_detail_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    orders = target_user.orders.prefetch_related("items").order_by("-created_at")

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "toggle_active":
            if target_user == request.user:
                messages.error(request, "You cannot deactivate your own admin account.")
            else:
                target_user.is_active = not target_user.is_active
                target_user.save(update_fields=["is_active"])
                state = "activated" if target_user.is_active else "deactivated"
                messages.success(request, f"Account for {target_user.email} has been {state}.")
        elif action == "change_role":
            new_role = request.POST.get("role")
            if target_user == request.user and new_role != User.Role.ADMIN:
                messages.error(request, "You cannot remove Admin privileges from your own account.")
            elif new_role in dict(User.Role.choices):
                target_user.role = new_role
                target_user.save()
                messages.success(request, f"Role updated to {target_user.get_role_display()}.")
        return redirect("dashboard:user_detail", pk=target_user.pk)

    return render(
        request,
        "dashboard/user_detail.html",
        {"target_user": target_user, "orders": orders, "active_nav": "users"},
    )


# ---------------- Inventory Management ----------------
@admin_required
def inventory_view(request):
    if request.method == "POST":
        product_id = request.POST.get("product_id")
        try:
            new_stock = int(request.POST.get("stock_quantity", 0))
            if new_stock < 0:
                raise ValueError
        except ValueError:
            messages.error(request, "Stock quantity must be a non-negative integer.")
            return redirect("dashboard:inventory")
        product = get_object_or_404(Product, pk=product_id)
        product.stock_quantity = new_stock
        product.save(update_fields=["stock_quantity"])
        messages.success(request, f"Updated stock for {product.name} to {new_stock}.")
        return redirect("dashboard:inventory")

    qs = Product.objects.select_related("category").order_by("stock_quantity", "name")
    filter_type = (request.GET.get("filter") or "").strip()
    if filter_type == "low":
        qs = qs.filter(stock_quantity__gt=0, stock_quantity__lte=settings.LOW_STOCK_THRESHOLD)
    elif filter_type == "out":
        qs = qs.filter(stock_quantity=0)

    summary = {
        "total": Product.objects.count(),
        "in_stock": Product.objects.filter(stock_quantity__gt=settings.LOW_STOCK_THRESHOLD).count(),
        "low_stock": Product.objects.filter(stock_quantity__gt=0, stock_quantity__lte=settings.LOW_STOCK_THRESHOLD).count(),
        "out_of_stock": Product.objects.filter(stock_quantity=0).count(),
    }

    return render(
        request,
        "dashboard/inventory.html",
        {
            "products": qs,
            "summary": summary,
            "filter_type": filter_type,
            "low_stock_threshold": settings.LOW_STOCK_THRESHOLD,
            "active_nav": "inventory",
        },
    )
