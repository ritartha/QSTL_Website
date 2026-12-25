from django.contrib import admin

from services.models import Service, ServiceBooking


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "starting_price", "order", "is_published", "updated_at")
    list_filter = ("is_published",)
    list_editable = ("order", "is_published")
    search_fields = ("title", "slug", "summary", "content")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(ServiceBooking)
class ServiceBookingAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "service", "organisation", "requested_date", "status", "created_at")
    list_filter = ("status", "service", "requested_date", "created_at")
    list_editable = ("status",)
    search_fields = ("name", "email", "phone", "organisation", "message")
    date_hierarchy = "created_at"
    raw_id_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")
