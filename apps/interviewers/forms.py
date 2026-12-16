from django import forms

from apps.common.forms import BOOTSTRAP_INPUT, UserNameFieldsMixin
from apps.common.models import JobRole

from .models import InterviewerProfile


class InterviewerProfileForm(UserNameFieldsMixin, forms.ModelForm):
    job_roles = forms.ModelMultipleChoiceField(
        label="Roles I can interview for",
        queryset=JobRole.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
        help_text="Hold Ctrl / Cmd to select more than one.",
    )

    class Meta:
        model = InterviewerProfile
        fields = ("phone", "years_of_experience", "bio", "job_roles")
        widgets = {
            "phone": forms.TextInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "tel"}),
            "years_of_experience": forms.NumberInput(attrs=BOOTSTRAP_INPUT | {"min": "0", "max": "60"}),
            "bio": forms.Textarea(attrs=BOOTSTRAP_INPUT | {"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._add_name_fields()
        self.fields["job_roles"].queryset = JobRole.objects.filter(is_active=True).order_by("name")
        self.order_fields(["first_name", "last_name", "phone", "years_of_experience", "job_roles", "bio"])

    def clean_phone(self):
        return (self.cleaned_data.get("phone") or "").replace(" ", "").replace("-", "")

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit:
            self._save_names()
        else:
            original_save_m2m = self.save_m2m

            def save_m2m():
                original_save_m2m()
                self._save_names()

            self.save_m2m = save_m2m
        return profile