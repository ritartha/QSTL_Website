import re
from datetime import timedelta
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Address, EmailOTP, User

PW = "Sturdy-Passw0rd-42"


class AuthBase(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self, email="ravi@example.com", **extra):
        data = {"email": email, "password": PW, "first_name": "Ravi", **extra}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/v1/auth/register/", data, format="json")

    def login(self, email="ravi@example.com", password=PW, path="/api/v1/auth/login/"):
        return self.client.post(path, {"email": email, "password": password}, format="json")

    def auth(self, access):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def make_customer(self, email="ravi@example.com"):
        self.register(email)
        return User.objects.get(email=email)

    def make_admin(self, email="boss@example.com"):
        return User.objects.create_superuser(email=email, password=PW)


class RegistrationTests(AuthBase):
    def test_register_creates_customer_and_sends_verification(self):
        r = self.register(gstin="21abcde1234f1z5", organisation="NIT")
        self.assertEqual(r.status_code, 201)
        u = User.objects.get(email="ravi@example.com")
        self.assertFalse(u.is_superuser or u.is_staff)
        self.assertEqual(u.profile.gstin, "21ABCDE1234F1Z5")
        self.assertEqual(len(mail.outbox), 1)

    def test_privileged_fields_are_ignored(self):
        self.register(is_superuser=True, is_staff=True, is_active=False)
        u = User.objects.get(email="ravi@example.com")
        self.assertFalse(u.is_superuser)
        self.assertFalse(u.is_staff)
        self.assertTrue(u.is_active)

    def test_duplicate_email_case_insensitive(self):
        self.register()
        r = self.register("RAVI@example.com")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], "validation_error")
        self.assertIn("email", r.json()["error"]["fields"])

    def test_weak_password_rejected(self):
        r = self.client.post("/api/v1/auth/register/", {"email": "a@b.com", "password": "12345678", "first_name": "A"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.json()["error"]["fields"])

    def test_invalid_gstin_rejected(self):
        self.assertEqual(self.register(gstin="BAD").status_code, 400)

    def test_registration_throttled(self):
        for i in range(3):
            self.assertEqual(self.register(f"u{i}@example.com").status_code, 201)
        self.assertEqual(self.register("u9@example.com").status_code, 429)


class LoginTests(AuthBase):
    def test_customer_login_and_me(self):
        self.make_customer()
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.auth(r.json()["access"])
        me = self.client.get("/api/v1/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "ravi@example.com")

    def test_wrong_password_and_unknown_email_look_identical(self):
        self.make_customer()
        a = self.login(password="nope-nope-nope")
        b = self.login(email="ghost@example.com")
        self.assertEqual(a.status_code, 401)
        self.assertEqual(a.json(), b.json())

    def test_login_throttled(self):
        for _ in range(5):
            self.login(password="bad")
        self.assertEqual(self.login(password="bad").status_code, 429)

    def test_superuser_cannot_use_customer_login(self):
        self.make_admin()
        self.assertEqual(self.login("boss@example.com").status_code, 401)

    def test_customer_cannot_use_admin_login(self):
        self.make_customer()
        self.assertEqual(self.login(path="/api/v1/admin-auth/login/").status_code, 401)

    def test_admin_login_ok_and_logged(self):
        self.make_admin()
        r = self.login("boss@example.com", path="/api/v1/admin-auth/login/")
        self.assertEqual(r.status_code, 200)
        from analytics.models import ActivityLog

        self.assertTrue(ActivityLog.objects.filter(action="admin_login").exists())

    def test_suspended_user_cannot_login(self):
        u = self.make_customer()
        u.is_active = False
        u.save()
        self.assertEqual(self.login().status_code, 401)


class TokenTests(AuthBase):
    def test_refresh_rotates_and_old_token_is_blacklisted(self):
        self.make_customer()
        t = self.login().json()
        r = self.client.post("/api/v1/auth/refresh/", {"refresh": t["refresh"]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertNotEqual(r.json()["refresh"], t["refresh"])
        again = self.client.post("/api/v1/auth/refresh/", {"refresh": t["refresh"]}, format="json")
        self.assertEqual(again.status_code, 401)

    def test_logout_blacklists_refresh(self):
        self.make_customer()
        t = self.login().json()
        self.auth(t["access"])
        self.assertEqual(self.client.post("/api/v1/auth/logout/", {"refresh": t["refresh"]}, format="json").status_code, 204)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", {"refresh": t["refresh"]}, format="json").status_code, 401)

    def test_admin_token_cannot_refresh_on_customer_endpoint_and_vice_versa(self):
        self.make_admin()
        self.make_customer()
        adm = self.login("boss@example.com", path="/api/v1/admin-auth/login/").json()
        cus = self.login().json()
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", {"refresh": adm["refresh"]}, format="json").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/admin-auth/refresh/", {"refresh": cus["refresh"]}, format="json").status_code, 401)

    def test_garbage_token_rejected(self):
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", {"refresh": "xyz"}, format="json").status_code, 401)


class EmailFlowTests(AuthBase):
    def _token_from_mail(self):
        return re.search(r"token=([\w-]+)", mail.outbox[-1].body).group(1)

    def test_verify_email_single_use(self):
        self.register()
        tok = self._token_from_mail()
        self.assertEqual(self.client.post("/api/v1/auth/verify-email/", {"token": tok}, format="json").status_code, 200)
        self.assertTrue(User.objects.get(email="ravi@example.com").is_email_verified)
        self.assertEqual(self.client.post("/api/v1/auth/verify-email/", {"token": tok}, format="json").status_code, 400)

    def test_forgot_password_does_not_reveal_accounts(self):
        self.make_customer()
        known = self.client.post("/api/v1/auth/forgot-password/", {"email": "ravi@example.com"}, format="json")
        unknown = self.client.post("/api/v1/auth/forgot-password/", {"email": "ghost@example.com"}, format="json")
        self.assertEqual(known.status_code, unknown.status_code)
        self.assertEqual(known.json(), unknown.json())

    def test_reset_password_flow_revokes_old_sessions(self):
        self.make_customer()
        old = self.login().json()
        mail.outbox.clear()
        self.client.post("/api/v1/auth/forgot-password/", {"email": "ravi@example.com"}, format="json")
        tok = self._token_from_mail()
        new_pw = "Another-Strong-Pass-77"
        r = self.client.post("/api/v1/auth/reset-password/", {"token": tok, "password": new_pw}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.login(password=new_pw).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", {"refresh": old["refresh"]}, format="json").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/reset-password/", {"token": tok, "password": new_pw}, format="json").status_code, 400)

    def test_no_reset_email_for_superuser(self):
        self.make_admin()
        self.client.post("/api/v1/auth/forgot-password/", {"email": "boss@example.com"}, format="json")
        self.assertEqual(len(mail.outbox), 0)

    def test_change_password(self):
        self.make_customer()
        self.auth(self.login().json()["access"])
        bad = self.client.post("/api/v1/auth/change-password/", {"current_password": "wrong", "new_password": "Brand-New-Pass-99"}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = self.client.post("/api/v1/auth/change-password/", {"current_password": PW, "new_password": "Brand-New-Pass-99"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.client.credentials()
        self.assertEqual(self.login(password="Brand-New-Pass-99").status_code, 200)


class EmailOTPTests(AuthBase):
    def _code(self):
        return re.search(r"code is (\d{6})", mail.outbox[-1].body).group(1)

    def verify(self, code, email="ravi@example.com"):
        return self.client.post("/api/v1/auth/verify-otp/", {"email": email, "code": code}, format="json")

    def resend(self):
        return self.client.post("/api/v1/auth/resend-otp/", {"email": "ravi@example.com"}, format="json")

    def wrong(self, code):
        return f"{(int(code) + 1) % 1_000_000:06d}"

    def test_code_from_registration_verifies_once(self):
        self.register()
        code = self._code()
        self.assertEqual(self.verify(code).status_code, 200)
        self.assertTrue(User.objects.get(email="ravi@example.com").is_email_verified)
        self.assertEqual(self.verify(code).status_code, 400)

    def test_code_locks_after_five_wrong_guesses(self):
        self.register()
        code = self._code()
        for _ in range(5):
            self.assertEqual(self.verify(self.wrong(code)).status_code, 400)
        self.assertEqual(self.verify(code).status_code, 400)

    def test_expired_code_rejected(self):
        self.register()
        EmailOTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.verify(self._code()).status_code, 400)

    def test_resend_cooldown_then_new_code(self):
        self.register()
        self.assertEqual(self.resend().status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        EmailOTP.objects.update(sent_at=timezone.now() - timedelta(minutes=2))
        self.resend()
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(self.verify(self._code()).status_code, 200)

    def test_daily_limit(self):
        self.register()
        EmailOTP.objects.update(sends=10, sent_at=timezone.now() - timedelta(minutes=2))
        self.resend()
        self.assertEqual(len(mail.outbox), 1)

    def test_unknown_email_looks_like_wrong_code(self):
        self.register()
        a = self.verify(self.wrong(self._code()))
        b = self.verify("123456", email="ghost@example.com")
        self.assertEqual(a.json(), b.json())


class EmailFailureTests(AuthBase):
    def test_failed_send_reports_error_and_keeps_quota(self):
        with mock.patch("accounts.services.send_mail", side_effect=OSError("smtp down")):
            self.assertEqual(self.register().status_code, 201)
            r = self.client.post("/api/v1/auth/resend-otp/", {"email": "ravi@example.com"}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(EmailOTP.objects.get().sends, 0)
        self.client.post("/api/v1/auth/resend-otp/", {"email": "ravi@example.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)


class PermissionTests(AuthBase):
    def test_anonymous_cannot_access_me(self):
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)

    def test_admin_token_is_not_a_customer(self):
        self.make_admin()
        self.auth(self.login("boss@example.com", path="/api/v1/admin-auth/login/").json()["access"])
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 403)

    def test_customer_cannot_use_admin_session_endpoint(self):
        self.make_customer()
        self.auth(self.login().json()["access"])
        self.assertEqual(self.client.get("/api/v1/admin-auth/session/").status_code, 403)

    def test_admin_session_endpoint(self):
        self.make_admin()
        self.auth(self.login("boss@example.com", path="/api/v1/admin-auth/login/").json()["access"])
        self.assertEqual(self.client.get("/api/v1/admin-auth/session/").status_code, 200)

    def test_suspension_kills_existing_tokens(self):
        from accounts.services import suspend_user

        u = self.make_customer()
        t = self.login().json()
        suspend_user(u)
        self.auth(t["access"])
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)
        self.client.credentials()
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", {"refresh": t["refresh"]}, format="json").status_code, 401)

    def test_profile_update_cannot_escalate(self):
        u = self.make_customer()
        self.auth(self.login().json()["access"])
        r = self.client.patch("/api/v1/me/", {"first_name": "Rav", "is_superuser": True, "email": "x@y.com", "profile": {"phone": "9876543210"}}, format="json")
        self.assertEqual(r.status_code, 200)
        u.refresh_from_db()
        self.assertFalse(u.is_superuser)
        self.assertEqual(u.email, "ravi@example.com")
        self.assertEqual(u.first_name, "Rav")
        self.assertEqual(u.profile.phone, "9876543210")


ADDR = {"kind": "shipping", "recipient": "Lab Store", "line1": "NIT Campus", "city": "Rourkela", "state": "Odisha", "pin_code": "769008"}


class AddressIsolationTests(AuthBase):
    def test_customer_only_sees_and_edits_own_addresses(self):
        a = self.make_customer("a@example.com")
        b = self.make_customer("b@example.com")
        self.auth(self.login("a@example.com").json()["access"])
        created = self.client.post("/api/v1/me/addresses/", ADDR, format="json")
        self.assertEqual(created.status_code, 201)
        addr_id = created.json()["id"]
        self.assertEqual(Address.objects.get(pk=addr_id).user, a)

        self.client.credentials()
        self.auth(self.login("b@example.com").json()["access"])
        self.assertEqual(self.client.get("/api/v1/me/addresses/").json()["count"] if "count" in self.client.get("/api/v1/me/addresses/").json() else len(self.client.get("/api/v1/me/addresses/").json()), 0)
        self.assertEqual(self.client.get(f"/api/v1/me/addresses/{addr_id}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/me/addresses/{addr_id}/", {"city": "Hacked"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/me/addresses/{addr_id}/").status_code, 404)
        self.assertTrue(Address.objects.filter(pk=addr_id, city="Rourkela").exists())
        self.assertIsNotNone(b)

    def test_single_default_per_kind(self):
        self.make_customer()
        self.auth(self.login().json()["access"])
        first = self.client.post("/api/v1/me/addresses/", {**ADDR, "is_default": True}, format="json").json()["id"]
        second = self.client.post("/api/v1/me/addresses/", {**ADDR, "is_default": True}, format="json").json()["id"]
        self.assertFalse(Address.objects.get(pk=first).is_default)
        self.assertTrue(Address.objects.get(pk=second).is_default)

    def test_bad_pin_rejected(self):
        self.make_customer()
        self.auth(self.login().json()["access"])
        self.assertEqual(self.client.post("/api/v1/me/addresses/", {**ADDR, "pin_code": "12"}, format="json").status_code, 400)


class PlatformTests(AuthBase):
    def test_health(self):
        r = self.client.get("/api/v1/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok"})

    def test_openapi_schema_is_admin_only_and_builds(self):
        self.assertEqual(self.client.get("/api/schema/").status_code, 401)
        self.make_admin()
        self.auth(self.login("boss@example.com", path="/api/v1/admin-auth/login/").json()["access"])
        r = self.client.get("/api/schema/")
        self.assertEqual(r.status_code, 200)

    def test_error_envelope_shape(self):
        r = self.client.get("/api/v1/me/")
        self.assertEqual(set(r.json()["error"]), {"code", "message", "fields"})
