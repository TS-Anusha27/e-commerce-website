from django.db.models import Count, ProtectedError, Q
from rest_framework import status, viewsets
from rest_framework.response import Response
from config.permissions import IsAdminOrReadOnly
from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "description"]

    def get_queryset(self):
        return Category.objects.annotate(
            product_count=Count("products", filter=Q(products__is_active=True))
        ).order_by("name")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            return Response(
                {
                    "success": False,
                    "message": "Cannot delete this category because products are still assigned to it.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"success": True, "message": "Category deleted."}, status=status.HTTP_200_OK)
