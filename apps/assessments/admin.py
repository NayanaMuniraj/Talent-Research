from django import forms
from django.contrib import admin

from .models import AttemptQuestion, Question, TestAttempt


class OptionsField(forms.CharField):
    widget = forms.Textarea

    def prepare_value(self, value):
        return "\n".join(value) if isinstance(value, list) else value

    def to_python(self, value):
        return [line.strip() for line in (value or "").splitlines() if line.strip()]


class QuestionForm(forms.ModelForm):
    options = OptionsField(help_text="One option per line.")

    class Meta:
        model = Question
        fields = "__all__"


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    form = QuestionForm
    list_display = ("__str__", "role", "skill", "experience_level", "difficulty", "is_active")
    list_filter = ("role", "skill", "experience_level", "difficulty", "is_active")
    search_fields = ("text",)


class AttemptQuestionInline(admin.TabularInline):
    model = AttemptQuestion
    extra = 0
    can_delete = False
    readonly_fields = ("text", "options", "answer", "selected")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ("profile", "status", "scheduled_for", "score_pct", "is_qualified")
    list_filter = ("status", "is_qualified")
    readonly_fields = ("profile", "started_at", "deadline", "submitted_at", "score_pct", "is_qualified")
    inlines = [AttemptQuestionInline]
