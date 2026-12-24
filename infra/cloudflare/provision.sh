#!/bin/sh
# One-time provisioning for the Cloudflare deployment declared in
# wrangler.jsonc. Creates the D1 database and R2 bucket, then prints
# the next steps. Re-running is safe: wrangler reports existing resources.
set -eu

cd "$(dirname "$0")/../.."

echo "Creating D1 database 'bestofblocket'..."
npx --yes wrangler d1 create bestofblocket

echo "Creating R2 bucket 'bestofblocket-media'..."
npx --yes wrangler r2 bucket create bestofblocket-media

cat <<'EOF'

Next steps:
  1. Paste the printed database_id into wrangler.jsonc (d1_databases).
  2. npx wrangler secret put DJANGO_SECRET_KEY
  3. npx wrangler secret put WORKERS_SETUP_TOKEN
  4. npx wrangler deploy
  5. Create the first admin and run migrations via the management
     endpoints documented in infra/cloudflare/README.md.
EOF
