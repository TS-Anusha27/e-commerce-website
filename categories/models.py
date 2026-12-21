from django.db import models
from django.utils.text import slugify
from config.validators import validate_uploaded_image


class Category(models.Model):
    """Product category model."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True, default="")
    icon = models.CharField(
        max_length=60,
        blank=True,
        default="bi-grid",
        help_text="Bootstrap Icons class name, e.g. bi-laptop",
    )
    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "categories"
        ordering = ["name"]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
