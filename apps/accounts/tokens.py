from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """
    Signed, expiring, single-use token for email verification.

    `is_email_verified` is part of the hash, so a link stops working as soon as
    it has been used once. The link also expires after PASSWORD_RESET_TIMEOUT.
    """

    key_salt = "apps.accounts.tokens.EmailVerificationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{user.is_email_verified}{timestamp}"


email_verification_token = EmailVerificationTokenGenerator()
