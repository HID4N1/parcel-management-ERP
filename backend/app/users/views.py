from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from rest_framework_simplejwt.utils import get_md5_hash_password
from django.middleware.csrf import get_token, CsrfViewMiddleware
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from .authentication import AgencyInactive

User = get_user_model()


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class RefreshThrottle(AnonRateThrottle):
    scope = "refresh"


def user_data(user):
    return {"id": user.pk, "email": user.email, "name": user.get_full_name() or user.email,
            "role": user.role,
            "agency_name": user.agency.name if user.role == "AGENT" and user.agency_id else None,
            "agency_city": user.agency.city if user.role == "AGENT" and user.agency_id else None,
            "agency_country": user.agency.country if user.role == "AGENT" and user.agency_id else None,
            "agency_is_partner": user.agency.is_partner if user.role == "AGENT" and user.agency_id else None}


def set_tokens(response, refresh):
    access = refresh.access_token
    for name, token, lifetime in (
        (settings.AUTH_ACCESS_COOKIE, access, settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"]),
        (settings.AUTH_REFRESH_COOKIE, refresh, settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]),
    ):
        response.set_cookie(name, str(token), max_age=int(lifetime.total_seconds()), httponly=True,
                            secure=settings.AUTH_COOKIE_SECURE, samesite="Lax", path="/api/")


def clear_tokens(response):
    for name in (settings.AUTH_ACCESS_COOKIE, settings.AUTH_REFRESH_COOKIE):
        response.set_cookie(name, "", max_age=0, expires="Thu, 01 Jan 1970 00:00:00 GMT",
                            httponly=True, secure=settings.AUTH_COOKIE_SECURE, samesite="Lax", path="/api/")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        get_token(request)
        return Response({"ready": True})


class CsrfAPIView(APIView):
    authentication_classes = []

    def dispatch(self, request, *args, **kwargs):
        check = CsrfViewMiddleware(lambda r: None)
        failure = check.process_view(request, lambda r: None, (), {})
        if failure:
            from django.http import JsonResponse
            return JsonResponse({"error": {"code": "csrf_failed", "message": "CSRF verification failed."}}, status=403)
        return super().dispatch(request, *args, **kwargs)


class LoginView(CsrfAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")
        user = authenticate(request, email=email, password=password)
        if not user or not user.is_active:
            return Response({"error": {"code": "invalid_credentials", "message": "Identifiants incorrects."}}, status=400)
        if user.role not in User.Role.values or (user.role == "AGENT" and not user.agency_id):
            return Response({"error": {"code": "invalid_account", "message": "Compte non configuré."}}, status=403)
        if user.role == "AGENT" and not user.agency.is_active:
            raise AgencyInactive()
        refresh = RefreshToken.for_user(user)
        response = Response({"user": user_data(user)})
        set_tokens(response, refresh)
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"user": user_data(request.user)})


class RefreshView(CsrfAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [RefreshThrottle]

    def post(self, request):
        try:
            refresh = RefreshToken(request.COOKIES.get(settings.AUTH_REFRESH_COOKIE, ""))
            user = User.objects.get(pk=refresh["user_id"], is_active=True)
            if user.role == "AGENT" and (not user.agency_id or not user.agency.is_active):
                raise AgencyInactive()
            if refresh.get(settings.SIMPLE_JWT["REVOKE_TOKEN_CLAIM"]) != get_md5_hash_password(user.password):
                raise TokenError("Password changed")
            refresh.blacklist()
            new_refresh = RefreshToken.for_user(user)
        except (TokenError, User.DoesNotExist, KeyError):
            return Response({"error": {"code": "invalid_token", "message": "Session expirée."}}, status=401)
        response = Response({"user": user_data(user)})
        set_tokens(response, new_refresh)
        return response


class LogoutView(CsrfAPIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE)
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        response = Response({"ok": True})
        clear_tokens(response)
        return response
