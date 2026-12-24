import re

from rest_framework import serializers

from app.agencies.models import Agency
from .models import User


class AccountSerializer(serializers.ModelSerializer):
    agency_name = serializers.CharField(source="agency.name", read_only=True)
    agency_country = serializers.CharField(source="agency.country", read_only=True)
    agency_is_active = serializers.BooleanField(source="agency.is_active", read_only=True)
    agency_is_partner = serializers.SerializerMethodField()

    def get_agency_is_partner(self, obj):
        return obj.agency.is_partner if obj.agency_id else None
    agency = serializers.PrimaryKeyRelatedField(queryset=Agency.objects.all(), allow_null=True, required=False)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)

    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "email", "phone", "role", "agency", "agency_name", "agency_country", "agency_is_active", "agency_is_partner", "is_active")
        read_only_fields = ("id", "agency_name", "agency_country", "agency_is_active", "agency_is_partner", "is_active")

    def to_internal_value(self, data):
        allowed = {"first_name", "last_name", "email", "phone", "role", "agency"}
        unknown = set(data) - allowed
        if unknown:
            raise serializers.ValidationError({key: "Ce champ ne peut pas être modifié." for key in unknown})
        return super().to_internal_value(data)

    def validate_email(self, value):
        value = User.objects.normalize_email(value.strip()).lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return value

    def validate_phone(self, value):
        value = value.strip()
        if value and not (re.fullmatch(r"\+[1-9]\d{6,14}", value) or re.fullmatch(r"0[567]\d{8}", value)):
            raise serializers.ValidationError("Entrez un numéro marocain (05, 06 ou 07) ou international, par exemple +212612345678.")
        return value

    def validate(self, attrs):
        if not self.instance and "role" not in attrs:
            raise serializers.ValidationError({"role": "Sélectionnez un rôle."})
        for field in ("first_name", "last_name"):
            value = attrs.get(field, getattr(self.instance, field, "") if self.instance else "").strip()
            if not value:
                raise serializers.ValidationError({field: "Ce champ est obligatoire."})
            if field in attrs:
                attrs[field] = value
        role = attrs.get("role", self.instance.role if self.instance else None)
        agency = attrs.get("agency", self.instance.agency if self.instance else None)
        if role == User.Role.AGENT:
            if agency is None:
                raise serializers.ValidationError({"agency": "Sélectionnez une agence."})
            if (not self.instance or self.instance.agency_id != agency.pk) and not agency.is_active:
                raise serializers.ValidationError({"agency": "Cette agence est inactive."})
        else:
            if "agency" in attrs and agency is not None:
                raise serializers.ValidationError({"agency": "Réservée aux agents."})
            attrs["agency"] = None
        return attrs
