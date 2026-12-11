from django.contrib.auth import get_user
from django.utils.crypto import constant_time_compare, salted_hmac
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


def session_fingerprint(session_key):
    return salted_hmac("organizador-session", session_key, algorithm="sha256").hexdigest()


class SessionBoundJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, token = result
        session = request.session
        session_user = get_user(request._request)
        expected_user_id = session.get("impersonated_user_id", session_user.pk)
        if (
            not session_user.is_authenticated
            or not session.session_key
            or str(user.pk) != str(expected_user_id)
            or not constant_time_compare(
                str(token.get("session", "")), session_fingerprint(session.session_key)
            )
        ):
            raise AuthenticationFailed("A sesión xa non é válida.")
        return result
