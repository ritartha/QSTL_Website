from django.contrib import admin

from notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "link", "read_at", "created_at")
    list_filter = ("read_at", "created_at")
    search_fields = ("title", "body", "user__email")
    raw_id_fields = ("user",)
