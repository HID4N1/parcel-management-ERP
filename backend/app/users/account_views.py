from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.conf import settings
from django.core.mail import send_mail
from rest_framework import generics, serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from .models import User
from .password_reset import build_reset_link, user_for_reset
from .permissions import IsAdmin
from .serializers import AccountSerializer
from .views import CsrfAPIView, clear_tokens


class AccountPagination(PageNumberPagination):
    page_size = 20


class AdminResetThrottle(UserRateThrottle):
    scope = "admin_reset"


class PublicResetThrottle(AnonRateThrottle):
    scope = "password_reset"


class PublicResetCheckThrottle(AnonRateThrottle):
    scope = "password_reset_check"


class PublicResetRequestThrottle(AnonRateThrottle):
    scope = "password_reset_request"


def lock_admins():
    # PostgreSQL row locks serialize decisions about the remaining active administrators.
    list(User.objects.select_for_update().filter(role=User.Role.ADMIN, is_active=True).order_by("pk"))


def protect_admin_change(actor, target, next_role, next_active):
    if actor.pk == target.pk and (next_role != target.role or not next_active):
        raise serializers.ValidationError({"role": "Vous ne pouvez pas changer votre rôle ou désactiver votre compte."})
    if target.role == User.Role.ADMIN and target.is_active and (next_role != User.Role.ADMIN or not next_active):
        if User.objects.filter(role=User.Role.ADMIN, is_active=True).count() <= 1:
            raise serializers.ValidationError({"role": "Le dernier administrateur actif doit être conservé."})


class AccountListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdmin]
    serializer_class = AccountSerializer
    pagination_class = AccountPagination

    def get_queryset(self):
        qs = User.objects.select_related("agency").order_by("last_name", "first_name", "id")
        p = self.request.query_params
        if s := p.get("search", "").strip():
            search = Q(first_name__icontains=s) | Q(last_name__icontains=s) | Q(email__icontains=s)
            if getattr(self, "include_phone_search", False):
                search |= Q(phone__icontains=s)
            qs = qs.filter(search)
        if role := p.get("role"):
            if role not in User.Role.values:
                raise serializers.ValidationError({"role": "Rôle invalide."})
            qs = qs.filter(role=role)
        if agency := p.get("agency"):
            if not agency.isdecimal():
                raise serializers.ValidationError({"agency": "Agence invalide."})
            qs = qs.filter(agency_id=int(agency))
        if "is_partner" in p:
            raise serializers.ValidationError({"is_partner": "Utilisez agency_is_partner."})
        for key in ("agency_is_partner", "is_active"):
            if key in p:
                if p[key] not in ("true", "false"):
                    raise serializers.ValidationError({key: "Utilisez true ou false."})
                qs = qs.filter(**{("agency__is_partner" if key == "agency_is_partner" else key): p[key] == "true"})
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = User(**serializer.validated_data)
                user.set_unusable_password()
                user.save()
        except IntegrityError:
            raise serializers.ValidationError({"email": "Cette adresse e-mail est déjà utilisée."})
        response = Response({**AccountSerializer(user).data, "setup_link": build_reset_link(user)}, status=status.HTTP_201_CREATED)
        response["Cache-Control"] = "no-store, private"
        return response


class AccountDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdmin]
    serializer_class = AccountSerializer
    queryset = User.objects.select_related("agency")
    http_method_names = ["get", "patch", "head", "options"]

    def patch(self, request, *args, **kwargs):
        with transaction.atomic():
            lock_admins()
            target = self.get_object()
            serializer = self.get_serializer(target, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            protect_admin_change(request.user, target, serializer.validated_data.get("role", target.role), target.is_active)
            try:
                serializer.save()
            except IntegrityError:
                raise serializers.ValidationError({"email": "Cette adresse e-mail est déjà utilisée."})
        return Response(serializer.data)


class AccountActivationView(APIView):
    permission_classes = [IsAdmin]
    managed_role = None

    def post(self, request, pk):
        if set(request.data) != {"is_active"} or not isinstance(request.data["is_active"], bool):
            raise serializers.ValidationError({"is_active": "Indiquez un booléen."})
        with transaction.atomic():
            lock_admins()
            queryset = User.objects.select_related("agency")
            if self.managed_role:
                queryset = queryset.filter(role=self.managed_role)
            target = generics.get_object_or_404(queryset, pk=pk)
            protect_admin_change(request.user, target, target.role, request.data["is_active"])
            target.is_active = request.data["is_active"]
            target.save(update_fields=["is_active"])
        return Response(AccountSerializer(target).data)


class AccountResetView(APIView):
    permission_classes = [IsAdmin]
    throttle_classes = [AdminResetThrottle]
    managed_role = None

    def post(self, request, pk):
        queryset = User.objects.filter(role=self.managed_role) if self.managed_role else User.objects.all()
        target = generics.get_object_or_404(queryset, pk=pk)
        if not target.is_active:
            raise serializers.ValidationError({"is_active": "Réactivez ce compte avant de générer un lien."})
        response = Response({"setup_link": build_reset_link(target)})
        response["Cache-Control"] = "no-store, private"
        return response


class ScopedAccountSerializer(AccountSerializer):
    def to_internal_value(self, data):
        role = self.context["managed_role"]
        allowed = {"first_name", "last_name", "email", "phone"}
        if role == User.Role.AGENT:
            allowed |= {"agency"}
        unknown = set(data) - allowed
        if unknown:
            raise serializers.ValidationError({key: "Ce champ ne peut pas être modifié." for key in unknown})
        return super().to_internal_value({**data, "role": role})


class ScopedAccountMixin:
    serializer_class = ScopedAccountSerializer
    managed_role = None

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "managed_role": self.managed_role}

    def get_queryset(self):
        if "role" in self.request.query_params:
            raise serializers.ValidationError({"role": "Ce filtre n'est pas disponible."})
        return super().get_queryset().filter(role=self.managed_role)


class AgentListCreateView(ScopedAccountMixin, AccountListCreateView):
    managed_role = User.Role.AGENT


class DriverListCreateView(ScopedAccountMixin, AccountListCreateView):
    managed_role = User.Role.DRIVER
    include_phone_search = True

    def get_queryset(self):
        if "agency" in self.request.query_params or "agency_is_partner" in self.request.query_params:
            raise serializers.ValidationError({"filters": "Ces filtres sont réservés aux agents."})
        return super().get_queryset()


class AgentDetailView(ScopedAccountMixin, AccountDetailView):
    managed_role = User.Role.AGENT


class DriverDetailView(ScopedAccountMixin, AccountDetailView):
    managed_role = User.Role.DRIVER


class AgentActivationView(AccountActivationView):
    managed_role = User.Role.AGENT


class DriverActivationView(AccountActivationView):
    managed_role = User.Role.DRIVER


class AgentResetView(AccountResetView):
    managed_role = User.Role.AGENT


class DriverResetView(AccountResetView):
    managed_role = User.Role.DRIVER


class PublicResetConfirmView(CsrfAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicResetThrottle]

    def post(self, request):
        user = user_for_reset(request.data.get("uid", ""), request.data.get("token", ""))
        if user is None:
            raise serializers.ValidationError({"token": "Ce lien est invalide ou expiré."})
        password = request.data.get("password", "")
        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        user.set_password(password)
        user.save(update_fields=["password"])
        response = Response({"ok": True})
        clear_tokens(response)
        return response


class PublicResetCheckView(CsrfAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicResetCheckThrottle]

    def post(self, request):
        user = user_for_reset(request.data.get("uid", ""), request.data.get("token", ""))
        if user is None:
            raise serializers.ValidationError({"token": "Ce lien est invalide ou expiré."})
        response = Response({"initial_setup": not user.has_usable_password()})
        response["Cache-Control"] = "no-store, private"
        return response


class ResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PublicResetRequestView(CsrfAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicResetRequestThrottle]

    def post(self, request):
        serializer = ResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            link = build_reset_link(user)
            send_mail(
                "Réinitialisation de votre mot de passe ColisDex",
                f"Pour réinitialiser votre mot de passe ColisDex, ouvrez ce lien : {link}\n\nSi vous n'avez pas fait cette demande, ignorez ce message.",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=True,
            )
        return Response({"ok": True})
