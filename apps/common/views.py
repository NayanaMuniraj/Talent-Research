from django.shortcuts import redirect, render
from django.views.generic import TemplateView

from apps.accounts.models import User

from .decorators import RoleRequiredMixin


class HomeView(TemplateView):
    """Landing page: send people where they belong."""

    template_name = "common/home.html"

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(request.user.dashboard_url)
        return super().get(request, *args, **kwargs)


class AdminDashboardView(RoleRequiredMixin, TemplateView):
    template_name = "common/admin_dashboard.html"
    allowed_roles = (User.Roles.ADMIN,)


def permission_denied_view(request, exception=None):
    return render(request, "403.html", {"exception": exception}, status=403)
