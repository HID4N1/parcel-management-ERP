from rest_framework import generics, serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from app.users.permissions import IsAdmin

from .models import Vehicle
from .serializers import VehicleSerializer


class VehiclePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class VehicleListCreateView(generics.ListCreateAPIView):
    serializer_class = VehicleSerializer
    permission_classes = [IsAdmin]
    pagination_class = VehiclePagination

    def get_queryset(self):
        queryset = Vehicle.objects.all()
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(registration_number__icontains=search)
        active = self.request.query_params.get("is_active")
        if active is not None:
            if active.lower() not in ("true", "false"):
                raise serializers.ValidationError({"is_active": "Use true or false."})
            queryset = queryset.filter(is_active=active.lower() == "true")
        return queryset.order_by("registration_number", "id")


class VehicleDetailView(generics.RetrieveUpdateAPIView):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "put", "head", "options"]


class VehicleActivationView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        vehicle = generics.get_object_or_404(Vehicle, pk=pk)
        value = request.data.get("is_active")
        if not isinstance(value, bool):
            raise serializers.ValidationError({"is_active": "Use true or false."})
        vehicle.is_active = value
        vehicle.save(update_fields=["is_active", "updated_at"])
        return Response(VehicleSerializer(vehicle).data)
