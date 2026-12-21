from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from products.models import Product
from .models import CartItem
from .serializers import CartSerializer
from .utils import get_or_create_cart


class CartAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        cart = get_or_create_cart(request)
        serializer = CartSerializer(cart, context={"request": request})
        return Response({"success": True, "cart": serializer.data})


class CartAddItemAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        product_id = request.data.get("product_id")
        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a valid positive number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if quantity < 1:
            return Response(
                {"success": False, "message": "Quantity must be at least 1."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        product = get_object_or_404(Product, pk=product_id, is_active=True)
        if product.stock_quantity <= 0:
            return Response(
                {"success": False, "message": f"{product.name} is currently out of stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cart = get_or_create_cart(request)
        item = CartItem.objects.filter(cart=cart, product=product).first()
        new_qty = (item.quantity + quantity) if item else quantity

        if new_qty > product.stock_quantity:
            return Response(
                {
                    "success": False,
                    "message": f"Only {product.stock_quantity} unit(s) of {product.name} available in stock.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if item:
            item.quantity = new_qty
            item.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(cart=cart, product=product, quantity=quantity)

        serializer = CartSerializer(cart, context={"request": request})
        return Response(
            {
                "success": True,
                "message": f"{product.name} added to your cart.",
                "cart": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class CartItemUpdateDeleteAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def _get_item(self, request, item_id):
        cart = get_or_create_cart(request)
        return cart, get_object_or_404(CartItem, pk=item_id, cart=cart)

    def patch(self, request, item_id):
        cart, item = self._get_item(request, item_id)
        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if quantity <= 0:
            item.delete()
            msg = "Item removed from cart."
        else:
            if not item.product.is_active or item.product.stock_quantity <= 0:
                return Response(
                    {"success": False, "message": "This product is no longer available."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if quantity > item.product.stock_quantity:
                return Response(
                    {
                        "success": False,
                        "message": f"Only {item.product.stock_quantity} unit(s) available in stock.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            item.quantity = quantity
            item.save(update_fields=["quantity"])
            msg = "Cart updated."

        serializer = CartSerializer(cart, context={"request": request})
        return Response({"success": True, "message": msg, "cart": serializer.data})

    def delete(self, request, item_id):
        cart, item = self._get_item(request, item_id)
        name = item.product.name
        item.delete()
        serializer = CartSerializer(cart, context={"request": request})
        return Response(
            {
                "success": True,
                "message": f"Removed {name} from your cart.",
                "cart": serializer.data,
            }
        )


class CartClearAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        cart = get_or_create_cart(request)
        cart.items.all().delete()
        serializer = CartSerializer(cart, context={"request": request})
        return Response({"success": True, "message": "Cart cleared.", "cart": serializer.data})
