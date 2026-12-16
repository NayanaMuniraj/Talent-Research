"""Server-side role-based access control.

Every protected view is guarded here. Hiding links in templates is only a
convenience - these checks are what actually enforce access.
"""

from functools import wraps

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import resolve_url

from apps.accounts.models import User


def _user_may_access(user, roles):
    if user.role in roles:
        return True
    # A Django superuser always counts as a platform admin.
    return User.Roles.ADMIN in roles and (user.is_superuser or user.is_staff)


def role_required(*roles):
    """Allow only authenticated users whose role is in `roles`.

    Unauthenticated users are redirected to the login page; authenticated users
    with the wrong role receive HTTP 403.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(
                    request.get_full_path(), resolve_url(settings.LOGIN_URL), "next"
                )
            if not _user_may_access(user, roles):
                raise PermissionDenied("Your account role cannot access this page.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


class RoleRequiredMixin:
    """Class-based-view flavour of `role_required`."""

    allowed_roles = ()

    @classmethod
    def as_view(cls, **kwargs):
        view = super().as_view(**kwargs)
        return role_required(*cls.allowed_roles)(view)


candidate_required = role_required(User.Roles.CANDIDATE)
interviewer_required = role_required(User.Roles.INTERVIEWER)
client_required = role_required(User.Roles.CLIENT)
admin_required = role_required(User.Roles.ADMIN)
