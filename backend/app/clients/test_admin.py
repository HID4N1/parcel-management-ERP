from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from app.users.models import User

from .models import Client


class ClientAdminTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            email="admin@client-admin.test", password="StrongPass123!"
        )
        self.client.force_login(self.admin_user)

    def test_admin_creation_uses_signed_in_user_and_readable_country(self):
        model_admin = admin.site._registry[Client]
        self.assertFalse(model_admin.has_delete_permission(None))
        add_url = reverse("admin:clients_client_add")
        form = self.client.get(add_url).context["adminform"].form
        self.assertNotIn("created_by", form.fields)
        self.assertIn(("MA", "Maroc"), form.fields["country"].choices)

        response = self.client.post(add_url, {
            "first_name": "  Nadia ", "last_name": " Ben Ali ",
            "phone": "+212612345678", "identity_number": "ID-123",
            "address": "Rue 1", "city": "Rabat", "country": "MA", "_save": "Save",
        })
        self.assertEqual(response.status_code, 302, response.context)
        saved = Client.objects.get()
        self.assertEqual(saved.created_by, self.admin_user)
        self.assertEqual((saved.city, saved.country), ("Rabat", "MA"))
        self.assertTrue(saved.created_at)
        self.assertTrue(saved.updated_at)

        changelist = self.client.get(reverse("admin:clients_client_changelist"))
        self.assertContains(changelist, "Maroc")
        self.assertNotContains(changelist, "ID-123")
        self.assertEqual(self.client.get(reverse("admin:clients_client_changelist"), {"q": "ID-123"}).context["cl"].result_count, 1)
        self.assertEqual(self.client.get(reverse("admin:clients_client_changelist"), {"country": "FR"}).context["cl"].result_count, 0)

    def test_admin_disables_individual_and_bulk_deletion(self):
        saved = Client.objects.create(first_name="Amine", last_name="Test", phone="+212612345678", created_by=self.admin_user)
        model_admin = admin.site._registry[Client]
        request = self.client.request().wsgi_request
        request.user = self.admin_user
        self.assertNotIn("delete_selected", model_admin.get_actions(request))
        self.assertEqual(self.client.get(reverse("admin:clients_client_delete", args=[saved.pk])).status_code, 403)
        self.assertTrue(Client.objects.filter(pk=saved.pk).exists())
