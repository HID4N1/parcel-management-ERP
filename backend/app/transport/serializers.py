from django.db import IntegrityError
from rest_framework import serializers

from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = ("id", "registration_number", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "is_active", "created_at", "updated_at")

    def validate_registration_number(self, value):
        value = value.strip().upper()
        if not value:
            raise serializers.ValidationError("This field is required.")
        existing = Vehicle.objects.filter(registration_number=value)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("A vehicle with this registration number already exists.")
        return value

    def create(self, validated_data):
        try:
            return super().create(validated_data)
        except IntegrityError as error:
            raise serializers.ValidationError({"registration_number": "A vehicle with this registration number already exists."}) from error

    def update(self, instance, validated_data):
        try:
            return super().update(instance, validated_data)
        except IntegrityError as error:
            raise serializers.ValidationError({"registration_number": "A vehicle with this registration number already exists."}) from error
