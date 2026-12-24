from rest_framework import serializers
import re

from app.agencies.countries import COUNTRY_CODES

from .models import Client, normalize_phone, normalize_space


class ClientSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.method == "POST" and request.user.role == "AGENT":
            fields["city"].read_only = True
            fields["country"].read_only = True
        return fields

    class Meta:
        model = Client
        fields = ("id", "first_name", "last_name", "phone", "identity_number", "address", "city", "country", "created_at", "updated_at", "created_by")
        read_only_fields = ("id", "created_at", "updated_at", "created_by")

    def validate(self, attrs):
        for field in ("first_name", "last_name", "identity_number", "address", "city"):
            if field in attrs:
                attrs[field] = normalize_space(attrs[field])
        for field in ("first_name", "last_name"):
            if field in attrs and not attrs[field]:
                raise serializers.ValidationError({field: "This field is required."})
        if "phone" in attrs:
            attrs["phone"] = normalize_phone(attrs["phone"])
            if not re.fullmatch(r"\+[1-9]\d{6,14}", attrs["phone"]):
                raise serializers.ValidationError({"phone": "Enter an international phone number, e.g. +212612345678."})
        if "country" in attrs:
            attrs["country"] = attrs["country"].strip().upper()
            if attrs["country"] and attrs["country"] not in COUNTRY_CODES:
                raise serializers.ValidationError({"country": "Enter a valid ISO 3166-1 alpha-2 country code."})
        return attrs


class ClientListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ("id", "first_name", "last_name", "phone", "city", "country")
