"""Forms used by students and by the admin review screen.

Student forms never decide a status: every request starts as Pending and only
an administrator can approve or reject it in Django Admin.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import (
    Career,
    CareerField,
    CareerRequest,
    Interest,
    InterestRequest,
    MajorCategory,
    RequestStatus,
    Skill,
)


class RegisterForm(UserCreationForm):
    """Student sign-up form built on Django's built-in user model."""

    email = forms.EmailField(
        required=False, help_text="Optional, but useful if you forget your password."
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class CareerRequestForm(forms.ModelForm):
    """The student form for a career that is missing from the catalogue."""

    class Meta:
        model = CareerRequest
        fields = ("career_name", "description", "requested_category")
        widgets = {
            "career_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Data Analyst",
                    "autocomplete": "off",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Optional: what attracts you to this career?",
                }
            ),
            "requested_category": forms.Select(attrs={"class": "form-select"}),
        }
        labels = {
            "career_name": "Career name",
            "description": "Description or reason for interest",
            "requested_category": "Related field or category",
        }

    def __init__(self, *args, student=None, **kwargs):
        self.student = student
        super().__init__(*args, **kwargs)
        self.fields["requested_category"].empty_label = "I'm not sure"
        self.fields["description"].required = False
        self.fields["requested_category"].required = False

    def clean_career_name(self):
        name = " ".join(self.cleaned_data["career_name"].split())
        if len(name) < 2:
            raise forms.ValidationError("Enter at least two characters.")
        return name

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get("career_name")
        if not name:
            return cleaned

        existing = Career.objects.filter(title__iexact=name).first()
        if existing:
            raise forms.ValidationError(
                f"“{existing.title}” already exists in SkillPath. "
                "Open its profile instead of requesting it again."
            )

        if self.student is not None and self.instance.pk is None:
            duplicate = (
                CareerRequest.objects.filter(
                    student=self.student,
                    career_name__iexact=name,
                    status__in=[RequestStatus.PENDING, RequestStatus.APPROVED],
                )
                .order_by("-submitted_at")
                .first()
            )
            if duplicate:
                raise forms.ValidationError(
                    f"You already requested “{duplicate.career_name}”. "
                    f"Its status is {duplicate.get_status_display()}."
                )
        return cleaned


class CustomInterestForm(forms.Form):
    """One row of the "add your own interest" form on the assessment page."""

    interest_name = forms.CharField(max_length=120)
    explanation = forms.CharField(max_length=500, required=False)

    def clean_interest_name(self):
        name = " ".join(self.cleaned_data["interest_name"].split())
        if len(name) < 2:
            raise forms.ValidationError("Enter at least two characters.")
        return name


class CareerRequestReviewForm(forms.ModelForm):
    """Admin form: review a request and optionally create the official career."""

    official_category = forms.ModelChoiceField(
        queryset=MajorCategory.objects.all(),
        required=False,
        label="Official category",
        help_text="Used to check the field below. The field itself sets the category.",
    )
    official_field = forms.ModelChoiceField(
        queryset=CareerField.objects.select_related("major_category"),
        required=False,
        label="Official career field",
        help_text="Required when you approve. Its category is linked automatically.",
    )
    official_summary = forms.CharField(
        max_length=240,
        required=False,
        label="Career summary",
        help_text="Optional one line shown on career cards.",
    )
    official_description = forms.CharField(
        required=False,
        label="Career description",
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text="Required when you approve. Pre-filled from the student's request.",
    )
    official_interests = forms.ModelMultipleChoiceField(
        queryset=Interest.objects.all(),
        required=False,
        label="Related interests",
        widget=forms.CheckboxSelectMultiple,
        help_text=(
            "Optional, weight 3 by default. Without at least one linked interest "
            "the new career will not receive a match percentage."
        ),
    )
    official_skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        required=False,
        label="Required skills",
        widget=forms.CheckboxSelectMultiple,
        help_text="Optional. Target level 70/100, learned in the order selected.",
    )

    class Meta:
        model = CareerRequest
        fields = ("career_name", "description", "requested_category", "status", "admin_note")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk or self.is_bound:
            return

        # Show what was used when the request was approved, so saving the page
        # again does not require re-entering the official career details.
        career = self.instance.approved_career
        if career is not None:
            first_field = career.fields.first()
            if first_field is not None:
                self.initial["official_category"] = first_field.major_category_id
                self.initial["official_field"] = first_field.id
            self.initial["official_summary"] = career.summary
            self.initial["official_description"] = career.description
            self.initial["official_interests"] = list(
                career.interest_links.values_list("interest_id", flat=True)
            )
            self.initial["official_skills"] = list(
                career.skill_links.values_list("skill_id", flat=True)
            )
            return

        self.initial["official_description"] = self.instance.description
        if self.instance.requested_category_id:
            self.initial["official_category"] = self.instance.requested_category_id

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("status") != RequestStatus.APPROVED:
            return cleaned

        field = cleaned.get("official_field")
        category = cleaned.get("official_category")

        if field is None:
            self.add_error(
                "official_field",
                "Choose the official career field before approving.",
            )
        elif category is not None and field.major_category_id != category.id:
            self.add_error(
                "official_field",
                "This field does not belong to the chosen category.",
            )

        if not (cleaned.get("official_description") or cleaned.get("description")):
            self.add_error(
                "official_description",
                "Add a career description before approving.",
            )
        return cleaned


class InterestRequestReviewForm(forms.ModelForm):
    """Admin form for approving or rejecting a custom interest."""

    class Meta:
        model = InterestRequest
        fields = ("interest_name", "explanation", "status", "admin_note")
