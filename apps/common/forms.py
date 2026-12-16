from django import forms

BOOTSTRAP_INPUT = {"class": "form-control"}


class UserNameFieldsMixin:
    """Adds editable first / last name to a profile ModelForm.

    The names live on the User model, so they are initialised from
    `instance.user` and written back in `save()`. Email is deliberately not
    editable here (changing it would invalidate verification).
    """

    def _add_name_fields(self):
        user = self.instance.user
        self.fields["first_name"] = forms.CharField(
            label="First name",
            max_length=150,
            initial=user.first_name,
            widget=forms.TextInput(attrs=BOOTSTRAP_INPUT),
        )
        self.fields["last_name"] = forms.CharField(
            label="Last name",
            max_length=150,
            initial=user.last_name,
            widget=forms.TextInput(attrs=BOOTSTRAP_INPUT),
        )
        # Show the name fields first.
        self.order_fields(["first_name", "last_name"])

    def _save_names(self):
        user = self.instance.user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.save(update_fields=["first_name", "last_name", "updated_at"])