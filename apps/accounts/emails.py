from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import email_verification_token


def build_verification_url(request, user):
    """Absolute URL of the single-use email verification link."""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    path = reverse("accounts:verify_email", kwargs={"uidb64": uidb64, "token": token})
    return request.build_absolute_uri(path)


def send_verification_email(request, user):
    """Send the verification email. Returns the number of messages sent."""
    context = {
        "user": user,
        "site_name": settings.SITE_NAME,
        "verification_url": build_verification_url(request, user),
        "timeout_days": settings.PASSWORD_RESET_TIMEOUT // 86400,
    }
    subject = render_to_string("accounts/emails/verification_subject.txt", context)
    subject = "".join(subject.splitlines()).strip()
    body = render_to_string("accounts/emails/verification_email.txt", context)
    return send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )
