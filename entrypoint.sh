#!/usr/bin/env bash
# Runs every time the container starts.
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

# Load the demo catalogue on first start (set SEED_DEMO=0 to skip).
if [ "${SEED_DEMO:-1}" = "1" ]; then
  python manage.py seed_demo
fi

exec gunicorn skillpath.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-3}" \
  --access-logfile -
