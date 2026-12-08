"""WSGI entry point used by Gunicorn and Docker."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "skillpath.settings")

application = get_wsgi_application()
