from django import forms

from apps.common.forms import BOOTSTRAP_INPUT, UserNameFieldsMixin

from .models import ClientProfile


class ClientProfileForm(UserNameFieldsMixin, forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = ("company_name", "designation", "phone", "website")
        widgets = {
            "company_name": forms.TextInput(attrs=BOOTSTRAP_INPUT),
            "designation": forms.TextInput(attrs=BOOTSTRAP_INPUT),
            "phone": forms.TextInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "tel"}),
            "website": forms.URLInput(attrs=BOOTSTRAP_INPUT | {"placeholder": "https://"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._add_name_fields()
        self.order_fields(["first_name", "last_name", "company_name", "designation", "phone", "website"])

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