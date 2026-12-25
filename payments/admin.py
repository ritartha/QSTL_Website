from django.contrib import admin

from payments.models import Payment, Refund, WebhookEvent


class RefundInline(admin.TabularInline):
    model = Refund
    extra = 0
    raw_id_fields = ("approved_by",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("provider_order_id", "provider_payment_id", "order", "provider", "amount", "currency", "status", "verified_at", "created_at")
    list_filter = ("status", "provider", "currency", "created_at")
    search_fields = ("provider_order_id", "provider_payment_id", "order__order_number", "order__user__email")
    date_hierarchy = "created_at"
    raw_id_fields = ("order",)
    readonly_fields = ("provider_order_id", "provider_payment_id", "amount", "currency", "raw_payload", "verified_at", "created_at", "updated_at")
    inlines = [RefundInline]


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("id", "payment", "amount", "status", "provider_refund_id", "approved_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("payment__provider_order_id", "provider_refund_id", "reason")
    raw_id_fields = ("payment", "approved_by")


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    """Read-only audit trail of provider webhooks."""

    list_display = ("event_id", "provider", "event_type", "processed_at", "created_at")
    list_filter = ("provider", "event_type", "created_at")
    search_fields = ("event_id", "event_type")
    readonly_fields = ("provider", "event_id", "event_type", "payload", "processed_at", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
