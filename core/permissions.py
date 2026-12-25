from rest_framework.permissions import BasePermission


class IsSuperUser(BasePermission):
    """Admin API: authenticated, active Django superuser. Re-checked on every request, never trusted from a token claim."""

    message = "Administrator access required."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and u.is_superuser)


class IsCustomer(BasePermission):
    """Customer API: authenticated, active and not a superuser."""

    message = "Customer account required."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and not u.is_superuser)


class IsVerifiedCustomer(IsCustomer):
    message = "Please verify your email address first."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and bool(getattr(request.user, "email_verified_at", None))
