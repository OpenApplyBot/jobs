#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$BASH_SOURCE")/.." && pwd)"
REPO="OpenApplyBot/jobs"
WORKER="openapplybot-api"
SECRET_NAME="OPENAPPLYBOT_INGEST_TOKEN"

for command in openssl npx gh; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Missing required command: $command" >&2
    exit 2
  }
done

gh auth status >/dev/null
TOKEN="$(openssl rand -hex 32)"
cleanup() { unset TOKEN; }
trap cleanup EXIT

cd "$ROOT/ai-platform/worker"
npm install
npx wrangler whoami >/dev/null
printf '%s' "$TOKEN" | npx wrangler secret put INGEST_TOKEN

printf '%s' "$TOKEN" | gh secret set "$SECRET_NAME" --repo "$REPO"
unset TOKEN

echo "Configured the Worker ingestion secret and GitHub Actions secret."
echo "Worker: $WORKER"
echo "Next: merge the PR, then run Actions > Sync jobs to Cloudflare > Run workflow."
