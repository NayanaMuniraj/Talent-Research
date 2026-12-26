"""Admin screens in the site's own templates: settings, questions, reviews."""
from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from apps.assessments.models import Question
from apps.interviews.models import PortalSettings, Round

from .decorators import admin_required
from .models import JobRole


class SettingsForm(forms.ModelForm):
    class Meta:
        model = PortalSettings
        fields = "__all__"


class RoleForm(forms.ModelForm):
    class Meta:
        model = JobRole
        fields = ("name", "is_active")


class QuestionForm(forms.ModelForm):
    options = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}), help_text="One option per line.")

    class Meta:
        model = Question
        fields = ("section", "role", "skill", "experience_level", "qualification",
                  "difficulty", "text", "options", "answer", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["options"] = "\n".join(self.instance.options)

    def clean_options(self):
        return [line.strip() for line in self.cleaned_data["options"].splitlines() if line.strip()]


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Round
        fields = ("communication", "technical", "problem_solving", "professionalism",
                  "feedback", "result", "video", "published")
        labels = {"published": "Publish to candidate"}

    def clean(self):
        data = super().clean()
        needed = ("communication", "technical", "problem_solving", "professionalism", "feedback", "result")
        if data.get("published") and not (self.instance.test_passed and all(data.get(k) for k in needed)):
            raise forms.ValidationError("To publish: passed test, all four ratings, feedback and a result.")
        return data

    def save(self):
        item = super().save(commit=False)
        if item.published:
            item.closed = True
        item.save()
        if item.published:
            rating = round((item.communication + item.technical + item.problem_solving + item.professionalism) / 4, 1)
            profile = item.profile
            if profile.best_rating is None or rating > profile.best_rating:
                profile.best_rating = rating
                profile.save(update_fields=["best_rating", "updated_at"])
        return item


def _page(request, form, title):
    return render(request, "common/panel_form.html", {"form": form, "title": title})


@admin_required
def portal_settings(request):
    role_form = RoleForm(request.POST if "add_role" in request.POST else None, prefix="role")
    form = SettingsForm(request.POST if "save" in request.POST else None, instance=PortalSettings.load())
    for f, text in ((form, "Settings saved."), (role_form, "Job role added.")):
        if f.is_valid():
            f.save()
            messages.success(request, text)
            return redirect("common:settings")
    return render(request, "common/settings.html", {
        "form": form, "role_form": role_form, "roles": JobRole.objects.all()})


@admin_required
def question_list(request):
    query = request.GET.get("q", "").strip()
    items = Question.objects.select_related("skill", "role").order_by("-pk")
    if query:
        items = items.filter(text__icontains=query)
    return render(request, "common/question_list.html", {
        "page": Paginator(items, 25).get_page(request.GET.get("page")), "query": query})


@admin_required
def question_edit(request, pk=None):
    item = get_object_or_404(Question, pk=pk) if pk else None
    form = QuestionForm(request.POST or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Question saved.")
        return redirect("common:questions")
    return _page(request, form, "Edit question" if pk else "Add question")


@admin_required
def review(request, pk):
    item = get_object_or_404(Round.objects.select_related("profile__user"), pk=pk, paid=True)
    form = ReviewForm(request.POST or None, request.FILES or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Review saved.")
        return redirect("common:candidate_detail", pk=item.profile_id)
    return _page(request, form, f"Review - {item.profile.full_name}")
