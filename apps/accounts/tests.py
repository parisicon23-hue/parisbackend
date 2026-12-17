from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User


class UserModelTests(TestCase):
    def test_superuser_created_with_email(self):
        user = User.objects.create_superuser("boss@example.com", "LongStrongPass1!", full_name="Boss")
        self.assertEqual(user.email, "boss@example.com")
        self.assertEqual(user.role, "super_admin")
        self.assertTrue(user.check_password("LongStrongPass1!"))

    def test_password_is_hashed(self):
        user = User.objects.create_user("staff@example.com", "LongStrongPass1!")
        self.assertNotEqual(user.password, "LongStrongPass1!")
        self.assertTrue(user.password.startswith("pbkdf2_"))


class AdminAuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("admin2@example.com", "LongStrongPass1!", full_name="Admin Two", role="super_admin")

    def test_login_requires_csrf_for_browser_requests(self):
        from rest_framework.test import APIClient

        browser = APIClient(enforce_csrf_checks=True)
        response = browser.post("/api/v1/accounts/login/", {"email": "admin@example.com", "password": "example"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_session_login_requires_valid_credentials(self):
        response = self.client.post("/api/v1/accounts/login/", {"email": "admin2@example.com", "password": "wrong-password"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_session_login_sets_cookie_and_returns_user(self):
        response = self.client.post("/api/v1/accounts/login/", {"email": "admin2@example.com", "password": "LongStrongPass1!"})
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn("sessionid", response.cookies)
        session = self.client.get("/api/v1/accounts/session/")
        self.assertTrue(session.data["authenticated"])
        self.assertEqual(session.data["user"]["email"], "admin2@example.com")

    def test_product_manager_cannot_access_staff_management(self):
        manager = User.objects.create_user("pm@example.com", "LongStrongPass1!", role="product_manager")
        self.client.force_authenticate(manager)
        response = self.client.get("/api/v1/accounts/staff/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_super_admin_can_list_staff(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/v1/accounts/staff/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
