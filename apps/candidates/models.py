import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse

from apps.common.choises import DocumentType, Qualification
from apps.common.models import JobRole, Skill, TimeStampedModel
from apps.common.validators import validate_github_url

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{10,15}$",
    message="Enter a valid phone number (10-15 digits, optional leading +).",
)


class CandidateProfile(TimeStampedModel):
    """Everything a candidate tells us about themselves (architecture doc §5.1)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="candidate_profile",
    )

    # Personal (name and email live on the User)
    phone = models.CharField("phone number", max_length=16, blank=True, validators=[phone_validator])

    city = models.CharField("city", max_length=80, blank=True)

    # Education
    qualification = models.CharField(
        "qualification", max_length=20, choices=Qualification.choices, blank=True
    )
    courses = models.TextField(
        "courses / certifications", blank=True, help_text="One per line."
    )

    # Career
    target_role = models.ForeignKey(
        JobRole,
        verbose_name="target interview role",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidates",
    )
    skills = models.ManyToManyField(Skill, blank=True, related_name="candidate_profiles")
    experience_years = models.DecimalField(
        "experience (years)",
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("60"))],
        help_text="Enter 0 if you are a fresher.",
    )

    # Work
    github_url = models.URLField("GitHub link", blank=True, validators=[validate_github_url])
    resume = models.ForeignKey(
        "CandidateDocument",
        verbose_name="current resume",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    # Results - written by the ratings step, never by the candidate.
    best_rating = models.DecimalField(
        "best rating", max_digits=3, decimal_places=1, null=True, blank=True, editable=False
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Profile of {self.user.email}"

    # -- convenience ---------------------------------------------------------
    @property
    def full_name(self):
        return self.user.get_full_name()

    @property
    def email(self):
        return self.user.email

    @property
    def is_fresher(self):
        return self.experience_years is not None and self.experience_years == 0

    @property
    def experience_display(self):
        if self.experience_years is None:
            return ""
        if self.is_fresher:
            return "Fresher"
        return f"{self.experience_years.normalize():f} years"

    @property
    def needs_projects(self):
        """Projects are mandatory for experienced candidates, optional for freshers."""
        return bool(self.pk and self.experience_years and self.experience_years > 0)

    def missing_fields(self):
        """Labels of required profile items that are still empty."""
        missing = []
        if not self.phone:
            missing.append("Phone number")
        if not self.qualification:
            missing.append("Qualification")
        if self.target_role_id is None:
            missing.append("Target interview role")
        if self.experience_years is None:
            missing.append("Experience")
        if not self.pk or not self.skills.exists():
            missing.append("Skills")
        if not self.city:
            missing.append("City")
        if not self.resume_id:
            missing.append("Resume")
        if self.needs_projects and not self.projects.exists():
            missing.append("Projects")
        return missing

    REQUIRED_FIELD_COUNT = 7

    @property
    def completion_percent(self):
        total = self.REQUIRED_FIELD_COUNT + self.needs_projects
        return round((total - len(self.missing_fields())) * 100 / total)

    @property
    def is_complete(self):
        """True when the profile may be used to book a qualifying test."""
        return not self.missing_fields()

    def get_absolute_url(self):
        return reverse("candidates:profile")


class Project(models.Model):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField("title", max_length=150)
    description = models.TextField("description", blank=True)
    tech_stack = models.CharField("technologies used", max_length=200, blank=True)
    link = models.URLField("project link", blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title


def document_upload_path(instance, filename):
    """candidates/<user id>/<type>/<random>.<ext> - the original name is kept
    in `original_name`, never used on disk."""
    extension = os.path.splitext(filename)[1].lower()
    return f"candidates/{instance.profile.user_id}/{instance.doc_type}/{uuid.uuid4().hex}{extension}"


class CandidateDocument(models.Model):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField("type", max_length=20, choices=DocumentType.choices)
    file = models.FileField(upload_to=document_upload_path, max_length=255)
    original_name = models.CharField("file name", max_length=255)
    # Filled by the resume-parser step.
    parsed_json = models.JSONField(null=True, blank=True, editable=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_name

    @property
    def is_resume(self):
        return self.doc_type == DocumentType.RESUME