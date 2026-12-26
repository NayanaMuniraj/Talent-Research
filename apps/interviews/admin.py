from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html

from apps.assessments.models import TestAttempt

from .models import PortalSettings, Round, Slot

admin.site.register(PortalSettings)


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ("starts_at", "interviewer", "min_experience", "max_experience", "qualification")


class AttemptInline(admin.TabularInline):
    model = TestAttempt
    fields = readonly_fields = ("status", "score_pct", "is_qualified", "submitted_at")
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Round)
class RoundAdmin(admin.ModelAdmin):
    list_display = ("profile", "amount", "paid", "test_passed", "slot", "result", "published", "closed")
    list_filter = ("paid", "test_passed", "published", "closed")
    readonly_fields = ("profile", "candidate", "order_id", "payment_id")
    inlines = [AttemptInline]

    @admin.display(description="Candidate")
    def candidate(self, obj):
        links = format_html('<a href="{}">Profile</a>', reverse(
            "admin:candidates_candidateprofile_change", args=[obj.profile_id]))
        if obj.profile.resume_id:
            links += format_html(' | <a href="{}">Resume</a>', reverse(
                "candidates:document_download", args=[obj.profile.resume_id]))
        return links

    def save_model(self, request, obj, form, change):
        scores = [obj.communication, obj.technical, obj.problem_solving, obj.professionalism]
        ready = obj.test_passed and obj.result and obj.feedback and all(scores)
        if obj.published and ready:
            obj.closed = True
            rating = round(sum(scores) / len(scores), 1)
            profile = obj.profile
            if profile.best_rating is None or rating > profile.best_rating:
                profile.best_rating = rating
                profile.save(update_fields=["best_rating", "updated_at"])
        elif obj.published:
            obj.published = False
            messages.warning(request, "Not published: needs a passed test, all four ratings, feedback and a result.")
        super().save_model(request, obj, form, change)
