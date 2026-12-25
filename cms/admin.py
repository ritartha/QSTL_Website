from django.contrib import admin

from cms.models import Announcement, Banner, MediaAsset, Page, PageSection, SiteSettings, Testimonial


class PageSectionInline(admin.StackedInline):
    model = PageSection
    extra = 0
    ordering = ("order", "id")


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "key", "seo_title", "updated_at")
    search_fields = ("title", "key", "seo_title", "seo_description", "body")
    inlines = [PageSectionInline]


@admin.register(PageSection)
class PageSectionAdmin(admin.ModelAdmin):
    list_display = ("heading", "type", "page", "order", "is_enabled", "updated_at")
    list_filter = ("page", "type", "is_enabled")
    list_editable = ("order", "is_enabled")
    search_fields = ("heading", "subheading", "body")


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("headline", "placement", "starts_at", "ends_at", "order", "is_active")
    list_filter = ("placement", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("headline", "link")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Brand", {"fields": ("site_name", "tagline", "logo", "footer_text")}),
        ("Contact", {"fields": ("contact_email", "contact_phone", "address", "map_embed_url", "social_links")}),
        ("Company & tax", {"fields": ("company_state", "company_gstin")}),
        ("Shipping", {"fields": ("shipping_flat_rate", "free_shipping_above")}),
        ("SEO defaults", {"fields": ("default_seo_title", "default_seo_description")}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("author", "organisation", "order", "is_published", "created_at")
    list_filter = ("is_published",)
    list_editable = ("order", "is_published")
    search_fields = ("author", "organisation", "text")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "published_at", "is_published", "created_at")
    list_filter = ("is_published", "published_at")
    list_editable = ("is_published",)
    search_fields = ("title", "body")
    date_hierarchy = "created_at"


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ("file", "alt_text", "uploaded_by", "created_at")
    search_fields = ("file", "alt_text")
    raw_id_fields = ("uploaded_by",)
