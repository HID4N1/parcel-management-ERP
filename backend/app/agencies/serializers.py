from rest_framework import serializers

from .countries import COUNTRY_CODES
from .models import Agency


class AgencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Agency
        fields = ("id", "name", "country", "city", "address", "phone", "is_hub", "is_partner", "lat", "long", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "name", "is_active", "created_at", "updated_at")

    def validate(self, attrs):
        latitude = attrs.get("lat", self.instance.lat if self.instance else None)
        longitude = attrs.get("long", self.instance.long if self.instance else None)
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError({"lat": "Latitude and longitude must be supplied together.",
                                               "long": "Latitude and longitude must be supplied together."})
        for field in ("city", "address"):
            if field in attrs:
                attrs[field] = attrs[field].strip()
                if not attrs[field]:
                    raise serializers.ValidationError({field: "This field is required."})
        if "country" in attrs:
            attrs["country"] = attrs["country"].strip().upper()
            if attrs["country"] not in COUNTRY_CODES:
                raise serializers.ValidationError({"country": "Enter a valid ISO 3166-1 alpha-2 country code."})
        if "phone" in attrs:
            attrs["phone"] = attrs["phone"].strip()
            import re
            if not attrs["phone"]:
                raise serializers.ValidationError({"phone": "This field is required."})
            if not re.fullmatch(r"\+[1-9]\d{6,14}", attrs["phone"]):
                raise serializers.ValidationError({"phone": "Enter an international phone number, e.g. +212612345678."})
        elif self.instance and not self.instance.phone.strip():
            raise serializers.ValidationError({"phone": "This field is required."})
        return attrs
