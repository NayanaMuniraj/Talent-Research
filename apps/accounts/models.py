from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.urls import reverse

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model. Authentication happens with email + password."""

    class Roles(models.TextChoices):
        CANDIDATE = "candidate", "Candidate"
        INTERVIEWER = "interviewer", "Interviewer"
        CLIENT = "client", "Client"
        ADMIN = "admin", "Admin"

    #: Roles a visitor may choose on the public registration form.
    PUBLIC_ROLES = (Roles.CANDIDATE, Roles.INTERVIEWER, Roles.CLIENT)

    #: Where each role lands after login / registration.
    DASHBOARD_URL_NAMES = {
        Roles.CANDIDATE: "candidates:dashboard",
        Roles.INTERVIEWER: "interviewers:dashboard",
        Roles.CLIENT: "clients:dashboard",
        Roles.ADMIN: "common:admin_dashboard",
    }

    email = models.EmailField("email address", unique=True, max_length=254)
    first_name = models.CharField("first name", max_length=150)
    last_name = models.CharField("last name", max_length=150)
    role = models.CharField(
        "role",
        max_length=20,
        choices=Roles.choices,
        default=Roles.CANDIDATE,
        db_index=True,
    )
    # Only ever set by the token-based verification flow - never by a form.
    is_email_verified = models.BooleanField(
        "email verified",
        default=False,
        help_text="Set automatically when the user confirms their email address.",
    )
    is_active = models.BooleanField(
        "active",
        default=True,
        help_text="Inactive accounts cannot log in.",
    )
    is_staff = models.BooleanField(
        "staff status",
        default=False,
        help_text="Designates whether the user can log into the Django admin site.",
    )
    created_at = models.DateTimeField("created at", auto_now_add=True)
    updated_at = models.DateTimeField("updated at", auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return self.email

    def clean(self):
        super().clean()
        self.email = self.__class__.objects.normalize_email(self.email).lower()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower()
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name

    @property
    def is_candidate(self):
        return self.role == self.Roles.CANDIDATE

    @property
    def is_interviewer(self):
        return self.role == self.Roles.INTERVIEWER

    @property
    def is_client(self):
        return self.role == self.Roles.CLIENT

    @property
    def is_admin_role(self):
        return self.role == self.Roles.ADMIN or self.is_superuser

    @property
    def dashboard_url(self):
        """URL of the dashboard this user is allowed to see."""
        if self.is_superuser and self.role not in self.DASHBOARD_URL_NAMES:
            return reverse("common:admin_dashboard")
        return reverse(self.DASHBOARD_URL_NAMES.get(self.role, "common:admin_dashboard"))
