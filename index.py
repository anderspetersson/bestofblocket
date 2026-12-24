"""Cloudflare Workers entrypoint for Bestofblocket.

Wraps the existing Django WSGI application with django-cf's DjangoCF
adapter, which sets DJANGO_ALLOW_ASYNC_UNSAFE and bridges Workers
requests to WSGI. Set the settings module before importing wsgi so
bestofblocket.conf.wsgi's setdefault does not fall back to production.
"""

import os

from django.core.wsgi import get_wsgi_application
from workers import WorkerEntrypoint, wsgi

# your Django settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bestofblocket.conf.settings.workers")
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "1")

application = get_wsgi_application()


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await wsgi.fetch(application, request, self.env)
