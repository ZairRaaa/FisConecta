from hashlib import sha512
from os import environ
from pathlib import Path

import dj_database_url

from .settings import *


DEBUG = False
SECRET_KEY = sha512(environ["DJANGO_SECRET_KEY"].encode()).hexdigest()
ALLOWED_HOSTS = [
    value.strip()
    for value in (
        environ.get("RENDER_EXTERNAL_HOSTNAME", ""),
        *environ.get("DJANGO_ALLOWED_HOSTS", "").split(","),
    )
    if value.strip()
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

DATABASES = {"default": dj_database_url.parse(environ["DATABASE_URL"], conn_health_checks=True)}
INSTALLED_APPS = [*INSTALLED_APPS, "archivos"]
ROOT_URLCONF = "config.production_urls"
MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]
STATIC_ROOT = BASE_DIR / "staticfiles"
FRONTEND_ROOT = Path(environ.get("FRONTEND_ROOT", BASE_DIR / "frontend"))
WHITENOISE_ROOT = FRONTEND_ROOT
STORAGES = {
    "default": {"BACKEND": "archivos.storage.DatabaseStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

MAILERS = {"default": {"BACKEND": "django.core.mail.backends.dummy.EmailBackend"}}
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
