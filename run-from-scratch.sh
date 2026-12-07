#!/usr/bin/env bash
# Destructive LOCAL job-catalog reset. Never touches remote services or user waitlists.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
root="$PWD"
state="$HOME/.local/share/openapplybot"
umask 077
yes=0
for arg in "$@"; do
  case "$arg" in
    --yes) yes=1 ;;
    -h|--help) echo "Usage: bash run-from-scratch.sh [--yes]"; echo "Environment: OPENAPPLY_WORKERS=4 OPENAPPLY_TIMEOUT=900 WORKDAY_FETCH_DETAILS=1 OPENAPPLY_PREVIEW_PORT=8123"; exit 0 ;;
    *) echo "Unknown argument: $arg" >&2; exit 2 ;;
  esac
done
[[ -f "$root/scripts/scrape_static.py" && -f "$root/backend/app/scrapers/manifest.json" && -f "$root/site/build.py" ]] || { echo "Run inside OpenApplyBot/jobs." >&2; exit 1; }
branch="$(git branch --show-current)"
[[ "$branch" == fix/guest-workspace-private-waitlist || "$branch" == main ]] || { echo "Unexpected branch: $branch" >&2; exit 1; }
workers="${OPENAPPLY_WORKERS:-4}"
timeout="${OPENAPPLY_TIMEOUT:-900}"
port="${OPENAPPLY_PREVIEW_PORT:-8123}"
[[ "$workers" =~ ^[1-8]$ && "$timeout" =~ ^[0-9]{2,4}$ && "$port" =~ ^[0-9]{1,5}$ ]] || { echo "Invalid workers, timeout or port" >&2; exit 2; }
(( 10#$timeout >= 10 && 10#$timeout <= 1800 && 10#$port >= 1024 && 10#$port <= 65535 )) || { echo "Timeout/port out of range" >&2; exit 2; }
mkdir -p "$state/logs"
exec 9>"$state/operator.lock"
flock -n 9 || { echo "Another OpenApplyBot operator command is running; stop it first." >&2; exit 1; }
# Verify the preview port before deleting anything.
python3 - "$port" <<'PY'
import socket, sys
with socket.socket() as s:
    try:
        s.bind(("127.0.0.1", int(sys.argv[1])))
    except OSError as exc:
        raise SystemExit(f"Preview port is unavailable: {exc}. Stop the previous preview first.")
PY
shopt -s nullglob
db_files=("$state/jobs.sqlite3" "$state/jobs.sqlite3-wal" "$state/jobs.sqlite3-shm" "$state/jobs.sqlite3-journal"
  "$state"/jobs-fresh-*.sqlite3 "$state"/jobs-fresh-*.sqlite3-wal "$state"/jobs-fresh-*.sqlite3-shm "$state"/jobs-fresh-*.sqlite3-journal
  "$state"/jobs.sqlite3.before-rollover-*
  "$root/backend/jobs.db" "$root/backend/jobs.db-wal" "$root/backend/jobs.db-shm" "$root/backend/jobs.db-journal"
  "$root/test.db" "$root/test.db-wal" "$root/test.db-shm" "$root/test.db-journal")
generated=("$root/data/active" "$root/site/dist" "$root"/site/.build-* "$root/site/test-artifacts")
echo "Branch: $branch"
echo "This permanently deletes local job databases (including rollover copies) and generated snapshots/builds:"
printf '  %s\n' "${db_files[@]}" "${generated[@]}"
echo "Tracked seed files, repository history, source permissions, company icons, credentials and Cloudflare D1 waitlist are NOT deleted."
echo "No Git push or deployment will occur."
if (( ! yes )); then
  read -r -p "Type RESET to continue: " answer
  [[ "$answer" == RESET ]] || { echo "Cancelled."; exit 0; }
fi
# Prepare dependencies before deleting the catalog.
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
py="$root/.venv/bin/python"
"$py" -m pip install -r backend/requirements.txt -r site/requirements.txt
log="$state/logs/reset-$(date -u +%Y%m%dT%H%M%SZ)-$$.log"
exec > >(tee -a "$log") 2>&1
trap 'echo "[ERROR] Stopped at line $LINENO; inspect $log. No deployment was performed." >&2' ERR
rm -f -- "${db_files[@]}"
rm -rf -- "${generated[@]}"
# Only the new database is used. --fresh explicitly disables recovering Git seed records.
echo "[1/5] Fresh full scrape"
WORKDAY_FETCH_DETAILS="${WORKDAY_FETCH_DETAILS:-1}" WORKDAY_DETAIL_WORKERS="${WORKDAY_DETAIL_WORKERS:-3}" \
  "$py" scripts/scrape_static.py --fresh --db "$state/jobs.sqlite3" --workers "$workers" --timeout "$timeout" --retries 2
echo "[2/5] Verify fresh active snapshot and capacity"
[[ -s data/active/manifest.json && -s data/active/verified-job-details.json ]]
"$py" scripts/history.py --check --max-jobs "${OPENAPPLY_MAX_JOBS:-1000000}" --max-bytes "${OPENAPPLY_MAX_BYTES:-2000000000}"
echo "[3/5] Cache missing company icons"
"$py" scripts/cache_company_icons.py --limit 500
echo "[4/5] Build and validate"
OPENAPPLY_SOCIAL_MODE=shared "$py" site/build.py
"$py" scripts/seo_audit.py
"$py" scripts/deploy_preflight.py
echo "[5/5] Local preview: http://127.0.0.1:$port/jobs/"
echo "Log: $log"
echo "Press Ctrl+C to stop the local server. No production deployment."
flock -u 9
exec "$py" -m http.server "$port" --bind 127.0.0.1 --directory site/dist
