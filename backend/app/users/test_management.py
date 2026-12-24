from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User


class ManagementTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.agency = Agency.objects.create(country="MA", city="Rabat", address="Rue", phone="+212612345678")
        self.admin = User.objects.create_user("admin@example.test", "StrongPass123!", role="ADMIN")
        self.agent = User.objects.create_user("agent@example.test", "StrongPass123!", role="AGENT", agency=self.agency)
        self.payload = {
            "first_name": "Amina", "last_name": "Bennani", "email": " Amina@Example.Test ",
            "role": "AGENT", "agency": self.agency.pk,
        }

    def test_admin_only_create_setup_link_and_duplicate(self):
        self.client.force_authenticate(user=self.agent)
        self.assertEqual(self.client.get("/api/v1/users/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/users/", self.payload, format="json").status_code, 403)
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.post("/api/v1/users/", {**self.payload, "is_staff": True}, format="json").status_code, 400)
        with patch("django.core.mail.send_mail") as send_mail:
            response = self.client.post("/api/v1/users/", self.payload, format="json")
            send_mail.assert_not_called()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response["Cache-Control"], "no-store, private")
        self.assertNotIn("email_sent", response.data)
        user = User.objects.get(pk=response.data["id"])
        self.assertEqual(user.email, "amina@example.test")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)
        self.assertEqual(User.objects.filter(agency=self.agency).count(), 2)
        self.assertEqual(self.client.post("/api/v1/users/", {**self.payload, "email": "AMINA@example.test"}, format="json").status_code, 400)
        self.assertNotIn("setup_link", self.client.get(f"/api/v1/users/{user.pk}/").data)
        params = parse_qs(urlparse(response.data["setup_link"]).query)
        self.client.force_authenticate(user=None)
        check = self.client.post("/api/v1/auth/password-reset/check/", {
            "uid": params["uid"][0], "token": params["token"][0],
        }, format="json")
        self.assertEqual(check.status_code, 200)
        self.assertTrue(check.data["initial_setup"])
        rejected = self.client.post("/api/v1/auth/password-reset/confirm/", {
            "uid": params["uid"][0], "token": params["token"][0], "password": "12345678",
        }, format="json")
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("password", rejected.data["error"]["details"])
        confirmed = self.client.post("/api/v1/auth/password-reset/confirm/", {
            "uid": params["uid"][0], "token": params["token"][0], "password": "FreshPass123!",
        }, format="json")
        self.assertEqual(confirmed.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("FreshPass123!"))

    def test_final_state_inactive_agency_and_role_clear(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post("/api/v1/users/", self.payload, format="json")
        pk = response.data["id"]
        for change in ({"agency": None}, {"role": "DRIVER", "agency": self.agency.pk},
                       {"role": "DRIVER", "is_partner": True}, {"password": "x"}):
            self.assertEqual(self.client.patch(f"/api/v1/users/{pk}/", change, format="json").status_code, 400)
        self.agency.is_active = False
        self.agency.save(update_fields=["is_active"])
        self.assertEqual(self.client.patch(f"/api/v1/users/{pk}/", {"phone": "+212612345679"}, format="json").status_code, 200)
        self.assertEqual(self.client.post("/api/v1/users/", {**self.payload, "email": "new@example.test"}, format="json").status_code, 400)
        response = self.client.patch(f"/api/v1/users/{pk}/", {"role": "DRIVER"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["agency"])
        self.assertIsNone(response.data["agency_is_partner"])

    def test_agent_phone_accepts_moroccan_mobile_prefixes(self):
        self.client.force_authenticate(user=self.admin)
        for prefix in ("05", "06", "07"):
            phone = f"{prefix}12345678"
            response = self.client.post("/api/v1/agents/", {
                **{key: value for key, value in self.payload.items() if key != "role"},
                "email": f"agent-{prefix}@example.test", "phone": phone,
            }, format="json")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertEqual(response.data["phone"], phone)

        invalid = self.client.post("/api/v1/agents/", {
            **{key: value for key, value in self.payload.items() if key != "role"},
            "email": "invalid@example.test", "phone": "061234567",
        }, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("phone", invalid.data["error"]["details"])

    def test_activation_admin_safeguards_and_reset_link_permissions(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.post(f"/api/v1/users/{self.admin.pk}/activation/", {"is_active": False}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(f"/api/v1/users/{self.admin.pk}/", {"role": "DRIVER"}, format="json").status_code, 400)
        other = User.objects.create_user("other@example.test", "StrongPass123!", role="ADMIN")
        self.assertEqual(self.client.post(f"/api/v1/users/{other.pk}/activation/", {"is_active": False}, format="json").status_code, 200)
        created = self.client.post("/api/v1/users/", self.payload, format="json")
        pk = created.data["id"]
        with patch("django.core.mail.send_mail") as send_mail:
            reset = self.client.post(f"/api/v1/users/{pk}/password-reset/", {}, format="json")
            send_mail.assert_not_called()
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(reset["Cache-Control"], "no-store, private")
        self.assertIn("/reset-password?", reset.data["setup_link"])
        self.client.force_authenticate(user=self.agent)
        self.assertEqual(self.client.post(f"/api/v1/users/{pk}/password-reset/", {}, format="json").status_code, 403)
        self.client.force_authenticate(user=None)
        with patch("app.users.account_views.send_mail") as send_mail:
            known = self.client.post("/api/v1/auth/password-reset/", {"email": "agent@example.test"}, format="json")
            unknown = self.client.post("/api/v1/auth/password-reset/", {"email": "missing@example.test"}, format="json")
            self.assertEqual(send_mail.call_count, 1)
        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.data, unknown.data)
        self.assertNotIn("setup_link", known.data)
