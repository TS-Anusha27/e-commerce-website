from django import forms
from django.conf import settings
from .models import Order


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full Name"}),
    )
    phone = forms.CharField(
        max_length=25,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+91 98765 43210"}),
    )
    email = forms.EmailField(
        max_length=255,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )
    street_address = forms.CharField(
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 2, "placeholder": "House/Flat No., Street, Landmark"}
        ),
    )
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "City"}),
    )
    state = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "State"}),
    )
    postal_code = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "PIN / Postal Code"}),
    )
    country = forms.CharField(
        max_length=100,
        initial="India",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Country"}),
    )
    order_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 2, "placeholder": "Delivery instructions (optional)"}
        ),
    )
    payment_method = forms.ChoiceField(choices=Order.PaymentMethod.choices, initial=Order.PaymentMethod.COD)

    def clean_payment_method(self):
        method = self.cleaned_data["payment_method"]
        if method == Order.PaymentMethod.ONLINE and not settings.PAYMENT_GATEWAY_ENABLED:
            raise forms.ValidationError(
                "Online payment gateway credentials are not configured yet. Please select Cash on Delivery."
            )
        return method
