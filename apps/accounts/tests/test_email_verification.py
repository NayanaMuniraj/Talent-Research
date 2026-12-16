from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.accounts.tokens import email_verification_token

from .factories import VALID_PASSWORD, make_user, registration_payload

User = get_user_model()


class EmailVerificationTests(TestCase):
    def setUp(self):
        self.user = make_user(User.Roles.CANDIDATE, email="verify@example.com")

    def _verify_url(self, user=None, token=None):
        user = user or self.user
        return reverse(
            "accounts:verify_email",
            kwargs={
                "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": token or email_verification_token.make_token(user),
            },
        )

    def test_new_user_starts_unverified(self):
        self.assertFalse(self.user.is_email_verified)

    def test_valid_link_sets_is_email_verified_true(self):
        response = self.client.get(self._verify_url())
        self.assertRedirects(response, reverse("accounts:login"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)

    def test_link_is_single_use(self):
        url = self._verify_url()
        self.client.get(url)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)

        # The token hash includes is_email_verified, so the same link is now dead.
        self.assertFalse(email_verification_token.check_token(self.user, url.split("/")[-2]))

    def test_tampered_token_is_rejected(self):
        response = self.client.get(self._verify_url(token="not-a-real-token"))
        self.assertRedirects(response, reverse("accounts:login"))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_email_verified)

    def test_token_of_one_user_does_not_verify_another(self):
        other = make_user(User.Roles.CLIENT, email="other@example.com")
        response = self.client.get(
            self._verify_url(user=other, token=email_verification_token.make_token(self.user))
        )
        self.assertRedirects(response, reverse("accounts:login"))
        other.refresh_from_db()
        self.assertFalse(other.is_email_verified)

    def test_registration_email_link_verifies_the_account(self):
        mail.outbox.clear()
        self.client.post(reverse("accounts:register"), registration_payload(email="flow@example.com"))
        self.assertEqual(len(mail.outbox), 1)

        link = next(
            line.strip()
            for line in mail.outbox[0].body.splitlines()
            if "/accounts/verify-email/" in line
        )
        self.client.get(link)

        user = User.objects.get(email="flow@example.com")
        self.assertTrue(user.is_email_verified)

    def test_user_cannot_set_verification_flag_through_the_registration_form(self):
        self.client.post(
            reverse("accounts:register"),
            registration_payload(email="sneaky@example.com", is_email_verified=True),
        )
        self.assertFalse(User.objects.get(email="sneaky@example.com").is_email_verified)

    def test_resend_verification_requires_login(self):
        response = self.client.post(reverse("accounts:resend_verification"))
        self.assertRedirects(response, reverse("accounts:login"))

    def test_logged_in_user_can_request_a_new_link(self):
        self.client.login(username="verify@example.com", password=VALID_PASSWORD)
        mail.outbox.clear()
        response = self.client.post(reverse("accounts:resend_verification"))
        self.assertRedirects(response, "/candidate/dashboard/")
        self.assertEqual(len(mail.outbox), 1)


class PasswordResetTests(TestCase):
    def test_reset_flow_changes_the_password(self):
        user = make_user(User.Roles.CLIENT, email="reset@example.com")
        mail.outbox.clear()

        response = self.client.post(
            reverse("accounts:password_reset"), {"email": "reset@example.com"}
        )
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

        link = next(
            line.strip()
            for line in mail.outbox[0].body.splitlines()
            if "/accounts/reset-password/" in line
        )
        # Django's confirm view redirects to a `set-password` URL before accepting POSTs.
        response = self.client.get(link, follow=True)
        new_password = "An0ther-Str0ng-Pass!"
        response = self.client.post(
            response.redirect_chain[-1][0] if response.redirect_chain else link,
            {"new_password1": new_password, "new_password2": new_password},
        )
        self.assertRedirects(response, reverse("accounts:password_reset_complete"))

        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))

    def test_reset_for_unknown_email_does_not_leak_account_existence(self):
        response = self.client.post(
            reverse("accounts:password_reset"), {"email": "ghost@example.com"}
        )
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)
