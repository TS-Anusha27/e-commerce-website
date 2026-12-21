from rest_framework import serializers
from .models import Cart, CartItem


class CartItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="product.id", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    category_name = serializers.CharField(source="product.category.name", read_only=True)
    image_url = serializers.SerializerMethodField()
    price = serializers.DecimalField(source="product.price", max_digits=10, decimal_places=2, read_only=True)
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(source="product.discount_percentage", read_only=True)
    stock_quantity = serializers.IntegerField(source="product.stock_quantity", read_only=True)
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    line_savings = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = (
            "id",
            "product_id",
            "product_name",
            "product_slug",
            "category_name",
            "image_url",
            "price",
            "unit_price",
            "discount_percentage",
            "stock_quantity",
            "quantity",
            "line_total",
            "line_savings",
        )

    def get_image_url(self, obj):
        if obj.product.image:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.product.image.url) if request else obj.product.image.url
        return ""


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    totals = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ("id", "items", "totals", "updated_at")

    def get_totals(self, obj):
        t = obj.get_totals()
        return {k: (str(v) if not isinstance(v, int) else v) for k, v in t.items()}
