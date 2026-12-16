from django.db import IntegrityError, models, transaction
from django.db.models.functions import Lower


class TimeStampedModel(models.Model):
    """Abstract base adding created / updated timestamps."""

    created_at = models.DateTimeField("created at", auto_now_add=True)
    updated_at = models.DateTimeField("updated at", auto_now=True)

    class Meta:
        abstract = True


class SkillQuerySet(models.QuerySet):
    def from_names(self, names):
        """Return Skill rows for `names`, creating any that do not exist yet.

        Matching is case-insensitive and whitespace-normalised, so "python",
        "Python" and " PYTHON " all resolve to the same row. Duplicates in
        `names` are collapsed while the original order is kept.
        """
        skills, seen = [], set()
        for raw in names:
            name = " ".join(str(raw).split())
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            skill = self.filter(name__iexact=name).first()
            if skill is None:
                try:
                    with transaction.atomic():
                        skill = self.create(name=name)
                except IntegrityError:
                    # Another request created it between our read and write.
                    skill = self.get(name__iexact=name)
            skills.append(skill)
        return skills


class Skill(TimeStampedModel):
    """A skill (Python, SQL, Docker ...). Used by candidates, interviewers and,
    later, the question bank."""

    name = models.CharField("name", max_length=60)

    objects = SkillQuerySet.as_manager()

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="uniq_skill_name_ci"),
        ]

    def __str__(self):
        return self.name


class JobRole(TimeStampedModel):
    """A role a candidate can target (Python Developer, QA Engineer ...)."""

    name = models.CharField("name", max_length=100)
    is_active = models.BooleanField(
        "active", default=True, help_text="Inactive roles cannot be chosen by new users."
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="uniq_jobrole_name_ci"),
        ]

    def __str__(self):
        return self.name