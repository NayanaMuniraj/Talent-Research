from django.contrib import admin, messages

from .models import InterviewerProfile


@admin.register(InterviewerProfile)
class InterviewerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "years_of_experience", "is_approved", "created_at")
    list_filter = ("is_approved",)
    search_fields = ("user__email", "user__first_name", "user__last_name", "phone")
    raw_id_fields = ("user",)
    filter_horizontal = ("job_roles", "skills")
    readonly_fields = ("created_at", "updated_at")
    list_select_related = ("user",)
    actions = ["approve_selected", "revoke_selected"]

    @admin.action(description="Approve selected interviewers")
    def approve_selected(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f"{updated} interviewer(s) approved.", messages.SUCCESS)

    @admin.action(description="Revoke approval of selected interviewers")
    def revoke_selected(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f"{updated} interviewer(s) set to not approved.", messages.WARNING)