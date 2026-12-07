#!/bin/sh
set -eu

: "${DATABASE_URL:?Configura DATABASE_URL}"
python manage.py migrate --noinput
python manage.py cargar_catalogos
python manage.py preparar_coordinacion
python manage.py preparar_cuentas_prueba
python manage.py cargar_portal_demo
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 4 --timeout 60
