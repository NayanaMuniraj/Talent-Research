from django.urls import reverse_lazy
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.common.decorators import RoleRequiredMixin
from apps.common.mixins import OwnProfileMixin, ProfileEditView

from .forms import InterviewerProfileForm
from .models import InterviewerProfile


class InterviewerMixin(RoleRequiredMixin, OwnProfileMixin):
    allowed_roles = (User.Roles.INTERVIEWER,)
    profile_model = InterviewerProfile


class DashboardView(InterviewerMixin, TemplateView):
    template_name = "interviewers/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        context.update(
            profile=profile,
            job_roles=profile.job_roles.all(),
            skills=profile.skills.all(),
        )
        return context


class ProfileUpdateView(InterviewerMixin, ProfileEditView):
    model = InterviewerProfile
    form_class = InterviewerProfileForm
    template_name = "interviewers/profile_form.html"
    success_url = reverse_lazy("interviewers:dashboard")