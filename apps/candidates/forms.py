from django import forms
from django.db.models import Q
from django.forms import inlineformset_factory

from apps.common.choises import DocumentType
from apps.common.forms import BOOTSTRAP_INPUT, UserNameFieldsMixin
from apps.common.models import JobRole, Skill
from apps.common.validators import validate_upload

from .models import CandidateDocument, CandidateProfile, Project

MAX_SKILLS = 30
MAX_SKILL_LENGTH = 60
MAX_DOCUMENTS = 15


def parse_skill_names(raw):
    """'python, SQL ,python' -> ['python', 'SQL'] (case-insensitive de-dupe)."""
    names, seen = [], set()
    for part in (raw or "").replace("\n", ",").split(","):
        name = " ".join(part.split())
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


class CandidateProfileForm(UserNameFieldsMixin, forms.ModelForm):
    skills = forms.CharField(
        label="Skills",
        required=False,
        widget=forms.TextInput(attrs=BOOTSTRAP_INPUT | {"placeholder": "Python, Django, SQL"}),
        help_text="Separate skills with commas.",
    )

    class Meta:
        model = CandidateProfile
        fields = (
            "phone",
            "city",
            "qualification",
            "courses",
            "target_role",
            "experience_years",
            "github_url",
        )
        widgets = {
            "city": forms.TextInput(attrs=BOOTSTRAP_INPUT),
            "phone": forms.TextInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "tel"}),
            "qualification": forms.Select(attrs={"class": "form-select"}),
            "courses": forms.Textarea(attrs=BOOTSTRAP_INPUT | {"rows": 3}),
            "target_role": forms.Select(attrs={"class": "form-select"}),
            "experience_years": forms.NumberInput(
                attrs=BOOTSTRAP_INPUT | {"step": "0.5", "min": "0", "max": "60"}
            ),
            "github_url": forms.URLInput(
                attrs=BOOTSTRAP_INPUT | {"placeholder": "https://github.com/username"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._add_name_fields()
        # Keep an already-chosen role selectable even if it was deactivated.
        roles = JobRole.objects.filter(Q(is_active=True) | Q(pk=self.instance.target_role_id))
        self.fields["target_role"].queryset = roles.order_by("name")
        self.fields["target_role"].empty_label = "Select a role"
        if self.instance.pk:
            self.fields["skills"].initial = ", ".join(
                self.instance.skills.values_list("name", flat=True)
            )
        self.order_fields(
            [
                "first_name",
                "last_name",
                "phone",
                "qualification",
                "courses",
                "target_role",
                "experience_years",
                "skills",
                "github_url",
            ]
        )

    def clean_skills(self):
        names = parse_skill_names(self.cleaned_data.get("skills"))
        if len(names) > MAX_SKILLS:
            raise forms.ValidationError(f"Please list at most {MAX_SKILLS} skills.")
        too_long = [n for n in names if len(n) > MAX_SKILL_LENGTH]
        if too_long:
            raise forms.ValidationError(
                f"Each skill must be {MAX_SKILL_LENGTH} characters or fewer."
            )
        return names

    def clean_phone(self):
        return (self.cleaned_data.get("phone") or "").replace(" ", "").replace("-", "")

    def clean_github_url(self):
        return (self.cleaned_data.get("github_url") or "").strip()

    def _save_related(self):
        self._save_names()
        self.instance.skills.set(Skill.objects.from_names(self.cleaned_data["skills"]))

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit:
            self._save_related()
        else:
            original_save_m2m = self.save_m2m

            def save_m2m():
                original_save_m2m()
                self._save_related()

            self.save_m2m = save_m2m
        return profile


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("title", "description", "tech_stack", "link")
        widgets = {
            "title": forms.TextInput(attrs=BOOTSTRAP_INPUT | {"autocomplete": "off"}),
            "description": forms.Textarea(attrs=BOOTSTRAP_INPUT | {"rows": 2}),
            "tech_stack": forms.TextInput(attrs=BOOTSTRAP_INPUT),
            "link": forms.URLInput(attrs=BOOTSTRAP_INPUT | {"placeholder": "https://"}),
        }


ProjectFormSet = inlineformset_factory(
    CandidateProfile,
    Project,
    form=ProjectForm,
    extra=2,
    max_num=10,
    validate_max=True,
    can_delete=True,
)


class DocumentUploadForm(forms.Form):
    doc_type = forms.ChoiceField(
        label="Document type",
        choices=DocumentType.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    file = forms.FileField(
        label="File",
        widget=forms.ClearableFileInput(attrs=BOOTSTRAP_INPUT),
        help_text="PDF or DOCX for resumes; PDF, DOCX, PNG or JPG for other documents. Max 5 MB.",
    )

    RESUME_EXTENSIONS = ("pdf", "docx")
    OTHER_EXTENSIONS = ("pdf", "docx", "png", "jpg", "jpeg")

    def __init__(self, *args, profile, **kwargs):
        super().__init__(*args, **kwargs)
        self.profile = profile

    def clean(self):
        cleaned = super().clean()
        doc_type, uploaded = cleaned.get("doc_type"), cleaned.get("file")
        if doc_type and uploaded:
            allowed = (
                self.RESUME_EXTENSIONS if doc_type == DocumentType.RESUME else self.OTHER_EXTENSIONS
            )
            try:
                validate_upload(uploaded, allowed)
            except forms.ValidationError as error:
                self.add_error("file", error)
        if self.profile.documents.count() >= MAX_DOCUMENTS:
            raise forms.ValidationError(
                f"You can store at most {MAX_DOCUMENTS} documents. Delete one first."
            )
        return cleaned

    def save(self):
        uploaded = self.cleaned_data["file"]
        document = CandidateDocument.objects.create(
            profile=self.profile,
            doc_type=self.cleaned_data["doc_type"],
            file=uploaded,
            original_name=uploaded.name[:255],
        )
        if document.is_resume:
            self.profile.resume = document
            self.profile.save(update_fields=["resume", "updated_at"])
        return document