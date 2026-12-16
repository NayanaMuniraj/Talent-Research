"""Shared choice lists used by more than one app."""

from django.db import models


class Qualification(models.TextChoices):
    HIGH_SCHOOL = "high_school", "High School"
    DIPLOMA = "diploma", "Diploma"
    BACHELORS = "bachelors", "Bachelor's Degree"
    MASTERS = "masters", "Master's Degree"
    DOCTORATE = "doctorate", "Doctorate (PhD)"
    OTHER = "other", "Other"


class DocumentType(models.TextChoices):
    RESUME = "resume", "Resume"
    CERTIFICATE = "certificate", "Certificate"
    WORK = "work", "Work document"