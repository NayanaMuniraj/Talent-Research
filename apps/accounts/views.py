from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.encoding import force_str
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_decode
from django.views.generic import CreateView

from .emails import send_verification_email
from .forms import (
    EmailAuthenticationForm,
    RegistrationForm,
    StyledPasswordResetForm,
    StyledSetPasswordForm,
)
from .models import User
from .tokens import email_verification_token


class RegisterView(CreateView):
    """Public registration for Candidate / Interviewer / Client."""

    model = User
    form_class = RegistrationForm
    template_name = "accounts/register.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(request.user.dashboard_url)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        send_verification_email(self.request, user)
        login(self.request, user)
        messages.success(
            self.request,
            "Welcome aboard! We've emailed you a link to verify your email address.",
        )
        return redirect(user.dashboard_url)

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)


class EmailLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        redirect_to = self.request.POST.get("next") or self.request.GET.get("next")
        if redirect_to and url_has_allowed_host_and_scheme(
            redirect_to,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return redirect_to
        return self.request.user.dashboard_url

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Welcome back, {self.request.user.get_short_name()}.")
        return response


class EmailLogoutView(LogoutView):
    """Django's logout view (POST only). Redirects to the login page."""

    next_page = reverse_lazy("accounts:login")


def verify_email(request, uidb64, token):
    """Confirm an email address from a signed, single-use link."""
    user = None
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and email_verification_token.check_token(user, token):
        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified", "updated_at"])
            messages.success(request, "Your email address has been verified.")
        else:
            messages.info(request, "This email address was already verified.")
        if request.user.is_authenticated:
            return redirect(request.user.dashboard_url)
        return redirect("accounts:login")

    messages.error(
        request,
        "This verification link is invalid or has expired. Please request a new one.",
    )
    return redirect("accounts:login")


def resend_verification_email(request):
    """Send a fresh verification link to the logged-in user."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.is_email_verified:
        messages.info(request, "Your email address is already verified.")
    else:
        send_verification_email(request, request.user)
        messages.success(request, "A new verification email is on its way.")
    return redirect(request.user.dashboard_url)


class ForgotPasswordView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/emails/password_reset_email.txt"
    subject_template_name = "accounts/emails/password_reset_subject.txt"
    form_class = StyledPasswordResetForm
    success_url = reverse_lazy("accounts:password_reset_done")


class ForgotPasswordDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class ResetPasswordConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    form_class = StyledSetPasswordForm
    success_url = reverse_lazy("accounts:password_reset_complete")


class ResetPasswordCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"