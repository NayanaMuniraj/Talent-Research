from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.common.choises import Qualification
from apps.common.models import JobRole, Skill, TimeStampedModel


class ExperienceLevel(models.TextChoices):
    ANY = "any", "Any"
    FRESHER = "fresher", "Fresher"
    JUNIOR = "junior", "Junior (under 3 years)"
    MID = "mid", "Mid (3 to under 7 years)"
    SENIOR = "senior", "Senior (7+ years)"


class Section(models.TextChoices):
    APTITUDE = "aptitude", "Aptitude and reasoning"
    TECHNICAL = "technical", "Technical"


class Question(TimeStampedModel):
    section = models.CharField(max_length=10, choices=Section.choices, default=Section.TECHNICAL)
    role = models.ForeignKey(JobRole, on_delete=models.CASCADE, null=True, blank=True, related_name="questions")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, null=True, blank=True, related_name="questions")
    experience_level = models.CharField(max_length=10, choices=ExperienceLevel.choices, default=ExperienceLevel.ANY)
    qualification = models.CharField(max_length=20, choices=Qualification.choices, blank=True, help_text="Blank = any.")
    difficulty = models.CharField(
        max_length=10, default="medium",
        choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")],
    )
    text = models.TextField()
    options = models.JSONField(default=list)
    answer = models.PositiveSmallIntegerField(help_text="Number of the correct option, starting at 1.")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.text[:70]

    def clean(self):
        if not isinstance(self.options, list) or len(self.options) < 2:
            raise ValidationError("Add at least two options.")
        if self.answer is not None and not 1 <= self.answer <= len(self.options):
            raise ValidationError({"answer": "Does not match any option."})


class TestAttempt(TimeStampedModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        EXPIRED = "expired", "Missed"

    OPEN = (Status.SCHEDULED, Status.IN_PROGRESS)

    profile = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="test_attempts")
    round = models.ForeignKey("interviews.Round", on_delete=models.CASCADE, null=True, blank=True, related_name="test_attempts")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED)
    scheduled_for = models.DateTimeField()
    started_at = models.DateTimeField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_qualified = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["profile"], condition=Q(status__in=["scheduled", "in_progress"]),
                name="one_open_attempt_per_profile",
            )
        ]


class AttemptQuestion(models.Model):
    """Snapshot, so later edits to the bank never change past results."""

    attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE, related_name="questions")
    section = models.CharField(max_length=10, choices=Section.choices, default=Section.TECHNICAL)
    text = models.TextField()
    options = models.JSONField()
    answer = models.PositiveSmallIntegerField()
    selected = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
