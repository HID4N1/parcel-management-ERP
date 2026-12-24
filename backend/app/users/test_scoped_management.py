from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User


class ScopedManagementTests(APITestCase):
    def setUp(self):
        self.agency = Agency.objects.create(country="MA", city="Rabat", address="Rue", phone="+212612345678", is_partner=True)
        self.admin = User.objects.create_user("admin@example.test", "StrongPass123!", role="ADMIN", first_name="Admin", last_name="One")
        self.agent = User.objects.create_user("agent@example.test", "StrongPass123!", role="AGENT", agency=self.agency, first_name="Agent", last_name="One")
        self.driver = User.objects.create_user("driver@example.test", "StrongPass123!", role="DRIVER", first_name="Driver", last_name="One", phone="+212612345679")
        self.agent_data = {"first_name":"New", "last_name":"Agent", "email":"newagent@example.test", "agency":self.agency.pk}
        self.driver_data = {"first_name":"New", "last_name":"Driver", "email":"newdriver@example.test", "phone":"+212612345680"}

    def test_list_search_filters_and_admin_only(self):
        self.client.force_authenticate(user=self.agent)
        for path in ("agents", "drivers"):
            self.assertEqual(self.client.get(f"/api/v1/{path}/").status_code, 403)
            self.assertEqual(self.client.post(f"/api/v1/{path}/", self.driver_data, format="json").status_code, 403)
        self.client.force_authenticate(user=self.admin)
        agents = self.client.get("/api/v1/agents/?agency_is_partner=true&agency=%s" % self.agency.pk)
        self.assertEqual([u["id"] for u in agents.data["results"]], [self.agent.pk])
        self.assertTrue(agents.data["results"][0]["agency_is_partner"])
        self.assertEqual(self.client.get("/api/v1/agents/?agency_is_partner=false").data["count"], 0)
        self.assertEqual([u["id"] for u in self.client.get("/api/v1/drivers/?search=612345679").data["results"]], [self.driver.pk])
        self.assertEqual(self.client.get("/api/v1/drivers/?is_partner=true").status_code, 400)
        self.assertEqual(self.client.get("/api/v1/agents/?role=ADMIN").status_code, 400)

    def test_creation_assigns_fixed_role_and_rejects_cross_role_fields(self):
        self.client.force_authenticate(user=self.admin)
        for path, payload, role in (("agents", self.agent_data, "AGENT"), ("drivers", self.driver_data, "DRIVER")):
            response = self.client.post(f"/api/v1/{path}/", payload, format="json")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertIn("/reset-password?", response.data["setup_link"])
            self.assertEqual(response["Cache-Control"], "no-store, private")
            self.assertEqual(User.objects.get(pk=response.data["id"]).role, role)
            for injected in ({"role":"ADMIN"}, {"role":"DRIVER"}, {"is_staff":True}, {"is_partner":True}, {"agency_is_partner":False}):
                invalid = self.client.post(f"/api/v1/{path}/", {**payload, "email":"other@example.test", **injected}, format="json")
                self.assertEqual(invalid.status_code, 400)
        for injected in ({"agency":self.agency.pk}, {"is_partner":False}):
            self.assertEqual(self.client.post("/api/v1/drivers/", {**self.driver_data, "email":"other@example.test", **injected}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/agents/", {**self.agent_data, "agency":None, "email":"other@example.test"}, format="json").status_code, 400)
        self.assertEqual(User.objects.filter(role="ADMIN").count(), 1)

    def test_cross_role_ids_and_role_changes_rejected_for_all_actions(self):
        self.client.force_authenticate(user=self.admin)
        for path, own, other in (("agents", self.agent, self.driver), ("drivers", self.driver, self.agent)):
            self.assertEqual(self.client.get(f"/api/v1/{path}/{other.pk}/").status_code, 404)
            self.assertEqual(self.client.patch(f"/api/v1/{path}/{other.pk}/", {"first_name":"Changed"}, format="json").status_code, 404)
            self.assertEqual(self.client.post(f"/api/v1/{path}/{other.pk}/activation/", {"is_active":False}, format="json").status_code, 404)
            self.assertEqual(self.client.post(f"/api/v1/{path}/{other.pk}/password-reset/", {}, format="json").status_code, 404)
            self.assertEqual(self.client.get(f"/api/v1/{path}/{self.admin.pk}/").status_code, 404)
            self.assertEqual(self.client.patch(f"/api/v1/{path}/{own.pk}/", {"role":"ADMIN"}, format="json").status_code, 400)
            self.assertEqual(self.client.patch(f"/api/v1/{path}/{own.pk}/", {"first_name":"Updated"}, format="json").status_code, 200)
            self.assertEqual(self.client.post(f"/api/v1/{path}/{own.pk}/activation/", {"is_active":False}, format="json").status_code, 200)
            self.assertEqual(self.client.post(f"/api/v1/{path}/{own.pk}/activation/", {"is_active":True}, format="json").status_code, 200)
            reset = self.client.post(f"/api/v1/{path}/{own.pk}/password-reset/", {}, format="json")
            self.assertEqual(reset.status_code, 200)
            self.assertIn("/reset-password?", reset.data["setup_link"])
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertEqual(self.admin.role, "ADMIN")

    def test_agency_partner_context_is_shared_and_account_cannot_change_it(self):
        self.client.force_authenticate(user=self.admin)
        second = User.objects.create_user("second@example.test", "StrongPass123!", role="AGENT", agency=self.agency)
        for agent in (self.agent, second):
            response = self.client.get(f"/api/v1/agents/{agent.pk}/")
            self.assertTrue(response.data["agency_is_partner"])
            self.assertNotIn("is_partner", response.data)
            for field in ("is_partner", "agency_is_partner"):
                self.assertEqual(self.client.patch(f"/api/v1/agents/{agent.pk}/", {field: False}, format="json").status_code, 400)
        other = Agency.objects.create(country="MA", city="Fès", address="Rue 2", phone="+212612345681")
        updated = self.client.patch(f"/api/v1/agents/{self.agent.pk}/", {"agency": other.pk}, format="json")
        self.assertEqual(updated.status_code, 200, updated.data)
        self.assertFalse(updated.data["agency_is_partner"])
        self.assertTrue(self.client.get(f"/api/v1/agents/{second.pk}/").data["agency_is_partner"])
