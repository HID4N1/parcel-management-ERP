"""Central pricing calculation. Parcel registration must recalculate and snapshot tariff and amount."""
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP

from rest_framework import serializers


CENT = Decimal("0.01")


def money(value):
    """Amounts are rounded to 2 MAD decimals using ROUND_HALF_UP."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_preview(configuration, *, pricing_type, delivery_mode, actual_weight=None, manual_amount=None):
    result = {
        "pricing_type": pricing_type,
        "delivery_mode": delivery_mode,
        "currency": "MAD",
        "configuration_revision": configuration.revision,
    }
    if pricing_type == "FORFAIT":
        minimum = configuration.minimum_forfait_price
        if manual_amount < minimum:
            raise serializers.ValidationError({"manual_amount": "Le montant doit être au moins égal au minimum FORFAIT."})
        result.update(actual_weight=None, rounded_weight=None, billable_weight=None, applied_rate=None,
                      applied_minimum=money(minimum), minimum_applied=False,
                      final_amount=money(manual_amount))
        return {key: str(value) if isinstance(value, Decimal) else value for key, value in result.items()}

    whole = actual_weight.to_integral_value(rounding=ROUND_FLOOR)
    rounded = whole if actual_weight - whole <= configuration.weight_tolerance else whole + 1
    billable = max(configuration.minimum_billable_weight, rounded)
    rate = configuration.pickup_rate if delivery_mode == "PICKUP" else configuration.home_delivery_rate
    minimum = configuration.minimum_standard_price
    calculated = money(billable * rate)
    result.update(actual_weight=actual_weight, rounded_weight=rounded, billable_weight=billable,
                  applied_rate=rate, applied_minimum=money(minimum), minimum_applied=calculated < minimum,
                  final_amount=max(calculated, money(minimum)))
    return {key: str(value) if isinstance(value, Decimal) else value for key, value in result.items()}
