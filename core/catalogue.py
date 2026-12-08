"""Import structured catalogue data into the existing SkillPath models.

The data lives in ``core/management/commands/catalogue_data/`` as plain Python
so the category -> field -> career hierarchy stays readable. Importing is safe
to repeat: records are matched case-insensitively by name, existing careers are
never overwritten, and only missing links are created.
"""

from django.db import transaction
from django.db.models import Max
from django.utils.text import slugify

from .models import (
    Career,
    CareerField,
    CareerInterest,
    CareerSkill,
    Interest,
    MajorCategory,
    Skill,
)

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


def field_tasks(field, skills):
    """Typical responsibilities shared by the careers in one field."""
    tools_used = ", ".join(skills[:3])
    return (
        f"- Apply {tools_used} in day-to-day work\n"
        f"- Collaborate with colleagues and clients on {field.name.lower()} projects\n"
        "- Keep records, follow professional standards and update skills regularly"
    )


def _get_or_create_interest(name, cache, stats, question=None, description=""):
    key = name.casefold()
    if key in cache:
        return cache[key]

    interest = Interest.objects.filter(name__iexact=name).first()
    if interest is None:
        interest = Interest.objects.create(
            name=name,
            slug=unique_slug(Interest, name),
            question=question or f"I am interested in {name.lower()}.",
            description=description or f"Interest in {name.lower()}.",
        )
        stats["interests_added"] += 1
    cache[key] = interest
    return interest


def _category(data, stats):
    category = MajorCategory.objects.filter(name__iexact=data["name"]).first()
    if category is None and data.get("renamed_from"):
        category = MajorCategory.objects.filter(
            name__iexact=data["renamed_from"]
        ).first()
        if category is not None:
            category.name = data["name"]
            category.slug = unique_slug(MajorCategory, data["name"])
            stats["categories_renamed"] += 1

    if category is None:
        category = MajorCategory(
            name=data["name"],
            slug=unique_slug(MajorCategory, data["name"]),
        )
        stats["categories_added"] += 1

    if data.get("description"):
        category.description = data["description"]
    if data.get("icon"):
        category.icon = data["icon"]
    category.save()
    return category


def _field(data, category, stats):
    field = CareerField.objects.filter(name__iexact=data["name"]).first()
    if field is None:
        field = CareerField.objects.create(
            name=data["name"],
            slug=unique_slug(CareerField, data["name"]),
            major_category=category,
        )
        stats["fields_added"] += 1
    return field


def _skill(name, stats):
    skill = Skill.objects.filter(name__iexact=name).first()
    if skill is None:
        skill = Skill.objects.create(
            name=name,
            slug=unique_slug(Skill, name),
            description=f"Used in {name.lower()} work.",
        )
        stats["skills_added"] += 1
    return skill


@transaction.atomic
def import_catalogue(categories, new_interests=()):
    """Create missing catalogue records and return a summary of what changed."""
    stats = {
        "categories_added": 0,
        "categories_renamed": 0,
        "fields_added": 0,
        "careers_added": 0,
        "careers_linked": 0,
        "skills_added": 0,
        "interests_added": 0,
    }
    interest_cache = {}

    for name, question, description in new_interests:
        _get_or_create_interest(
            name, interest_cache, stats, question=question, description=description
        )

    for category_data in categories:
        category = _category(category_data, stats)

        for field_data in category_data["fields"]:
            field = _field(field_data, category, stats)

            field_skills = [_skill(name, stats) for name in field_data.get("skills", [])]
            field_interests = [
                (_get_or_create_interest(name, interest_cache, stats), weight)
                for name, weight in field_data.get("interests", [])
            ]

            for title, blurb in field_data.get("careers", []):
                title = " ".join(title.split())
                career = Career.objects.filter(title__iexact=title).first()
                if career is None:
                    career = Career.objects.create(
                        title=title,
                        slug=unique_slug(Career, title),
                        summary=blurb[:240],
                        description=(
                            f"{blurb}\n\nThis role belongs to the {field.name} field "
                            f"in {category.name}."
                        ),
                        typical_tasks=field_tasks(field, [s.name for s in field_skills]),
                        tools=field_data.get("tools", ""),
                        education=field_data.get("education", ""),
                    )
                    stats["careers_added"] += 1
                else:
                    stats["careers_linked"] += 1

                # A career can sit in more than one field; this keeps it valid.
                career.fields.add(field)

                for interest, weight in field_interests:
                    CareerInterest.objects.get_or_create(
                        career=career,
                        interest=interest,
                        defaults={"weight": weight},
                    )

                priority = (
                    career.skill_links.aggregate(highest=Max("priority"))["highest"]
                    or 0
                ) + 1
                for skill in field_skills:
                    _link, created = CareerSkill.objects.get_or_create(
                        career=career,
                        skill=skill,
                        defaults={
                            "required_level": DEFAULT_REQUIRED_LEVEL,
                            "priority": priority,
                        },
                    )
                    if created:
                        priority += 1

    return stats
