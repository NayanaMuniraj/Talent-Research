from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .factories import VALID_PASSWORD, make_user

User = get_user_model()


class LoginTests(TestCase):
    def setUp(self):
        self.url = reverse("accounts:login")

    def _login(self, email, password=VALID_PASSWORD):
        return self.client.post(self.url, {"username": email, "password": password})

    def test_login_page_loads(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_candidate_login_redirects_to_candidate_dashboard(self):
        make_user(User.Roles.CANDIDATE, email="c@example.com")
        self.assertRedirects(self._login("c@example.com"), "/candidate/dashboard/")

    def test_interviewer_login_redirects_to_interviewer_dashboard(self):
        make_user(User.Roles.INTERVIEWER, email="i@example.com")
        self.assertRedirects(self._login("i@example.com"), "/interviewer/dashboard/")

    def test_client_login_redirects_to_client_dashboard(self):
        make_user(User.Roles.CLIENT, email="cl@example.com")
        self.assertRedirects(self._login("cl@example.com"), "/client/dashboard/")

    def test_admin_login_redirects_to_admin_panel(self):
        User.objects.create_superuser(
            email="root@example.com",
            password=VALID_PASSWORD,
            first_name="Root",
            last_name="Admin",
        )
        self.assertRedirects(self._login("root@example.com"), "/admin-panel/")

    def test_login_is_case_insensitive_on_email(self):
        make_user(User.Roles.CANDIDATE, email="case@example.com")
        self.assertRedirects(self._login("CASE@Example.com"), "/candidate/dashboard/")

    def test_invalid_password_is_rejected(self):
        make_user(User.Roles.CANDIDATE, email="c@example.com")
        response = self._login("c@example.com", "wrong-password")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_unknown_email_is_rejected(self):
        response = self._login("nobody@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_inactive_user_cannot_login(self):
        make_user(User.Roles.CANDIDATE, email="off@example.com", is_active=False)
        response = self._login("off@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_honours_safe_next_parameter(self):
        make_user(User.Roles.CANDIDATE, email="c@example.com")
        response = self.client.post(
            self.url,
            {"username": "c@example.com", "password": VALID_PASSWORD, "next": "/candidate/dashboard/"},
        )
        self.assertRedirects(response, "/candidate/dashboard/")

    def test_login_ignores_unsafe_next_parameter(self):
        make_user(User.Roles.CANDIDATE, email="c@example.com")
        response = self.client.post(
            self.url,
            {"username": "c@example.com", "password": VALID_PASSWORD, "next": "https://evil.example.net/"},
        )
        self.assertRedirects(response, "/candidate/dashboard/")


class LogoutTests(TestCase):
    def test_logout_redirects_to_login_and_protects_pages_again(self):
        make_user(User.Roles.CANDIDATE, email="c@example.com")
        self.client.login(username="c@example.com", password=VALID_PASSWORD)
        self.assertEqual(self.client.get("/candidate/dashboard/").status_code, 200)

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))

        response = self.client.get("/candidate/dashboard/")
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next=/candidate/dashboard/"
        )
