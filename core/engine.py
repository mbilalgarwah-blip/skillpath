"""The rule-based recommendation engine.

This is deliberately simple, transparent Python - no machine learning and no
generative AI. Every number can be explained to the examiner.

Career match:
    points earned  = sum(interest weight x the student's rating 1-5)
    points possible = sum(interest weight x 5)
    match %        = earned / possible * 100

Skill gap:
    gap = max(0, required level - current level)
"""

import re

from django.db.models import Q

from .models import (
    Career,
    CareerRecommendation,
    RoadmapProgress,
    StudentInterest,
    StudentSkill,
)

MAX_RATING = 5

# Words that are too common to be useful when looking for similar careers.
STOP_WORDS = {
    "and", "the", "for", "with", "of", "in", "on", "at", "to", "a", "an",
    "my", "your", "our", "career", "job", "role", "work",
}


def student_ratings(user):
    """Return {interest_id: rating} for one student."""
    return {
        answer.interest_id: answer.rating
        for answer in StudentInterest.objects.filter(user=user)
    }


def score_career(career, ratings):
    """Score one career against the student's ratings.

    ``score`` is None when the career has no interest links yet. In that case
    there is not enough information for an honest percentage, so the pages
    show a clear message instead of inventing a number.
    """
    links = list(career.interest_links.all())
    earned = 0
    possible = 0
    matches = []

    for link in links:
        rating = ratings.get(link.interest_id, 0)
        earned += link.weight * rating
        possible += link.weight * MAX_RATING
        if rating >= 4:
            matches.append((link.weight * rating, link.interest.name, rating))

    score = round(earned / possible * 100) if possible else None
    matches.sort(reverse=True)
    return {
        "career": career,
        "score": score,
        "matches": matches,
        "has_data": possible > 0,
    }


def recommend_careers(user, careers=None):
    """Score every career and return them best-first.

    If the student picked major categories, only careers in those categories
    are considered.
    """
    ratings = student_ratings(user)
    if careers is None:
        careers = career_queryset()
    results = [score_career(career, ratings) for career in careers]
    # Careers without interest data go last and never get a fake percentage.
    results.sort(
        key=lambda item: (
            item["score"] is None,
            -(item["score"] or 0),
            item["career"].title,
        )
    )
    return results


def career_queryset():
    """All careers with the data the engine needs pre-loaded."""
    return Career.objects.prefetch_related("interest_links__interest", "fields")


def explain(result):
    """Turn a scored result into a short human explanation."""
    if result["score"] is None:
        return (
            "This career has no interest mapping yet, so no match percentage is "
            "shown. An administrator can link interests to it in the admin panel."
        )
    if not result["matches"]:
        return (
            "No strong interest match yet. Rate the statements that describe you "
            "with 4 or 5 to improve this result."
        )
    parts = [f"{name} ({rating}/5)" for _points, name, rating in result["matches"][:3]]
    return "Matched because you rated " + ", ".join(parts) + "."


def save_recommendations(user, results):
    """Replace the student's saved recommendations with a new ranking.

    Careers without a computable score are skipped, because storing a 0 would
    look like a real (and very bad) match.
    """
    CareerRecommendation.objects.filter(user=user).delete()
    CareerRecommendation.objects.bulk_create(
        [
            CareerRecommendation(
                user=user,
                career=result["career"],
                score=result["score"],
                explanation=explain(result),
            )
            for result in results
            if result["score"] is not None
        ]
    )


def similar_careers(name, category=None, limit=6):
    """Return existing careers related to a career name the student typed.

    Only real catalogue data is used: matching words in the title, summary,
    description, career-field names and skill names, then a fallback to the
    chosen category. Nothing is invented, and the result may be empty.
    """
    words = [
        word
        for word in re.split(r"[^a-z0-9]+", name.lower())
        if len(word) >= 3 and word not in STOP_WORDS
    ]

    careers = Career.objects.prefetch_related("fields__major_category")
    matches = []

    if words:
        query = Q()
        for word in words:
            query |= (
                Q(title__icontains=word)
                | Q(summary__icontains=word)
                | Q(description__icontains=word)
                | Q(fields__name__icontains=word)
                | Q(skill_links__skill__name__icontains=word)
            )
        matches = list(careers.filter(query).distinct()[:limit])

    if len(matches) < limit:
        fallback = careers
        if category is not None:
            fallback = fallback.filter(fields__major_category=category)
        else:
            fallback = fallback.none()
        for career in fallback.distinct():
            if career not in matches:
                matches.append(career)
            if len(matches) >= limit:
                break

    return matches[:limit]


def skill_gaps(user, career):
    """Compare the student's skill levels with the career's target levels."""
    current = {
        row.skill_id: row.current_level
        for row in StudentSkill.objects.filter(user=user)
    }
    rows = []
    for link in career.skill_links.select_related("skill").order_by("priority"):
        level = current.get(link.skill_id, 0)
        rows.append(
            {
                "skill": link.skill,
                "required": link.required_level,
                "current": level,
                "gap": max(0, link.required_level - level),
                "priority": link.priority,
                "note": link.note,
            }
        )
    return rows


def build_roadmap(user, career):
    """Ordered learning steps for every skill the student has not reached yet."""
    progress = {
        row.skill_id: row.status
        for row in RoadmapProgress.objects.filter(user=user, career=career)
    }
    steps = []
    for row in skill_gaps(user, career):
        if row["gap"] == 0:
            continue
        steps.append(
            {
                **row,
                "step": len(steps) + 1,
                "status": progress.get(row["skill"].id, RoadmapProgress.NOT_STARTED),
                "reason": _reason(row),
            }
        )
    return steps


def _reason(row):
    if row["current"] == 0:
        opening = "Start from the basics: you rated this 0/100."
    else:
        opening = (
            f"You are at {row['current']}/100 and the target is "
            f"{row['required']}/100, a gap of {row['gap']} points."
        )
    if row["note"]:
        return f"{opening} {row['note']}"
    return opening
