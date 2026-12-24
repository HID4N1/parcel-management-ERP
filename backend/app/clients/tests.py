from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User
from .models import Client


class ClientApiTests(APITestCase):
    def setUp(self):
        self.agency = Agency.objects.create(country="MA", city="Rabat", address="Rue 1", phone="+212612345678")
        self.admin = User.objects.create_user(email="admin@clients.test", role="ADMIN")
        self.agent = User.objects.create_user(email="agent@clients.test", role="AGENT", agency=self.agency)
        self.driver = User.objects.create_user(email="driver@clients.test", role="DRIVER")
        self.payload = {"first_name": " Élodie  ", "last_name": " Ben  Ali ", "phone": "+33 6 12 34 56 78", "identity_number": "AB-123 / Z", "address": " 12  Rue  A ", "city": " Paris ", "country": "fr"}
        self.client.force_authenticate(self.admin)

    def create_client(self, **changes):
        response = self.client.post("/api/v1/clients/", {**self.payload, **changes}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response

    def test_global_visibility_creation_and_server_assigned_creator(self):
        created = self.create_client(created_by=self.driver.pk)
        pk = created.data["id"]
        self.assertEqual(created.data["created_by"], self.admin.pk)
        self.assertEqual(created.data["first_name"], "Élodie")
        self.assertEqual(created.data["last_name"], "Ben Ali")
        self.assertEqual(created.data["phone"], "+33612345678")
        self.assertEqual(created.data["identity_number"], "AB-123 / Z")
        self.assertEqual(created.data["city"], "Paris")
        self.assertEqual(created.data["country"], "FR")
        listing = self.client.get("/api/v1/clients/")
        self.assertNotIn("identity_number", listing.data["results"][0])
        self.assertNotIn("created_by", listing.data["results"][0])
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get("/api/v1/clients/").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/v1/clients/{pk}/").data["identity_number"], "AB-123 / Z")
        agent_created = self.create_client(first_name="Youssef", identity_number="", address="", city="", country="", created_by=self.admin.pk)
        self.assertEqual(agent_created.data["created_by"], self.agent.pk)
        self.assertEqual(agent_created.data["city"], "Rabat")
        self.assertEqual(agent_created.data["country"], "MA")
        self.assertEqual(self.client.get("/api/v1/clients/").data["count"], 2)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(f'/api/v1/clients/{agent_created.data["id"]}/').status_code, 200)

    def test_agent_location_is_inherited_and_ignores_overrides(self):
        self.client.force_authenticate(self.agent)
        for location in ({}, {"city": "Paris", "country": "FR"}, {"city": "x" * 200, "country": "invalid"}):
            with self.subTest(location=location):
                payload = {key: value for key, value in self.payload.items() if key not in ("city", "country")}
                response = self.client.post("/api/v1/clients/", {**payload, **location}, format="json")
                self.assertEqual(response.status_code, 201, response.data)
                self.assertEqual((response.data["city"], response.data["country"]), ("Rabat", "MA"))
                saved = Client.objects.get(pk=response.data["id"])
                self.assertEqual((saved.city, saved.country), ("Rabat", "MA"))

    def test_existing_client_location_is_preserved_after_agency_changes(self):
        admin_client = self.create_client().data["id"]
        self.client.force_authenticate(self.agent)
        agent_client = self.create_client(first_name="Amine").data["id"]
        self.agency.city = "Fès"
        self.agency.country = "TN"
        self.agency.save()
        self.assertEqual((Client.objects.get(pk=admin_client).city, Client.objects.get(pk=admin_client).country), ("Paris", "FR"))
        self.assertEqual((Client.objects.get(pk=agent_client).city, Client.objects.get(pk=agent_client).country), ("Rabat", "MA"))
        later = self.create_client(first_name="Nadia")
        self.assertEqual((later.data["city"], later.data["country"]), ("Fès", "TN"))

    def test_admin_only_edit_and_no_delete(self):
        pk = self.create_client().data["id"]
        self.assertEqual(self.client.patch(f"/api/v1/clients/{pk}/", {"city": " Lyon "}, format="json").data["city"], "Lyon")
        self.assertEqual(self.client.delete(f"/api/v1/clients/{pk}/").status_code, 405)
        self.client.force_authenticate(self.agent)
        own = self.create_client(first_name="Amine").data["id"]
        for client_id in (pk, own):
            self.assertEqual(self.client.patch(f"/api/v1/clients/{client_id}/", {"city": "Fès"}, format="json").status_code, 403)
            self.assertEqual(self.client.put(f"/api/v1/clients/{client_id}/", self.payload, format="json").status_code, 403)
        self.client.force_authenticate(self.driver)
        for method, path in (("get", "/api/v1/clients/"), ("get", f"/api/v1/clients/{pk}/"), ("post", "/api/v1/clients/"), ("post", "/api/v1/clients/duplicates/")):
            self.assertEqual(getattr(self.client, method)(path, self.payload, format="json").status_code, 403)

    def test_validation_optional_fields_and_shared_phone(self):
        for payload in ({"first_name": "", "last_name": "X", "phone": "+212612345678"}, {"first_name": "X", "last_name": " ", "phone": "+212612345678"}, {"first_name": "X", "last_name": "Y", "phone": "123"}):
            self.assertEqual(self.client.post("/api/v1/clients/", payload, format="json").status_code, 400)
        self.create_client(identity_number="", address="", city="", country="")
        self.create_client(first_name="Other", last_name="Person", identity_number="", address="", city="", country="")
        self.assertEqual(Client.objects.filter(phone="+33612345678").count(), 2)

    def test_search_pagination_and_duplicate_suggestions(self):
        pk = self.create_client().data["id"]
        self.create_client(first_name="Nadia", last_name="Ziani", identity_number="ID456", phone="+212612345679")
        for search in ("Élodie", "Ben Ali", "612345678", "AB-123"):
            result = self.client.get("/api/v1/clients/", {"search": search})
            self.assertEqual(result.data["count"], 1)
            self.assertEqual(result.data["results"][0]["id"], pk)
        page = self.client.get("/api/v1/clients/", {"page_size": 1, "page": 2})
        self.assertEqual(page.data["count"], 2)
        self.assertEqual(len(page.data["results"]), 1)
        suggestions = self.client.post("/api/v1/clients/duplicates/", self.payload, format="json")
        self.assertEqual([item["id"] for item in suggestions.data["results"]], [pk])
        self.assertNotIn("identity_number", suggestions.data["results"][0])

    def test_inactive_accounts_and_agency(self):
        pk = self.create_client().data["id"]
        self.agency.is_active = False
        self.agency.save()
        self.client.force_authenticate(self.agent)
        for path in ("/api/v1/clients/", f"/api/v1/clients/{pk}/", "/api/v1/clients/duplicates/"):
            self.assertEqual(self.client.get(path).status_code, 403)
        self.assertEqual(self.client.post("/api/v1/clients/", self.payload, format="json").status_code, 403)
        self.agent.is_active = False
        self.agent.save()
        self.assertEqual(self.client.get("/api/v1/clients/").status_code, 403)
