import json
import os

from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.assessments import services as tests
from apps.candidates.models import CandidateProfile
from apps.common.decorators import candidate_required

from . import services
from .models import Round


def _profile(request):
    return CandidateProfile.objects.get_or_create(user=request.user)[0]


@candidate_required
def home(request):
    profile = _profile(request)
    tests.refresh(profile)
    current = services.open_round(profile)
    order = None
    pending = request.GET.get("order")
    if pending and not current:
        order = profile.rounds.filter(order_id=pending, paid=False).first()
    return render(request, "interviews/home.html", {
        "complete": profile.is_complete,
        "current": current,
        "fee": services.fee_for(profile) if profile.is_complete else None,
        "order": order,
        "mode": services.payment_mode(),
        "key_id": os.environ.get("RAZORPAY_KEY_ID", ""),
        "slots": services.available_slots(current) if current and not current.slot else [],
        "attempt": profile.test_attempts.filter(status="in_progress").first(),
        "chances": tests.attempts_left(current) if current else 0,
        "rounds": profile.rounds.filter(paid=True),
    })


@candidate_required
@require_POST
def pay(request):
    try:
        order = services.create_order(_profile(request))
    except services.FlowError as error:
        messages.error(request, str(error))
        return redirect("interviews:home")
    return redirect(f"/candidate/interview/?order={order.order_id}")


@candidate_required
@require_POST
def confirm(request):
    order = get_object_or_404(Round, order_id=request.POST.get("order_id"), profile=_profile(request))
    if order.order_id.startswith("demo_"):
        valid = services.payment_mode() == "demo"
        payment_id = "demo"
    else:
        payment_id = request.POST.get("razorpay_payment_id", "")
        valid = services.signed(
            os.environ.get("RAZORPAY_KEY_SECRET", ""), f"{order.order_id}|{payment_id}".encode(),
            request.POST.get("razorpay_signature", ""),
        )
    if valid:
        services.fulfil(order.order_id, payment_id)
        messages.success(request, "Payment received.")
    else:
        messages.error(request, "This payment could not be verified.")
    return redirect("interviews:home")


@csrf_exempt
@require_POST
def webhook(request):
    secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
    if not services.signed(secret, request.body, request.headers.get("X-Razorpay-Signature", "")):
        return HttpResponseBadRequest()
    event = json.loads(request.body)
    if event.get("event") == "payment.captured":
        payment = event["payload"]["payment"]["entity"]
        order = Round.objects.filter(order_id=payment.get("order_id")).first()
        if order and payment.get("amount") == order.amount * 100:
            services.fulfil(order.order_id, payment["id"])
    return HttpResponse("ok")


@candidate_required
@require_POST
def book(request, pk):
    current = services.open_round(_profile(request))
    try:
        if not current:
            raise services.FlowError("Pay the interview fee first.")
        services.book(current, pk)
    except services.FlowError as error:
        messages.error(request, str(error))
    return redirect("interviews:home")


@candidate_required
@require_POST
def start_test(request):
    current = services.open_round(_profile(request))
    try:
        attempt = tests.begin(current)
    except tests.AssessmentError as error:
        messages.error(request, str(error))
        return redirect("interviews:home")
    return redirect("assessments:take", pk=attempt.pk)


@candidate_required
def video(request, pk):
    item = get_object_or_404(Round, pk=pk, profile=_profile(request), published=True)
    if not item.video:
        raise Http404
    return FileResponse(item.video.open("rb"))
