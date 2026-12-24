# Cloudflare infrastructure

The entire Cloudflare deployment is declared in [`wrangler.jsonc`](../../wrangler.jsonc)
(Worker entrypoint, D1 binding, R2 binding, custom-domain routes, static
assets, and the `collectstatic` build command). This directory only holds
the one-time provisioning steps that cannot be expressed in that file.

## One-time provisioning

Requires a Cloudflare account and `wrangler` (run via `npx wrangler`).

```sh
# 1. Create the D1 database and R2 bucket (idempotent-ish; re-running
#    reports the existing resources). Paste the printed database_id
#    into wrangler.jsonc's d1_databases entry.
./infra/cloudflare/provision.sh

# 2. Secrets (never committed):
#    DJANGO_SECRET_KEY is required by the workers settings.
#    WORKERS_SETUP_TOKEN is only needed once, to create the first
#    admin user (see below); remove it afterwards.
npx wrangler secret put DJANGO_SECRET_KEY
npx wrangler secret put WORKERS_SETUP_TOKEN

# 3. Deploy (builds staticfiles via the wrangler build command):
npx wrangler deploy
```

## First-run setup (against the deployed Worker)

Migrations and admin creation cannot run from a local shell against the
D1 binding, so the Worker exposes two POST-only management endpoints
(see `bestofblocket/core/management_views.py`):

```sh
# Create the first superuser (requires the WORKERS_SETUP_TOKEN secret):
curl -X POST https://www.bestofblocket.se/__create_admin__/ \
  -H "X-Setup-Token: $WORKERS_SETUP_TOKEN" \
  -d "username=admin&email=me@anderspetersson.se&password=<password>"

# Apply migrations (requires an authenticated superuser session):
# log in at /admin/ first, then POST /__run_migrations__/ from a
# browser session, or use curl with the session cookie.
curl -X POST https://www.bestofblocket.se/__run_migrations__/ \
  -H "Cookie: sessionid=<session cookie>"
```

Then delete the setup token secret (Cloudflare dashboard / API) — it is
no longer needed once an admin exists.

## Local development

Local development is unchanged: Postgres + `bestofblocket.conf.settings.local`
(see `.github/workflows/test.yml`). The Workers path is exercised by:

```sh
# Settings import + collectstatic, exactly as the wrangler build does:
WORKERS_CI=1 DJANGO_SETTINGS_MODULE=bestofblocket.conf.settings.workers \
  uv run django-admin collectstatic --noinput

# Local Worker with emulated D1/R2:
npx wrangler dev
```

## What was retired

The GKE deployment (`infra/deployment.yaml`, `infra/routes.yaml`,
`Dockerfile`, Gunicorn/Postgres) is replaced by this Worker. The
`production` and `local` settings remain for reference and local tests;
`workers` is the deployed settings module.
