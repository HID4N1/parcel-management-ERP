import re

from django.core.exceptions import ValidationError
from django.db import models

from app.agencies.countries import COUNTRY_CODES


def normalize_space(value):
    return " ".join((value if isinstance(value, str) else "").split())


def normalize_phone(value):
    return re.sub(r"[\s().-]", "", value if isinstance(value, str) else "")


class Client(models.Model):
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30)
    identity_number = models.CharField(max_length=100, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=150, blank=True, default="")
    country = models.CharField(max_length=2, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey("users.User", on_delete=models.PROTECT, related_name="created_clients")

    def clean(self):
        super().clean()
        errors = {}
        for field in ("first_name", "last_name", "identity_number", "address", "city"):
            setattr(self, field, normalize_space(getattr(self, field)))
        for field in ("first_name", "last_name"):
            if not getattr(self, field):
                errors[field] = "This field is required."
        self.phone = normalize_phone(self.phone)
        if not re.fullmatch(r"\+[1-9]\d{6,14}", self.phone):
            errors["phone"] = "Enter an international phone number, e.g. +212612345678."
        self.country = (self.country or "").strip().upper()
        if self.country and self.country not in COUNTRY_CODES:
            errors["country"] = "Enter a valid ISO 3166-1 alpha-2 country code."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
