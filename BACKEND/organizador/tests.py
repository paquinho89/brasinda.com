from datetime import timedelta
from unittest.mock import patch

from django.core.signing import dumps
from django.contrib.sessions.models import Session
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import CodigoAcceso, Organizador


class LoginCodigoTests(TestCase):
    email = "proba@example.com"

    def setUp(self):
        send_patch = patch("organizador.views.resend.Emails.send")
        random_patch = patch("organizador.views.secrets.randbelow", return_value=1234)
        self.send = send_patch.start()
        random_patch.start()
        self.addCleanup(send_patch.stop)
        self.addCleanup(random_patch.stop)

    def solicitar(self):
        return self.client.post(
            "/organizador/login/", {"email": self.email}, content_type="application/json"
        )

    def verificar(self, token, code="001234", email=None):
        return self.client.post(
            "/organizador/login/verify/",
            {"email": email or self.email, "token": token, "code": code},
            content_type="application/json",
        )

    def test_codigo_non_aparece_no_token_e_so_se_pode_usar_unha_vez(self):
        with patch("organizador.views.secrets.token_urlsafe", return_value="A" * 43):
            response = self.solicitar()
        self.assertEqual(response.status_code, 200)
        token = response.json()["token"]
        self.assertEqual(token, "A" * 43)
        self.assertNotIn("001234", str(response.json()))
        self.assertIn("001234", self.send.call_args.args[0]["html"])
        challenge = CodigoAcceso.objects.get()
        self.assertNotEqual(challenge.token_hash, token)
        self.assertNotEqual(challenge.codigo_hash, "001234")

        self.assertEqual(self.verificar(token, email="outra@example.com").status_code, 400)
        verified = self.verificar(token)
        self.assertEqual(verified.status_code, 200)
        self.assertIn("access_token", verified.json())
        self.assertEqual(self.verificar(token).status_code, 400)

    def test_rexeita_tokens_antigos_e_codigos_caducados(self):
        response = self.solicitar()
        token = response.json()["token"]
        old_token = dumps({"email": self.email, "code": "001234"}, salt="organizador-otp")
        self.assertEqual(self.verificar(old_token).status_code, 400)
        CodigoAcceso.objects.update(expira_en=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.verificar(token).status_code, 400)
        self.assertEqual(self.solicitar().status_code, 200)

    def test_limite_intentos_sobrevive_reenvio(self):
        response = self.solicitar()
        token = response.json()["token"]
        self.assertEqual(self.solicitar().status_code, 429)
        for _ in range(4):
            self.assertEqual(self.verificar(token, "999999").status_code, 400)
        CodigoAcceso.objects.update(enviado_en=timezone.now() - timedelta(seconds=61))
        new_token = self.solicitar().json()["token"]
        self.assertEqual(self.verificar(token).status_code, 400)
        self.assertEqual(self.verificar(new_token, "999999").status_code, 400)
        self.assertEqual(self.verificar(new_token).status_code, 429)
        self.assertEqual(self.solicitar().status_code, 429)
        CodigoAcceso.objects.update(expira_en=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.solicitar().status_code, 200)

    def test_fallo_envio_non_devolve_exito_ni_reinicia_intentos(self):
        token = self.solicitar().json()["token"]
        self.assertEqual(self.verificar(token, "999999").status_code, 400)
        CodigoAcceso.objects.update(enviado_en=timezone.now() - timedelta(seconds=61))
        self.send.side_effect = RuntimeError("erro de envío")
        with self.assertLogs("organizador.views", level="ERROR"):
            self.assertEqual(self.solicitar().status_code, 503)
        self.assertEqual(CodigoAcceso.objects.get().intentos, 1)
        self.assertEqual(self.verificar(token).status_code, 400)
        self.send.side_effect = None
        self.assertEqual(self.solicitar().status_code, 200)


@override_settings(SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True)
class SessionTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.user = Organizador.objects.create_user(
            username="session", email="session@example.com", password="test-password",
            nome_organizador="Session",
        )
        self.csrf = self.client.get("/organizador/auth/csrf/").json()["csrf_token"]

    def post(self, url, data=None, csrf=None):
        return self.client.post(
            url, data or {}, content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf if csrf is None else csrf,
        )

    def login(self, remember):
        response = self.post("/organizador/login/", {
            "email": self.user.email, "password": "test-password", "remember": remember,
        })
        self.assertEqual(response.status_code, 200)
        self.csrf = response.json()["csrf_token"]
        return response

    def test_remember_cookie_slides_and_logout_revokes_access(self):
        response = self.login(True)
        cookie = response.cookies["sessionid"]
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["max-age"], 30 * 24 * 60 * 60)
        self.assertNotIn("refresh_token", response.json())
        access = response.json()["access_token"]
        session_key = cookie.value
        original_expiry = Session.objects.get(session_key=session_key).expire_date
        self.assertEqual(
            self.client.get("/organizador/perfil/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code, 200
        )
        self.assertEqual(
            Client().get("/organizador/perfil/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code, 401
        )
        self.assertEqual(self.post("/organizador/auth/refresh/", csrf="invalid").status_code, 403)
        later = timezone.now() + timedelta(minutes=5)
        with patch("django.contrib.sessions.backends.base.timezone.now", return_value=later):
            renewed = self.post("/organizador/auth/refresh/")
        self.assertEqual(renewed.status_code, 200)
        self.assertGreater(Session.objects.get(session_key=session_key).expire_date, original_expiry)
        self.assertEqual(renewed.cookies["sessionid"]["max-age"], 30 * 24 * 60 * 60)
        self.assertEqual(self.post("/organizador/auth/logout/").status_code, 200)
        self.client.cookies["sessionid"] = session_key
        self.assertEqual(
            self.client.get("/organizador/perfil/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code, 401
        )
        self.assertEqual(self.post("/organizador/auth/refresh/").status_code, 401)

    def test_session_cookie_without_remember_and_login_csrf(self):
        self.assertEqual(self.post("/organizador/login/", {
            "email": self.user.email, "password": "test-password",
        }, csrf="invalid").status_code, 403)
        response = self.login(False)
        self.assertEqual(response.cookies["sessionid"]["max-age"], "")
        self.assertEqual(self.post("/organizador/auth/refresh/").cookies["sessionid"]["max-age"], "")

    def test_expired_session_cannot_refresh_or_use_access_token(self):
        response = self.login(True)
        session_key = response.cookies["sessionid"].value
        access = response.json()["access_token"]
        Session.objects.filter(session_key=session_key).update(
            expire_date=timezone.now() - timedelta(seconds=1),
        )
        self.assertEqual(self.post("/organizador/auth/refresh/").status_code, 401)
        self.assertEqual(
            self.client.get("/organizador/perfil/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code,
            401,
        )

    def test_google_and_email_login_honor_remember(self):
        with patch("organizador.views.id_token.verify_oauth2_token", return_value={
            "email": self.user.email, "email_verified": True,
        }):
            google = self.post("/organizador/auth/google/", {"token": "google", "remember": True})
        self.assertEqual(google.status_code, 200)
        self.assertEqual(google.cookies["sessionid"]["max-age"], 30 * 24 * 60 * 60)
        self.csrf = google.json()["csrf_token"]
        with patch("organizador.views.resend.Emails.send"), patch(
            "organizador.views.secrets.randbelow", return_value=1234
        ):
            challenge = self.post("/organizador/login/", {"email": self.user.email})
        self.assertEqual(challenge.status_code, 200)
        verified = self.post("/organizador/login/verify/", {
            "email": self.user.email, "code": "001234",
            "token": challenge.json()["token"], "remember": False,
        })
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.cookies["sessionid"]["max-age"], "")
        self.assertNotEqual(google.cookies["sessionid"].value, verified.cookies["sessionid"].value)

    def test_cross_origin_logout_is_rejected(self):
        self.login(True)
        response = self.client.post(
            "/organizador/auth/logout/", {}, content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf, HTTP_ORIGIN="https://attacker.example",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.post("/organizador/auth/refresh/").status_code, 200)

    @override_settings(SUPERADMIN_EMAIL="session@example.com")
    def test_impersonation_and_return_use_same_revocable_session(self):
        other = Organizador.objects.create_user(
            username="other", email="other@example.com", password="test-password",
            nome_organizador="Other",
        )
        access = self.login(True).json()["access_token"]
        response = self.client.post(
            f"/organizador/admin/impersonar/{other.pk}/", {},
            content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {access}",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["impersonating"])
        self.assertNotIn("refresh_token", response.json())
        self.assertEqual(
            self.client.get("/organizador/admin/organizadores/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code,
            401,
        )
        impersonated_access = response.json()["access_token"]
        restored = self.client.post(
            "/organizador/admin/restaurar/", {}, content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {impersonated_access}",
        )
        self.assertEqual(restored.status_code, 200)
        self.assertTrue(restored.json()["organizador"]["is_superadmin"])
        self.assertFalse(restored.json()["impersonating"])
