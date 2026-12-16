from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.views.generic import UpdateView

from .decorators import RoleRequiredMixin


class OwnProfileMixin:
    """Resolves the logged-in user's profile, creating it if it is missing
    (e.g. accounts that existed before profiles were introduced)."""

    profile_model = None

    def get_profile(self):
        if not hasattr(self, "_profile"):
            self._profile, _ = self.profile_model.objects.get_or_create(user=self.request.user)
        return self._profile


class ProfileEditView(RoleRequiredMixin, OwnProfileMixin, SuccessMessageMixin, UpdateView):
    """Generic 'edit my profile' page. Subclasses set the model, form,
    template, allowed role and success URL."""

    success_message = "Your profile has been saved."

    def get_object(self, queryset=None):
        return self.get_profile()

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)