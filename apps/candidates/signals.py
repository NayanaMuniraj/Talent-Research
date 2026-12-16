from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.accounts.models import User

from .models import CandidateDocument, CandidateProfile


@receiver(post_save, sender=User)
def ensure_candidate_profile(sender, instance, **kwargs):
    """Every candidate gets a profile - on registration and also when an admin
    switches an existing user to the candidate role."""
    if instance.role == User.Roles.CANDIDATE:
        CandidateProfile.objects.get_or_create(user=instance)


@receiver(post_delete, sender=CandidateDocument)
def delete_document_file(sender, instance, **kwargs):
    """Remove the stored file once the row is gone."""
    storage, name = instance.file.storage, instance.file.name
    if name:
        transaction.on_commit(lambda: storage.delete(name))