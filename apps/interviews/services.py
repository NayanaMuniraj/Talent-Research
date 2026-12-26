import base64
import hashlib
import hmac
import json
import os
import urllib.request
import uuid
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import PortalSettings, Round, Slot


class FlowError(Exception):
    pass


def payment_mode():
    if os.environ.get("PAYMENT_MODE") == "demo":
        return "demo"
    return "razorpay" if os.environ.get("RAZORPAY_KEY_ID") and os.environ.get("RAZORPAY_KEY_SECRET") else "off"


def fee_for(profile):
    s = PortalSettings.load()
    return s.fee_experienced if profile.experience_years >= s.experienced_from_years else s.fee_fresher


def open_round(profile):
    current = profile.rounds.filter(paid=True, closed=False).first()
    slot = current and current.slot
    if slot and not current.test_passed and slot.starts_at <= timezone.now():
        current.slot = None  # missed without passing: rebook at no cost
        current.save(update_fields=["slot", "updated_at"])
    return current


def create_order(profile):
    if not profile.is_complete:
        raise FlowError("Complete your profile before paying.")
    if open_round(profile):
        raise FlowError("You have already paid for this interview.")
    mode, amount = payment_mode(), fee_for(profile)
    if mode == "off":
        raise FlowError("Payments are not set up yet.")
    existing = profile.rounds.filter(paid=False, closed=False, amount=amount).first()
    if existing and existing.order_id.startswith("demo_") == (mode == "demo"):
        return existing
    if mode == "demo":
        order_id = f"demo_{uuid.uuid4().hex}"
    else:
        key = f"{os.environ['RAZORPAY_KEY_ID']}:{os.environ['RAZORPAY_KEY_SECRET']}"
        request = urllib.request.Request(
            "https://api.razorpay.com/v1/orders",
            data=json.dumps({"amount": amount * 100, "currency": "INR"}).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(key.encode()).decode()},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                order_id = json.load(response)["id"]
        except OSError:
            raise FlowError("The payment service did not respond. Try again.") from None
    return Round.objects.create(profile=profile, amount=amount, order_id=order_id)


def signed(secret, message, signature):
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(expected.encode(), signature.encode())


@transaction.atomic
def fulfil(order_id, payment_id):
    """Safe to call twice (browser and webhook)."""
    item = Round.objects.select_for_update().get(order_id=order_id)
    if item.paid:
        return
    if item.profile.rounds.filter(paid=True, closed=False).exists():
        item.payment_id, item.closed = payment_id, True  # paid twice: refund from Razorpay
        item.save()
        return
    s = PortalSettings.load()
    item.paid, item.payment_id = True, payment_id
    item.pass_mark, item.attempts_allowed = s.pass_mark, s.attempts
    item.test_passed = not s.retest_on_reinterview and item.profile.rounds.filter(test_passed=True).exists()
    item.save()


def available_slots(item):
    years = item.profile.experience_years
    lead = timedelta(minutes=15 if item.test_passed else 45)
    return Slot.objects.filter(
        Q(max_experience__isnull=True) | Q(max_experience__gt=years),
        round__isnull=True, starts_at__gt=timezone.now() + lead,
        min_experience__lte=years, qualification__in=["", item.profile.qualification],
    )


@transaction.atomic
def book(item, slot_id):
    Slot.objects.select_for_update().filter(pk=slot_id).first()
    slot = available_slots(item).filter(pk=slot_id).first()
    if item.slot or not slot:
        raise FlowError("That slot is not available.")
    item.slot = slot
    item.save(update_fields=["slot", "updated_at"])
