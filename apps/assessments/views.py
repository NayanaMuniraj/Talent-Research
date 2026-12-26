from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.candidates.models import CandidateProfile
from apps.common.decorators import candidate_required

from . import services
from .models import TestAttempt


def _profile(request):
    return CandidateProfile.objects.get_or_create(user=request.user)[0]


def _attempt(request, pk):
    return get_object_or_404(TestAttempt, pk=pk, profile=_profile(request))


@candidate_required
def test_home(request):
    return redirect("interviews:home")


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
@require_POST
def save(request, pk):
    saved = services.save_answer(
        _attempt(request, pk), request.POST.get("question") or 0, request.POST.get("value"))
    return JsonResponse({"saved": saved}, status=200 if saved else 409)


@candidate_required
def result(request, pk):
    attempt = _attempt(request, pk)
    if attempt.status != TestAttempt.Status.COMPLETED:
        return redirect("assessments:home")
    return render(request, "assessments/result.html", {"attempt": attempt})
