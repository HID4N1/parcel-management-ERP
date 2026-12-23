from django.conf import settings
from django.middleware.csrf import CsrfViewMiddleware
from rest_framework.exceptions import PermissionDenied
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.authentication import JWTAuthentication


class AgencyInactive(APIException):
    status_code = 403
    default_detail = "Cette agence est désactivée. L'accès agent est suspendu jusqu'à sa réactivation par un administrateur."
    default_code = "agency_inactive"


class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.AUTH_ACCESS_COOKIE)
        if not raw_token:
            return None
        if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
            check = CsrfViewMiddleware(lambda r: None)
            failure = check.process_view(request._request, lambda r: None, (), {})
            if failure:
                raise PermissionDenied("CSRF verification failed.")
        token = self.get_validated_token(raw_token)
        user = self.get_user(token)
        if not user.is_active:
            raise PermissionDenied("Account is inactive.")
        if user.role == "AGENT" and (not user.agency_id or not user.agency.is_active):
            raise AgencyInactive()
        return user, token
