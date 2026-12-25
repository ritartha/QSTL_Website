from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from team.models import TeamMember
from team.serializers import TeamMemberSerializer


class TeamMemberViewSet(viewsets.ReadOnlyModelViewSet):
    """Public: only members published in the Django admin, in admin-defined order."""

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = TeamMemberSerializer
    lookup_field = "slug"
    pagination_class = None
    queryset = TeamMember.objects.filter(is_published=True).order_by("order", "name")
