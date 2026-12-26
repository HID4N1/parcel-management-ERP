from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from app.agencies.models import Agency
from app.users.models import User


class UserAdminTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            email="admin@example.test", password="StrongPass123!"
        )
        self.client.force_login(self.admin_user)
        self.agency = Agency.objects.create(city="Centre", phone="+212612345678")

    def test_agency_is_registered_and_user_add_form_has_assignment_fields(self):
        self.assertIn(Agency, admin.site._registry)
        response = self.client.get(reverse("admin:agencies_agency_changelist"))
        self.assertIn("delete_selected", response.context["cl"].model_admin.get_actions(response.wsgi_request))
        response = self.client.get(reverse("admin:users_user_add"))
        self.assertEqual(response.status_code, 200)
        for field in ("role", "agency"):
            self.assertIn(field, response.context["adminform"].form.fields)

    def test_admin_can_add_agency(self):
        response = self.client.post(
            reverse("admin:agencies_agency_add"),
            {"name": "North", "country": "MA", "city": "Rabat", "address": "Main Street", "phone": "+212612345678"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Agency.objects.filter(name="North").exists())

    def test_admin_can_create_agent_with_agency(self):
        response = self.client.post(
            reverse("admin:users_user_add"),
            {
                "email": "agent@example.test",
                "usable_password": "true",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "first_name": "Test",
                "last_name": "Agent",
                "role": User.Role.AGENT,
                "agency": self.agency.pk,
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="agent@example.test")
        self.assertEqual(user.agency, self.agency)
        self.assertFalse(user.agency.is_partner)
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_admin_requires_agency_for_agent(self):
        response = self.client.post(
            reverse("admin:users_user_add"),
            {
                "email": "agent@example.test",
                "usable_password": "true",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "role": User.Role.AGENT,
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("agency", response.context["adminform"].form.errors)
        self.assertFalse(User.objects.filter(email="agent@example.test").exists())

    def test_superuser_can_assign_inactive_agency(self):
        self.agency.is_active = False
        self.agency.save()
        response = self.client.post(
            reverse("admin:users_user_add"),
            {"email": "agent@example.test", "usable_password": "true", "password1": "StrongPass123!",
             "password2": "StrongPass123!", "role": User.Role.AGENT, "agency": self.agency.pk, "_save": "Save"},
        )
        self.assertEqual(response.status_code, 302, response.context)
        self.assertEqual(User.objects.get(email="agent@example.test").agency, self.agency)
