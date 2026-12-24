import os

from .base import *

# Cloudflare Workers (Python) settings.
#
# Database: D1 via django-cf. Media: R2 via django-cf's R2Storage.
# Static files are collected at build time (see wrangler.jsonc "build")
# and served by the Worker's static-assets directory, so STATIC_URL is
# the site root. No filesystem, Postgres, whitenoise, or anymail here.

INSTALLED_APPS: tuple[str, ...] = tuple(
    app for app in INSTALLED_APPS if app != "anymail"
)
MIDDLEWARE: tuple[str, ...] = tuple(
    middleware for middleware in MIDDLEWARE if not middleware.startswith("whitenoise.")
)
MIDDLEWARE = ("django.middleware.security.SecurityMiddleware",) + MIDDLEWARE

try:
    # In the Workers runtime, secrets set with `wrangler secret put` are
    # exposed through `workers.env`. Fall back to os.environ for local
    # builds (collectstatic) and for WORKERS_CI.
    from workers import env as _cf_env

    SECRET_KEY = _cf_env.DJANGO_SECRET_KEY

except (ImportError, AttributeError):
    SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or (
        "workers-ci-insecure-key" if os.getenv("WORKERS_CI") == "1" else ""
    )

DEBUG = False
TEMPLATE_DEBUG = False
ALLOWED_HOSTS = ["*"]
PREPEND_WWW = True

# Workers CI has no sqlite3 module, so collectstatic must run without a
# database engine (same guard as the official django-cf D1 template).
if os.getenv("WORKERS_CI") == "1":
    DATABASES = {}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django_cf.db.backends.d1",
            # Must match the D1 binding name in wrangler.jsonc.
            "CLOUDFLARE_BINDING": "DB",
        }
    }

# The app sends no mail; keep the dummy backend so anymail is never loaded.
EMAIL_BACKEND: str = "django.core.mail.backends.dummy.EmailBackend"

STORAGES = {
    "default": {
        "BACKEND": "django_cf.storage.R2Storage",
        "OPTIONS": {
            # Must match the R2 binding name in wrangler.jsonc.
            "binding": "MEDIA_BUCKET",
            "location": "",
        },
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

MEDIA_URL = os.environ.get("MEDIA_URL", "https://media.bestofblocket.se/")
STATIC_URL = "/"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s %(process)d %(thread)d %(message)s"
        },
    },
    "handlers": {
        "console": {
            "level": "ERROR",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        }
    },
    "loggers": {
        "": {
            "handlers": ["console"],
        }
    },
}
