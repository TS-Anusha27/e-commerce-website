from decimal import Decimal
from rest_framework import serializers
from categories.models import Category
from .models import Product, ProductImage


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("id", "image", "alt_text", "sort_order")


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    effective_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    stock_status_label = serializers.CharField(read_only=True)
    gallery_images = ProductImageSerializer(many=True, read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "description",
            "short_description",
            "category",
            "category_name",
            "category_slug",
            "price",
            "discounted_price",
            "effective_price",
            "discount_percentage",
            "stock_quantity",
            "in_stock",
            "is_low_stock",
            "stock_status_label",
            "image",
            "image_url",
            "gallery_images",
            "rating",
            "review_count",
            "specifications",
            "is_featured",
            "is_bestseller",
            "is_active",
            "sales_count",
            "created_at",
        )
        read_only_fields = ("id", "slug", "rating", "review_count", "sales_count", "created_at")

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return ""

    def validate(self, attrs):
        price = attrs.get("price", getattr(self.instance, "price", None))
        discounted = attrs.get("discounted_price", getattr(self.instance, "discounted_price", None))
        if price is not None and price <= Decimal("0"):
            raise serializers.ValidationError({"price": "Price must be greater than zero."})
        if discounted is not None:
            if discounted <= Decimal("0"):
                raise serializers.ValidationError(
                    {"discounted_price": "Discounted price must be greater than zero."}
                )
            if price is not None and discounted >= price:
                raise serializers.ValidationError(
                    {"discounted_price": "Discounted price must be less than the regular price."}
                )
        return attrs
