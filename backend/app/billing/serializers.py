from decimal import Decimal

from rest_framework import serializers

from .models import PricingConfiguration


class StrictDecimalField(serializers.DecimalField):
    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, (str, int, Decimal)):
            raise serializers.ValidationError("Entrez un nombre décimal valide.")
        return super().to_internal_value(data)


class PricingConfigurationSerializer(serializers.ModelSerializer):
    pickup_rate = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    home_delivery_rate = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    weight_tolerance = StrictDecimalField(max_digits=4, decimal_places=3, min_value=Decimal("0"), max_value=Decimal("0.999"))
    minimum_billable_weight = StrictDecimalField(max_digits=10, decimal_places=3, min_value=Decimal("0.001"))
    minimum_standard_price = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    minimum_forfait_price = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    updated_by = serializers.SerializerMethodField()

    class Meta:
        model = PricingConfiguration
        fields = ("pickup_rate", "home_delivery_rate", "weight_tolerance", "minimum_billable_weight", "minimum_standard_price", "minimum_forfait_price", "revision", "updated_at", "updated_by")
        read_only_fields = ("revision", "updated_at", "updated_by")

    def get_updated_by(self, obj):
        if not obj.updated_by:
            return None
        return {"id": obj.updated_by_id, "name": obj.updated_by.get_full_name().strip() or obj.updated_by.email}


class PricingPreviewSerializer(serializers.Serializer):
    pricing_type = serializers.ChoiceField(choices=("STANDARD", "FORFAIT"))
    delivery_mode = serializers.ChoiceField(choices=("PICKUP", "HOME_DELIVERY"))
    actual_weight = StrictDecimalField(max_digits=10, decimal_places=3, min_value=Decimal("0.001"), required=False)
    manual_amount = StrictDecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"), required=False)

    def validate(self, attrs):
        allowed = {"pricing_type", "delivery_mode", "actual_weight" if attrs.get("pricing_type") == "STANDARD" else "manual_amount"}
        unknown = set(self.initial_data) - allowed
        if unknown:
            raise serializers.ValidationError({key: "Ce champ ne s'applique pas à ce tarif." for key in unknown})
        required = "actual_weight" if attrs["pricing_type"] == "STANDARD" else "manual_amount"
        if required not in attrs:
            raise serializers.ValidationError({required: "Ce champ est requis."})
        return attrs
