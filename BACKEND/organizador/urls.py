"""BACKEND URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from .views import crear_organizador, verificar_email, login_organizador, verify_login_code, recuperar_contrasena, reset_contrasena, perfil_organizador, google_auth, stripe_onboarding_status, stripe_onboarding_link, stripe_dashboard_link, stripe_onboarding_prefill_debug, admin_listar_organizadores, admin_impersonar_organizador
from .sessions import csrf_token, logout_session, refresh_session
from .views import admin_restaurar_sesion

urlpatterns = [
    path("admin/organizadores/", admin_listar_organizadores, name="admin_listar_organizadores"),
    path("admin/impersonar/<int:organizador_id>/", admin_impersonar_organizador, name="admin_impersonar_organizador"),
    path("admin/restaurar/", admin_restaurar_sesion, name="admin_restaurar_sesion"),
    path('crear-organizador/', crear_organizador, name="nuevo_organizador"),
    path("verificar/<uidb64>/<token>/", verificar_email),
    path("login/", login_organizador, name="login_organizador"),
    path("login/verify/", verify_login_code, name="verify_login_code"),
    path("recuperar-contrasena/", recuperar_contrasena),
    path("reset-password/<uidb64>/<token>/", reset_contrasena, name="reset_contrasena"),
    path("perfil/", perfil_organizador, name="perfil_organizador"),
    path("auth/google/", google_auth, name="google_auth"),
    path("auth/csrf/", csrf_token, name="csrf_token"),
    path("auth/refresh/", refresh_session, name="refresh_session"),
    path("auth/logout/", logout_session, name="logout_session"),
    path("stripe/onboarding-status/", stripe_onboarding_status, name="stripe_onboarding_status"),
    path("stripe/onboarding-link/", stripe_onboarding_link, name="stripe_onboarding_link"),
    path("stripe/dashboard-link/", stripe_dashboard_link, name="stripe_dashboard_link"),
    path("stripe/onboarding-debug/", stripe_onboarding_prefill_debug, name="stripe_onboarding_prefill_debug"),
]
