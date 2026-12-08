"""Database models for SkillPath.

Hierarchy: MajorCategory -> CareerField -> Career
A career can belong to several fields (and therefore several categories),
which keeps the catalogue realistic.
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


def profile_for(user):
    """Return the student's profile, creating it the first time it is needed."""
    profile, _created = StudentProfile.objects.get_or_create(user=user)
    return profile


class MajorCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(
        max_length=16,
        blank=True,
        help_text="Optional emoji shown on the category card, for example 💻",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Major categories"

    def __str__(self):
        return self.name

    @property
    def career_count(self):
        return Career.objects.filter(fields__major_category=self).distinct().count()


class CareerField(models.Model):
    major_category = models.ForeignKey(
        MajorCategory, on_delete=models.CASCADE, related_name="fields"
    )
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Interest(models.Model):
    """An interest statement the student rates from 1 (not interested) to 5."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    question = models.TextField(
        help_text="Statement shown in the assessment, e.g. 'I enjoy solving technical problems.'"
    )
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Skill(models.Model):
    name = models.CharField(max_length=140, unique=True)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Career(models.Model):
    title = models.CharField(max_length=140, unique=True)
    slug = models.SlugField(max_length=160, unique=True)
    summary = models.CharField(
        max_length=240, blank=True, help_text="One line shown on cards."
    )
    description = models.TextField(help_text="What this career is about.")
    typical_tasks = models.TextField(
        blank=True, help_text="One task per line; shown as a bullet list."
    )
    tools = models.CharField(
        max_length=240, blank=True, help_text="Comma separated, e.g. Python, Git, Excel"
    )
    education = models.TextField(
        blank=True,
        help_text="Typical education or qualification path, e.g. a degree plus a licence.",
    )
    fields = models.ManyToManyField(CareerField, related_name="careers", blank=True)
    interests = models.ManyToManyField(
        Interest, through="CareerInterest", related_name="careers", blank=True
    )
    skills = models.ManyToManyField(
        Skill, through="CareerSkill", related_name="careers", blank=True
    )

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("career_detail", args=[self.slug])

    @property
    def categories(self):
        return MajorCategory.objects.filter(fields__careers=self).distinct()


class CareerInterest(models.Model):
    """How strongly an interest points towards a career (weight 1-5)."""

    career = models.ForeignKey(
        Career, on_delete=models.CASCADE, related_name="interest_links"
    )
    interest = models.ForeignKey(
        Interest, on_delete=models.CASCADE, related_name="career_links"
    )
    weight = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    class Meta:
        unique_together = ("career", "interest")
        ordering = ["-weight", "interest__name"]

    def __str__(self):
        return f"{self.career} / {self.interest} (weight {self.weight})"


class CareerSkill(models.Model):
    """A skill a career needs, at a target level, in learning order."""

    career = models.ForeignKey(
        Career, on_delete=models.CASCADE, related_name="skill_links"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="career_links"
    )
    required_level = models.PositiveSmallIntegerField(
        default=70,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Target level on the 0-100 scale.",
    )
    priority = models.PositiveSmallIntegerField(
        default=1, help_text="Lower numbers are learned first."
    )
    note = models.CharField(
        max_length=200,
        blank=True,
        help_text="Why this skill matters, or what it unlocks next.",
    )

    class Meta:
        unique_together = ("career", "skill")
        ordering = ["priority", "skill__name"]

    def __str__(self):
        return f"{self.career} / {self.skill}"


class StudentProfile(models.Model):
    """Extra student data that does not belong on Django's User model."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    selected_career = models.ForeignKey(
        Career,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    selected_categories = models.ManyToManyField(
        MajorCategory, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile of {self.user.username}"


class StudentInterest(models.Model):
    """The student's rating (1-5) for one interest statement."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interest_answers"
    )
    interest = models.ForeignKey(
        Interest, on_delete=models.CASCADE, related_name="student_answers"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    class Meta:
        unique_together = ("user", "interest")

    def __str__(self):
        return f"{self.user} / {self.interest}: {self.rating}"


class StudentSkill(models.Model):
    """The student's self-assessed current level (0-100) for one skill."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="skill_levels"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="student_levels"
    )
    current_level = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "skill")

    def __str__(self):
        return f"{self.user} / {self.skill}: {self.current_level}"


class CareerRecommendation(models.Model):
    """A saved rule-based match score for one student and one career."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendations"
    )
    career = models.ForeignKey(
        Career, on_delete=models.CASCADE, related_name="recommendations"
    )
    score = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "career")
        ordering = ["-score", "career__title"]

    def __str__(self):
        return f"{self.user} / {self.career}: {self.score}%"


class RoadmapProgress(models.Model):
    """Which roadmap steps the student has started or finished."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    STATUS_CHOICES = [
        (NOT_STARTED, "Not started"),
        (IN_PROGRESS, "In progress"),
        (COMPLETED, "Completed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="roadmap_progress"
    )
    career = models.ForeignKey(
        Career, on_delete=models.CASCADE, related_name="roadmap_progress"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="roadmap_progress"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=NOT_STARTED
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "career", "skill")
        verbose_name_plural = "Roadmap progress"

    def __str__(self):
        return f"{self.user} / {self.skill}: {self.get_status_display()}"


class RequestStatus(models.TextChoices):
    """The review states shared by career and interest requests."""

    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class CareerRequest(models.Model):
    """A student asking SkillPath to add a career that is missing.

    Requests are never careers: only an administrator can turn an approved
    request into an official Career record (see core/services.py).
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="career_requests",
    )
    career_name = models.CharField(
        max_length=140, db_index=True, help_text="The career the student is looking for."
    )
    description = models.TextField(
        blank=True,
        help_text="Optional: why the student is interested in this career.",
    )
    requested_category = models.ForeignKey(
        MajorCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="career_requests",
        help_text="Optional: the area the student thinks this career belongs to.",
    )
    status = models.CharField(
        max_length=10,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
        db_index=True,
    )
    admin_note = models.TextField(
        blank=True, help_text="Optional note that the student can read."
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    approved_career = models.ForeignKey(
        Career,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="career_requests",
        help_text="Filled in automatically when an administrator approves this request.",
    )

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "career request"
        verbose_name_plural = "career requests"
        constraints = [
            models.CheckConstraint(
                check=~models.Q(career_name=""),
                name="career_request_name_not_blank",
            )
        ]

    def __str__(self):
        return f"{self.career_name} ({self.get_status_display()})"

    @property
    def is_pending(self):
        return self.status == RequestStatus.PENDING


class InterestRequest(models.Model):
    """A student suggesting an interest statement that is missing.

    An approved request becomes an official Interest, which then appears in
    every student's interest assessment.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interest_requests",
    )
    interest_name = models.CharField(max_length=120, db_index=True)
    explanation = models.TextField(
        blank=True, help_text="Optional: why the student is interested in this topic."
    )
    status = models.CharField(
        max_length=10,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
        db_index=True,
    )
    admin_note = models.TextField(
        blank=True, help_text="Optional note that the student can read."
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    approved_interest = models.ForeignKey(
        Interest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="interest_requests",
        help_text="Filled in automatically when an administrator approves this request.",
    )

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "interest request"
        verbose_name_plural = "interest requests"
        constraints = [
            models.CheckConstraint(
                check=~models.Q(interest_name=""),
                name="interest_request_name_not_blank",
            )
        ]

    def __str__(self):
        return f"{self.interest_name} ({self.get_status_display()})"

    @property
    def is_pending(self):
        return self.status == RequestStatus.PENDING


# ---------------------------------------------------------------------------
# Scenario-based interest quiz
# ---------------------------------------------------------------------------


class QuizArea(models.Model):
    """A broad interest area the quiz can point to, such as technology or arts.

    Each area links to the catalogue categories it represents, so results can
    be turned into real careers, and to interest statements, so the existing
    rule-based matching engine can score careers from the quiz answers.
    """

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    icon = models.CharField(max_length=16, blank=True, help_text="Optional emoji.")
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    categories = models.ManyToManyField(
        MajorCategory, blank=True, related_name="quiz_areas"
    )
    interests = models.ManyToManyField(Interest, blank=True, related_name="quiz_areas")

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class QuizStyle(models.Model):
    """A way of working the quiz can detect (practical, creative, analytical...)."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class QuizQuestion(models.Model):
    """One scenario shown on its own page in the quiz."""

    slug = models.SlugField(max_length=120, unique=True)
    prompt = models.CharField(max_length=220)
    help_text = models.CharField(
        max_length=240, blank=True, help_text="Optional hint under the scenario."
    )
    order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(
        default=True, help_text="Only active questions are shown to students."
    )

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.order}. {self.prompt}"


class QuizOption(models.Model):
    """One answer choice for a scenario."""

    question = models.ForeignKey(
        QuizQuestion, on_delete=models.CASCADE, related_name="options"
    )
    text = models.CharField(max_length=220)
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["order", "id"]
        unique_together = ("question", "order")

    def __str__(self):
        return self.text


class QuizOptionAreaScore(models.Model):
    """How many points an answer choice adds to one interest area (0-5)."""

    option = models.ForeignKey(
        QuizOption, on_delete=models.CASCADE, related_name="area_scores"
    )
    area = models.ForeignKey(
        QuizArea, on_delete=models.CASCADE, related_name="option_scores"
    )
    points = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(5)]
    )

    class Meta:
        unique_together = ("option", "area")
        ordering = ["-points", "area__order"]
        verbose_name = "option area score"
        verbose_name_plural = "option area scores"

    def __str__(self):
        return f"{self.option} / {self.area}: {self.points}"


class QuizOptionStyleScore(models.Model):
    """How many points an answer choice adds to one work style (0-5)."""

    option = models.ForeignKey(
        QuizOption, on_delete=models.CASCADE, related_name="style_scores"
    )
    style = models.ForeignKey(
        QuizStyle, on_delete=models.CASCADE, related_name="option_scores"
    )
    points = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(5)]
    )

    class Meta:
        unique_together = ("option", "style")
        ordering = ["-points", "style__order"]
        verbose_name = "option style score"
        verbose_name_plural = "option style scores"

    def __str__(self):
        return f"{self.option} / {self.style}: {self.points}"


class QuizSession(models.Model):
    """One attempt at the quiz by one student.

    A new session is created for every retake, so earlier results are kept.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_sessions"
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        state = "completed" if self.completed_at else "in progress"
        return f"{self.user} quiz ({state})"

    @property
    def is_complete(self):
        return self.completed_at is not None


class QuizAnswer(models.Model):
    """The option the student chose for one question in one session."""

    session = models.ForeignKey(
        QuizSession, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(
        QuizQuestion, on_delete=models.CASCADE, related_name="answers"
    )
    option = models.ForeignKey(
        QuizOption, on_delete=models.CASCADE, related_name="answers"
    )
    answered_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("session", "question")
        ordering = ["question__order"]

    def __str__(self):
        return f"{self.session.user} / {self.question.order}: {self.option.text}"


class QuizAreaResult(models.Model):
    """The stored score and explanation for one area in one session."""

    session = models.ForeignKey(
        QuizSession, on_delete=models.CASCADE, related_name="area_results"
    )
    area = models.ForeignKey(
        QuizArea, on_delete=models.CASCADE, related_name="results"
    )
    points = models.PositiveSmallIntegerField(default=0)
    max_points = models.PositiveSmallIntegerField(default=0)
    percent = models.PositiveSmallIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    rank = models.PositiveSmallIntegerField(default=1)
    is_primary = models.BooleanField(default=False)
    is_secondary = models.BooleanField(default=False)
    explanation = models.TextField(blank=True)

    class Meta:
        unique_together = ("session", "area")
        ordering = ["rank", "area__name"]

    def __str__(self):
        return f"{self.session.user} / {self.area}: {self.percent}%"
