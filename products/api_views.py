from django.db.models import Case, DecimalField, F, Q, When
from rest_framework import viewsets
from config.permissions import IsAdminOrReadOnly
from .models import Product
from .serializers import ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        is_admin = bool(user and user.is_authenticated and user.is_admin_user)
        qs = Product.objects.select_related("category").prefetch_related("gallery_images")
        if not is_admin:
            qs = qs.filter(is_active=True)

        qs = qs.annotate(
            sort_price=Case(
                When(discounted_price__isnull=False, discounted_price__lt=F("price"), then=F("discounted_price")),
                default=F("price"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )

        params = self.request.query_params
        q = (params.get("search") or params.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q))

        category = params.get("category")
        if category:
            if category.isdigit():
                qs = qs.filter(category_id=int(category))
            else:
                qs = qs.filter(category__slug=category)

        min_price = params.get("min_price")
        max_price = params.get("max_price")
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

        min_rating = params.get("rating")
        if min_rating:
            try:
                qs = qs.filter(rating__gte=float(min_rating))
            except ValueError:
                pass

        if params.get("featured") == "1":
            qs = qs.filter(is_featured=True)
        if params.get("bestseller") == "1":
            qs = qs.filter(is_bestseller=True)
        if params.get("offers") == "1":
            qs = qs.filter(discounted_price__isnull=False, discounted_price__lt=F("price"))
        if params.get("in_stock") == "1":
            qs = qs.filter(stock_quantity__gt=0)

        ordering = params.get("ordering") or params.get("sort") or "newest"
        sort_map = {
            "price_asc": "sort_price",
            "price_desc": "-sort_price",
            "sort_price": "sort_price",
            "-sort_price": "-sort_price",
            "newest": "-created_at",
            "popularity": "-sales_count",
            "rating": "-rating",
            "-rating": "-rating",
        }
        return qs.order_by(sort_map.get(ordering, "-created_at"), "-id")
