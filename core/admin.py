"""Django Admin configuration - the only admin area the project needs."""

from django.contrib import admin
from django.utils import timezone

from .forms import CareerRequestReviewForm, InterestRequestReviewForm
from .models import (
    Career,
    CareerField,
    CareerInterest,
    CareerRecommendation,
    CareerRequest,
    CareerSkill,
    Interest,
    InterestRequest,
    MajorCategory,
    QuizAnswer,
    QuizArea,
    QuizAreaResult,
    QuizOption,
    QuizOptionAreaScore,
    QuizOptionStyleScore,
    QuizQuestion,
    QuizSession,
    QuizStyle,
    RequestStatus,
    RoadmapProgress,
    Skill,
    StudentInterest,
    StudentProfile,
    StudentSkill,
)
from .services import approve_career_request, approve_interest_request


class CareerInterestInline(admin.TabularInline):
    model = CareerInterest
    extra = 1


class CareerSkillInline(admin.TabularInline):
    model = CareerSkill
    extra = 1


@admin.register(MajorCategory)
class MajorCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "career_count")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(CareerField)
class CareerFieldAdmin(admin.ModelAdmin):
    list_display = ("name", "major_category")
    list_filter = ("major_category",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Career)
class CareerAdmin(admin.ModelAdmin):
    list_display = ("title", "summary", "skill_count", "interest_count")
    search_fields = ("title", "summary", "description", "education", "tools")
    list_filter = ("fields__major_category", "fields")
    filter_horizontal = ("fields",)
    prepopulated_fields = {"slug": ("title",)}
    inlines = [CareerInterestInline, CareerSkillInline]

    @admin.display(description="Skills")
    def skill_count(self, obj):
        return obj.skill_links.count()

    @admin.display(description="Interests")
    def interest_count(self, obj):
        return obj.interest_links.count()


@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    list_display = ("name", "question")
    search_fields = ("name", "question")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(CareerInterest)
class CareerInterestAdmin(admin.ModelAdmin):
    list_display = ("career", "interest", "weight")
    list_filter = ("interest",)
    search_fields = ("career__title", "interest__name")


@admin.register(CareerSkill)
class CareerSkillAdmin(admin.ModelAdmin):
    list_display = ("career", "skill", "required_level", "priority")
    list_filter = ("career",)
    search_fields = ("career__title", "skill__name")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "selected_career", "created_at")
    search_fields = ("user__username", "user__email")
    list_filter = ("selected_career",)


@admin.register(StudentInterest)
class StudentInterestAdmin(admin.ModelAdmin):
    list_display = ("user", "interest", "rating")
    list_filter = ("interest",)
    search_fields = ("user__username",)


@admin.register(StudentSkill)
class StudentSkillAdmin(admin.ModelAdmin):
    list_display = ("user", "skill", "current_level", "updated_at")
    list_filter = ("skill",)
    search_fields = ("user__username", "skill__name")


@admin.register(CareerRecommendation)
class CareerRecommendationAdmin(admin.ModelAdmin):
    list_display = ("user", "career", "score", "created_at")
    list_filter = ("career",)
    search_fields = ("user__username", "career__title")


@admin.register(RoadmapProgress)
class RoadmapProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "career", "skill", "status", "updated_at")
    list_filter = ("status", "career")
    search_fields = ("user__username", "skill__name")


# ---------------------------------------------------------------------------
# Interest quiz
# ---------------------------------------------------------------------------


class QuizOptionAreaScoreInline(admin.TabularInline):
    model = QuizOptionAreaScore
    extra = 1


class QuizOptionStyleScoreInline(admin.TabularInline):
    model = QuizOptionStyleScore
    extra = 1


class QuizOptionInline(admin.TabularInline):
    model = QuizOption
    extra = 1
    fields = ("order", "text")
    ordering = ("order", "id")


@admin.register(QuizArea)
class QuizAreaAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "category_count", "interest_count")
    list_display_links = ("name",)
    list_editable = ("order",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("categories", "interests")

    @admin.display(description="Categories")
    def category_count(self, obj):
        return obj.categories.count()

    @admin.display(description="Interests")
    def interest_count(self, obj):
        return obj.interests.count()


@admin.register(QuizStyle)
class QuizStyleAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "description")
    list_display_links = ("name",)
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ("order", "prompt", "option_count", "is_active")
    list_display_links = ("prompt",)
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("prompt", "help_text", "options__text")
    prepopulated_fields = {"slug": ("prompt",)}
    inlines = [QuizOptionInline]

    @admin.display(description="Options")
    def option_count(self, obj):
        return obj.options.count()


@admin.register(QuizOption)
class QuizOptionAdmin(admin.ModelAdmin):
    list_display = ("question", "order", "text")
    list_filter = ("question__is_active",)
    search_fields = ("text", "question__prompt")
    inlines = [QuizOptionAreaScoreInline, QuizOptionStyleScoreInline]


@admin.register(QuizSession)
class QuizSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "started_at", "completed_at", "answer_count")
    list_filter = ("completed_at",)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "started_at", "completed_at")
    date_hierarchy = "started_at"

    @admin.display(description="Answers")
    def answer_count(self, obj):
        return obj.answers.count()


@admin.register(QuizAnswer)
class QuizAnswerAdmin(admin.ModelAdmin):
    list_display = ("session", "question", "option", "answered_at")
    list_filter = ("question",)
    search_fields = ("session__user__username", "question__prompt", "option__text")


@admin.register(QuizAreaResult)
class QuizAreaResultAdmin(admin.ModelAdmin):
    list_display = (
        "session",
        "area",
        "percent",
        "rank",
        "is_primary",
        "is_secondary",
    )
    list_filter = ("area", "is_primary", "is_secondary")
    search_fields = ("session__user__username", "area__name")


@admin.register(CareerRequest)
class CareerRequestAdmin(admin.ModelAdmin):
    """Review student career requests and turn approved ones into careers."""

    form = CareerRequestReviewForm
    list_display = (
        "career_name",
        "student",
        "requested_category",
        "status",
        "submitted_at",
        "reviewed_at",
    )
    list_filter = ("status", "requested_category", "submitted_at")
    search_fields = (
        "career_name",
        "description",
        "student__username",
        "student__email",
    )
    date_hierarchy = "submitted_at"
    readonly_fields = ("submitted_at", "reviewed_at", "approved_career")
    fieldsets = (
        (
            "Student request",
            {
                "fields": (
                    "student",
                    "career_name",
                    "description",
                    "requested_category",
                    "submitted_at",
                )
            },
        ),
        (
            "Review",
            {
                "fields": ("status", "admin_note", "reviewed_at", "approved_career"),
                "description": (
                    "Set the status to Approved and fill in the official career "
                    "section below to add it to the catalogue. Set it to Rejected "
                    "to decline the request."
                ),
            },
        ),
        (
            "Official career (used when the status is Approved)",
            {
                "fields": (
                    "official_category",
                    "official_field",
                    "official_summary",
                    "official_description",
                    "official_interests",
                    "official_skills",
                ),
                "description": (
                    "The field sets the category. Interests and skills are optional, "
                    "but a career needs at least one linked interest before the "
                    "recommendation engine can calculate a match percentage."
                ),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if obj.status == RequestStatus.APPROVED:
            approve_career_request(
                obj,
                field=form.cleaned_data.get("official_field"),
                summary=form.cleaned_data.get("official_summary") or "",
                description=form.cleaned_data.get("official_description") or "",
                interests=form.cleaned_data.get("official_interests") or [],
                skills=form.cleaned_data.get("official_skills") or [],
            )
        else:
            obj.reviewed_at = (
                timezone.now() if obj.status == RequestStatus.REJECTED else None
            )
            obj.save()


@admin.register(InterestRequest)
class InterestRequestAdmin(admin.ModelAdmin):
    """Review custom interests and publish approved ones to the assessment."""

    form = InterestRequestReviewForm
    list_display = (
        "interest_name",
        "student",
        "status",
        "submitted_at",
        "reviewed_at",
    )
    list_filter = ("status", "submitted_at")
    search_fields = (
        "interest_name",
        "explanation",
        "student__username",
        "student__email",
    )
    date_hierarchy = "submitted_at"
    readonly_fields = ("submitted_at", "reviewed_at", "approved_interest")
    fieldsets = (
        (
            "Student request",
            {
                "fields": (
                    "student",
                    "interest_name",
                    "explanation",
                    "submitted_at",
                )
            },
        ),
        (
            "Review",
            {
                "fields": (
                    "status",
                    "admin_note",
                    "reviewed_at",
                    "approved_interest",
                ),
                "description": (
                    "Approving creates the official interest statement (or reuses "
                    "one with the same name), so it appears in every future "
                    "interest assessment."
                ),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if obj.status == RequestStatus.APPROVED:
            approve_interest_request(obj)
        else:
            obj.reviewed_at = (
                timezone.now() if obj.status == RequestStatus.REJECTED else None
            )
            obj.save()
