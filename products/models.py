from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify
from categories.models import Category
from config.validators import validate_uploaded_image


class Product(models.Model):
    """Core product catalog model."""

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sku = models.CharField(max_length=64, unique=True, blank=True, null=True)
    description = models.TextField()
    short_description = models.CharField(max_length=280, blank=True, default="")
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discounted_price = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.00"))
    review_count = models.PositiveIntegerField(default=0)
    specifications = models.JSONField(default=dict, blank=True)
    is_featured = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sales_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["price"]),
            models.Index(fields=["rating"]),
            models.Index(fields=["-sales_count"]),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        if self.price is not None and self.price <= 0:
            raise ValidationError({"price": "Price must be greater than zero."})
        if self.discounted_price is not None:
            if self.discounted_price <= 0:
                raise ValidationError(
                    {"discounted_price": "Discounted price must be greater than zero."}
                )
            if self.price is not None and self.discounted_price >= self.price:
                raise ValidationError(
                    {"discounted_price": "Discounted price must be lower than regular price."}
                )

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        if not self.short_description and self.description:
            self.short_description = self.description[:220]
        super().save(*args, **kwargs)

    @property
    def effective_price(self):
        if self.discounted_price is not None and self.discounted_price < self.price:
            return self.discounted_price
        return self.price

    @property
    def has_discount(self):
        return self.discounted_price is not None and self.discounted_price < self.price

    @property
    def discount_percentage(self):
        if self.has_discount and self.price > 0:
            pct = ((self.price - self.discounted_price) / self.price) * 100
            return int(round(pct))
        return 0

    @property
    def in_stock(self):
        return self.is_active and self.stock_quantity > 0

    @property
    def is_low_stock(self):
        return 0 < self.stock_quantity <= settings.LOW_STOCK_THRESHOLD

    @property
    def stock_status_label(self):
        if self.stock_quantity == 0:
            return "Out of Stock"
        if self.is_low_stock:
            return f"Only {self.stock_quantity} left"
        return "In Stock"

    def refresh_rating(self):
        agg = self.reviews.aggregate(
            avg_rating=models.Avg("rating"),
            total=models.Count("id"),
        )
        avg_val = agg["avg_rating"] or 0
        self.rating = Decimal(str(round(float(avg_val), 2)))
        self.review_count = agg["total"] or 0
        self.save(update_fields=["rating", "review_count"])


class ProductImage(models.Model):
    """Additional gallery images for a product."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="gallery_images"
    )
    image = models.ImageField(
        upload_to="products/gallery/",
        validators=[validate_uploaded_image],
    )
    alt_text = models.CharField(max_length=200, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "product_images"
        ordering = ["sort_order", "created_at"]

    def __str__(self):
        return f"Image for {self.product.name}"
