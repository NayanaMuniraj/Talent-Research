from django.contrib import messages
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.common.decorators import RoleRequiredMixin, role_required
from apps.common.mixins import OwnProfileMixin, ProfileEditView

from .forms import CandidateProfileForm, DocumentUploadForm, ProjectFormSet
from .models import CandidateDocument, CandidateProfile


class CandidateMixin(RoleRequiredMixin, OwnProfileMixin):
    allowed_roles = (User.Roles.CANDIDATE,)
    profile_model = CandidateProfile


class DashboardView(CandidateMixin, TemplateView):
    template_name = "candidates/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        context.update(
            profile=profile,
            missing_fields=profile.missing_fields(),
            completion_percent=profile.completion_percent,
        )
        return context


class ProfileView(CandidateMixin, TemplateView):
    """Read-only profile page, including documents and the results section."""

    template_name = "candidates/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.get_profile()
        context.update(
            profile=profile,
            skills=profile.skills.all(),
            projects=profile.projects.all(),
            documents=profile.documents.all(),
            upload_form=kwargs.get("upload_form") or DocumentUploadForm(profile=profile),
            missing_fields=profile.missing_fields(),
            completion_percent=profile.completion_percent,
        )
        return context


class ProfileUpdateView(CandidateMixin, ProfileEditView):
    form_class = CandidateProfileForm
    template_name = "candidates/profile_form.html"
    success_url = reverse_lazy("candidates:profile")
    model = CandidateProfile

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if "project_formset" not in context:
            context["project_formset"] = ProjectFormSet(instance=self.object, prefix="projects")
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        formset = ProjectFormSet(request.POST, instance=self.object, prefix="projects")
        valid = form.is_valid() and formset.is_valid()
        if valid and form.cleaned_data.get("experience_years"):
            kept = [f for f in formset.forms
                    if f.cleaned_data.get("title") and not f.cleaned_data.get("DELETE")]
            if not kept:
                formset.non_form_errors().append("Add at least one project. It is required for experienced candidates.")
                valid = False
        if valid:
            with transaction.atomic():
                self.object = form.save()
                formset.save()
            messages.success(request, self.success_message)
            return redirect(self.get_success_url())
        messages.error(request, "Please correct the errors below.")
        return self.render_to_response(self.get_context_data(form=form, project_formset=formset))


class DocumentUploadView(CandidateMixin, View):
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        form = DocumentUploadForm(request.POST, request.FILES, profile=self.get_profile())
        if form.is_valid():
            document = form.save()
            label = "Resume" if document.is_resume else "Document"
            messages.success(request, f"{label} uploaded.")
        else:
            for errors in form.errors.values():
                for error in errors:
                    messages.error(request, error)
        return redirect("candidates:profile")


class DocumentDeleteView(CandidateMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, *args, **kwargs):
        document = get_object_or_404(CandidateDocument, pk=pk, profile=self.get_profile())
        document.delete()
        messages.success(request, "Document deleted.")
        return redirect("candidates:profile")


@role_required(User.Roles.CANDIDATE, User.Roles.ADMIN)
def document_download(request, pk):
    """Serve a stored document to its owner (or an admin). Files are never
    exposed through a public /media/ URL."""
    document = get_object_or_404(CandidateDocument.objects.select_related("profile"), pk=pk)
    if request.user.role == User.Roles.CANDIDATE and document.profile.user_id != request.user.pk:
        raise Http404
    try:
        handle = document.file.open("rb")
    except FileNotFoundError:
        raise Http404 from None
    return FileResponse(handle, as_attachment=True, filename=document.original_name)