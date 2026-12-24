from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
import re

from .countries import COUNTRY_CODES


class Agency(models.Model):
    name = models.CharField(max_length=160)
    country = models.CharField(max_length=2)
    city = models.CharField(max_length=150)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=30)
    is_hub = models.BooleanField(default=False)
    is_partner = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    long = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    lat = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )

    def __str__(self):
        return self.name

    def _generate_name_for_city_change(self):
        city = (self.city or "").strip()
        previous_city = None if self._state.adding else type(self).objects.filter(pk=self.pk).values_list("city", flat=True).first()
        if self._state.adding or city != previous_city:
            if not city:
                raise ValidationError({"city": "This field is required."})
            self.city = city
            self.name = f"Agence {city}"
            return True
        return False

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is None or {"lat", "long"} & set(update_fields):
            self._validate_coordinates()
        if update_fields is None or "phone" in update_fields:
            self._validate_phone()
        if update_fields is None or "city" in update_fields:
            if self._generate_name_for_city_change() and update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"name"}
        return super().save(*args, **kwargs)

    def _validate_coordinates(self):
        if (self.lat is None) != (self.long is None):
            raise ValidationError({"lat": "Latitude and longitude must be supplied together.",
                                   "long": "Latitude and longitude must be supplied together."})
        for field, minimum, maximum in (("lat", -90, 90), ("long", -180, 180)):
            value = getattr(self, field)
            if value is None:
                continue
            try:
                number = Decimal(str(value))
            except InvalidOperation:
                raise ValidationError({field: "Enter a valid decimal coordinate."})
            if not number.is_finite() or not minimum <= number <= maximum:
                raise ValidationError({field: f"Value must be between {minimum} and {maximum}."})

    def _validate_phone(self):
        self.phone = (self.phone or "").strip()
        if not self.phone:
            raise ValidationError({"phone": "This field is required."})
        if not re.fullmatch(r"\+[1-9]\d{6,14}", self.phone):
            raise ValidationError({"phone": "Enter an international phone number, e.g. +212612345678."})

    def clean(self):
        super().clean()
        self._generate_name_for_city_change()
        errors = {}
        try:
            self._validate_coordinates()
        except ValidationError as error:
            errors.update(error.message_dict)
        for field in ("name", "city", "address"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                errors[field] = "This field is required."
            else:
                setattr(self, field, value.strip())
        self.country = (self.country or "").strip().upper()
        if self.country not in COUNTRY_CODES:
            errors["country"] = "Enter a valid ISO 3166-1 alpha-2 country code."
        try:
            self._validate_phone()
        except ValidationError as error:
            errors.update(error.message_dict)
        if errors:
            raise ValidationError(errors)
