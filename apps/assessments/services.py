import random
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.candidates.models import CandidateProfile

from .models import AttemptQuestion, ExperienceLevel, Question, Section, TestAttempt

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


def grace():
    return timedelta(seconds=10)


def attempts_left(item):
    used = item.test_attempts.filter(status=Status.COMPLETED).count()
    return max(item.attempts_allowed - used, 0)


def refresh(profile):
    """Close attempts whose time has run out (no background worker needed)."""
    now = timezone.now()
    for attempt in profile.test_attempts.filter(status__in=TestAttempt.OPEN):
        if attempt.status == Status.SCHEDULED and now > window_end(attempt):
            attempt.status = Status.EXPIRED
            attempt.save(update_fields=["status", "updated_at"])
        elif attempt.status == Status.IN_PROGRESS and now > attempt.deadline + grace():
            submit(attempt)


def pick_questions(profile):
    total = setting("TEST_QUESTION_COUNT", 50)
    aptitude = setting("TEST_APTITUDE_COUNT", 20)
    base = Question.objects.filter(
        experience_level__in=[ExperienceLevel.ANY, experience_level(profile.experience_years)],
        qualification__in=["", profile.qualification],
        is_active=True,
    )
    technical = base.filter(
        Q(skill__in=profile.skills.all()) | Q(role_id=profile.target_role_id, skill__isnull=True),
        Q(role__isnull=True) | Q(role_id=profile.target_role_id),
        section=Section.TECHNICAL,
    ).distinct()
    seen = set(AttemptQuestion.objects.filter(attempt__profile=profile).values_list("text", flat=True))
    picked = []
    for queryset, count in ((base.filter(section=Section.APTITUDE), aptitude), (technical, total - aptitude)):
        pool = list(queryset)
        if len(pool) < count and count != aptitude:
            general = base.filter(section=Section.TECHNICAL, role__isnull=True, skill__isnull=True)
            pool += random.sample(list(general), min(count - len(pool), general.count()))
        if len(pool) < count:
            raise AssessmentError("Not enough questions for your profile yet. Please contact support.")
        random.shuffle(pool)
        pool.sort(key=lambda q: q.text in seen)  # unseen questions first
        picked += pool[:count]
    return picked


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
            attempt=attempt, section=q.section, text=q.text,
            options=[q.options[i] for i in order],
            answer=order.index(q.answer - 1) + 1,
        ))
    AttemptQuestion.objects.bulk_create(rows)
    attempt.status = Status.IN_PROGRESS
    attempt.started_at = now
    attempt.deadline = now + timedelta(minutes=setting("TEST_DURATION_MINUTES", 40))
    attempt.save()
    return attempt


def begin(item):
    """Start a test for a paid round that has a booked slot."""
    if not item or not item.slot:
        raise AssessmentError("Pay the fee and book a slot first.")
    if item.test_passed or not attempts_left(item):
        raise AssessmentError("No test is due.")
    if item.slot.starts_at - timezone.now() < timedelta(minutes=41):
        raise AssessmentError("There is not enough time before your interview.")
    try:
        with transaction.atomic():
            attempt = TestAttempt.objects.create(profile=item.profile, round=item, scheduled_for=timezone.now())
            return start(attempt)
    except IntegrityError:
        raise AssessmentError("You already have a test in progress.") from None


@transaction.atomic
def _choice(question, value):
    valid = {str(n) for n in range(1, len(question.options) + 1)}
    return int(value) if str(value) in valid else None


@transaction.atomic
def save_answer(attempt, question_id, value):
    """Auto-save one answer while the timer is running."""
    attempt = TestAttempt.objects.select_for_update().get(pk=attempt.pk)
    if attempt.status != Status.IN_PROGRESS or timezone.now() > attempt.deadline + grace():
        return False
    question = attempt.questions.filter(pk=question_id).first()
    if not question:
        return False
    question.selected = _choice(question, value)
    question.save(update_fields=["selected"])
    return True


@transaction.atomic
def submit(attempt, answers=None):
    """`answers` maps AttemptQuestion id -> chosen option number (strings are fine)."""
    attempt = TestAttempt.objects.select_for_update().get(pk=attempt.pk)
    if attempt.status != Status.IN_PROGRESS:
        return attempt
    now = timezone.now()
    if now > attempt.deadline + grace():
        answers = None  # too late: grade only what was auto-saved
    questions = list(attempt.questions.all())
    if answers is not None:
        for q in questions:
            q.selected = _choice(q, answers.get(q.pk, ""))
        AttemptQuestion.objects.bulk_update(questions, ["selected"])
    correct = sum(q.selected == q.answer for q in questions)
    attempt.score_pct = correct * 100 // (len(questions) or 1)
    item = attempt.round
    attempt.is_qualified = attempt.score_pct >= (item.pass_mark if item else 60)
    attempt.status = Status.COMPLETED
    attempt.submitted_at = now
    attempt.save()
    if item:
        if attempt.is_qualified:
            item.test_passed = True
        elif not attempts_left(item):
            item.closed, item.slot = True, None
        item.save(update_fields=["test_passed", "closed", "slot", "updated_at"])
    return attempt
