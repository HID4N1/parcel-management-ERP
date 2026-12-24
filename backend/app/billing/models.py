from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class PricingConfiguration(models.Model):
    """The sole current ColisDex tariff, identified by primary key 1."""

    pickup_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("20.00"), validators=[MinValueValidator(Decimal("0.01"))])
    home_delivery_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("30.00"), validators=[MinValueValidator(Decimal("0.01"))])
    weight_tolerance = models.DecimalField(max_digits=4, decimal_places=3, default=Decimal("0.500"))
    minimum_billable_weight = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("10.000"), validators=[MinValueValidator(Decimal("0.001"))])
    minimum_standard_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("200.00"), validators=[MinValueValidator(Decimal("0.01"))])
    minimum_forfait_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("200.00"), validators=[MinValueValidator(Decimal("0.01"))])
    revision = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(null=True, blank=True)
    updated_by = models.ForeignKey("users.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="pricing_updates")

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="billing_single_pricing_configuration")]

    def __str__(self):
        return f"Tarification (révision {self.revision})"
