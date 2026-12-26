from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from app.billing.views import PricingConfigurationView, PricingPreviewView


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


from app.users.views import CsrfView, LoginView, MeView, RefreshView, LogoutView
from app.agencies.views import AgencyListCreateView, AgencyDetailView, AgencyActivationView
from app.transport.views import VehicleListCreateView, VehicleDetailView, VehicleActivationView
from app.clients.views import ClientListCreateView, ClientDetailView, ClientDuplicateView
from app.shipments.payment_views import CollectionListView, CollectionDetailView
from app.users.account_views import (AccountListCreateView, AccountDetailView, AccountActivationView,
    AccountResetView, PublicResetConfirmView, PublicResetCheckView, PublicResetRequestView,
    AgentListCreateView, AgentDetailView, AgentActivationView, AgentResetView,
    DriverListCreateView, DriverDetailView, DriverActivationView, DriverResetView)

urlpatterns = [
    path('payments/', CollectionListView.as_view(), name='payment-list'),
    path('payments/<int:pk>/', CollectionDetailView.as_view(), name='payment-detail'),
    path("parcels/", include("app.shipments.urls")),
    path("pricing/configuration/", PricingConfigurationView.as_view(), name="pricing-configuration"),
    path("pricing/preview/", PricingPreviewView.as_view(), name="pricing-preview"),
    path("vehicles/", VehicleListCreateView.as_view(), name="vehicle-list"),
    path("vehicles/<int:pk>/", VehicleDetailView.as_view(), name="vehicle-detail"),
    path("vehicles/<int:pk>/activation/", VehicleActivationView.as_view(), name="vehicle-activation"),
    path("clients/", ClientListCreateView.as_view(), name="client-list"),
    path("clients/duplicates/", ClientDuplicateView.as_view(), name="client-duplicates"),
    path("clients/<int:pk>/", ClientDetailView.as_view(), name="client-detail"),
    path("health/", health, name="api-health"),
    path("auth/csrf/", CsrfView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/me/", MeView.as_view()),
    path("auth/refresh/", RefreshView.as_view()),
    path("auth/logout/", LogoutView.as_view()),
    path("auth/password-reset/", PublicResetRequestView.as_view()),
    path("auth/password-reset/check/", PublicResetCheckView.as_view()),
    path("auth/password-reset/confirm/", PublicResetConfirmView.as_view()),
    path("users/", AccountListCreateView.as_view()),
    path("users/<int:pk>/", AccountDetailView.as_view()),
    path("users/<int:pk>/activation/", AccountActivationView.as_view()),
    path("users/<int:pk>/password-reset/", AccountResetView.as_view()),
    path("agents/", AgentListCreateView.as_view()),
    path("agents/<int:pk>/", AgentDetailView.as_view()),
    path("agents/<int:pk>/activation/", AgentActivationView.as_view()),
    path("agents/<int:pk>/password-reset/", AgentResetView.as_view()),
    path("drivers/", DriverListCreateView.as_view()),
    path("drivers/<int:pk>/", DriverDetailView.as_view()),
    path("drivers/<int:pk>/activation/", DriverActivationView.as_view()),
    path("drivers/<int:pk>/password-reset/", DriverResetView.as_view()),
    path("agencies/", AgencyListCreateView.as_view(), name="agency-list"),
    path("agencies/<int:pk>/", AgencyDetailView.as_view(), name="agency-detail"),
    path("agencies/<int:pk>/activation/", AgencyActivationView.as_view(), name="agency-activation"),
]
