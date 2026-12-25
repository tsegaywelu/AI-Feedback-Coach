from django.test import TestCase
from rest_framework.test import APIClient

from .models import User


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(username="student1", password="demo1234", role=User.Role.STUDENT)

    def test_login_returns_tokens_and_role(self):
        response = self.client.post(
            "/api/auth/token/", {"username": "student1", "password": "demo1234"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["role"], "student")

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            "/api/auth/token/", {"username": "student1", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, 401)

    def test_me_requires_a_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_me_returns_the_logged_in_user(self):
        login = self.client.post(
            "/api/auth/token/", {"username": "student1", "password": "demo1234"}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "student1")
