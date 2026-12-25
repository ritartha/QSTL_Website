from rest_framework import viewsets

from core.permissions import IsCustomer, IsSuperUser


class OwnedByUserMixin:
    """Customer viewsets only ever see rows owned by request.user, so other ids return 404 not 403."""

    owner_field = "user"

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(**{self.owner_field: self.request.user})

    def perform_create(self, serializer):
        serializer.save(**{self.owner_field: self.request.user})


class CustomerViewSet(OwnedByUserMixin, viewsets.ModelViewSet):
    permission_classes = [IsCustomer]


class AuditedModelViewSetMixin:
    """Every admin write creates an ActivityLog row, so no admin view can skip auditing."""

    def _log(self, action, instance, before=None, after=None):
        from analytics.services import log_activity

        log_activity(self.request, action, instance, before=before, after=after)

    def perform_create(self, serializer):
        instance = serializer.save()
        self._log("create", instance, after=serializer.data)

    def perform_update(self, serializer):
        before = type(serializer.instance).objects.filter(pk=serializer.instance.pk).values().first()
        instance = serializer.save()
        self._log("update", instance, before=before, after=serializer.data)

    def perform_destroy(self, instance):
        before = type(instance).objects.filter(pk=instance.pk).values().first()
        self._log("delete", instance, before=before)
        instance.delete()


class AdminModelViewSet(AuditedModelViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsSuperUser]
