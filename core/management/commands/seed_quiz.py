"""Load or update the scenario-based interest quiz.

Safe to run more than once: areas, styles, questions and options are matched
by a stable key, so editing the data file and running the command again
updates the quiz instead of duplicating it.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from core.management.commands.quiz_data import (
    QUIZ_AREAS,
    QUIZ_QUESTIONS,
    QUIZ_STYLES,
)
from core.models import (
    Interest,
    MajorCategory,
    QuizArea,
    QuizOption,
    QuizOptionAreaScore,
    QuizOptionStyleScore,
    QuizQuestion,
    QuizStyle,
)


class Command(BaseCommand):
    help = "Create or update the 18-question scenario-based interest quiz."

    @transaction.atomic
    def handle(self, *args, **options):
        missing_categories = set()
        missing_interests = set()

        for data in QUIZ_AREAS:
            area, _created = QuizArea.objects.update_or_create(
                slug=data["slug"],
                defaults={
                    "name": data["name"],
                    "icon": data.get("icon", ""),
                    "description": data.get("description", ""),
                    "order": data.get("order", 1),
                },
            )
            categories = MajorCategory.objects.filter(slug__in=data["categories"])
            interests = Interest.objects.filter(slug__in=data["interests"])
            missing_categories.update(
                set(data["categories"]) - set(categories.values_list("slug", flat=True))
            )
            missing_interests.update(
                set(data["interests"]) - set(interests.values_list("slug", flat=True))
            )
            area.categories.set(categories)
            area.interests.set(interests)

        for data in QUIZ_STYLES:
            QuizStyle.objects.update_or_create(
                slug=data["slug"],
                defaults={
                    "name": data["name"],
                    "description": data.get("description", ""),
                    "order": data.get("order", 1),
                },
            )

        area_by_slug = {area.slug: area for area in QuizArea.objects.all()}
        style_by_slug = {style.slug: style for style in QuizStyle.objects.all()}

        for data in QUIZ_QUESTIONS:
            question, _created = QuizQuestion.objects.update_or_create(
                slug=data["slug"],
                defaults={
                    "prompt": data["prompt"],
                    "help_text": data.get("help_text", ""),
                    "order": data["order"],
                    "is_active": True,
                },
            )

            keep_ids = []
            for index, option_data in enumerate(data["options"], start=1):
                option, _opt_created = QuizOption.objects.update_or_create(
                    question=question,
                    order=index,
                    defaults={"text": option_data["text"]},
                )
                option.area_scores.all().delete()
                option.style_scores.all().delete()

                QuizOptionAreaScore.objects.bulk_create(
                    [
                        QuizOptionAreaScore(
                            option=option,
                            area=area_by_slug[slug],
                            points=points,
                        )
                        for slug, points in option_data.get("areas", {}).items()
                        if slug in area_by_slug
                    ]
                )
                QuizOptionStyleScore.objects.bulk_create(
                    [
                        QuizOptionStyleScore(
                            option=option,
                            style=style_by_slug[slug],
                            points=points,
                        )
                        for slug, points in option_data.get("styles", {}).items()
                        if slug in style_by_slug
                    ]
                )
                keep_ids.append(option.id)

            # Remove options that were deleted from the data file.
            question.options.exclude(id__in=keep_ids).delete()

        active_questions = QuizQuestion.objects.filter(is_active=True).count()
        self.stdout.write(
            self.style.SUCCESS(
                "Quiz ready: "
                f"{QuizArea.objects.count()} areas, "
                f"{QuizStyle.objects.count()} work styles, "
                f"{active_questions} active questions, "
                f"{QuizOption.objects.count()} answer choices."
            )
        )
        if missing_categories:
            self.stdout.write(
                self.style.WARNING(
                    "Categories not found (run import_catalogue first): "
                    + ", ".join(sorted(missing_categories))
                )
            )
        if missing_interests:
            self.stdout.write(
                self.style.WARNING(
                    "Interests not found (run import_catalogue first): "
                    + ", ".join(sorted(missing_interests))
                )
            )
