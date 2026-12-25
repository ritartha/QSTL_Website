from django.contrib import admin

from analytics.models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Read-only audit trail."""

    list_display = ("created_at", "actor", "action", "object_type", "object_id", "ip_address")
    list_filter = ("action", "object_type", "created_at")
    search_fields = ("actor__email", "object_type", "object_id", "ip_address")
    date_hierarchy = "created_at"
    readonly_fields = ("actor", "action", "object_type", "object_id", "before", "after", "ip_address", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
