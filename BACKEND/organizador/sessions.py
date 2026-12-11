from django.conf import settings
from django.contrib.auth import get_user, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken

from .authentication import session_fingerprint
from .models import Organizador


SESSION_AGE = 30 * 24 * 60 * 60


def session_payload(request, user):
    access = AccessToken.for_user(user)
    access["session"] = session_fingerprint(request.session.session_key)
    return {
        "access_token": str(access),
        "organizador": {
            "id": user.pk,
            "email": user.email,
            "nome_organizador": user.nome_organizador,
            "foto_url": request.build_absolute_uri(user.foto_organizador.url) if user.foto_organizador else None,
            "is_superadmin": user.email.strip().lower() == settings.SUPERADMIN_EMAIL,
        },
        "impersonating": bool(request.session.get("impersonated_user_id")),
        "csrf_token": get_token(request),
    }


def start_session(request, user, remember):
    login(request._request, user, backend="organizador.backends.EmailBackend")
    request.session.cycle_key()
    request.session.pop("impersonated_user_id", None)
    request.session.set_expiry(SESSION_AGE if remember is True else 0)
    return session_payload(request, user)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def csrf_token(request):
    return Response({"csrf_token": get_token(request)})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@csrf_protect
def refresh_session(request):
    user = get_user(request._request)
    if not user.is_authenticated or not user.is_active:
        return Response({"detail": "Sesión non válida ou caducada."}, status=401)
    impersonated_id = request.session.get("impersonated_user_id")
    if impersonated_id:
        if user.email.strip().lower() != settings.SUPERADMIN_EMAIL:
            return Response({"detail": "Sesión non válida."}, status=401)
        user = Organizador.objects.filter(pk=impersonated_id, is_active=True).first()
        if not user:
            return Response({"detail": "Organizador non dispoñible."}, status=401)
    request.session.modified = True
    return Response(session_payload(request, user))


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@csrf_protect
def logout_session(request):
    logout(request._request)
    return Response({"message": "Sesión pechada."})
