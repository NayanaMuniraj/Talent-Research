from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.candidates.models import CandidateProfile
from apps.common.decorators import candidate_required

from . import services
from .forms import ScheduleForm
from .models import TestAttempt


def _profile(request):
    return CandidateProfile.objects.get_or_create(user=request.user)[0]


def _attempt(request, pk):
    return get_object_or_404(TestAttempt, pk=pk, profile=_profile(request))


@candidate_required
def test_home(request):
    profile = _profile(request)
    services.refresh(profile)
    form = ScheduleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.schedule(profile, form.cleaned_data["scheduled_for"])
        except services.AssessmentError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Test booked.")
            return redirect("assessments:home")
    current = profile.test_attempts.filter(status__in=TestAttempt.OPEN).first()
    return render(request, "assessments/home.html", {
        "form": form,
        "current": current,
        "can_start": current and current.scheduled_for <= timezone.now(),
        "attempts": profile.test_attempts.all(),
        "qualified": profile.test_attempts.filter(is_qualified=True).exists(),
        "next_allowed": services.next_allowed_at(profile),
        "complete": profile.is_complete,
    })


@candidate_required
@require_POST
def start_test(request, pk):
    try:
        services.start(_attempt(request, pk))
    except services.AssessmentError as error:
        messages.error(request, str(error))
        return redirect("assessments:home")
    return redirect("assessments:take", pk=pk)


@candidate_required
def take_test(request, pk):
    attempt = _attempt(request, pk)
    if attempt.status != TestAttempt.Status.IN_PROGRESS:
        return redirect("assessments:result", pk=pk)
    if request.method == "POST":
        answers = {q.pk: request.POST.get(f"q{q.pk}") for q in attempt.questions.all()}
        services.submit(attempt, answers)
        return redirect("assessments:result", pk=pk)
    seconds = (attempt.deadline - timezone.now()).total_seconds()
    if seconds <= 0:
        services.refresh(attempt.profile)
    return render(request, "assessments/take.html", {
        "attempt": attempt,
        "questions": attempt.questions.all(),
        "seconds_left": max(int(seconds), 0),
    })


@candidate_required
def result(request, pk):
    attempt = _attempt(request, pk)
    if attempt.status != TestAttempt.Status.COMPLETED:
        return redirect("assessments:home")
    return render(request, "assessments/result.html", {"attempt": attempt})
