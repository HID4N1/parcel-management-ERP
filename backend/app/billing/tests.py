from decimal import Decimal

from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User
from .models import PricingConfiguration


class PricingTests(APITestCase):
    def setUp(self):
        self.agency = Agency.objects.create(city="Rabat", country="MA", phone="+212612345678")
        self.admin = User.objects.create_user(email="admin@pricing.test", password="StrongPass123!", role="ADMIN")
        self.other_admin = User.objects.create_user(email="other@pricing.test", password="StrongPass123!", role="ADMIN")
        self.agent = User.objects.create_user(email="agent@pricing.test", password="StrongPass123!", role="AGENT", agency=self.agency)
        self.driver = User.objects.create_user(email="driver@pricing.test", password="StrongPass123!", role="DRIVER")
        self.config_url = "/api/v1/pricing/configuration/"
        self.preview_url = "/api/v1/pricing/preview/"
        self.client.force_authenticate(self.admin)

    def preview(self, weight=None, mode="PICKUP", pricing_type="STANDARD", amount=None):
        data = {"pricing_type": pricing_type, "delivery_mode": mode}
        if weight is not None: data["actual_weight"] = weight
        if amount is not None: data["manual_amount"] = amount
        return self.client.post(self.preview_url, data, format="json")

    def update(self, **changes):
        configuration = PricingConfiguration.objects.get(pk=1)
        data = {field: str(getattr(configuration, field)) for field in (
            "pickup_rate", "home_delivery_rate", "weight_tolerance", "minimum_billable_weight",
            "minimum_standard_price", "minimum_forfait_price")}
        data.update(changes)
        data["revision"] = configuration.revision
        return self.client.put(self.config_url, data, format="json")

    def test_defaults_and_standard_examples(self):
        self.assertEqual(PricingConfiguration.objects.count(), 1)
        for actual, mode, rounded, billable, final in [
            ("6", "PICKUP", "6", "10.000", "200.00"),
            ("10.5", "PICKUP", "10", "10.000", "200.00"),
            ("10.6", "PICKUP", "11", "11", "220.00"),
            ("6", "HOME_DELIVERY", "6", "10.000", "300.00"),
            ("10.6", "HOME_DELIVERY", "11", "11", "330.00"),
        ]:
            with self.subTest(actual=actual, mode=mode):
                response = self.preview(actual, mode)
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(response.data["rounded_weight"], rounded)
                self.assertEqual(response.data["billable_weight"], billable)
                self.assertEqual(response.data["final_amount"], final)
                self.assertEqual(response.data["currency"], "MAD")
        self.assertEqual(self.preview("10.500", "PICKUP").data["final_amount"], "200.00")
        self.assertEqual(self.preview("10.501", "PICKUP").data["final_amount"], "220.00")

    def test_configuration_changes_all_fields(self):
        response = self.update(pickup_rate="22", home_delivery_rate="35", weight_tolerance="0.200",
                               minimum_billable_weight="12", minimum_standard_price="400", minimum_forfait_price="250")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["revision"], 2)
        self.assertEqual(response.data["updated_by"]["id"], self.admin.pk)
        self.assertIsNotNone(response.data["updated_at"])
        self.assertEqual(self.preview("10.3").data["rounded_weight"], "11")
        self.assertEqual(self.preview("10.3").data["billable_weight"], "12.000")
        self.assertEqual(self.preview("10.3").data["final_amount"], "400.00")
        self.assertEqual(self.preview("12.2", "HOME_DELIVERY").data["final_amount"], "420.00")
        self.assertEqual(self.preview(pricing_type="FORFAIT", amount="249.99").status_code, 400)
        self.assertEqual(self.preview(pricing_type="FORFAIT", amount="250").data["final_amount"], "250.00")
        self.assertEqual(self.preview(pricing_type="FORFAIT", mode="HOME_DELIVERY", amount="275").data["final_amount"], "275.00")

    def test_validation_and_stale_update(self):
        for key, value in [
            ("pickup_rate", "0"), ("home_delivery_rate", "-1"), ("weight_tolerance", "1"),
            ("weight_tolerance", "-0.1"), ("minimum_billable_weight", "0"),
            ("minimum_standard_price", "0"), ("minimum_forfait_price", "0"),
            ("pickup_rate", "NaN"), ("pickup_rate", "abc"),
        ]:
            with self.subTest(key=key, value=value):
                self.assertEqual(self.update(**{key: value}).status_code, 400)
        for data in [
            {"pricing_type": "OTHER", "delivery_mode": "PICKUP", "actual_weight": "1"},
            {"pricing_type": "STANDARD", "delivery_mode": "OTHER", "actual_weight": "1"},
            {"pricing_type": "STANDARD", "delivery_mode": "PICKUP"},
            {"pricing_type": "FORFAIT", "delivery_mode": "PICKUP"},
            {"pricing_type": "STANDARD", "delivery_mode": "PICKUP", "actual_weight": "0"},
            {"pricing_type": "STANDARD", "delivery_mode": "PICKUP", "actual_weight": "oops"},
            {"pricing_type": "STANDARD", "delivery_mode": "PICKUP", "actual_weight": 1.1},
            {"pricing_type": "FORFAIT", "delivery_mode": "PICKUP", "manual_amount": "200", "actual_weight": "1"},
        ]:
            with self.subTest(data=data): self.assertEqual(self.client.post(self.preview_url, data, format="json").status_code, 400)
        stale = self.client.get(self.config_url).data
        self.assertEqual(self.update(pickup_rate="21").status_code, 200)
        response = self.client.put(self.config_url, {**{key: stale[key] for key in (
            "pickup_rate", "home_delivery_rate", "weight_tolerance", "minimum_billable_weight",
            "minimum_standard_price", "minimum_forfait_price", "revision")}, "pickup_rate": "25"}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(PricingConfiguration.objects.get(pk=1).pickup_rate, Decimal("21"))

    def test_permissions(self):
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get(self.config_url).status_code, 403)
        self.assertEqual(self.update().status_code, 403)
        self.assertEqual(self.preview("6").status_code, 200)
        self.agency.is_active = False; self.agency.save(update_fields=["is_active"])
        self.assertEqual(self.preview("6").status_code, 403)
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get(self.config_url).status_code, 403)
        self.assertEqual(self.preview("6").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.admin.is_active = False; self.admin.save(update_fields=["is_active"])
        self.assertEqual(self.client.get(self.config_url).status_code, 403)
        self.assertEqual(self.preview("6").status_code, 403)

    def test_admin_draft_preview_uses_validated_settings_without_saving(self):
        saved = PricingConfiguration.objects.get(pk=1)
        draft = {field: str(getattr(saved, field)) for field in (
            "pickup_rate", "home_delivery_rate", "weight_tolerance", "minimum_billable_weight",
            "minimum_standard_price", "minimum_forfait_price")}
        draft.update(pickup_rate="25.00", home_delivery_rate="40.00", weight_tolerance="0.200",
                     minimum_billable_weight="12.000", minimum_standard_price="350.00",
                     minimum_forfait_price="250.00")
        payload = {"pricing_type": "STANDARD", "delivery_mode": "PICKUP", "actual_weight": "10.3",
                   "draft_configuration": draft}
        response = self.client.post(self.preview_url, payload, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["draft_applied"])
        self.assertEqual(response.data["rounded_weight"], "11")
        self.assertEqual(response.data["billable_weight"], "12.000")
        self.assertEqual(response.data["final_amount"], "350.00")
        self.assertEqual(self.preview("10.3").data["final_amount"], "200.00")
        saved.refresh_from_db()
        self.assertEqual(saved.revision, 1)
        self.assertEqual(saved.pickup_rate, Decimal("20.00"))
        response = self.client.post(self.preview_url, {"pricing_type": "FORFAIT", "delivery_mode": "HOME_DELIVERY",
            "manual_amount": "249.99", "draft_configuration": draft}, format="json")
        self.assertEqual(response.status_code, 400)
        response = self.client.post(self.preview_url, {"pricing_type": "FORFAIT", "delivery_mode": "HOME_DELIVERY",
            "manual_amount": "250.00", "draft_configuration": draft}, format="json")
        self.assertEqual(response.data["final_amount"], "250.00")
        for bad in ({**draft, "pickup_rate": "0"}, {**draft, "weight_tolerance": "1"},
                    {**draft, "minimum_forfait_price": "abc"}, {**draft, "extra": "1"}):
            with self.subTest(bad=bad):
                response = self.client.post(self.preview_url, {**payload, "draft_configuration": bad}, format="json")
                self.assertEqual(response.status_code, 400)
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.post(self.preview_url, payload, format="json").status_code, 403)
        self.assertFalse(self.preview("6").data["draft_applied"])
