from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts import serializers as s
from accounts.models import Address, EmailToken, User
from accounts.services import (
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    blacklist_refresh,
    consume_email_otp,
    consume_email_token,
    issue_tokens,
    revoke_all_tokens,
    rotate_tokens,
    send_otp_email,
    send_password_reset_email,
    send_verification_email,
)
from analytics.services import log_activity
from core.mixins import CustomerViewSet
from core.permissions import IsCustomer, IsSuperUser

INVALID = "Invalid email or password."


def _password_errors(password, user=None):
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise ValidationError({"password": list(exc.messages)})


class NoAuthentication(BaseAuthentication):
    """Ignores any Authorization header (a stale token must not block login) but advertises Bearer so failures return 401, not 403."""

    def authenticate(self, request):
        return None

    def authenticate_header(self, request):
        return "Bearer"


class ThrottledAPIView(APIView):
    throttle_classes = [ScopedRateThrottle]
    permission_classes = [AllowAny]
    authentication_classes = [NoAuthentication]


class RegisterView(ThrottledAPIView):
    throttle_scope = "register"

    def post(self, request):
        ser = s.RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            user = ser.save()
            transaction.on_commit(lambda: send_verification_email(user))
        return Response({"detail": "Account created. Check your email to verify your address."}, status=status.HTTP_201_CREATED)


class LoginView(ThrottledAPIView):
    throttle_scope = "login"
    role = ROLE_CUSTOMER

    def post(self, request):
        ser = s.LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(request, username=ser.validated_data["email"].lower(), password=ser.validated_data["password"])
        # Same generic failure for wrong password, unknown email, suspended user and wrong role: nothing to enumerate.
        if user is None or not user.is_active or user.is_superuser != (self.role == ROLE_ADMIN):
            raise AuthenticationFailed(INVALID)
        tokens = issue_tokens(user, self.role)
        if self.role == ROLE_ADMIN:
            log_activity(request, "admin_login", user, actor=user)
        return Response({**tokens, "user": s.MeSerializer(user).data if self.role == ROLE_CUSTOMER else {"email": user.email, "is_staff": user.is_staff, "is_superuser": user.is_superuser}})


class AdminLoginView(LoginView):
    role = ROLE_ADMIN


class RefreshView(ThrottledAPIView):
    throttle_scope = "login"
    role = ROLE_CUSTOMER

    def post(self, request):
        ser = s.RefreshSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return Response(rotate_tokens(ser.validated_data["refresh"], self.role))


class AdminRefreshView(RefreshView):
    role = ROLE_ADMIN


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = s.RefreshSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        blacklist_refresh(ser.validated_data["refresh"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerifyEmailView(ThrottledAPIView):
    throttle_scope = "password_reset"

    def post(self, request):
        ser = s.TokenSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = consume_email_token(ser.validated_data["token"], EmailToken.Purpose.VERIFY)
        if user is None:
            raise ValidationError({"token": ["This link is invalid or has expired."]})
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        return Response({"detail": "Email verified."})


def _unverified_customer(email):
    return User.objects.filter(
        email__iexact=email, email_verified_at__isnull=True, is_active=True, is_staff=False, is_superuser=False
    ).first()


class VerifyOTPView(ThrottledAPIView):
    throttle_scope = "otp_verify"

    def post(self, request):
        ser = s.VerifyOTPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = _unverified_customer(ser.validated_data["email"])
        # One message for a wrong code, an expired code and an unknown email.
        if user is None or not consume_email_otp(user, ser.validated_data["code"]):
            raise ValidationError({"code": ["Invalid or expired code."]})
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        return Response({"detail": "Email verified. You can sign in now."})


class ResendOTPView(ThrottledAPIView):
    throttle_scope = "otp_send"

    def post(self, request):
        ser = s.ResendOTPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = _unverified_customer(ser.validated_data["email"])
        if user:
            send_otp_email(user)
        return Response({"detail": "If that account needs verification, a code has been sent."})


class ResendVerificationView(APIView):
    permission_classes = [IsCustomer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        if not request.user.is_email_verified:
            send_verification_email(request.user)
        return Response({"detail": "If verification is pending, a new email has been sent."})


class ForgotPasswordView(ThrottledAPIView):
    throttle_scope = "password_reset"

    def post(self, request):
        ser = s.ForgotPasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=ser.validated_data["email"], is_active=True, is_superuser=False).first()
        if user:
            send_password_reset_email(user)
        # Identical response whether or not the account exists.
        return Response({"detail": "If that email is registered, a reset link has been sent."})


class ResetPasswordView(ThrottledAPIView):
    throttle_scope = "password_reset"

    def post(self, request):
        ser = s.ResetPasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = consume_email_token(ser.validated_data["token"], EmailToken.Purpose.RESET)
        if user is None:
            raise ValidationError({"token": ["This link is invalid or has expired."]})
        _password_errors(ser.validated_data["password"], user)
        user.set_password(ser.validated_data["password"])
        user.save(update_fields=["password"])
        revoke_all_tokens(user)
        return Response({"detail": "Password updated. Please sign in."})


class ChangePasswordView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        ser = s.ChangePasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(ser.validated_data["current_password"]):
            raise ValidationError({"current_password": ["Current password is incorrect."]})
        _password_errors(ser.validated_data["new_password"], user)
        user.set_password(ser.validated_data["new_password"])
        user.save(update_fields=["password"])
        revoke_all_tokens(user)
        return Response({"detail": "Password changed. Please sign in again."})


class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsCustomer]
    serializer_class = s.MeSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class DeactivateAccountView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request):
        if not request.user.check_password(request.data.get("password", "")):
            raise ValidationError({"password": ["Password is incorrect."]})
        request.user.is_active = False
        request.user.save(update_fields=["is_active"])
        revoke_all_tokens(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AddressViewSet(CustomerViewSet):
    queryset = Address.objects.all()
    serializer_class = s.AddressSerializer
    filter_backends: list = []
    pagination_class = None


class AdminSessionView(APIView):
    """Lets the admin UI confirm a stored token is still a valid superuser session."""

    permission_classes = [IsSuperUser]

    def get(self, request):
        u = request.user
        return Response({
            "email": u.email, "first_name": u.first_name, "last_name": u.last_name,
            "date_joined": u.date_joined, "last_login": u.last_login,
            "is_staff": u.is_staff, "is_superuser": True,
        })


# ---- OpenAPI annotations (APIView-based endpoints cannot be introspected) ----
_OK = {200: OpenApiTypes.OBJECT}
for _view, _req, _auth in [
    (RegisterView, s.RegisterSerializer, []),
    (LoginView, s.LoginSerializer, []),
    (AdminLoginView, s.LoginSerializer, []),
    (RefreshView, s.RefreshSerializer, []),
    (AdminRefreshView, s.RefreshSerializer, []),
    (VerifyEmailView, s.TokenSerializer, []),
    (VerifyOTPView, s.VerifyOTPSerializer, []),
    (ResendOTPView, s.ResendOTPSerializer, []),
    (ForgotPasswordView, s.ForgotPasswordSerializer, []),
    (ResetPasswordView, s.ResetPasswordSerializer, []),
    (LogoutView, s.RefreshSerializer, None),
    (ChangePasswordView, s.ChangePasswordSerializer, None),
    (ResendVerificationView, None, None),
    (DeactivateAccountView, None, None),
]:
    _kw = {"request": _req, "responses": _OK}
    if _auth is not None:
        _kw["auth"] = _auth
    extend_schema(**_kw)(_view.post)
extend_schema(responses=_OK)(AdminSessionView.get)
