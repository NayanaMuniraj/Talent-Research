from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm, UserChangeForm
from django.core.exceptions import ValidationError

from .forms import RegistrationForm
from .models import User


class AdminUserCreationForm(RegistrationForm):
    """Add-user form for the Django admin: every role is selectable here."""

    role = forms.ChoiceField(label="Role", choices=User.Roles.choices)

    class Meta(RegistrationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "email", "role", "is_active", "is_staff")

    def clean_role(self):
        role = self.cleaned_data.get("role")
        if role not in dict(User.Roles.choices):
            raise ValidationError("Select a valid role.")
        return role

    def save(self, commit=True):
        # Skip RegistrationForm.save(), which force-downgrades staff/role.
        user = forms.ModelForm.save(self, commit=False)
        user.email = user.email.lower()
        user.role = self.cleaned_data["role"]
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = AdminUserCreationForm
    change_password_form = AdminPasswordChangeForm
    ordering = ("-created_at",)

    list_display = (
        "email",
        "full_name",
        "role",
        "is_active",
        "is_email_verified",
        "created_at",
    )
    list_filter = ("role", "is_active", "is_email_verified", "is_staff", "is_superuser")
    search_fields = ("email", "first_name", "last_name")
    # is_email_verified is changed only by the token flow, never edited by hand.
    readonly_fields = ("is_email_verified", "last_login", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        ("Role & status", {"fields": ("role", "is_active", "is_email_verified")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "role",
                    "is_active",
                    "is_staff",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    @admin.display(description="Name", ordering="first_name")
    def full_name(self, obj):
        return obj.get_full_name()


admin.site.site_header = "Interview Platform Administration"
admin.site.site_title = "Interview Platform Admin"
admin.site.index_title = "Platform management"
