#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$BASH_SOURCE")/.." && pwd)"
MODE="--preview"
if [[ "$#" -gt 0 ]]; then MODE="$1"; fi

if [[ -z "$(printenv OPENAPPLYBOT_API_BASE || true)" ]]; then
  echo "Set OPENAPPLYBOT_API_BASE to the deployed HTTPS Worker URL first." >&2
  exit 2
fi

case "$MODE" in
  --preview)
    BRANCH="ai-agent-preview"
    ;;
  --production)
    if [[ "$(printenv OPENAPPLYBOT_CONFIRM_PRODUCTION || true)" != "YES" ]]; then
      echo "Production cutover is guarded. Set OPENAPPLYBOT_CONFIRM_PRODUCTION=YES to continue." >&2
      exit 2
    fi
    BRANCH="main"
    ;;
  *)
    echo "Usage: $0 [--preview|--production]" >&2
    exit 2
    ;;
esac

python3 "$ROOT/site/minimal/build.py"

cd "$ROOT"
npx wrangler@4 pages deploy "$ROOT/site/minimal/dist" \
  --project-name openapplybot \
  --branch "$BRANCH"
