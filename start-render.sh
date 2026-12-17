#!/bin/sh
set -eu

if [ "${RENDER_MIGRATE_ON_START:-false}" = "true" ]; then
    python manage.py migrate --noinput
fi

if [ -n "${DJANGO_SUPERUSER_EMAIL:-}" ]; then
    python manage.py bootstrap_superuser
    unset DJANGO_SUPERUSER_EMAIL DJANGO_SUPERUSER_FULL_NAME DJANGO_SUPERUSER_PASSWORD
fi

python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 2 --timeout 120 --access-logfile -
