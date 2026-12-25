from django.contrib import admin

from reviews.models import Review


@admin.action(description="Approve selected reviews")
def approve(modeladmin, request, queryset):
    queryset.update(moderation=Review.Moderation.APPROVED)


@admin.action(description="Reject selected reviews")
def reject(modeladmin, request, queryset):
    queryset.update(moderation=Review.Moderation.REJECTED)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "title", "is_verified_purchase", "moderation", "created_at")
    list_filter = ("moderation", "rating", "is_verified_purchase", "created_at")
    list_editable = ("moderation",)
    search_fields = ("title", "body", "product__name", "product__sku", "user__email")
    raw_id_fields = ("product", "user")
    actions = [approve, reject]
