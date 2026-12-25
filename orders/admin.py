from django.contrib import admin

from orders.models import (
    Coupon,
    Order,
    OrderItem,
    OrderStatusHistory,
    Quotation,
    QuotationDocument,
    QuotationItem,
    QuotationMessage,
)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "kind", "value", "min_order", "used_count", "usage_limit", "per_user_limit", "valid_from", "valid_to", "is_active")
    list_filter = ("kind", "is_active", "valid_to")
    list_editable = ("is_active",)
    search_fields = ("code",)
    readonly_fields = ("used_count", "created_at", "updated_at")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("sku", "name", "product", "variant", "unit_price", "quantity", "gst_rate", "hsn_code", "line_total")
    raw_id_fields = ("product", "variant")


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    can_delete = False
    fields = ("from_status", "to_status", "note", "actor", "created_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "status", "total", "courier", "tracking_number", "invoice_number", "created_at")
    list_filter = ("status", "created_at", "courier")
    search_fields = ("order_number", "public_id", "user__email", "tracking_number", "invoice_number", "buyer_gstin")
    date_hierarchy = "created_at"
    list_select_related = ("user",)
    raw_id_fields = ("user", "coupon", "source_quotation")
    readonly_fields = ("public_id", "order_number", "created_at", "updated_at")
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    fieldsets = (
        (None, {"fields": ("order_number", "public_id", "user", "status")}),
        ("Addresses", {"fields": ("billing_address", "shipping_address", "buyer_gstin")}),
        ("Totals", {"fields": ("subtotal", "discount_total", "cgst", "sgst", "igst", "shipping_total", "total", "coupon")}),
        ("Fulfilment", {"fields": ("courier", "tracking_number", "stock_hold_expires_at")}),
        ("Invoice & source", {"fields": ("invoice_number", "invoice_file", "source_quotation")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0


class QuotationDocumentInline(admin.TabularInline):
    model = QuotationDocument
    extra = 0
    raw_id_fields = ("uploaded_by",)


class QuotationMessageInline(admin.StackedInline):
    model = QuotationMessage
    extra = 0
    raw_id_fields = ("author",)


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "product", "service", "status", "quantity", "total", "valid_until", "created_at")
    list_filter = ("status", "created_at", "valid_until")
    search_fields = ("reference", "public_id", "user__email", "institution", "application")
    date_hierarchy = "created_at"
    list_select_related = ("user", "product", "service")
    raw_id_fields = ("user", "product", "service")
    readonly_fields = ("public_id", "reference", "created_at", "updated_at")
    inlines = [QuotationItemInline, QuotationDocumentInline, QuotationMessageInline]
