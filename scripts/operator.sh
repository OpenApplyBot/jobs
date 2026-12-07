#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
state="$HOME/.local/share/openapplybot"
umask 077
mkdir -p "$state/logs"
exec 9>"$state/operator.lock"
flock -n 9 || { echo "[ERROR] Another operator command is running"; exit 1; }
log="$state/logs/$(date -u +%Y%m%dT%H%M%SZ)-$$.log"
exec > >(tee -a "$log") 2>&1
trap 'echo "[ERROR] line $LINENO; see $log" >&2' ERR
mode="${1:-}"; shift || true
python_bin="${OPENAPPLY_PYTHON:-.venv/bin/python}"
step(){ local label="$1"; shift; printf '[RUN] %s\n' "$label"; "$@" || { local rc=$?; printf '[ERROR] %s (exit %s)\n' "$label" "$rc"; return "$rc"; }; printf '[OK]  %s\n' "$label"; }
setup(){
  if [[ ! -x "$python_bin" ]]; then step "Create virtual environment" python3 -m venv .venv; fi
  local hash
  hash="$(sha256sum backend/requirements.txt site/requirements.txt | sha256sum)"
  if [[ ! -f .venv/openapply-requirements.sha || "$(cat .venv/openapply-requirements.sha)" != "$hash" ]]; then
    step "Install dependencies" "$python_bin" -m pip install -r backend/requirements.txt -r site/requirements.txt
    printf '%s\n' "$hash" > .venv/openapply-requirements.sha
  fi
}
sync(){
  [[ "$(git branch --show-current)" == main ]] || { echo "[ERROR] Switch to main after merging"; exit 1; }
  step "Git pull" git pull --ff-only origin main
}
build(){
  local fingerprint stamp="$state/build-$(printf "%s" "$PWD" | sha256sum | cut -c1-16).fingerprint"
  fingerprint="$(OPENAPPLY_SOCIAL_MODE=shared "$python_bin" scripts/build_fingerprint.py)" || return $?
  if [[ -f "$stamp" && "$(cat "$stamp")" == "$fingerprint" && -f site/dist/index.html ]]; then
    echo "[OK] Reusing unchanged recent build"
  else
    rm -f "$stamp"
    step "Build" env OPENAPPLY_SOCIAL_MODE=shared "$python_bin" site/build.py || return $?
  fi
  step "SEO audit" "$python_bin" scripts/seo_audit.py || return $?
  step "Cloudflare preflight" "$python_bin" scripts/deploy_preflight.py || return $?
  printf "%s\n" "$fingerprint" > "$stamp"
}
capacity(){
  "$python_bin" scripts/history.py --max-jobs "${OPENAPPLY_MAX_JOBS:-1000000}" --max-bytes "${OPENAPPLY_MAX_BYTES:-2000000000}" "$@"
}
db="$state/jobs.sqlite3"
fresh(){
  local arg
  for arg in "$@"; do if [[ "$arg" == "--sources" || "$arg" == --sources=* || "$arg" == "--db" || "$arg" == --db=* || "$arg" == "--fresh" ]]; then echo "[ERROR] Rollover requires a complete source run, not a partial or custom DB run"; return 1; fi; done
  local next="$state/jobs-fresh-$(date -u +%Y%m%dT%H%M%SZ)-$$.sqlite3"
  step "Scrape into new DB" "$python_bin" scripts/scrape_static.py --fresh --db "$next" "$@"
  if [[ -f "$db" ]]; then mv "$db" "$db.before-rollover-$(date -u +%Y%m%dT%H%M%SZ)-$$"; fi
  mv "$next" "$db"
  echo "[OK] Fresh DB installed; previous database retained locally"
}
case "$mode" in
  scrape)
    sync; setup
    if [[ "${1:-}" == "--audit" ]]; then shift; PATH="$(dirname "$python_bin" | xargs realpath):$PATH" bash scripts/audit-scrapers-local.sh "$@"; exit; fi
    rc=0; capacity || rc=$?
    if ((rc==10)); then fresh "$@"; elif ((rc==0)); then
      step "Scrape sources" "$python_bin" scripts/scrape_static.py --db "$db" "$@"
    else exit "$rc"; fi
    rc=0; capacity || rc=$?
    if ((rc==10)); then
      fresh "$@"
      rc=0; capacity --check || rc=$?
      if ((rc!=0)); then echo "[ERROR] Fresh dataset exceeds budget; preserve and stop"; exit 1; fi
    elif ((rc!=0)); then exit "$rc"; fi
    rc=0; build || rc=$?
    if ((rc==42)); then
      echo "[CAPACITY] Pages build exceeds asset budget; archiving before reset"
      archive_rc=0; capacity --force || archive_rc=$?
      if ((archive_rc!=10)); then echo "[ERROR] Archive not verified; refusing reset"; exit 1; fi
      fresh "$@"
      rc=0; capacity --check || rc=$?
      if ((rc!=0)); then echo "[ERROR] Fresh dataset exceeds budget; preserve and stop"; exit 1; fi
      build
    elif ((rc!=0)); then exit "$rc"; fi
    echo "[OK] Scrape and build complete"
    ;;
  preview)
    sync; setup; build
    echo "[OK] Preview http://127.0.0.1:8080"
    exec "$python_bin" -m http.server 8080 --bind 127.0.0.1 --directory site/dist
    ;;
  deploy)
    sync; setup; build
    step "Deploy validated static site" bash scripts/deploy-pages.sh "$@"
    echo "[OK] Deployment command completed; verify production URLs"
    ;;
  *) echo "Usage: $0 {scrape|preview|deploy}"; exit 2 ;;
esac
echo "[OK] Log: $log"
