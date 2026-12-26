from datetime import datetime, timedelta

from django import forms
from django.utils import timezone

from apps.common.choises import Qualification
from .models import Slot

DAYS = [(i, d) for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])]


def _date():
    return forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))


def _time():
    return forms.TimeField(widget=forms.TimeInput(attrs={"type": "time"}))


class SlotBatchForm(forms.Form):
    from_date = _date()
    to_date = _date()
    weekdays = forms.TypedMultipleChoiceField(choices=DAYS, coerce=int, widget=forms.CheckboxSelectMultiple)
    start_time = _time()
    end_time = _time()
    duration_minutes = forms.IntegerField(min_value=10, max_value=240, initial=30)
    interviewer = forms.CharField(max_length=80)
    meeting_link = forms.URLField(required=False)
    min_experience = forms.DecimalField(min_value=0, initial=0, max_digits=4, decimal_places=1)
    max_experience = forms.DecimalField(required=False, min_value=0, max_digits=4, decimal_places=1)
    qualification = forms.ChoiceField(required=False, choices=[("", "Any")] + Qualification.choices)

    def clean(self):
        data = super().clean()
        first, last = data.get("from_date"), data.get("to_date")
        if first and last and not 0 <= (last - first).days <= 90:
            raise forms.ValidationError("Choose a date range of up to 90 days.")
        if data.get("start_time") and data.get("end_time") and data["start_time"] >= data["end_time"]:
            raise forms.ValidationError("End time must be after start time.")
        high = data.get("max_experience")
        if high is not None and high <= data.get("min_experience", 0):
            raise forms.ValidationError("Maximum experience must exceed the minimum.")
        return data

    def save(self):
        d, created = self.cleaned_data, 0
        step = timedelta(minutes=d["duration_minutes"])
        day = d["from_date"]
        while day <= d["to_date"]:
            start = timezone.make_aware(datetime.combine(day, d["start_time"]))
            end = timezone.make_aware(datetime.combine(day, d["end_time"]))
            while day.weekday() in d["weekdays"] and start + step <= end:
                overlap = Slot.objects.filter(
                    interviewer=d["interviewer"], starts_at__lt=start + step, ends_at__gt=start)
                if start > timezone.now() and not overlap.exists():
                    Slot.objects.create(
                        starts_at=start, ends_at=start + step,
                        **{k: d[k] for k in ("interviewer", "meeting_link", "min_experience",
                                             "max_experience", "qualification")})
                    created += 1
                start += step
            day += timedelta(days=1)
        return created
