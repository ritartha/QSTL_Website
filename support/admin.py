from django.contrib import admin

from support.models import SupportTicket, TicketMessage


class TicketMessageInline(admin.StackedInline):
    model = TicketMessage
    extra = 0
    raw_id_fields = ("author",)


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("subject", "user", "category", "priority", "status", "order", "updated_at")
    list_filter = ("status", "priority", "category", "created_at")
    list_editable = ("priority", "status")
    search_fields = ("subject", "public_id", "user__email", "category", "order__order_number")
    date_hierarchy = "created_at"
    raw_id_fields = ("user", "order")
    readonly_fields = ("public_id", "created_at", "updated_at")
    inlines = [TicketMessageInline]
