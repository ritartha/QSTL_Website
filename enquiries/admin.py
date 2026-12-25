from django.contrib import admin

from enquiries.models import Enquiry


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "organisation", "source", "status", "created_at")
    list_filter = ("status", "source", "created_at")
    list_editable = ("status",)
    search_fields = ("name", "email", "phone", "organisation", "subject", "message")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "updated_at")
