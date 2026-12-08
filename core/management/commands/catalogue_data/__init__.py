"""Structured catalogue data used by ``manage.py import_catalogue``.

Each part is a list of categories in the requested order. Keeping the data in
separate modules makes it easy to read, edit and review without touching the
importer itself.
"""

from .new_interests import NEW_INTERESTS
from .part_built_environment import CATEGORIES as PART_BUILT_ENVIRONMENT
from .part_business_law_education import CATEGORIES as PART_BUSINESS_LAW_EDUCATION
from .part_health_engineering import CATEGORIES as PART_HEALTH_ENGINEERING
from .part_media_design_science import CATEGORIES as PART_MEDIA_DESIGN_SCIENCE
from .part_service_sector import CATEGORIES as PART_SERVICE_SECTOR

CATEGORIES = (
    PART_HEALTH_ENGINEERING
    + PART_BUSINESS_LAW_EDUCATION
    + PART_MEDIA_DESIGN_SCIENCE
    + PART_BUILT_ENVIRONMENT
    + PART_SERVICE_SECTOR
)

__all__ = ["CATEGORIES", "NEW_INTERESTS"]
