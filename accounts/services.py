import hashlib
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import EmailOTP, EmailToken, User

logger = logging.getLogger(__name__)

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


# ---------- Email codes ----------
def _otp_hash(user, code):
    return salted_hmac("accounts.email_otp", f"{user.pk}:{code}", algorithm="sha256").hexdigest()


def issue_email_otp(user):
    """Return a new 6-digit code, or None during the resend cooldown or past the daily limit."""
    now = timezone.now()
    with transaction.atomic():
        EmailOTP.objects.get_or_create(user=user)
        otp = EmailOTP.objects.select_for_update().get(user=user)
        if otp.sent_at and now - otp.sent_at < timedelta(seconds=settings.EMAIL_OTP_COOLDOWN):
            return None
        if otp.window_started_at is None or now - otp.window_started_at >= timedelta(days=1):
            otp.window_started_at, otp.sends = now, 0
        if otp.sends >= settings.EMAIL_OTP_DAILY_LIMIT:
            return None
        code = f"{secrets.randbelow(1_000_000):06d}"
        otp.code_hash = _otp_hash(user, code)
        otp.expires_at = now + timedelta(seconds=settings.EMAIL_OTP_TTL)
        otp.sent_at = now
        otp.attempts = 0
        otp.sends += 1
        otp.save()
    return code


def consume_email_otp(user, code):
    """True once for the right, unexpired code. Each code allows a limited number of guesses."""
    now = timezone.now()
    live = EmailOTP.objects.filter(user=user, expires_at__gt=now)
    # Count the guess first, in one UPDATE, so parallel requests cannot pass the limit.
    if not live.filter(attempts__lt=settings.EMAIL_OTP_MAX_ATTEMPTS).update(attempts=F("attempts") + 1):
        return False
    otp = live.first()
    if otp is None or not constant_time_compare(otp.code_hash, _otp_hash(user, code)):
        return False
    return bool(live.filter(code_hash=otp.code_hash).update(expires_at=now))


class EmailNotSent(APIException):
    status_code = 503
    default_detail = "We could not send the email. Please try again shortly."


def _release_otp_slot(user):
    """A code that never left the server must not count towards the cooldown or daily limit."""
    EmailOTP.objects.filter(user=user, sends__gt=0).update(sent_at=None, sends=F("sends") - 1)


def send_otp_email(user):
    code = issue_email_otp(user)
    if code is None:
        return
    try:
        send_mail(
            "Your QSTL verification code",
            f"Your verification code is {code}.\n\nIt expires in 10 minutes.",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
    except Exception:
        logger.exception("Verification code email failed")
        _release_otp_slot(user)
        raise EmailNotSent()


def send_verification_email(user):
    raw = create_email_token(user, EmailToken.Purpose.VERIFY)
    link = f"{settings.FRONTEND_URL}/verify-email.html?token={raw}"
    code = issue_email_otp(user)
    code_text = f"Your verification code is {code} (expires in 10 minutes).\n\nOr use this link: " if code else "Verify your email: "
    try:
        send_mail(
            "Verify your QSTL account",
            f"Welcome to Quanta Scientific TechnoLab.\n\n{code_text}{link}\n\nThe link expires in 24 hours.",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
    except Exception:
        # The account already exists, so registration still succeeds; the profile page can resend.
        logger.exception("Verification email failed")
        if code:
            _release_otp_slot(user)


def send_password_reset_email(user):
    raw = create_email_token(user, EmailToken.Purpose.RESET)
    link = f"{settings.FRONTEND_URL}/reset-password.html?token={raw}"
    send_mail(
        "Reset your QSTL password",
        f"Use this link to choose a new password: {link}\n\nIt expires in 1 hour. If you did not ask for it, ignore this email.",
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )
