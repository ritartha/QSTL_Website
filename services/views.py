from rest_framework import serializers, viewsets
from rest_framework.permissions import AllowAny

from services.models import Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["slug", "title", "summary", "content", "icon", "image", "starting_price"]


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    """Public: only published services, in admin-defined order."""

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = ServiceSerializer
    lookup_field = "slug"
    pagination_class = None
    queryset = Service.objects.filter(is_published=True).order_by("order", "title")
