import random
from datetime import timedelta
from decimal import ROUND_DOWN, Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.candidates.models import CandidateProfile

from .models import AttemptQuestion, ExperienceLevel, Question, TestAttempt

Status = TestAttempt.Status


class AssessmentError(Exception):
    pass


def setting(name, default):
    return getattr(settings, name, default)


def experience_level(years):
    if years == 0:
        return ExperienceLevel.FRESHER
    if years < 3:
        return ExperienceLevel.JUNIOR
    if years < 7:
        return ExperienceLevel.MID
    return ExperienceLevel.SENIOR


def window_end(attempt):
    return attempt.scheduled_for + timedelta(hours=setting("TEST_WINDOW_HOURS", 2))


def next_allowed_at(profile):
    """End of the cool-off after a failed attempt, or None."""
    last = profile.test_attempts.filter(status=Status.COMPLETED).order_by("-submitted_at").first()
    if not last or last.is_qualified:
        return None
    until = last.submitted_at + timedelta(days=setting("TEST_COOLOFF_DAYS", 7))
    return until if until > timezone.now() else None


def refresh(profile):
    """Close attempts whose time has run out (no background worker needed)."""
    now = timezone.now()
    for attempt in profile.test_attempts.filter(status__in=TestAttempt.OPEN):
        if attempt.status == Status.SCHEDULED and now > window_end(attempt):
            attempt.status = Status.EXPIRED
            attempt.save(update_fields=["status", "updated_at"])
        elif attempt.status == Status.IN_PROGRESS and now > attempt.deadline + grace():
            submit(attempt, {})


def grace():
    return timedelta(seconds=30)


def schedule(profile, when):
    refresh(profile)
    if not profile.is_complete:
        raise AssessmentError("Complete your profile before booking a test.")
    if profile.test_attempts.filter(is_qualified=True).exists():
        raise AssessmentError("You have already qualified.")
    until = next_allowed_at(profile)
    if until and when < until:
        raise AssessmentError(f"You can re-attempt after {timezone.localtime(until):%d %b %Y, %H:%M}.")
    try:
        with transaction.atomic():
            return TestAttempt.objects.create(profile=profile, scheduled_for=when)
    except IntegrityError:
        raise AssessmentError("You already have a test booked.") from None


def pick_questions(profile):
    count = setting("TEST_QUESTION_COUNT", 20)
    pool = list(
        Question.objects.filter(
            Q(skill__in=profile.skills.all()) | Q(role_id=profile.target_role_id, skill__isnull=True),
            Q(role__isnull=True) | Q(role_id=profile.target_role_id),
            experience_level__in=[ExperienceLevel.ANY, experience_level(profile.experience_years)],
            qualification__in=["", profile.qualification],
            is_active=True,
        ).distinct()
    )
    if len(pool) < count:
        raise AssessmentError("Not enough questions for your profile yet. Please contact support.")
    return random.sample(pool, count)


@transaction.atomic
def start(attempt):
    CandidateProfile.objects.select_for_update().get(pk=attempt.profile_id)
    attempt.refresh_from_db()
    if attempt.status == Status.IN_PROGRESS:
        return attempt
    now = timezone.now()
    if attempt.status != Status.SCHEDULED or not attempt.scheduled_for <= now <= window_end(attempt):
        raise AssessmentError("This test cannot be started right now.")
    if not attempt.profile.is_complete:
        raise AssessmentError("Complete your profile before starting the test.")
    rows = []
    for q in pick_questions(attempt.profile):
        order = random.sample(range(len(q.options)), len(q.options))
        rows.append(AttemptQuestion(
            attempt=attempt, text=q.text,
            options=[q.options[i] for i in order],
            answer=order.index(q.answer - 1) + 1,
        ))
    AttemptQuestion.objects.bulk_create(rows)
    attempt.status = Status.IN_PROGRESS
    attempt.started_at = now
    attempt.deadline = now + timedelta(minutes=setting("TEST_DURATION_MINUTES", 30))
    attempt.save()
    return attempt


@transaction.atomic
def submit(attempt, answers):
    """`answers` maps AttemptQuestion id -> chosen option number (strings are fine)."""
    attempt = TestAttempt.objects.select_for_update().get(pk=attempt.pk)
    if attempt.status != Status.IN_PROGRESS:
        return attempt
    now = timezone.now()
    if now > attempt.deadline + grace():
        answers = {}
    questions = list(attempt.questions.all())
    for q in questions:
        value = str(answers.get(q.pk, ""))
        valid = {str(n) for n in range(1, len(q.options) + 1)}
        q.selected = int(value) if value in valid else None
    AttemptQuestion.objects.bulk_update(questions, ["selected"])
    correct = sum(q.selected == q.answer for q in questions)
    score = Decimal(correct * 100) / Decimal(len(questions) or 1)
    attempt.score_pct = score.quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    attempt.is_qualified = attempt.score_pct >= setting("TEST_PASS_MARK", 75)
    attempt.status = Status.COMPLETED
    attempt.submitted_at = now
    attempt.save()
    return attempt
