from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User
from .models import Vehicle


class VehicleApiTests(APITestCase):
    def setUp(self):
        agency = Agency.objects.create(country="MA", city="Rabat", address="Rue 1", phone="+212612345678")
        self.admin = User.objects.create_user(email="admin-vehicle@test.example", role="ADMIN")
        self.agent = User.objects.create_user(email="agent-vehicle@test.example", role="AGENT", agency=agency)
        self.driver = User.objects.create_user(email="driver-vehicle@test.example", role="DRIVER")
        self.first = Vehicle.objects.create(registration_number=" AB-12 ")
        self.client.force_authenticate(self.admin)

    def test_admin_create_retrieve_update_and_no_delete(self):
        response = self.client.post("/api/v1/vehicles/", {"registration_number": "  xy / 34  ", "is_active": False}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["registration_number"], "XY / 34")
        self.assertTrue(response.data["is_active"])
        pk = response.data["id"]
        self.assertEqual(self.client.get(f"/api/v1/vehicles/{pk}/").status_code, 200)
        response = self.client.patch(f"/api/v1/vehicles/{pk}/", {"registration_number": " cd.56 "}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["registration_number"], "CD.56")
        self.assertEqual(self.client.delete(f"/api/v1/vehicles/{pk}/").status_code, 405)
        self.assertTrue(Vehicle.objects.filter(pk=pk).exists())

    def test_normalized_duplicates_and_required_registration(self):
        for value in ("  ab-12  ", "\tAB-12\n"):
            response = self.client.post("/api/v1/vehicles/", {"registration_number": value}, format="json")
            self.assertEqual(response.status_code, 400, response.data)
            self.assertIn("registration_number", response.data["error"]["details"])
        response = self.client.patch(f"/api/v1/vehicles/{self.first.pk}/", {"registration_number": "  "}, format="json")
        self.assertEqual(response.status_code, 400)
        second = Vehicle.objects.create(registration_number="XY-9")
        response = self.client.patch(f"/api/v1/vehicles/{second.pk}/", {"registration_number": "ab-12"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_search_filter_pagination_and_order(self):
        Vehicle.objects.create(registration_number="ZZ-1", is_active=False)
        Vehicle.objects.create(registration_number="AA-1")
        response = self.client.get("/api/v1/vehicles/?page_size=2")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        self.assertEqual([item["registration_number"] for item in response.data["results"]], ["AA-1", "AB-12"])
        self.assertEqual(len(self.client.get("/api/v1/vehicles/?page=2&page_size=2").data["results"]), 1)
        self.assertEqual(self.client.get("/api/v1/vehicles/?search=ab").data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/vehicles/?is_active=false").data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/vehicles/?is_active=bad").status_code, 400)

    def test_activation_is_separate_and_preserves_registration(self):
        url = f"/api/v1/vehicles/{self.first.pk}/activation/"
        self.assertEqual(self.client.post(url, {"is_active": "false"}, format="json").status_code, 400)
        response = self.client.post(url, {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_active"])
        self.assertEqual(response.data["registration_number"], "AB-12")
        self.assertTrue(self.client.post(url, {"is_active": True}, format="json").data["is_active"])

    def test_agent_driver_and_anonymous_denied_all_endpoints(self):
        for user, status in ((self.agent, 403), (self.driver, 403), (None, 401)):
            self.client.force_authenticate(user)
            for response in (
                self.client.get("/api/v1/vehicles/"),
                self.client.get(f"/api/v1/vehicles/{self.first.pk}/"),
                self.client.post("/api/v1/vehicles/", {"registration_number": "ZZ"}, format="json"),
                self.client.patch(f"/api/v1/vehicles/{self.first.pk}/", {"registration_number": "ZZ"}, format="json"),
                self.client.post(f"/api/v1/vehicles/{self.first.pk}/activation/", {"is_active": False}, format="json"),
            ):
                self.assertEqual(response.status_code, status, response.data)


class VehicleDatabaseTests(TestCase):
    def test_database_unique_constraint_and_model_normalization(self):
        first = Vehicle.objects.create(registration_number=" ab/12 ")
        self.assertEqual(first.registration_number, "AB/12")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vehicle.objects.create(registration_number="AB/12")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vehicle.objects.bulk_create([Vehicle(registration_number=" ab/12 ")])
