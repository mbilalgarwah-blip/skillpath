"""Helpers used when an administrator approves a student request.

Keeping this logic outside the admin class means the same rules are used by
the admin panel and by the tests, and it stays easy to explain: a request only
becomes an official record here, after a human has approved it.
"""

from django.utils import timezone
from django.utils.text import slugify

from .models import (
    Career,
    CareerInterest,
    CareerSkill,
    Interest,
    RequestStatus,
)

DEFAULT_INTEREST_WEIGHT = 3
DEFAULT_REQUIRED_LEVEL = 70


def unique_slug(model, value):
    """Return a slug for ``value`` that no other row of ``model`` uses."""
    base = slugify(value)[:140] or "item"
    slug = base
    counter = 2
    while model.objects.filter(slug=slug).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def approve_career_request(
    career_request,
    *,
    field=None,
    summary="",
    description="",
    interests=(),
    skills=(),
):
    """Create (or reuse) the official Career and mark the request approved.

    Reusing an existing title keeps the catalogue free of duplicates when a
    student requested a career that an administrator added in the meantime.
    """
    title = " ".join(career_request.career_name.split())
    career = Career.objects.filter(title__iexact=title).first()

    if career is None:
        career = Career.objects.create(
            title=title,
            slug=unique_slug(Career, title),
            summary=(summary or "").strip()[:240],
            description=(description or career_request.description or "").strip(),
        )
    else:
        changed = False
        if summary and not career.summary:
            career.summary = summary.strip()[:240]
            changed = True
        if description and not career.description:
            career.description = description.strip()
            changed = True
        if changed:
            career.save()

    if field is not None:
        career.fields.add(field)

    for interest in interests:
        CareerInterest.objects.get_or_create(
            career=career,
            interest=interest,
            defaults={"weight": DEFAULT_INTEREST_WEIGHT},
        )

    for priority, skill in enumerate(skills, start=1):
        CareerSkill.objects.get_or_create(
            career=career,
            skill=skill,
            defaults={
                "required_level": DEFAULT_REQUIRED_LEVEL,
                "priority": priority,
            },
        )

    career_request.approved_career = career
    career_request.status = RequestStatus.APPROVED
    career_request.reviewed_at = career_request.reviewed_at or timezone.now()
    career_request.save()
    return career


def approve_interest_request(interest_request):
    """Create (or reuse) the official Interest and mark the request approved."""
    name = " ".join(interest_request.interest_name.split())
    interest = Interest.objects.filter(name__iexact=name).first()

    if interest is None:
        explanation = interest_request.explanation.strip()
        interest = Interest.objects.create(
            name=name,
            slug=unique_slug(Interest, name),
            question=explanation or f"I am interested in {name}.",
            description=explanation,
        )

    interest_request.approved_interest = interest
    interest_request.status = RequestStatus.APPROVED
    interest_request.reviewed_at = interest_request.reviewed_at or timezone.now()
    interest_request.save()
    return interest
