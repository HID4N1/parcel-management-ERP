from django.urls import path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


from app.users.views import CsrfView, LoginView, MeView, RefreshView, LogoutView
from app.agencies.views import AgencyListCreateView, AgencyDetailView, AgencyActivationView

urlpatterns = [
    path("health/", health, name="api-health"),
    path("auth/csrf/", CsrfView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/me/", MeView.as_view()),
    path("auth/refresh/", RefreshView.as_view()),
    path("auth/logout/", LogoutView.as_view()),
    path("agencies/", AgencyListCreateView.as_view(), name="agency-list"),
    path("agencies/<int:pk>/", AgencyDetailView.as_view(), name="agency-detail"),
    path("agencies/<int:pk>/activation/", AgencyActivationView.as_view(), name="agency-activation"),
]
