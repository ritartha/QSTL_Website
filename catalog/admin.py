from django.contrib import admin

from catalog.models import Category, Product, ProductDocument, ProductImage, ProductVariant


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "slug", "order", "is_active", "product_count", "updated_at")
    list_filter = ("is_active", "parent")
    list_editable = ("order", "is_active")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Products")
    def product_count(self, obj):
        return obj.products.count()


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    fields = ("image", "alt_text", "order", "is_primary")


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ("sku", "name", "options", "price_override", "stock", "is_active")


class ProductDocumentInline(admin.TabularInline):
    model = ProductDocument
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "category", "purchase_mode", "base_price", "discount_price", "gst_rate", "stock", "availability", "is_published", "is_featured", "updated_at")
    list_filter = ("is_published", "is_featured", "purchase_mode", "availability", "category", "created_at")
    list_editable = ("is_published", "is_featured", "availability")
    search_fields = ("name", "sku", "slug", "hsn_code", "short_description")
    list_select_related = ("category",)
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("related",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [ProductImageInline, ProductVariantInline, ProductDocumentInline]
    fieldsets = (
        (None, {"fields": ("name", "slug", "sku", "category", "short_description", "description", "specifications")}),
        ("Pricing & tax", {"fields": ("purchase_mode", "base_price", "discount_price", "hsn_code", "gst_rate")}),
        ("Inventory & delivery", {"fields": ("stock", "availability", "delivery_estimate", "warranty")}),
        ("Visibility", {"fields": ("is_published", "is_featured", "related")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "product", "price_override", "stock", "is_active")
    list_filter = ("is_active",)
    search_fields = ("sku", "name", "product__name", "product__sku")
    raw_id_fields = ("product",)


@admin.register(ProductDocument)
class ProductDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "product", "kind", "created_at")
    list_filter = ("kind",)
    search_fields = ("title", "product__name", "product__sku")
    raw_id_fields = ("product",)
