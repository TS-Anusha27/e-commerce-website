from django.core.paginator import Paginator
from django.db.models import Count, F, Q, Case, When, DecimalField
from django.shortcuts import get_object_or_404, render
from accounts.models import WishlistItem
from categories.models import Category
from reviews.models import Review
from .models import Product


def _user_wishlist_ids(user):
    if user.is_authenticated:
        return set(WishlistItem.objects.filter(user=user).values_list("product_id", flat=True))
    return set()


def home_view(request):
    categories = Category.objects.annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    ).order_by("name")[:6]

    base_qs = Product.objects.filter(is_active=True).select_related("category")
    featured_products = base_qs.filter(is_featured=True).order_by("-created_at")[:8]
    if not featured_products:
        featured_products = base_qs.order_by("-created_at")[:8]

    bestsellers = base_qs.filter(is_bestseller=True).order_by("-sales_count", "-rating")[:4]
    if not bestsellers:
        bestsellers = base_qs.order_by("-sales_count", "-rating")[:4]

    special_offers = (
        base_qs.filter(discounted_price__isnull=False, discounted_price__lt=F("price"))
        .order_by("-created_at")[:4]
    )

    recent_reviews = (
        Review.objects.select_related("user", "product")
        .filter(rating__gte=4)
        .order_by("-created_at")[:3]
    )

    wishlist_ids = _user_wishlist_ids(request.user)

    return render(
        request,
        "products/home.html",
        {
            "categories": categories,
            "featured_products": featured_products,
            "bestsellers": bestsellers,
            "special_offers": special_offers,
            "recent_reviews": recent_reviews,
            "wishlist_ids": wishlist_ids,
        },
    )


def shop_view(request):
    qs = Product.objects.filter(is_active=True).select_related("category").annotate(
        sort_price=Case(
            When(discounted_price__isnull=False, discounted_price__lt=F("price"), then=F("discounted_price")),
            default=F("price"),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    )

    q = (request.GET.get("q") or "").strip()
    category_slug = (request.GET.get("category") or "").strip()
    min_price = (request.GET.get("min_price") or "").strip()
    max_price = (request.GET.get("max_price") or "").strip()
    min_rating = (request.GET.get("rating") or "").strip()
    offers_only = request.GET.get("offers") == "1"
    in_stock_only = request.GET.get("in_stock") == "1"
    sort = (request.GET.get("sort") or "newest").strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(description__icontains=q)
            | Q(short_description__icontains=q)
            | Q(category__name__icontains=q)
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            qs = qs.filter(category=active_category)

    if min_price:
        try:
            qs = qs.filter(sort_price__gte=float(min_price))
        except ValueError:
            pass

    if max_price:
        try:
            qs = qs.filter(sort_price__lte=float(max_price))
        except ValueError:
            pass

    if min_rating:
        try:
            qs = qs.filter(rating__gte=float(min_rating))
        except ValueError:
            pass

    if offers_only:
        qs = qs.filter(discounted_price__isnull=False, discounted_price__lt=F("price"))

    if in_stock_only:
        qs = qs.filter(stock_quantity__gt=0)

    sort_map = {
        "price_asc": "sort_price",
        "price_desc": "-sort_price",
        "newest": "-created_at",
        "popularity": "-sales_count",
        "rating": "-rating",
    }
    qs = qs.order_by(sort_map.get(sort, "-created_at"), "-id")

    paginator = Paginator(qs, 12)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    ).order_by("name")

    query_params = request.GET.copy()
    query_params.pop("page", None)

    return render(
        request,
        "products/shop.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "active_category": active_category,
            "q": q,
            "selected_category": category_slug,
            "min_price": min_price,
            "max_price": max_price,
            "min_rating": min_rating,
            "offers_only": offers_only,
            "in_stock_only": in_stock_only,
            "sort": sort,
            "query_string": query_params.urlencode(),
            "total_results": paginator.count,
            "wishlist_ids": _user_wishlist_ids(request.user),
        },
    )


def product_detail_view(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("gallery_images"),
        slug=slug,
        is_active=True,
    )
    reviews = product.reviews.select_related("user").order_by("-created_at")
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .order_by("-rating", "-sales_count")[:4]
    )

    user_review = None
    in_wishlist = False
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        in_wishlist = WishlistItem.objects.filter(user=request.user, product=product).exists()

    # Rating breakdown bars (5 down to 1)
    rating_breakdown = []
    total_reviews = reviews.count()
    for star in [5, 4, 3, 2, 1]:
        cnt = reviews.filter(rating=star).count()
        pct = int(round((cnt / total_reviews) * 100)) if total_reviews else 0
        rating_breakdown.append({"star": star, "count": cnt, "percent": pct})

    return render(
        request,
        "products/product_detail.html",
        {
            "product": product,
            "reviews": reviews,
            "user_review": user_review,
            "related_products": related_products,
            "in_wishlist": in_wishlist,
            "rating_breakdown": rating_breakdown,
            "wishlist_ids": _user_wishlist_ids(request.user),
        },
    )


def categories_page_view(request):
    categories = Category.objects.annotate(
        product_count=Count("products", filter=Q(products__is_active=True))
    ).order_by("name")
    return render(request, "products/categories.html", {"categories": categories})


def info_page_view(request, page):
    pages = {
        "about": {
            "title": "About Novara",
            "subtitle": "Thoughtfully curated essentials designed for modern everyday living.",
            "icon": "bi-stars",
        },
        "contact": {
            "title": "Contact Us",
            "subtitle": "We are here to help with orders, returns, and product questions.",
            "icon": "bi-headset",
        },
        "privacy": {
            "title": "Privacy Policy",
            "subtitle": "How we collect, protect, and respect your personal data.",
            "icon": "bi-shield-check",
        },
        "terms": {
            "title": "Terms & Conditions",
            "subtitle": "Clear policies governing shopping, delivery, and returns on Novara.",
            "icon": "bi-file-earmark-text",
        },
    }
    meta = pages.get(page, pages["about"])
    return render(request, "products/info_page.html", {"page_key": page, "meta": meta})
