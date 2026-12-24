from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Trim, Upper


class Vehicle(models.Model):
    registration_number = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("registration_number", "id")
        constraints = [models.UniqueConstraint(Upper(Trim("registration_number")), name="transport_vehicle_registration_normalized_unique")]

    def __str__(self):
        return self.registration_number

    def clean(self):
        super().clean()
        self.registration_number = (self.registration_number or "").strip().upper()
        if not self.registration_number:
            raise ValidationError({"registration_number": "This field is required."})

    def save(self, *args, **kwargs):
        if kwargs.get("update_fields") is None or "registration_number" in kwargs["update_fields"]:
            self.registration_number = (self.registration_number or "").strip().upper()
            if not self.registration_number:
                raise ValidationError({"registration_number": "This field is required."})
        return super().save(*args, **kwargs)
