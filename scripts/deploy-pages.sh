#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check=0; skip=0; debug=0; shared=0
while (($#)); do
  case "$1" in
    --check) check=1 ;;
    --skip-caching) skip=1 ;;
    --debug) debug=1 ;;
    --shared-social) shared=1 ;;
    *) echo "Usage: bash scripts/deploy-pages.sh [--check] [--skip-caching] [--debug] [--shared-social]"; exit 2 ;;
  esac
  shift
done
python_bin="${OPENAPPLY_PYTHON:-.venv/bin/python}"
[[ -x "$python_bin" ]] || python_bin=python3
umask 077
state="$HOME/.local/share/openapplybot"
mkdir -p "$state/deploy-logs"
exec 8>"$state/deploy.lock"
flock -n 8 || { echo "Another deployment is running"; exit 1; }
if ((shared)); then OPENAPPLY_SOCIAL_MODE=shared "$python_bin" site/build.py; fi
# Hold a shared checkout-specific lock through validation and upload.
exec 7>site/.dist.lock
flock -s 7
"$python_bin" scripts/deploy_preflight.py
"$python_bin" scripts/seo_audit.py
if ((check)); then exit 0; fi
version="${OPENAPPLY_WRANGLER_VERSION:-4.171.0}"
[[ "$version" =~ ^4\.[0-9]+\.[0-9]+$ ]] || { echo "Specify an explicit Wrangler 4 version"; exit 2; }
board_dir="$(mktemp -d)"
trap 'rm -rf -- "$board_dir"' EXIT
"$python_bin" site/jobs_only.py "$board_dir"
args=(pages deploy "$board_dir" --project-name openapplybot --branch main)
if ((skip)); then args+=(--skip-caching); fi
if ((debug)); then export WRANGLER_LOG=debug; fi
log="$(mktemp "$state/deploy-logs/deploy-XXXXXXXX.log")"
echo "Private Wrangler log: $log (may contain sensitive diagnostic information; do not share unredacted)"
if npx --yes "wrangler@$version" "${args[@]}" 2>&1 | tee "$log"; then
  echo "Wrangler completed successfully. Verify production URLs before submitting IndexNow."
else
  echo "Deployment failed. Existing successful deployment remains separate. Do not repeatedly retry." >&2
  echo "Inspect $log and https://www.cloudflarestatus.com/. For asset-cache failures try --skip-caching once; use --shared-social to reduce optional image assets." >&2
  exit 1
fi
