from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts import views as v

router = DefaultRouter()
router.register("me/addresses", v.AddressViewSet, basename="address")

urlpatterns = [
    path("auth/register/", v.RegisterView.as_view()),
    path("auth/login/", v.LoginView.as_view()),
    path("auth/refresh/", v.RefreshView.as_view()),
    path("auth/logout/", v.LogoutView.as_view()),
    path("auth/verify-email/", v.VerifyEmailView.as_view()),
    path("auth/verify-otp/", v.VerifyOTPView.as_view()),
    path("auth/resend-otp/", v.ResendOTPView.as_view()),
    path("auth/resend-verification/", v.ResendVerificationView.as_view()),
    path("auth/forgot-password/", v.ForgotPasswordView.as_view()),
    path("auth/reset-password/", v.ResetPasswordView.as_view()),
    path("auth/change-password/", v.ChangePasswordView.as_view()),
    path("admin-auth/login/", v.AdminLoginView.as_view()),
    path("admin-auth/refresh/", v.AdminRefreshView.as_view()),
    path("admin-auth/logout/", v.LogoutView.as_view()),
    path("admin-auth/session/", v.AdminSessionView.as_view()),
    path("me/", v.MeView.as_view()),
    path("me/deactivate/", v.DeactivateAccountView.as_view()),
    path("", include(router.urls)),
]
