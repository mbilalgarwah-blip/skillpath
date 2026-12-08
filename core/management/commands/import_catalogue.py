"""Populate SkillPath with the expanded career catalogue.

Usage:
    python manage.py import_catalogue

Safe to run more than once: existing categories, fields, careers, skills and
interests are reused, so no duplicates are created and existing records keep
their content.
"""

from django.core.management.base import BaseCommand

from core.catalogue import import_catalogue
from core.models import Career, CareerField, MajorCategory, Interest, Skill

from .catalogue_data import CATEGORIES, NEW_INTERESTS


class Command(BaseCommand):
    help = "Load or refresh the expanded career catalogue (25 categories, 500+ careers)."

    def handle(self, *args, **options):
        stats = import_catalogue(CATEGORIES, NEW_INTERESTS)

        self.stdout.write(
            self.style.SUCCESS(
                "Catalogue import complete:\n"
                f"  Categories added: {stats['categories_added']} "
                f"(renamed {stats['categories_renamed']})\n"
                f"  Fields added:     {stats['fields_added']}\n"
                f"  Careers added:    {stats['careers_added']}\n"
                f"  Careers linked:   {stats['careers_linked']} already existed\n"
                f"  Skills added:     {stats['skills_added']}\n"
                f"  Interests added:  {stats['interests_added']}"
            )
        )
        self.stdout.write(
            f"Totals now: {MajorCategory.objects.count()} categories, "
            f"{CareerField.objects.count()} fields, {Career.objects.count()} careers, "
            f"{Skill.objects.count()} skills, {Interest.objects.count()} interests."
        )
