from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import Address, CustomerProfile, EmailToken, User


class CustomerProfileInline(admin.StackedInline):
    model = CustomerProfile
    can_delete = False
    extra = 0


class AddressInline(admin.TabularInline):
    model = Address
    extra = 0
    fields = ("kind", "recipient", "phone", "line1", "city", "state", "pin_code", "is_default")


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [CustomerProfileInline, AddressInline]
    ordering = ("-date_joined",)
    list_display = ("email", "first_name", "last_name", "account_type", "organisation", "is_email_verified", "is_active", "is_staff", "is_superuser", "date_joined", "last_login")
    list_filter = ("is_active", "is_staff", "is_superuser", "profile__account_type", "date_joined")
    search_fields = ("email", "first_name", "last_name", "profile__phone", "profile__organisation", "profile__gstin")
    list_select_related = ("profile",)
    date_hierarchy = "date_joined"
    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        ("Verification", {"fields": ("email_verified_at",)}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "username", "password1", "password2")}),)

    @admin.display(description="Account type", ordering="profile__account_type")
    def account_type(self, obj):
        return getattr(getattr(obj, "profile", None), "account_type", "")

    @admin.display(description="Organisation", ordering="profile__organisation")
    def organisation(self, obj):
        return getattr(getattr(obj, "profile", None), "organisation", "")

    @admin.display(boolean=True, description="Email verified")
    def is_email_verified(self, obj):
        return obj.is_email_verified


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "account_type", "organisation", "department", "gstin", "created_at")
    list_filter = ("account_type", "created_at")
    search_fields = ("user__email", "user__first_name", "user__last_name", "phone", "organisation", "gstin")
    raw_id_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("recipient", "user", "kind", "city", "state", "pin_code", "country", "is_default")
    list_filter = ("kind", "is_default", "state", "country")
    search_fields = ("recipient", "user__email", "line1", "city", "pin_code", "phone")
    raw_id_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(EmailToken)
class EmailTokenAdmin(admin.ModelAdmin):
    """Read-only: only token hashes are stored."""

    list_display = ("user", "purpose", "expires_at", "used_at", "created_at")
    list_filter = ("purpose", "created_at")
    search_fields = ("user__email",)
    exclude = ("token_hash",)
    readonly_fields = ("user", "purpose", "expires_at", "used_at", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
