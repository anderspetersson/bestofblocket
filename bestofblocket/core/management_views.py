"""Management endpoints for the Workers deployment.

These replace `django-admin migrate` / `createsuperuser`, which cannot
run against the D1 binding from a local shell. Both endpoints require
POST, and the admin-creation endpoint additionally requires a one-time
setup token stored as the WORKERS_SETUP_TOKEN secret (set with
`wrangler secret put`, removed after the first admin is created).
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.core.management import call_command
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST


def _is_superuser(user):
    return user.is_authenticated and user.is_superuser


@require_POST
@user_passes_test(_is_superuser)
def run_migrations_view(request):
    try:
        call_command("migrate", interactive=False)
        return JsonResponse({"status": "success", "message": "Migrations applied."})
    except Exception as exc:  # noqa: BLE001 - surfaced to the caller
        return JsonResponse({"status": "error", "message": str(exc)}, status=500)


@csrf_exempt
@require_POST
def create_admin_view(request):
    expected_token = os.environ.get("WORKERS_SETUP_TOKEN")
    if not expected_token or request.headers.get("X-Setup-Token") != expected_token:
        return JsonResponse(
            {"status": "error", "message": "Invalid setup token."}, status=403
        )
    username = request.POST.get("username", "admin")
    email = request.POST.get("email", "")
    password = request.POST.get("password", "")
    if not password:
        return JsonResponse(
            {"status": "error", "message": "Password is required."}, status=400
        )
    User = get_user_model()
    if User.objects.filter(username=username).exists():
        return JsonResponse(
            {"status": "info", "message": f"Admin user '{username}' already exists."}
        )
    User.objects.create_superuser(username, email, password)
    return JsonResponse(
        {"status": "success", "message": f"Admin user '{username}' created."}
    )
