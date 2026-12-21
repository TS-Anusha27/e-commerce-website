import json
from django import forms
from categories.models import Category
from products.models import Product


class ProductForm(forms.ModelForm):
    specifications_text = forms.CharField(
        required=False,
        label="Specifications (one per line as Key: Value)",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Brand: Novara\nWarranty: 1 Year\nColor: Silver",
            }
        ),
    )

    class Meta:
        model = Product
        fields = (
            "name",
            "sku",
            "category",
            "short_description",
            "description",
            "price",
            "discounted_price",
            "stock_quantity",
            "image",
            "is_featured",
            "is_bestseller",
            "is_active",
        )
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "sku": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. NVR-EL-001"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "short_description": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
            "discounted_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0.01"}),
            "stock_quantity": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "is_featured": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_bestseller": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.specifications:
            lines = [f"{k}: {v}" for k, v in self.instance.specifications.items()]
            self.fields["specifications_text"].initial = "\n".join(lines)

    def clean_specifications_text(self):
        raw = (self.cleaned_data.get("specifications_text") or "").strip()
        if not raw:
            return {}
        if raw.startswith("{"):
            try:
                data = json.loads(raw)
                if isinstance(data, dict):
                    return {str(k).strip(): str(v).strip() for k, v in data.items()}
            except json.JSONDecodeError:
                pass
        specs = {}
        for line in raw.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                if k.strip():
                    specs[k.strip()] = v.strip()
        return specs

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.specifications = self.cleaned_data.get("specifications_text", {})
        if commit:
            instance.save()
        return instance


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description", "icon", "image")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Electronics"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "icon": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. bi-headphones"}),
            "image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*"}),
        }
