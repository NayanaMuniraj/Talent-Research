from django.apps import AppConfig


class InterviewersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.interviewers"
    label = "interviewers"
    verbose_name = "Interviewers"

    def ready(self):
        from . import signals  # noqa: F401