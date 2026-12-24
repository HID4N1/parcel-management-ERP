from django.db.models import Q
from rest_framework import generics, permissions
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Client, normalize_phone, normalize_space
from .serializers import ClientListSerializer, ClientSerializer


class ClientPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated or not user.is_active:
            return False
        if user.role == "AGENT" and (not user.agency_id or not user.agency.is_active):
            return False
        if request.method in permissions.SAFE_METHODS or request.method == "POST":
            return user.role in ("ADMIN", "AGENT")
        return user.role == "ADMIN"


class ClientPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ClientListCreateView(generics.ListCreateAPIView):
    permission_classes = [ClientPermission]
    pagination_class = ClientPagination

    def get_serializer_class(self):
        return ClientListSerializer if self.request.method == "GET" else ClientSerializer

    def get_queryset(self):
        queryset = Client.objects.all().order_by("last_name", "first_name", "id")
        search = normalize_space(self.request.query_params.get("search", ""))
        if search:
            for term in search.split():
                queryset = queryset.filter(Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(phone__icontains=term) | Q(identity_number__icontains=term))
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        location = {"city": user.agency.city, "country": user.agency.country} if user.role == "AGENT" else {}
        serializer.save(created_by=user, **location)


class ClientDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [ClientPermission]
    serializer_class = ClientSerializer
    queryset = Client.objects.all()
    http_method_names = ["get", "patch", "put", "head", "options"]


class ClientDuplicateView(APIView):
    permission_classes = [ClientPermission]

    def post(self, request):
        first = normalize_space(request.data.get("first_name", ""))
        last = normalize_space(request.data.get("last_name", ""))
        phone = normalize_phone(request.data.get("phone", ""))
        identity = normalize_space(request.data.get("identity_number", ""))
        query = Q()
        if identity:
            query |= Q(identity_number__iexact=identity)
        if first and last:
            query |= Q(first_name__iexact=first, last_name__iexact=last)
        if phone and first:
            query |= Q(phone=phone, first_name__iexact=first)
        if phone and last:
            query |= Q(phone=phone, last_name__iexact=last)
        if not query:
            return Response({"results": []})
        matches = Client.objects.filter(query).order_by("last_name", "first_name", "id")[:10]
        return Response({"results": ClientListSerializer(matches, many=True).data})
