import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import EmailToken, User

ROLE_CUSTOMER = "customer"
ROLE_ADMIN = "admin"


# ---------- JWT ----------
def issue_tokens(user, role):
    """Create a rotating refresh/access pair. Admin tokens get shorter lifetimes and a role claim."""
    refresh = RefreshToken.for_user(user)
    refresh["role"] = role
    if role == ROLE_ADMIN:
        refresh.set_exp(lifetime=settings.ADMIN_REFRESH_TOKEN_LIFETIME)
        access = refresh.access_token
        access.set_exp(lifetime=settings.ADMIN_ACCESS_TOKEN_LIFETIME)
    else:
        access = refresh.access_token
    access["role"] = role
    return {"access": str(access), "refresh": str(refresh)}


def rotate_tokens(refresh_str, role):
    """Validate a refresh token, blacklist it and issue a new pair. The role is re-checked against the database."""
    try:
        old = RefreshToken(refresh_str)
    except TokenError:
        raise AuthenticationFailed("Invalid or expired token.")
    if old.get("role", ROLE_CUSTOMER) != role:
        raise AuthenticationFailed("Invalid or expired token.")
    user = User.objects.filter(pk=old["user_id"], is_active=True).first()
    if user is None or (role == ROLE_ADMIN) != user.is_superuser:
        raise AuthenticationFailed("Invalid or expired token.")
    old.blacklist()
    return issue_tokens(user, role)


def blacklist_refresh(refresh_str):
    try:
        RefreshToken(refresh_str).blacklist()
    except TokenError:
        pass


def revoke_all_tokens(user):
    """Used on suspension and password reset: every outstanding refresh token stops working."""
    for tok in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=tok)


def suspend_user(user):
    user.is_active = False
    user.save(update_fields=["is_active"])
    revoke_all_tokens(user)


# ---------- Email tokens ----------
def _hash(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def create_email_token(user, purpose):
    ttl = settings.EMAIL_VERIFY_TTL if purpose == EmailToken.Purpose.VERIFY else settings.PASSWORD_RESET_TTL
    EmailToken.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(used_at=timezone.now())
    raw = secrets.token_urlsafe(32)
    EmailToken.objects.create(user=user, purpose=purpose, token_hash=_hash(raw), expires_at=timezone.now() + timedelta(seconds=ttl))
    return raw


def consume_email_token(raw, purpose):
    """Return the user for a valid single-use token, else None."""
    tok = (
        EmailToken.objects.select_related("user")
        .filter(token_hash=_hash(raw or ""), purpose=purpose, used_at__isnull=True, expires_at__gt=timezone.now())
        .first()
    )
    if tok is None:
        return None
    tok.used_at = timezone.now()
    tok.save(update_fields=["used_at"])
    return tok.user


def send_verification_email(user):
    raw = create_email_token(user, EmailToken.Purpose.VERIFY)
    link = f"{settings.FRONTEND_URL}/verify-email.html?token={raw}"
    send_mail(
        "Verify your QSTL account",
        f"Welcome to Quanta Scientific TechnoLab.\n\nVerify your email: {link}\n\nThis link expires in 24 hours.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )


def send_password_reset_email(user):
    raw = create_email_token(user, EmailToken.Purpose.RESET)
    link = f"{settings.FRONTEND_URL}/reset-password.html?token={raw}"
    send_mail(
        "Reset your QSTL password",
        f"Use this link to choose a new password: {link}\n\nIt expires in 1 hour. If you did not ask for it, ignore this email.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
