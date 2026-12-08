"""Page views for the two student journeys.

Path A ("I know my career"): dashboard -> careers -> skill assessment -> gaps -> roadmap
Path B ("Help me discover"): dashboard -> discover -> assessment -> recommendations
                             -> career profile -> skills -> gaps -> roadmap
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .engine import (
    build_roadmap,
    career_queryset,
    recommend_careers,
    similar_careers,
    skill_gaps,
)
from .forms import CareerRequestForm, CustomInterestForm, RegisterForm
from .models import (
    Career,
    CareerField,
    CareerRequest,
    Interest,
    InterestRequest,
    MajorCategory,
    QuizAnswer,
    QuizArea,
    QuizQuestion,
    QuizSession,
    QuizStyle,
    RequestStatus,
    RoadmapProgress,
    StudentInterest,
    StudentSkill,
    profile_for,
)
from .quiz import (
    EXPLORE_LIMIT,
    active_questions,
    area_blocks,
    complete_session,
    first_unanswered_step,
    quiz_style_profile,
    refresh_recommendations,
)

RATING_SCALE = [1, 2, 3, 4, 5]
MAX_CUSTOM_INTERESTS = 5


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(
        request,
        "core/home.html",
        {
            "career_count": Career.objects.count(),
            "category_count": MajorCategory.objects.count(),
            "categories": MajorCategory.objects.all()[:8],
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            profile_for(user)
            login(request, user)
            messages.success(request, "Welcome to SkillPath! Let's find your path.")
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form})


@login_required
def dashboard(request):
    profile = profile_for(request.user)
    career_requests = request.user.career_requests.select_related("approved_career")
    interest_requests = request.user.interest_requests.select_related("approved_interest")
    quiz_session = (
        QuizSession.objects.filter(user=request.user, completed_at__isnull=True)
        .order_by("-started_at")
        .first()
    )
    quiz_total = QuizQuestion.objects.filter(is_active=True).count()
    return render(
        request,
        "core/dashboard.html",
        {
            "profile": profile,
            "selected_career": profile.selected_career,
            "selected_categories": profile.selected_categories.all(),
            "top_recommendations": request.user.recommendations.select_related("career")[:3],
            "answer_count": request.user.interest_answers.count(),
            "total_interests": Interest.objects.count(),
            "quiz_session": quiz_session,
            "quiz_answered": quiz_session.answers.count() if quiz_session else 0,
            "quiz_total": quiz_total,
            "quiz_completed": QuizSession.objects.filter(
                user=request.user, completed_at__isnull=False
            ).exists(),
            "career_requests": career_requests[:3],
            "interest_requests": interest_requests[:3],
            "pending_career_count": career_requests.filter(
                status=RequestStatus.PENDING
            ).count(),
            "pending_interest_count": interest_requests.filter(
                status=RequestStatus.PENDING
            ).count(),
        },
    )


@login_required
def discover(request):
    """Choose major categories, then answer the interest assessment."""
    profile = profile_for(request.user)

    if request.method == "POST":
        chosen = MajorCategory.objects.filter(id__in=request.POST.getlist("categories"))
        if not chosen:
            messages.warning(request, "Select at least one category to continue.")
            return redirect("discover")
        profile.selected_categories.set(chosen)
        messages.success(
            request, "Categories saved. Now rate how much each statement sounds like you."
        )
        return redirect("assessment")

    return render(
        request,
        "core/discover.html",
        {
            "categories": MajorCategory.objects.prefetch_related("fields__careers"),
            "selected_ids": set(profile.selected_categories.values_list("id", flat=True)),
        },
    )


@login_required
def career_list(request):
    """Browse, search and filter the whole catalogue, 24 careers per page."""
    careers = Career.objects.prefetch_related("fields__major_category")
    active_category = None
    active_field = None

    query = request.GET.get("q", "").strip()
    if query:
        careers = careers.filter(
            Q(title__icontains=query) | Q(summary__icontains=query)
        )

    slug = request.GET.get("category", "").strip()
    if slug:
        active_category = get_object_or_404(MajorCategory, slug=slug)
        careers = careers.filter(fields__major_category=active_category).distinct()
        fields = active_category.fields.all()
    else:
        fields = CareerField.objects.select_related("major_category").order_by(
            "major_category__name", "name"
        )

    field_slug = request.GET.get("field", "").strip()
    if field_slug:
        active_field = get_object_or_404(CareerField, slug=field_slug)
        careers = careers.filter(fields=active_field).distinct()

    paginator = Paginator(careers, 24)
    page_obj = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "core/career_list.html",
        {
            "careers": page_obj.object_list,
            "page_obj": page_obj,
            "career_total": paginator.count,
            "query_string": params.urlencode(),
            "categories": MajorCategory.objects.all(),
            "fields": fields,
            "query": query,
            "active_category": active_category,
            "active_field": active_field,
            "selected_career": profile_for(request.user).selected_career,
        },
    )


@login_required
def career_request(request):
    """Ask SkillPath to add a career that is not in the catalogue."""
    profile = profile_for(request.user)
    form = CareerRequestForm(request.POST or None, student=request.user)

    if request.method == "POST":
        typed_name = " ".join(request.POST.get("career_name", "").split())
        existing = (
            Career.objects.filter(title__iexact=typed_name).first()
            if typed_name
            else None
        )
        if existing:
            # Show the existing profile instead of storing a duplicate request.
            messages.info(
                request,
                f"{existing.title} already exists in SkillPath, so there is no need "
                "to request it. Here is its profile.",
            )
            return redirect("career_detail", slug=existing.slug)

    if request.method == "POST" and form.is_valid():
        name = form.cleaned_data["career_name"]

        duplicate = (
            CareerRequest.objects.filter(
                student=request.user, career_name__iexact=name
            )
            .exclude(status=RequestStatus.REJECTED)
            .first()
        )
        if duplicate:
            messages.info(
                request,
                f"You already requested “{duplicate.career_name}”. "
                f"Its status is {duplicate.get_status_display()}.",
            )
            return redirect("my_requests")

        new_request = form.save(commit=False)
        new_request.student = request.user
        new_request.save()
        messages.success(
            request,
            f"Thank you! “{new_request.career_name}” was sent for review. "
            "You can follow its status in My Requests.",
        )
        return redirect("my_requests")

    query = (request.POST.get("career_name") or request.GET.get("q") or "").strip()
    existing_career = Career.objects.filter(title__iexact=query).first() if query else None
    related = (
        similar_careers(query, category=profile.selected_categories.first())
        if query
        else []
    )

    return render(
        request,
        "core/career_request.html",
        {
            "form": form,
            "query": query,
            "existing_career": existing_career,
            "similar_careers": related,
            "my_requests": request.user.career_requests.all()[:5],
        },
    )


@login_required
def my_requests(request):
    """The student's own career and interest requests, with their statuses."""
    career_requests = request.user.career_requests.select_related(
        "requested_category", "approved_career"
    )
    interest_requests = request.user.interest_requests.select_related(
        "approved_interest"
    )
    pending = career_requests.filter(status=RequestStatus.PENDING).count()
    pending += interest_requests.filter(status=RequestStatus.PENDING).count()
    return render(
        request,
        "core/my_requests.html",
        {
            "career_requests": career_requests,
            "interest_requests": interest_requests,
            "pending_count": pending,
        },
    )


@login_required
@require_POST
def interest_request(request):
    """Submit one or more custom interests for administrator review."""
    names = request.POST.getlist("interest_name")
    explanations = request.POST.getlist("interest_explanation")

    entries = []
    invalid = []
    for index, raw_name in enumerate(names):
        if not raw_name.strip():
            continue
        form = CustomInterestForm(
            {
                "interest_name": raw_name,
                "explanation": (
                    explanations[index] if index < len(explanations) else ""
                ),
            }
        )
        if form.is_valid():
            entries.append(form.cleaned_data)
        else:
            invalid.append(raw_name.strip())

    if invalid:
        messages.error(
            request,
            "Please check these interests: " + ", ".join(invalid) + ".",
        )
        return redirect("assessment")
    if not entries:
        messages.warning(request, "Type at least one interest before submitting.")
        return redirect("assessment")
    if len(entries) > MAX_CUSTOM_INTERESTS:
        messages.error(
            request,
            f"Please submit at most {MAX_CUSTOM_INTERESTS} interests at a time.",
        )
        return redirect("assessment")

    created = []
    already_available = []
    already_requested = []
    seen = set()

    for entry in entries:
        name = entry["interest_name"]
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)

        if Interest.objects.filter(name__iexact=name).exists():
            already_available.append(name)
            continue

        duplicate = (
            InterestRequest.objects.filter(
                student=request.user, interest_name__iexact=name
            )
            .exclude(status=RequestStatus.REJECTED)
            .first()
        )
        if duplicate:
            already_requested.append(
                f"{duplicate.interest_name} ({duplicate.get_status_display()})"
            )
            continue

        InterestRequest.objects.create(
            student=request.user,
            interest_name=name,
            explanation=entry["explanation"],
        )
        created.append(name)

    if created:
        messages.success(
            request,
            "Sent for review: " + ", ".join(created) + ". "
            "You can follow the status on this page.",
        )
    if already_available:
        messages.info(
            request,
            "Already in the assessment: " + ", ".join(already_available) + ".",
        )
    if already_requested:
        messages.info(
            request,
            "Already requested: " + ", ".join(already_requested) + ".",
        )
    return redirect("assessment")


@login_required
def career_detail(request, slug):
    career = get_object_or_404(
        Career.objects.prefetch_related(
            "fields__major_category", "interest_links__interest", "skill_links__skill"
        ),
        slug=slug,
    )
    tasks = [
        line.strip().lstrip("-•").strip()
        for line in career.typical_tasks.splitlines()
        if line.strip()
    ]
    tools = [tool.strip() for tool in career.tools.split(",") if tool.strip()]
    related_careers = (
        Career.objects.filter(fields__in=career.fields.all())
        .exclude(pk=career.pk)
        .prefetch_related("fields__major_category")
        .distinct()[:6]
    )
    return render(
        request,
        "core/career_detail.html",
        {
            "career": career,
            "tasks": tasks,
            "tools": tools,
            "related_careers": related_careers,
            "selected_career": profile_for(request.user).selected_career,
        },
    )


@login_required
@require_POST
def choose_career(request, slug):
    career = get_object_or_404(Career, slug=slug)
    profile = profile_for(request.user)
    profile.selected_career = career
    profile.save()
    messages.success(
        request,
        f"{career.title} is now your selected career. Rate your current skills next.",
    )
    return redirect("skill_assessment")


@login_required
def assessment(request):
    """Introduction to the scenario-based interest quiz."""
    total = QuizQuestion.objects.filter(is_active=True).count()
    session = (
        QuizSession.objects.filter(user=request.user, completed_at__isnull=True)
        .order_by("-started_at")
        .first()
    )
    last_completed = (
        QuizSession.objects.filter(user=request.user, completed_at__isnull=False)
        .order_by("-completed_at")
        .first()
    )

    if request.method == "POST":
        if total == 0:
            messages.error(
                request,
                "The quiz has no questions yet. Please ask the administrator to add them.",
            )
            return redirect("assessment")

        if request.POST.get("action") == "restart":
            QuizSession.objects.filter(
                user=request.user, completed_at__isnull=True
            ).delete()
            session = None

        if session is None:
            session = QuizSession.objects.create(user=request.user)

        questions = list(active_questions())
        step = first_unanswered_step(session, questions)
        return redirect(f"{reverse('quiz')}?step={step}")

    # Interests the student asked for and an administrator approved.
    extra_interests = Interest.objects.filter(
        interest_requests__student=request.user,
        interest_requests__status=RequestStatus.APPROVED,
    ).distinct()
    extra_ratings = {
        row.interest_id: row.rating
        for row in StudentInterest.objects.filter(
            user=request.user, interest__in=extra_interests
        )
    }
    extra_rows = [
        {"interest": interest, "rating": extra_ratings.get(interest.id)}
        for interest in extra_interests
    ]

    return render(
        request,
        "core/assessment.html",
        {
            "question_total": total,
            "area_total": QuizArea.objects.count(),
            "area_list": QuizArea.objects.all(),
            "style_list": QuizStyle.objects.all(),
            "session": session,
            "answered_count": session.answers.count() if session else 0,
            "last_completed": last_completed,
            "extra_rows": extra_rows,
            "scale": RATING_SCALE,
            "interest_requests": request.user.interest_requests.all(),
        },
    )


@login_required
def quiz(request):
    """One scenario at a time, with saved answers and back navigation."""
    questions = list(active_questions())
    total = len(questions)
    if total == 0:
        messages.warning(
            request, "No quiz questions are configured yet. Please try again later."
        )
        return redirect("assessment")

    session = (
        QuizSession.objects.filter(user=request.user, completed_at__isnull=True)
        .order_by("-started_at")
        .first()
    )
    if session is None:
        session = QuizSession.objects.create(user=request.user)

    answers = {
        answer.question_id: answer
        for answer in session.answers.select_related("option")
    }

    def clamp(value):
        try:
            number = int(value)
        except (TypeError, ValueError):
            return 1
        return min(max(number, 1), total)

    step = clamp(request.POST.get("step") or request.GET.get("step") or 1)
    question = questions[step - 1]
    error = None

    if request.method == "POST":
        option_id = request.POST.get("option")
        option = question.options.filter(id=option_id).first() if option_id else None

        if option is None:
            error = "Choose one answer before moving on."
        else:
            answer, _created = QuizAnswer.objects.update_or_create(
                session=session, question=question, defaults={"option": option}
            )
            answers[question.id] = answer

            if step < total:
                return redirect(f"{reverse('quiz')}?step={step + 1}")

            missing = [
                index
                for index, item in enumerate(questions, start=1)
                if item.id not in answers
            ]
            if missing:
                messages.error(
                    request,
                    f"You still have {len(missing)} unanswered question"
                    f"{'s' if len(missing) != 1 else ''}. "
                    f"Please answer question {missing[0]} first.",
                )
                return redirect(f"{reverse('quiz')}?step={missing[0]}")

            complete_session(session)
            messages.success(
                request, "Thank you! Here is your interest profile and career matches."
            )
            return redirect("recommendations")

    selected = answers.get(question.id)
    questions_nav = [
        {
            "number": index,
            "answered": item.id in answers,
            "current": index == step,
        }
        for index, item in enumerate(questions, start=1)
    ]

    return render(
        request,
        "core/quiz.html",
        {
            "session": session,
            "question": question,
            "step": step,
            "total": total,
            "percent": round(step / total * 100),
            "selected_id": selected.option_id if selected else None,
            "answered_count": len(answers),
            "questions_nav": questions_nav,
            "is_last": step == total,
            "prev_step": step - 1,
            "error": error,
        },
    )


@login_required
@require_POST
def rate_extra_interests(request):
    """Optional 1-5 ratings for custom interests an administrator approved."""
    extra_interests = Interest.objects.filter(
        interest_requests__student=request.user,
        interest_requests__status=RequestStatus.APPROVED,
    ).distinct()

    saved = 0
    for interest in extra_interests:
        raw = (request.POST.get(f"extra_{interest.id}") or "").strip()
        if raw.isdigit() and 1 <= int(raw) <= 5:
            StudentInterest.objects.update_or_create(
                user=request.user,
                interest=interest,
                defaults={"rating": int(raw)},
            )
            saved += 1

    if saved:
        refresh_recommendations(request.user)
        messages.success(
            request,
            f"Saved {saved} extra interest rating{'s' if saved != 1 else ''}. "
            "They now count towards your career matches.",
        )
    else:
        messages.warning(request, "Rate at least one of your extra interests first.")
    return redirect("assessment")


@login_required
def recommendations(request):
    """The quiz results: areas, fields, careers and the ranked matches."""
    profile = profile_for(request.user)
    session = (
        QuizSession.objects.filter(user=request.user, completed_at__isnull=False)
        .order_by("-completed_at")
        .first()
    )

    if session is None:
        return render(
            request,
            "core/recommendations.html",
            {
                "session": None,
                "question_total": QuizQuestion.objects.filter(is_active=True).count(),
                "selected_career": profile.selected_career,
            },
        )

    results = list(
        session.area_results.select_related("area")
        .prefetch_related("area__categories")
        .order_by("rank")
    )
    primary = [row for row in results if row.is_primary]
    secondary = [row for row in results if row.is_secondary]
    strong = bool(primary)
    explore = results[:EXPLORE_LIMIT] if not strong else []
    shown = (primary + secondary) if strong else explore

    scored_rows = recommend_careers(request.user, career_queryset())
    scored_by_id = {row["career"].id: row for row in scored_rows}
    blocks = area_blocks(shown, scored_by_id)

    recommended_categories = []
    seen_categories = set()
    for block in blocks:
        for category in block["categories"]:
            if category.id not in seen_categories:
                seen_categories.add(category.id)
                recommended_categories.append(category)

    scored_only = [row for row in scored_rows if row["score"] is not None]

    return render(
        request,
        "core/recommendations.html",
        {
            "session": session,
            "area_results": results,
            "primary_results": primary,
            "secondary_results": secondary,
            "explore_results": explore,
            "is_strong": strong,
            "style_rows": quiz_style_profile(session)[:5],
            "area_blocks": blocks,
            "recommended_categories": recommended_categories,
            "top_matches": scored_only[:6],
            "scored_count": len(scored_only),
            "selected_career": profile.selected_career,
        },
    )


@login_required
def skill_assessment(request):
    profile = profile_for(request.user)
    career = profile.selected_career

    if career is None:
        messages.info(request, "Choose a career first, then rate your skills.")
        return redirect("career_list")

    links = list(career.skill_links.select_related("skill").order_by("priority"))
    if not links:
        messages.warning(
            request,
            "This career has no required skills yet. Please ask the administrator to add them.",
        )
        return redirect("career_detail", slug=career.slug)

    current = {
        row.skill_id: row.current_level
        for row in StudentSkill.objects.filter(user=request.user)
    }

    if request.method == "POST":
        levels = {}
        invalid = []
        for link in links:
            raw = request.POST.get(f"skill_{link.skill_id}", "").strip()
            if raw == "":
                levels[link.skill_id] = 0
                continue
            try:
                level = int(raw)
            except ValueError:
                level = None
            if level is None or not 0 <= level <= 100:
                invalid.append(link.skill.name)
            else:
                levels[link.skill_id] = level

        if invalid:
            messages.error(
                request,
                "Use a whole number from 0 to 100 for: " + ", ".join(invalid),
            )
        else:
            for skill_id, level in levels.items():
                StudentSkill.objects.update_or_create(
                    user=request.user, skill_id=skill_id, defaults={"current_level": level}
                )
            messages.success(request, "Skill levels saved. Here is your skill gap analysis.")
            return redirect("skill_gap")

    rows = [{"link": link, "current": current.get(link.skill_id, 0)} for link in links]
    return render(
        request,
        "core/skill_assessment.html",
        {"career": career, "rows": rows},
    )


@login_required
def skill_gap(request):
    profile = profile_for(request.user)
    career = profile.selected_career

    if career is None:
        messages.info(request, "Choose a career first.")
        return redirect("career_list")

    rows = skill_gaps(request.user, career)
    missing = [row for row in rows if row["gap"] > 0]
    average_gap = round(sum(row["gap"] for row in rows) / len(rows)) if rows else 0
    biggest = max(rows, key=lambda row: row["gap"]) if rows else None

    return render(
        request,
        "core/skill_gap.html",
        {
            "career": career,
            "rows": rows,
            "missing": missing,
            "average_gap": average_gap,
            "biggest": biggest,
            "met_count": len(rows) - len(missing),
        },
    )


@login_required
def roadmap(request):
    profile = profile_for(request.user)
    career = profile.selected_career

    if career is None:
        messages.info(request, "Choose a career first.")
        return redirect("career_list")

    steps = build_roadmap(request.user, career)
    completed = sum(1 for step in steps if step["status"] == RoadmapProgress.COMPLETED)
    percent = round(completed / len(steps) * 100) if steps else 0

    return render(
        request,
        "core/roadmap.html",
        {
            "career": career,
            "steps": steps,
            "completed": completed,
            "percent": percent,
            "statuses": RoadmapProgress.STATUS_CHOICES,
        },
    )


@login_required
@require_POST
def update_roadmap_status(request):
    profile = profile_for(request.user)
    career = profile.selected_career

    if career is None:
        messages.info(request, "Choose a career first.")
        return redirect("career_list")

    skill_id = request.POST.get("skill_id")
    status = request.POST.get("status")
    valid_statuses = {choice[0] for choice in RoadmapProgress.STATUS_CHOICES}

    if status not in valid_statuses:
        messages.error(request, "Unknown status.")
        return redirect("roadmap")

    link = career.skill_links.filter(skill_id=skill_id).first()
    if link is None:
        messages.error(request, "That skill is not part of this career roadmap.")
        return redirect("roadmap")

    RoadmapProgress.objects.update_or_create(
        user=request.user,
        career=career,
        skill=link.skill,
        defaults={"status": status},
    )
    return redirect("roadmap")
