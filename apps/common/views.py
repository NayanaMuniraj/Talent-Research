from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.views.generic import TemplateView

from apps.accounts.models import User

from apps.interviews.forms import SlotBatchForm
from apps.interviews.models import Round
from .decorators import RoleRequiredMixin, admin_required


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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paid = Round.objects.filter(paid=True).select_related("profile__user", "slot")
        context.update(
            candidates=User.objects.filter(role=User.Roles.CANDIDATE).count(),
            paid=paid.count(),
            revenue=paid.aggregate(total=Sum("amount"))["total"] or 0,
            to_review=paid.filter(test_passed=True, published=False, closed=False),
        )
        return context


@admin_required
def create_slots(request):
    form = SlotBatchForm(request.POST or None)
    if form.is_valid():
        messages.success(request, f"{form.save()} slot(s) created.")
        return redirect("common:create_slots")
    return render(request, "common/create_slots.html", {"form": form})


def permission_denied_view(request, exception=None):
    return render(request, "403.html", {"exception": exception}, status=403)
