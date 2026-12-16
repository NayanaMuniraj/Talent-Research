from django import forms
from django.utils import timezone


class ScheduleForm(forms.Form):
    scheduled_for = forms.DateTimeField(
        label="Date and time",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
    )

    def clean_scheduled_for(self):
        when = self.cleaned_data["scheduled_for"]
        # One minute of slack so "now" is accepted.
        if when < timezone.now() - timezone.timedelta(minutes=1):
            raise forms.ValidationError("Choose a time that is not in the past.")
        if when > timezone.now() + timezone.timedelta(days=60):
            raise forms.ValidationError("Choose a time within the next 60 days.")
        return when
