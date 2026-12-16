from django.conf import settings
from django.core.validators import MaxValueValidator, RegexValidator
from django.db import models

from apps.common.models import JobRole, Skill, TimeStampedModel

phone_validator = RegexValidator(
    regex=r"^\+?[0-9]{10,15}$",
    message="Enter a valid phone number (10-15 digits, optional leading +).",
)


class InterviewerProfile(TimeStampedModel):
    """Profile of a user with the interviewer role."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interviewer_profile",
    )
    phone = models.CharField("phone number", max_length=16, blank=True, validators=[phone_validator])
    bio = models.TextField("short bio", blank=True)
    years_of_experience = models.PositiveSmallIntegerField(
        "years of experience", null=True, blank=True, validators=[MaxValueValidator(60)]
    )
    job_roles = models.ManyToManyField(
        JobRole, verbose_name="roles I can interview for", blank=True, related_name="interviewers"
    )
    skills = models.ManyToManyField(Skill, blank=True, related_name="interviewer_profiles")
    is_approved = models.BooleanField(
        "approved",
        default=False,
        help_text="Only approved interviewers can be assigned interviews. Set by an admin.",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Interviewer {self.user.email}"

    @property
    def full_name(self):
        return self.user.get_full_name()