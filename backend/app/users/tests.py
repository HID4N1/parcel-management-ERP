from rest_framework.test import APITestCase

from app.agencies.models import Agency
from app.users.models import User
from app.users.permissions import IsAdmin, IsAgent, IsDriver


class AuthenticationTests(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from app.users.views import LoginView, RefreshView
        cls.throttled = (LoginView, RefreshView)
        cls.old_throttles = [view.throttle_classes for view in cls.throttled]
        for view in cls.throttled:
            view.throttle_classes = []

    @classmethod
    def tearDownClass(cls):
        for view, old in zip(cls.throttled, cls.old_throttles):
            view.throttle_classes = old
        super().tearDownClass()

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.client.handler.enforce_csrf_checks = True
        self.agency = Agency.objects.create(city="Centre", country="MA", phone="+212612345678")
        self.users = {}
        for role in User.Role.values:
            self.users[role] = User.objects.create_user(
                email=f"{role.lower()}@example.test", password="StrongPass123!", role=role,
                agency=self.agency if role == "AGENT" else None,
            )
        self.csrf()

    def csrf(self):
        self.client.get("/api/v1/auth/csrf/")
        self.csrf_token = self.client.cookies["csrftoken"].value

    def post(self, path, data=None, csrf=True):
        return self.client.post(path, data or {}, format="json", HTTP_X_CSRFTOKEN=self.csrf_token if csrf else "")

    def login(self, role):
        return self.post("/api/v1/auth/login/", {"email": self.users[role].email, "password": "StrongPass123!"})

    def test_login_and_current_user_for_each_role(self):
        for role in User.Role.values:
            with self.subTest(role=role):
                self.client.cookies.clear()
                self.csrf()
                response = self.login(role)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["user"]["role"], role)
                self.assertNotIn("access", response.data)
                self.assertTrue(response.cookies["karim_access"]["httponly"])
                me = self.client.get("/api/v1/auth/me/")
                self.assertEqual(me.data["user"]["role"], role)
                self.assertEqual(me.data["user"]["agency_name"], "Agence Centre" if role == "AGENT" else None)
                self.assertEqual(me.data["user"]["agency_city"], "Centre" if role == "AGENT" else None)
                self.assertEqual(me.data["user"]["agency_country"], "MA" if role == "AGENT" else None)

    def test_invalid_and_inactive_login(self):
        self.assertEqual(self.post("/api/v1/auth/login/", {"email": self.users["ADMIN"].email, "password": "bad"}).status_code, 400)
        user = self.users["DRIVER"]
        user.is_active = False
        user.save()
        self.assertEqual(self.login("DRIVER").status_code, 400)

    def test_csrf_login_refresh_and_logout(self):
        self.assertEqual(self.post("/api/v1/auth/login/", {"email": self.users["ADMIN"].email, "password": "StrongPass123!"}, csrf=False).status_code, 403)
        self.login("ADMIN")
        self.assertEqual(self.post("/api/v1/auth/refresh/", csrf=False).status_code, 403)
        self.assertEqual(self.post("/api/v1/auth/me/", csrf=False).status_code, 403)
        self.assertEqual(self.post("/api/v1/auth/logout/", csrf=False).status_code, 403)

    def test_refresh_rotation_logout_and_inactive_account(self):
        self.login("AGENT")
        old = self.client.cookies["karim_refresh"].value
        self.assertEqual(self.post("/api/v1/auth/refresh/").status_code, 200)
        new = self.client.cookies["karim_refresh"].value
        self.assertNotEqual(old, new)
        self.client.cookies["karim_refresh"] = old
        self.assertEqual(self.post("/api/v1/auth/refresh/").status_code, 401)
        self.client.cookies["karim_refresh"] = new
        self.assertEqual(self.post("/api/v1/auth/logout/").status_code, 200)
        self.client.cookies["karim_refresh"] = new
        self.assertEqual(self.post("/api/v1/auth/refresh/").status_code, 401)
        self.login("AGENT")
        user = self.users["AGENT"]
        user.is_active = False
        user.save()
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)
        self.assertEqual(self.post("/api/v1/auth/refresh/").status_code, 401)

    def test_roles_use_database_and_multiple_agents(self):
        second = User.objects.create_user(email="agent2@example.test", password="StrongPass123!", role="AGENT", agency=self.agency)
        self.assertEqual(self.agency.agents.count(), 2)
        self.login("AGENT")
        request = type("Request", (), {"user": self.users["AGENT"]})()
        self.assertTrue(IsAgent().has_permission(request, None))
        self.assertFalse(IsAdmin().has_permission(request, None))
        self.assertFalse(IsDriver().has_permission(request, None))
        self.users["AGENT"].role = "DRIVER"
        self.users["AGENT"].agency = None
        self.users["AGENT"].save()
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["role"], "DRIVER")

    def test_password_reset_invalidates_existing_tokens(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        self.login("DRIVER")
        user = self.users["DRIVER"]
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        check = self.post("/api/v1/auth/password-reset/check/", {"uid": uid, "token": token})
        self.assertEqual(check.status_code, 200)
        self.assertFalse(check.data["initial_setup"])
        response = self.post("/api/v1/auth/password-reset/confirm/", {
            "uid": uid, "token": token, "password": "FreshPass123!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)
        self.assertEqual(self.post("/api/v1/auth/refresh/").status_code, 401)
        self.assertEqual(self.post("/api/v1/auth/password-reset/check/", {"uid": uid, "token": token}).status_code, 400)

    def test_reset_clears_session_and_new_password_logs_in_for_staff_roles(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        for role in ("AGENT", "DRIVER"):
            with self.subTest(role=role):
                self.client.cookies.clear()
                self.csrf()
                user = self.users[role]
                self.assertEqual(self.login(role).status_code, 200)
                user.refresh_from_db()
                response = self.post("/api/v1/auth/password-reset/confirm/", {
                    "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                    "token": default_token_generator.make_token(user),
                    "password": "FreshPass123!",
                })
                self.assertEqual(response.status_code, 200, response.data)
                for cookie in ("karim_access", "karim_refresh"):
                    self.assertEqual(response.cookies[cookie].value, "")
                    self.assertEqual(response.cookies[cookie]["max-age"], 0)
                self.assertEqual(self.post("/api/v1/auth/login/", {
                    "email": user.email, "password": "FreshPass123!",
                }).status_code, 200)
                self.assertEqual(self.client.get("/api/v1/auth/me/").data["user"]["role"], role)
