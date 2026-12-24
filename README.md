# Bestofblocket

This repo holds the source code for the website [Bestofblocket.se](https://www.bestofblocket.se)

## Tech Stack

* Python
* Django (on Cloudflare Workers via `django-cf`)
* TailwindCSS
* Cloudflare D1 (database)
* Cloudflare R2 (media)
* Github Actions

Deployment is declared in `wrangler.jsonc`; see
[`infra/cloudflare/README.md`](infra/cloudflare/README.md) for
provisioning and first-run setup. Local development still uses
Postgres with `bestofblocket.conf.settings.local`.
