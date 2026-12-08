"""ASGI entry point (not required for the demo, kept for completeness)."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "skillpath.settings")

application = get_asgi_application()
