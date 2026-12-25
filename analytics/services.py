import json

from django.core.serializers.json import DjangoJSONEncoder

from analytics.models import ActivityLog


def _clean(data):
    """Round-trip through JSON so Decimals, dates and UUIDs are storable."""
    if data is None:
        return None
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder, default=str))


def client_ip(request):
    return request.META.get("REMOTE_ADDR") if request else None


def log_activity(request, action, instance=None, before=None, after=None, actor=None):
    user = actor or (getattr(request, "user", None) if request else None)
    return ActivityLog.objects.create(
        actor=user if user is not None and user.is_authenticated else None,
        action=action,
        object_type=instance._meta.label if instance is not None else "",
        object_id=str(getattr(instance, "pk", "")) if instance is not None else "",
        before=_clean(before),
        after=_clean(after),
        ip_address=client_ip(request),
    )
