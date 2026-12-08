"""Scoring for the scenario-based interest quiz.

The quiz is not a personality test and it does not guess. Every answer choice
carries points towards one or more interest areas and work styles. The score
for an area is simply the points the student collected divided by the points
that were available to collect, so the number can always be explained:

    area % = points earned / points possible x 100

The same answers are then turned into ordinary interest ratings, which lets
the existing rule-based career engine keep working unchanged.
"""

from collections import defaultdict

from django.db.models import Count
from django.utils import timezone

from .engine import career_queryset, explain, recommend_careers, save_recommendations
from .models import (
    Career,
    CareerField,
    Interest,
    QuizArea,
    QuizAreaResult,
    QuizQuestion,
    QuizStyle,
    StudentInterest,
)

# A result is only called "primary" when the answers really point there.
STRONG_MATCH_MIN = 50
PRIMARY_MIN_PERCENT = 50
PRIMARY_GAP = 12
SECONDARY_MIN_PERCENT = 35
SECONDARY_GAP = 25
MAX_PRIMARY = 3
MAX_SECONDARY = 3
EXPLORE_LIMIT = 4
MIN_AREA_POINTS = 3
CAREER_FIT_MIN = 25


def active_questions():
    """All questions the student should see, with everything scoring needs."""
    return (
        QuizQuestion.objects.filter(is_active=True)
        .prefetch_related(
            "options__area_scores__area",
            "options__style_scores__style",
        )
        .order_by("order", "id")
    )


def first_unanswered_step(session, questions):
    """1-based number of the first question this session has not answered."""
    answered = set(session.answers.values_list("question_id", flat=True))
    for index, question in enumerate(questions, start=1):
        if question.id not in answered:
            return index
    return len(questions) if questions else 1


def _question_maxima(question):
    """Best points available per area and style in one question."""
    area_max = defaultdict(int)
    style_max = defaultdict(int)
    for option in question.options.all():
        for score in option.area_scores.all():
            area_max[score.area_id] = max(area_max[score.area_id], score.points)
        for score in option.style_scores.all():
            style_max[score.style_id] = max(style_max[score.style_id], score.points)
    return area_max, style_max


def _area_explanation(area, percent, evidence):
    if not evidence:
        return f"Your answers did not point towards {area.name}."
    choices = " and ".join(f"“{text}”" for _points, text in evidence)
    if percent >= STRONG_MATCH_MIN:
        return f"You chose {choices}. Those choices point towards {area.name}."
    return f"You sometimes chose {choices}, which touches {area.name}."


def _label_rows(rows):
    """Mark primary and secondary areas without forcing a single winner."""
    for row in rows:
        row["is_primary"] = False
        row["is_secondary"] = False

    if not rows or rows[0]["percent"] < STRONG_MATCH_MIN:
        return

    top = rows[0]["percent"]
    primary_threshold = max(PRIMARY_MIN_PERCENT, top - PRIMARY_GAP)
    primary = [row for row in rows if row["percent"] >= primary_threshold][:MAX_PRIMARY]
    for row in primary:
        row["is_primary"] = True

    secondary_threshold = max(SECONDARY_MIN_PERCENT, top - SECONDARY_GAP)
    secondary = [
        row
        for row in rows
        if not row["is_primary"] and row["percent"] >= secondary_threshold
    ][:MAX_SECONDARY]
    for row in secondary:
        row["is_secondary"] = True


def score_answers(session):
    """Return (area rows, style rows) calculated only from saved answers.

    Areas and styles the student never met are left out entirely, so no
    percentage is invented.
    """
    answers = list(
        session.answers.select_related("question", "option").prefetch_related(
            "question__options__area_scores",
            "question__options__style_scores",
            "option__area_scores__area",
            "option__style_scores__style",
        )
    )
    areas = {
        area.id: area
        for area in QuizArea.objects.prefetch_related("categories", "interests")
    }
    styles = {style.id: style for style in QuizStyle.objects.all()}

    area_points = defaultdict(int)
    area_possible = defaultdict(int)
    area_evidence = defaultdict(list)
    style_points = defaultdict(int)
    style_possible = defaultdict(int)

    for answer in answers:
        question_area_max, question_style_max = _question_maxima(answer.question)
        for area_id, maximum in question_area_max.items():
            area_possible[area_id] += maximum
        for style_id, maximum in question_style_max.items():
            style_possible[style_id] += maximum

        for score in answer.option.area_scores.all():
            area_points[score.area_id] += score.points
            if score.points:
                area_evidence[score.area_id].append((score.points, answer.option.text))
        for score in answer.option.style_scores.all():
            style_points[score.style_id] += score.points

    area_rows = []
    for area_id, possible in area_possible.items():
        area = areas.get(area_id)
        if area is None or possible < MIN_AREA_POINTS:
            continue
        points = area_points.get(area_id, 0)
        percent = round(points / possible * 100)
        evidence = sorted(area_evidence.get(area_id, []), reverse=True)[:2]
        area_rows.append(
            {
                "area": area,
                "points": points,
                "possible": possible,
                "percent": percent,
                "explanation": _area_explanation(area, percent, evidence),
            }
        )

    area_rows.sort(
        key=lambda row: (
            -row["percent"],
            -row["points"],
            row["area"].order,
            row["area"].name,
        )
    )
    for index, row in enumerate(area_rows, start=1):
        row["rank"] = index
    _label_rows(area_rows)

    style_rows = []
    for style_id, possible in style_possible.items():
        style = styles.get(style_id)
        if style is None or possible < MIN_AREA_POINTS:
            continue
        style_rows.append(
            {
                "style": style,
                "points": style_points.get(style_id, 0),
                "possible": possible,
                "percent": round(style_points.get(style_id, 0) / possible * 100),
            }
        )
    style_rows.sort(key=lambda row: (-row["percent"], row["style"].order))

    return area_rows, style_rows


def save_area_results(session):
    """Store the scored areas for a session (replacing any older run)."""
    area_rows, _style_rows = score_answers(session)
    session.area_results.all().delete()
    QuizAreaResult.objects.bulk_create(
        [
            QuizAreaResult(
                session=session,
                area=row["area"],
                points=row["points"],
                max_points=row["possible"],
                percent=row["percent"],
                rank=row["rank"],
                is_primary=row["is_primary"],
                is_secondary=row["is_secondary"],
                explanation=row["explanation"],
            )
            for row in area_rows
        ]
    )
    return area_rows


def apply_to_interests(session):
    """Turn area scores into ordinary interest ratings for the career engine.

    A 100% area becomes a 5/5 interest, 50% becomes 3/5, and so on. Only
    interests linked to a quiz area are replaced; the student's own custom
    interest ratings are left alone.
    """
    mapped_ids = set(
        Interest.objects.filter(quiz_areas__isnull=False)
        .values_list("id", flat=True)
        .distinct()
    )
    StudentInterest.objects.filter(
        user=session.user, interest_id__in=mapped_ids
    ).delete()

    best = {}
    for result in session.area_results.prefetch_related("area__interests"):
        if not result.max_points:
            continue
        rating = min(5, max(1, 1 + round(result.percent * 4 / 100)))
        for interest in result.area.interests.all():
            best[interest.id] = max(best.get(interest.id, 1), rating)

    StudentInterest.objects.bulk_create(
        [
            StudentInterest(user=session.user, interest_id=interest_id, rating=rating)
            for interest_id, rating in best.items()
        ]
    )


def refresh_recommendations(user):
    """Re-run the existing rule-based engine and save its ranking."""
    save_recommendations(user, recommend_careers(user, career_queryset()))


def complete_session(session):
    """Score a finished session, update interests and save career matches."""
    if session.completed_at is not None:
        return list(session.area_results.all())
    session.completed_at = timezone.now()
    session.save(update_fields=["completed_at"])
    rows = save_area_results(session)
    apply_to_interests(session)
    refresh_recommendations(session.user)
    return rows


def quiz_style_profile(session):
    """Work-style percentages for a session, best first."""
    return score_answers(session)[1]


def area_blocks(results, scored_by_id, limit=3):
    """Build the career suggestions shown under each interest area.

    ``scored_by_id`` is the output of the existing engine, keyed by career id,
    so no percentage is recalculated or invented here.
    """
    blocks = []
    for result in results:
        area = result.area
        categories = list(area.categories.all())
        if not categories:
            blocks.append(
                {
                    "result": result,
                    "area": area,
                    "categories": [],
                    "fields": [],
                    "careers": [],
                }
            )
            continue

        careers = (
            Career.objects.filter(fields__major_category__in=categories)
            .distinct()
            .prefetch_related("fields__major_category")
        )
        items = []
        for career in careers:
            scored = scored_by_id.get(career.id)
            if not scored or scored["score"] is None:
                continue
            items.append(
                {
                    "career": career,
                    "score": scored["score"],
                    "why": explain(scored),
                }
            )
        items.sort(key=lambda item: (-item["score"], item["career"].title))

        strong = [item for item in items if item["score"] >= CAREER_FIT_MIN][:limit]
        chosen = strong or items[:limit]

        fields = (
            CareerField.objects.filter(
                major_category__in=categories, careers__isnull=False
            )
            .annotate(career_total=Count("careers", distinct=True))
            .order_by("-career_total", "name")[:6]
        )
        blocks.append(
            {
                "result": result,
                "area": area,
                "categories": categories,
                "fields": fields,
                "careers": chosen,
            }
        )
    return blocks
