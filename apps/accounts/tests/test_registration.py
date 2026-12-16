from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .factories import VALID_PASSWORD, make_user, registration_payload

User = get_user_model()


class RegistrationTests(TestCase):
    url = None

    def setUp(self):
        self.url = reverse("accounts:register")

    def _register(self, **overrides):
        return self.client.post(self.url, registration_payload(**overrides))

    def test_registration_page_loads(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_candidate_can_register_and_lands_on_candidate_dashboard(self):
        response = self._register(email="cand@example.com", role=User.Roles.CANDIDATE)
        self.assertRedirects(response, "/candidate/dashboard/")
        user = User.objects.get(email="cand@example.com")
        self.assertEqual(user.role, User.Roles.CANDIDATE)
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_email_verified)
        self.assertFalse(user.is_staff)

    def test_interviewer_can_register(self):
        response = self._register(email="intv@example.com", role=User.Roles.INTERVIEWER)
        self.assertRedirects(response, "/interviewer/dashboard/")
        self.assertEqual(
            User.objects.get(email="intv@example.com").role, User.Roles.INTERVIEWER
        )

    def test_client_can_register(self):
        response = self._register(email="client@example.com", role=User.Roles.CLIENT)
        self.assertRedirects(response, "/client/dashboard/")
        self.assertEqual(User.objects.get(email="client@example.com").role, User.Roles.CLIENT)

    def test_admin_role_is_not_offered_in_the_form(self):
        response = self.client.get(self.url)
        offered = [value for value, _ in response.context["form"].fields["role"].choices]
        self.assertNotIn(User.Roles.ADMIN, offered)
        self.assertCountEqual(
            [v for v in offered if v],
            [User.Roles.CANDIDATE, User.Roles.INTERVIEWER, User.Roles.CLIENT],
        )

    def test_admin_role_cannot_be_posted(self):
        response = self._register(email="hacker@example.com", role=User.Roles.ADMIN)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "role", "Select a valid profile type.")
        self.assertFalse(User.objects.filter(email="hacker@example.com").exists())

    def test_duplicate_email_is_rejected(self):
        make_user(email="taken@example.com")
        response = self._register(email="taken@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email address already exists.",
        )
        self.assertEqual(User.objects.filter(email="taken@example.com").count(), 1)

    def test_duplicate_email_is_case_insensitive(self):
        make_user(email="mixed@example.com")
        response = self._register(email="MiXeD@Example.com")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact="mixed@example.com").count(), 1)

    def test_invalid_email_is_rejected(self):
        response = self._register(email="not-an-email")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("email"))

    def test_weak_password_is_rejected(self):
        response = self._register(password1="12345", password2="12345")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertFalse(User.objects.filter(email="asha.rao@example.com").exists())

    def test_password_confirmation_must_match(self):
        response = self._register(password2=VALID_PASSWORD + "x")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("password2"))

    def test_required_fields_are_enforced(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        for field in ("first_name", "last_name", "email", "role", "password1", "password2"):
            self.assertIn(field, response.context["form"].errors)

    def test_password_is_hashed_not_stored_in_plain_text(self):
        self._register(email="hash@example.com")
        user = User.objects.get(email="hash@example.com")
        self.assertNotEqual(user.password, VALID_PASSWORD)
        self.assertTrue(user.check_password(VALID_PASSWORD))

    def test_verification_email_is_sent_on_registration(self):
        self._register(email="mailme@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("mailme@example.com", mail.outbox[0].to)
        self.assertIn("/accounts/verify-email/", mail.outbox[0].body)
