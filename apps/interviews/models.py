from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.choises import Qualification
from apps.common.models import TimeStampedModel

RATING = [MinValueValidator(1), MaxValueValidator(5)]


class PortalSettings(models.Model):
    fee_fresher = models.PositiveIntegerField(default=500)
    fee_experienced = models.PositiveIntegerField(default=750)
    experienced_from_years = models.DecimalField(max_digits=4, decimal_places=1, default=2)
    pass_mark = models.PositiveSmallIntegerField(default=60)
    attempts = models.PositiveSmallIntegerField(default=3)
    retest_on_reinterview = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "portal settings"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Slot(TimeStampedModel):
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    interviewer = models.CharField(max_length=80)
    meeting_link = models.URLField(blank=True)
    min_experience = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    max_experience = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, help_text="Excluded. Blank = no limit.")
    qualification = models.CharField(max_length=20, choices=Qualification.choices, blank=True, help_text="Blank = any.")

    class Meta:
        ordering = ["starts_at"]
        constraints = [models.UniqueConstraint(fields=["starts_at", "interviewer"], name="uniq_slot")]

    def __str__(self):
        return f"{self.starts_at:%d %b %Y %H:%M} UTC - {self.interviewer}"


class Round(TimeStampedModel):
    """One payment = one interview round."""

    RESULTS = [("selected", "Selected"), ("on_hold", "On hold"), ("not_selected", "Not selected")]

    profile = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="rounds")
    amount = models.PositiveIntegerField()
    order_id = models.CharField(max_length=80, unique=True)
    payment_id = models.CharField(max_length=80, blank=True)
    paid = models.BooleanField(default=False)
    closed = models.BooleanField(default=False)
    pass_mark = models.PositiveSmallIntegerField(default=60)
    attempts_allowed = models.PositiveSmallIntegerField(default=3)
    test_passed = models.BooleanField(default=False)
    slot = models.OneToOneField(Slot, on_delete=models.SET_NULL, null=True, blank=True, related_name="round")

    communication = models.PositiveSmallIntegerField(null=True, blank=True, validators=RATING)
    technical = models.PositiveSmallIntegerField(null=True, blank=True, validators=RATING)
    problem_solving = models.PositiveSmallIntegerField(null=True, blank=True, validators=RATING)
    professionalism = models.PositiveSmallIntegerField(null=True, blank=True, validators=RATING)
    feedback = models.TextField(blank=True)
    result = models.CharField(max_length=15, choices=RESULTS, blank=True)
    video = models.FileField(upload_to="interviews/", blank=True)
    published = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["profile"], condition=models.Q(paid=True, closed=False), name="one_open_round")]

    def __str__(self):
        return f"{self.profile} - {self.order_id}"
