from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from catalog.models import Category, Product
from catalog.serializers import CategorySerializer, ProductSerializer


class PublicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """Public storefront data: no authentication, so a stale token can never block browsing."""

    authentication_classes = []
    permission_classes = [AllowAny]
    lookup_field = "slug"


class CategoryViewSet(PublicReadOnlyViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    pagination_class = None


class ProductViewSet(PublicReadOnlyViewSet):
    """Only products published in the Django admin are exposed."""

    serializer_class = ProductSerializer
    filterset_fields = ["category__slug", "availability", "purchase_mode", "is_featured"]
    search_fields = ["name", "sku", "short_description"]
    ordering_fields = ["name", "base_price", "created_at"]

    def get_queryset(self):
        return (
            Product.objects.filter(is_published=True, category__is_active=True)
            .select_related("category")
            .prefetch_related("images", "related")
            .order_by("-is_featured", "-created_at")
        )
