"""Cloudflare Workers entrypoint for Bestofblocket.

Wraps the existing Django WSGI application with django-cf's DjangoCF
adapter, which sets DJANGO_ALLOW_ASYNC_UNSAFE and bridges Workers
requests to WSGI. Set the settings module before importing wsgi so
bestofblocket.conf.wsgi's setdefault does not fall back to production.
"""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bestofblocket.conf.settings.workers")

from django_cf import DjangoCF
from workers import WorkerEntrypoint

from bestofblocket.conf.wsgi import application


class Default(DjangoCF, WorkerEntrypoint):
    def get_app(self):
        return application
