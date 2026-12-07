#!/usr/bin/env bash
# One-command local preview, never pushes or deploys.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
root="$PWD"
state="$HOME/.local/share/openapplybot"
ui=0; fresh=0; yes=0; expand=1; updated=0
for arg in "$@"; do
 case "$arg" in
  --ui-only) ui=1 ;;
  --fresh) fresh=1 ;;
  --yes) yes=1 ;;
  --skip-expand) expand=0 ;;
  --updated) updated=1 ;;
  -h|--help) echo "Usage: bash run-preview.sh [--ui-only | --fresh [--yes]] [--skip-expand]"; exit 0 ;;
  *) echo "Unknown option: $arg" >&2; exit 2 ;;
 esac
done
if (( ui && fresh )); then echo "Choose --ui-only or --fresh, not both." >&2; exit 2; fi
branch="$(git branch --show-current)"
[[ "$branch" == fix/guest-workspace-private-waitlist || "$branch" == main ]] || { echo "Switch to the preview branch first." >&2; exit 1; }
if (( ! updated )); then
 git pull --ff-only origin "$branch"
 exec bash "$root/run-preview.sh" "$@" --updated
fi
for tool in python3 node npm flock; do command -v "$tool" >/dev/null || { echo "Missing required command: $tool" >&2; exit 1; }; done
umask 077
mkdir -p "$state/logs"
exec 9>"$state/operator.lock"
flock -n 9 || { echo "Another operator is running; stop it first." >&2; exit 1; }
log="$state/logs/preview-$(date -u +%Y%m%dT%H%M%SZ)-$$.log"
exec > >(tee -a "$log") 2>&1
trap 'code=$?; echo "[FAIL] Exit $code at line $LINENO. Log: $log. No deployment."; exit "$code"' ERR
python3 - <<'PY'
import socket
with socket.socket() as s:
    try:s.bind(("127.0.0.1",8123))
    except OSError:raise SystemExit("Port 8123 busy. Stop the previous preview with Ctrl+C.")
PY
workers="${OPENAPPLY_WORKERS:-4}"
timeout="${OPENAPPLY_TIMEOUT:-900}"
[[ "$workers" =~ ^[1-8]$ && "$timeout" =~ ^[0-9]{2,4}$ ]] && ((10#$timeout>=10 && 10#$timeout<=1800)) || { echo "Invalid scraper settings"; exit 2; }
echo "[1/7] Dependencies"
[[ -x .venv/bin/python ]] || python3 -m venv .venv
py="$root/.venv/bin/python"
"$py" -m pip install -r backend/requirements.txt -r site/requirements.txt
if [[ ! -d site/node_modules/playwright || ! -d site/node_modules/@axe-core/playwright ]]; then
 npm install --prefix site --no-save --no-package-lock playwright @axe-core/playwright
fi
npx --prefix site playwright install chromium
echo "[2/7] Code regression checks"
(cd backend && PYTHONPATH=. "$py" -m pytest -q tests/test_connectors.py tests/test_public_feeds.py tests/test_listing_adapters.py)
"$py" -m unittest discover -s site/tests -v
node --input-type=module --check < site/assets/app.js
node site/tests/catalog-worker.cjs
node --test site/tests/waitlist.mjs
echo "[3/7] Employer expansion"
if (( !ui && expand )); then
 "$py" scripts/expand_company_sources.py --activate --workers 4 --timeout 180
else
 echo "Employer expansion skipped."
fi
echo "[4/7] Job refresh"
if (( !ui )); then
 db="$state/jobs.sqlite3"
 args=()
 if (( fresh )); then
  echo "Fresh mode permanently deletes the canonical local jobs database; waitlist is untouched."
  if (( !yes )); then read -r -p "Type RESET to continue: " answer; [[ "$answer" == RESET ]] || exit 0; fi
  rm -f -- "$db" "$db-wal" "$db-shm" "$db-journal"
  args+=(--fresh)
 fi
 WORKDAY_FETCH_DETAILS="${WORKDAY_FETCH_DETAILS:-1}" WORKDAY_DETAIL_WORKERS="${WORKDAY_DETAIL_WORKERS:-3}" \
 "$py" scripts/scrape_static.py "${args[@]}" --db "$db" --workers "$workers" --timeout "$timeout" --retries 2
 [[ -s data/active/manifest.json && -s data/active/verified-job-details.json ]]
 "$py" scripts/history.py --check --max-jobs "${OPENAPPLY_MAX_JOBS:-1000000}" --max-bytes "${OPENAPPLY_MAX_BYTES:-2000000000}"
 "$py" - <<'PY'
import json
from pathlib import Path
p=max(Path("data/active/reports").glob("*.jsonl"),key=lambda p:p.stat().st_mtime)
r=json.loads(p.read_text().splitlines()[-1])
print("SCRAPE REPORT:",r["successful"],"/",r["sources"],"successful sources;",r["published"],"recent jobs;",r["unverified"],"unverified")
for row in r["results"]:
    if row["status"]!="ok":print("SOURCE WARNING:",row["source"],row["status"])
if not r["published"]:raise SystemExit("No recent jobs published")
PY
 "$py" scripts/cache_company_icons.py --limit 500
else
 echo "Using existing job data; no scraping or reset."
fi
echo "[5/7] Build and output validation"
OPENAPPLY_SOCIAL_MODE=shared "$py" site/build.py
"$py" scripts/seo_audit.py
"$py" scripts/deploy_preflight.py
echo "[6/7] Browser and accessibility checks"
rm -f site/test-artifacts/failure.png site/test-artifacts/failure.json
node site/tests/browser.mjs
"$py" - <<'PY'
import json
from pathlib import Path
p=Path("site/test-artifacts/accessibility.json")
rows=json.loads(p.read_text())
issues=sum(len(x["violations"]) for x in rows)
print(f"Accessibility audit: {len(rows)} views, {issues} rule violations (review report; not a clean bill of health).")
PY
echo "[7/7] Local preview ready: http://127.0.0.1:8123/jobs/"
echo "Log: $log"
echo "Screenshots and accessibility report: site/test-artifacts/"
echo "Waitlist uses mock tests only here; live D1/Turnstile is not exercised."
echo "Stop with Ctrl+C. No Git push or production deployment."
flock -u 9
exec "$py" -m http.server 8123 --bind 127.0.0.1 --directory site/dist
