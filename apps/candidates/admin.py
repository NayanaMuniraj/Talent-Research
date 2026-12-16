from django.contrib import admin

from .models import CandidateDocument, CandidateProfile, Project


class ProjectInline(admin.TabularInline):
    model = Project
    extra = 0


class CandidateDocumentInline(admin.TabularInline):
    model = CandidateDocument
    extra = 0
    fields = ("doc_type", "original_name", "file", "uploaded_at")
    readonly_fields = ("uploaded_at",)


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "phone",
        "qualification",
        "target_role",
        "experience_display",
        "best_rating",
        "created_at",
    )
    list_filter = ("qualification", "target_role")
    search_fields = ("user__email", "user__first_name", "user__last_name", "phone")
    raw_id_fields = ("user", "resume")
    filter_horizontal = ("skills",)
    readonly_fields = ("best_rating", "created_at", "updated_at")
    list_select_related = ("user", "target_role")
    inlines = [ProjectInline, CandidateDocumentInline]

    @admin.display(description="Experience")
    def experience_display(self, obj):
        return obj.experience_display or "-"