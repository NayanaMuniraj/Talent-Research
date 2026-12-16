from django.urls import reverse_lazy
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.common.decorators import RoleRequiredMixin
from apps.common.mixins import OwnProfileMixin, ProfileEditView

from .forms import ClientProfileForm
from .models import ClientProfile


class ClientMixin(RoleRequiredMixin, OwnProfileMixin):
    allowed_roles = (User.Roles.CLIENT,)
    profile_model = ClientProfile


class DashboardView(ClientMixin, TemplateView):
    template_name = "clients/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile"] = self.get_profile()
        return context


class ProfileUpdateView(ClientMixin, ProfileEditView):
    model = ClientProfile
    form_class = ClientProfileForm
    template_name = "clients/profile_form.html"
    success_url = reverse_lazy("clients:dashboard")