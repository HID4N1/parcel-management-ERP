from django.db.models import Q
from rest_framework import generics, permissions, serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Agency
from .serializers import AgencySerializer


class AgencyPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated or not request.user.is_active:
            return False
        if request.user.role == "AGENT" and (not request.user.agency_id or not request.user.agency.is_active):
            return False
        if request.method in permissions.SAFE_METHODS:
            return request.user.role in ("ADMIN", "AGENT")
        return request.user.role == "ADMIN"


class AgencyPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class AgencyQuerysetMixin:
    serializer_class = AgencySerializer
    permission_classes = [AgencyPermission]

    def get_queryset(self):
        if self.request.user.role == "ADMIN":
            return Agency.objects.all().order_by("name", "id")
        return Agency.objects.filter(pk=self.request.user.agency_id).order_by("name", "id")


class AgencyListCreateView(AgencyQuerysetMixin, generics.ListCreateAPIView):
    pagination_class = AgencyPagination

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        search = params.get("search", "").strip()
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(city__icontains=search))
        country = params.get("country", "").strip().upper()
        if country:
            queryset = queryset.filter(country=country)
        for key in ("is_hub", "is_partner", "is_active"):
            if key in params:
                value = params[key].lower()
                if value not in ("true", "false"):
                    raise serializers.ValidationError({key: "Use true or false."})
                queryset = queryset.filter(**{key: value == "true"})
        return queryset


class AgencyDetailView(AgencyQuerysetMixin, generics.RetrieveUpdateAPIView):
    http_method_names = ["get", "patch", "put", "head", "options"]


class AgencyActivationView(AgencyQuerysetMixin, APIView):
    def post(self, request, pk):
        if request.user.role != "ADMIN":
            self.permission_denied(request)
        agency = generics.get_object_or_404(Agency, pk=pk)
        value = request.data.get("is_active")
        if not isinstance(value, bool):
            raise serializers.ValidationError({"is_active": "Use true or false."})
        agency.is_active = value
        agency.save(update_fields=["is_active", "updated_at"])
        return Response(AgencySerializer(agency).data, status=status.HTTP_200_OK)
