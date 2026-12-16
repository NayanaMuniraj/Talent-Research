from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.tests.factories import VALID_PASSWORD, make_user

User = get_user_model()

CANDIDATE_DASH = "/candidate/dashboard/"
INTERVIEWER_DASH = "/interviewer/dashboard/"
CLIENT_DASH = "/client/dashboard/"
ADMIN_DASH = "/admin-panel/"
ALL_DASHBOARDS = (CANDIDATE_DASH, INTERVIEWER_DASH, CLIENT_DASH, ADMIN_DASH)


class RoleAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.candidate = make_user(User.Roles.CANDIDATE, email="c@example.com")
        cls.interviewer = make_user(User.Roles.INTERVIEWER, email="i@example.com")
        cls.client_user = make_user(User.Roles.CLIENT, email="cl@example.com")
        cls.admin = User.objects.create_superuser(
            email="root@example.com",
            password=VALID_PASSWORD,
            first_name="Root",
            last_name="Admin",
        )

    def _login(self, email):
        self.assertTrue(self.client.login(username=email, password=VALID_PASSWORD))

    def _assert_access(self, email, allowed):
        self._login(email)
        for url in ALL_DASHBOARDS:
            with self.subTest(url=url, user=email):
                status = self.client.get(url).status_code
                self.assertEqual(status, 200 if url == allowed else 403)
        self.client.logout()

    def test_candidate_only_reaches_candidate_dashboard(self):
        self._assert_access("c@example.com", CANDIDATE_DASH)

    def test_interviewer_only_reaches_interviewer_dashboard(self):
        self._assert_access("i@example.com", INTERVIEWER_DASH)

    def test_client_only_reaches_client_dashboard(self):
        self._assert_access("cl@example.com", CLIENT_DASH)

    def test_admin_reaches_admin_dashboard(self):
        self._login("root@example.com")
        self.assertEqual(self.client.get(ADMIN_DASH).status_code, 200)

    def test_unauthenticated_users_are_redirected_to_login(self):
        for url in ALL_DASHBOARDS:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_dashboards_render_their_titles(self):
        expectations = {
            "c@example.com": (CANDIDATE_DASH, "Candidate Dashboard"),
            "i@example.com": (INTERVIEWER_DASH, "Interviewer Dashboard"),
            "cl@example.com": (CLIENT_DASH, "Client Dashboard"),
            "root@example.com": (ADMIN_DASH, "Admin Dashboard"),
        }
        for email, (url, text) in expectations.items():
            with self.subTest(user=email):
                self._login(email)
                self.assertContains(self.client.get(url), text)
                self.client.logout()

    def test_home_redirects_authenticated_user_to_their_dashboard(self):
        self._login("i@example.com")
        self.assertRedirects(self.client.get("/"), INTERVIEWER_DASH)

    def test_django_admin_site_rejects_non_staff(self):
        self._login("c@example.com")
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])
