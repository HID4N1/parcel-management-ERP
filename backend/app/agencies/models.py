from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator


class Agency(models.Model):
    name = models.CharField(max_length=150, unique=True)
    adresse = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=30, blank=True)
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
