from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, serializers, status
from types import SimpleNamespace
from rest_framework.response import Response
from rest_framework.views import APIView

from app.users.permissions import IsAdmin, IsAgent
from .models import PricingConfiguration
from .serializers import PricingConfigurationSerializer, PricingPreviewSerializer
from .services import calculate_preview


class PricingPreviewPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return IsAdmin().has_permission(request, view) or IsAgent().has_permission(request, view)


class PricingConfigurationView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response(PricingConfigurationSerializer(PricingConfiguration.objects.get(pk=1)).data)

    @transaction.atomic
    def put(self, request):
        configuration = PricingConfiguration.objects.select_for_update().get(pk=1)
        if not isinstance(request.data, dict) or set(request.data) != (set(PricingConfigurationSerializer.Meta.fields[:6]) | {"revision"}):
            raise serializers.ValidationError({"detail": "Envoyez les six paramètres et la révision actuelle."})
        revision = request.data.get("revision")
        if type(revision) is not int or revision < 1:
            raise serializers.ValidationError({"revision": "Révision invalide."})
        if revision != configuration.revision:
            return Response({"error": {"code": "stale_configuration", "message": "La tarification a été modifiée. Rechargez les paramètres avant de réessayer."}}, status=status.HTTP_409_CONFLICT)
        serializer = PricingConfigurationSerializer(configuration, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(revision=configuration.revision + 1, updated_at=timezone.now(), updated_by=request.user)
        return Response(PricingConfigurationSerializer(configuration).data)


class PricingPreviewView(APIView):
    permission_classes = [PricingPreviewPermission]

    def post(self, request):
        if not isinstance(request.data, dict):
            raise serializers.ValidationError({"detail": "Envoyez un objet JSON."})
        data = request.data.copy()
        draft = data.pop("draft_configuration", None) if "draft_configuration" in data else None
        has_draft = "draft_configuration" in request.data
        if has_draft and request.user.role != "ADMIN":
            self.permission_denied(request)
        serializer = PricingPreviewSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        configuration = PricingConfiguration.objects.get(pk=1)
        if has_draft:
            fields = set(PricingConfigurationSerializer.Meta.fields[:6])
            if not isinstance(draft, dict) or set(draft) != fields:
                raise serializers.ValidationError({"draft_configuration": "Envoyez les six paramètres de tarification."})
            draft_serializer = PricingConfigurationSerializer(data=draft)
            draft_serializer.is_valid(raise_exception=True)
            configuration = SimpleNamespace(**draft_serializer.validated_data, revision=configuration.revision)
        return Response({**calculate_preview(configuration, **serializer.validated_data), "draft_applied": has_draft})
