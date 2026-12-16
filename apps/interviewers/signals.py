from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import User

from .models import InterviewerProfile


@receiver(post_save, sender=User)
def ensure_interviewer_profile(sender, instance, **kwargs):
    if instance.role == User.Roles.INTERVIEWER:
        InterviewerProfile.objects.get_or_create(user=instance)