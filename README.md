# Bestofblocket

This repo holds the source code for the website [Bestofblocket.se](https://www.bestofblocket.se)

## Tech Stack

* Python
* Django
* TailwindCSS
* Gunicorn
* Postgresql
* Cloudflare R2
* Kubernetes (kiac — local cluster, see `infra/kiac/README.md`)
* Docker
* Github Actions

## AVIF images

Run `uv run django-admin migrate` with the usual Django settings before
deploying the updated app. New JPEG and static PNG uploads get an AVIF
alternative when it is smaller. The original stays available to browsers
without AVIF support and to API clients.

To process existing ads, run `uv run django-admin backfill_avif` with access
to the configured media storage. This reads the original files and writes
new files under `blocketimages/avif/`. It skips ads that already have an
AVIF copy, so an interrupted run can be resumed. Missing or unreadable
images are reported on stderr. Page requests never run the encoder.
