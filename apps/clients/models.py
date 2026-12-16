from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

from apps.common.models import TimeStampedModel

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{10,15}$",
    message="Enter a valid phone number (10-15 digits, optional leading +).",
)


class ClientProfile(TimeStampedModel):
    """Profile of a user with the client (hiring company) role."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_profile",
    )
    company_name = models.CharField("company name", max_length=150, blank=True)
    designation = models.CharField("your designation", max_length=100, blank=True)
    phone = models.CharField("phone number", max_length=16, blank=True, validators=[phone_validator])
    website = models.URLField("company website", blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.company_name or f"Client {self.user.email}"

    @property
    def full_name(self):
        return self.user.get_full_name()

    @property
    def is_complete(self):
        return bool(self.company_name)