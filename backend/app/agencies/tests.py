from django.core.exceptions import ValidationError
from rest_framework.test import APITestCase

from app.users.models import User
from .models import Agency


class AgencyApiTests(APITestCase):
    def setUp(self):
        self.first = Agency.objects.create(country="MA", city="Rabat", address="Rue 1", phone="+212612345678")
        self.second = Agency.objects.create(country="MA", city="Casablanca", address="Rue 2", phone="+212612345679", is_hub=True)
        self.admin = User.objects.create_user(email="admin@test.example", role="ADMIN")
        self.agent = User.objects.create_user(email="agent@test.example", role="AGENT", agency=self.first)
        self.other_agent = User.objects.create_user(email="other@test.example", role="AGENT", agency=self.first)
        self.driver = User.objects.create_user(email="driver@test.example", role="DRIVER")
        self.client.force_authenticate(self.admin)

    def test_admin_crud_without_delete_and_without_users(self):
        response = self.client.get("/api/v1/agencies/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertNotIn("agents", response.data["results"][0])
        response = self.client.post("/api/v1/agencies/", {"name": "Ignored", "country": "ma", "city": " Tangier ", "address": " Port ", "phone": "+212612345679", "is_hub": False}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        pk = response.data["id"]
        self.assertEqual(response.data["name"], "Agence Tangier")
        self.assertEqual(response.data["country"], "MA")
        self.assertFalse(response.data["is_partner"])
        self.assertTrue(response.data["is_active"])
        response = self.client.patch(f"/api/v1/agencies/{pk}/", {"city": " Tetouan "}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["city"], "Tetouan")
        self.assertEqual(response.data["name"], "Agence Tetouan")
        self.assertEqual(self.client.get(f"/api/v1/agencies/{pk}/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/v1/agencies/{pk}/").status_code, 405)

    def test_agent_only_reads_own_agency_and_driver_denied(self):
        self.client.force_authenticate(self.agent)
        response = self.client.get("/api/v1/agencies/")
        self.assertEqual([agency["id"] for agency in response.data["results"]], [self.first.pk])
        self.assertEqual(self.client.get(f"/api/v1/agencies/{self.first.pk}/").status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/agencies/{self.second.pk}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/v1/agencies/{self.first.pk}/", {"name": "Changed"}, format="json").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/agencies/", {"name": "New"}, format="json").status_code, 403)
        self.assertEqual(self.client.post(f"/api/v1/agencies/{self.first.pk}/activation/", {"is_active": False}, format="json").status_code, 403)
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.get("/api/v1/agencies/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/v1/agencies/{self.first.pk}/").status_code, 403)

    def test_activation_preserves_agents_and_history(self):
        self.assertEqual(self.first.agents.count(), 2)
        response = self.client.post(f"/api/v1/agencies/{self.first.pk}/activation/", {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_active"])
        self.agent.refresh_from_db()
        self.other_agent.refresh_from_db()
        self.assertTrue(self.agent.is_active)
        self.assertTrue(self.other_agent.is_active)
        self.assertEqual(self.agent.agency_id, self.first.pk)
        self.assertEqual(self.first.agents.count(), 2)
        self.assertEqual(self.client.post(f"/api/v1/agencies/{self.first.pk}/activation/", {"is_active": True}, format="json").status_code, 200)
        self.first.refresh_from_db()
        self.assertTrue(self.first.is_active)

    def test_validation_filters_and_pagination(self):
        for payload in ({"country": "MA", "city": "  ", "address": "X"},
                        {"name": "X", "country": "ZZ", "city": "X", "address": "X"},
                        {"name": "X", "country": "MA", "city": "X", "address": " "},
                        {"name": "X", "country": "MA", "city": "X", "address": "X", "phone": "123"}):
            with self.subTest(payload=payload):
                response = self.client.post("/api/v1/agencies/", payload, format="json")
                self.assertEqual(response.status_code, 400, response.data)
                self.assertIn("details", response.data["error"])
        for payload in ({"country": "MA", "city": "X", "address": "X"},
                        {"country": "MA", "city": "X", "address": "X", "phone": "  "}):
            response = self.client.post("/api/v1/agencies/", payload, format="json")
            self.assertEqual(response.status_code, 400, response.data)
            self.assertIn("phone", response.data["error"]["details"])
        response = self.client.patch(f"/api/v1/agencies/{self.first.pk}/", {"phone": " "}, format="json")
        self.assertEqual(response.status_code, 400, response.data)
        self.first.refresh_from_db()
        self.assertEqual(self.first.phone, "+212612345678")
        self.assertEqual(self.client.get("/api/v1/agencies/?search=Casa").data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/agencies/?country=MA&is_hub=true&is_active=true").data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/agencies/?is_hub=maybe").status_code, 400)
        page = self.client.get("/api/v1/agencies/?page_size=1&page=2")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.data["count"], 2)
        self.assertEqual(len(page.data["results"]), 1)
        self.assertEqual(page.data["results"][0]["name"], "Agence Rabat")

    def test_duplicate_city_and_legacy_name_preservation(self):
        response = self.client.post("/api/v1/agencies/", {"country": "MA", "city": " Rabat ", "address": "Rue 3", "phone": "+212612345680"}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["name"], "Agence Rabat")
        self.assertEqual(Agency.objects.filter(name="Agence Rabat").count(), 2)
        Agency.objects.filter(pk=self.first.pk).update(name="Ancien centre")
        response = self.client.patch(f"/api/v1/agencies/{self.first.pk}/", {"address": "Rue 4", "name": "Injected"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["name"], "Ancien centre")
        response = self.client.patch(f"/api/v1/agencies/{self.first.pk}/", {"city": "  Évry-Courcouronnes  "}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["name"], "Agence Évry-Courcouronnes")
        self.assertEqual(response.data["city"], "Évry-Courcouronnes")
        self.second.city = " Lyon "
        self.second.save(update_fields={"city"})
        self.second.refresh_from_db()
        self.assertEqual((self.second.city, self.second.name), ("Lyon", "Agence Lyon"))

    def test_phone_required_for_model_and_legacy_record_edit(self):
        with self.assertRaises(ValidationError):
            Agency.objects.create(country="MA", city="Fès", address="Rue 5", phone="")
        Agency.objects.filter(pk=self.first.pk).update(phone="")
        response = self.client.patch(f"/api/v1/agencies/{self.first.pk}/", {"address": "Rue 6"}, format="json")
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("phone", response.data["error"]["details"])

    def test_coordinates_create_edit_clear_and_validate(self):
        payload = {"country": "MA", "city": "Fès", "address": "Rue 5", "phone": "+212612345681",
                   "lat": "-34.125", "long": "-6.800001"}
        created = self.client.post("/api/v1/agencies/", payload, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        pk = created.data["id"]
        self.assertEqual(created.data["lat"], "-34.125000")
        self.assertEqual(str(Agency.objects.get(pk=pk).long), "-6.800001")
        edited = self.client.patch(f"/api/v1/agencies/{pk}/", {"lat": "0", "long": "0"}, format="json")
        self.assertEqual(edited.status_code, 200, edited.data)
        self.assertEqual((edited.data["lat"], edited.data["long"]), ("0.000000", "0.000000"))
        self.assertEqual(self.client.get(f"/api/v1/agencies/{pk}/").data["lat"], "0.000000")
        for change in ({"lat": None}, {"long": None}, {"lat": "90.000001"}, {"long": "-180.000001"}):
            with self.subTest(change=change):
                response = self.client.patch(f"/api/v1/agencies/{pk}/", change, format="json")
                self.assertEqual(response.status_code, 400, response.data)
        cleared = self.client.patch(f"/api/v1/agencies/{pk}/", {"lat": None, "long": None}, format="json")
        self.assertEqual(cleared.status_code, 200, cleared.data)
        self.assertIsNone(cleared.data["lat"])
        self.assertIsNone(cleared.data["long"])
        invalid = self.client.post("/api/v1/agencies/", {**payload, "long": None}, format="json")
        self.assertEqual(invalid.status_code, 400)
        with self.assertRaises(ValidationError):
            Agency.objects.create(country="MA", city="Test", address="Rue", phone="+212612345682", lat=0)

    def test_inactive_assignment_rejected(self):
        self.first.is_active = False
        self.first.save()
        with self.assertRaises(ValidationError):
            User.objects.create_user(email="new@test.example", role="AGENT", agency=self.first)
        self.other_agent.agency = self.first
        self.other_agent.save()  # Existing assignment remains valid.
        self.other_agent.agency = self.second
        self.other_agent.save()
        self.other_agent.agency = self.first
        with self.assertRaises(ValidationError):
            self.other_agent.save()


class InactiveAgencySessionTests(APITestCase):
    def test_existing_access_and_refresh_are_denied(self):
        agency = Agency.objects.create(country="MA", city="Rabat", address="Rue 1", phone="+212612345678")
        agent = User.objects.create_user(email="agent@test.example", password="StrongPass123!", role="AGENT", agency=agency)
        from app.users.views import LoginView, RefreshView
        old = LoginView.throttle_classes, RefreshView.throttle_classes
        LoginView.throttle_classes = []
        RefreshView.throttle_classes = []
        try:
            self.client.get("/api/v1/auth/csrf/")
            token = self.client.cookies["csrftoken"].value
            login = self.client.post("/api/v1/auth/login/", {"email": agent.email, "password": "StrongPass123!"}, format="json", HTTP_X_CSRFTOKEN=token)
            self.assertEqual(login.status_code, 200, login.data)
            agency.is_active = False
            agency.save()
            response = self.client.get("/api/v1/auth/me/")
            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.data["error"]["code"], "agency_inactive")
            self.assertEqual(self.client.get("/api/v1/agencies/").status_code, 403)
            self.assertEqual(self.client.post("/api/v1/auth/refresh/", format="json", HTTP_X_CSRFTOKEN=token).status_code, 403)
            self.client.cookies.clear()
            self.client.get("/api/v1/auth/csrf/")
            token = self.client.cookies["csrftoken"].value
            self.assertEqual(self.client.post("/api/v1/auth/login/", {"email": agent.email, "password": "StrongPass123!"}, format="json", HTTP_X_CSRFTOKEN=token).status_code, 403)
        finally:
            LoginView.throttle_classes, RefreshView.throttle_classes = old


class AgencyPartnerTests(APITestCase):
    def setUp(self):
        self.agency = Agency.objects.create(country="MA", city="Rabat", address="Rue", phone="+212612345678")
        self.admin = User.objects.create_user("admin@partner.test", role="ADMIN")
        self.agent = User.objects.create_user("agent@partner.test", role="AGENT", agency=self.agency)

    def test_admin_updates_and_filters_partner_status(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/v1/agencies/?is_partner=false").data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/agencies/?is_partner=maybe").status_code, 400)
        updated = self.client.patch(f"/api/v1/agencies/{self.agency.pk}/", {"is_partner": True}, format="json")
        self.assertEqual(updated.status_code, 200, updated.data)
        self.assertTrue(updated.data["is_partner"])
        self.assertEqual(self.client.get("/api/v1/agencies/?is_partner=true").data["count"], 1)
        self.agent.refresh_from_db()
        self.client.force_authenticate(self.agent)
        self.assertTrue(self.client.get("/api/v1/auth/me/").data["user"]["agency_is_partner"])
        self.assertEqual(self.client.patch(f"/api/v1/agencies/{self.agency.pk}/", {"is_partner": False}, format="json").status_code, 403)
