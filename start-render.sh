#!/bin/sh
set -eu

if [ "${RENDER_MIGRATE_ON_START:-false}" = "true" ]; then
    python manage.py migrate --noinput
fi

python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 2 --timeout 120 --access-logfile -
