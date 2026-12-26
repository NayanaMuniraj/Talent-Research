from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm
from django.core.exceptions import ValidationError

from .models import User

BOOTSTRAP_INPUT = {"class": "form-control"}


class RegistrationForm(forms.ModelForm):
    """
    Public registration form.

    Only Candidate / Interviewer / Client are offered, and `role` is validated
    server-side too, so a crafted POST cannot create an admin account.
    Password hashing is Django's (`set_password`); nothing is stored in clear.
    """

    role = forms.ChoiceField(
        label="Profile Type",
        choices=[("", "Select a profile type")]
        + [(value, label) for value, label in User.Roles.choices if value in User.PUBLIC_ROLES],
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"invalid_choice": "Select a valid profile type."},
    )
    phone = forms.RegexField(label="Phone number", regex=r"^\+?[0-9]{10,15}$", widget=forms.TextInput(attrs=BOOTSTRAP_INPUT))
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "new-password"}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    password2 = forms.CharField(
        label="Confirm Password",
        strip=False,
        widget=forms.PasswordInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "new-password"}),
        help_text="Enter the same password again for verification.",
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "role")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].widget.attrs.update(BOOTSTRAP_INPUT | {"autofocus": True})
        self.fields["last_name"].widget.attrs.update(BOOTSTRAP_INPUT)
        self.fields["email"].widget.attrs.update(BOOTSTRAP_INPUT | {"autocomplete": "email"})
        for name in ("first_name", "last_name", "email"):
            self.fields[name].required = True

    def clean_first_name(self):
        return (self.cleaned_data.get("first_name") or "").strip()

    def clean_last_name(self):
        return (self.cleaned_data.get("last_name") or "").strip()

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_role(self):
        role = self.cleaned_data.get("role")
        if role not in User.PUBLIC_ROLES:
            raise ValidationError("Select a valid profile type.")
        return role

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("The two password fields didn't match.")
        return password2

    def _post_clean(self):
        super()._post_clean()
        password = self.cleaned_data.get("password2")
        if password:
            # Runs AUTH_PASSWORD_VALIDATORS against the half-built user, so
            # similarity to name/email is caught as well.
            try:
                password_validation.validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error("password2", error)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = user.email.lower()
        user.role = self.cleaned_data["role"]
        user.set_password(self.cleaned_data["password1"])
        # Hard guarantees: registration can never grant admin or verified status.
        user.is_staff = False
        user.is_superuser = False
        user.is_active = True
        user.is_email_verified = False
        if commit:
            user.save()
            profile = getattr(user, "candidate_profile", None)
            if profile:
                profile.phone = self.cleaned_data["phone"]
                profile.save(update_fields=["phone", "updated_at"])
        return user


class EmailAuthenticationForm(AuthenticationForm):
    """Login with email + password (USERNAME_FIELD is `email`)."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Invalid email or password, or the account is inactive.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email"
        self.fields["username"].widget = forms.EmailInput(
            attrs=BOOTSTRAP_INPUT | {"autofocus": True, "autocomplete": "email"}
        )
        self.fields["password"].widget.attrs.update(
            BOOTSTRAP_INPUT | {"autocomplete": "current-password"}
        )

    def clean_username(self):
        return (self.cleaned_data.get("username") or "").strip().lower()

    def confirm_login_allowed(self, user):
        # ModelBackend already blocks inactive users; this keeps the rule explicit.
        if not user.is_active:
            raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")


class StyledPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update(
            BOOTSTRAP_INPUT | {"autofocus": True, "autocomplete": "email"}
        )

    def clean_email(self):
        return (self.cleaned_data.get("email") or "").strip().lower()


class StyledSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].widget.attrs.update(BOOTSTRAP_INPUT)
        self.fields["new_password2"].widget.attrs.update(BOOTSTRAP_INPUT)