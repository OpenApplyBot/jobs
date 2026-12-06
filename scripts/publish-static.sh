#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v flock >/dev/null
mkdir -p "$HOME/.local/share/openapplybot"
exec 9>"$HOME/.local/share/openapplybot/publish.lock"
flock -n 9 || { echo "Another scrape/publish is running"; exit 1; }
push=0
deploy=0
while [[ "${1:-}" == "--push" || "${1:-}" == "--deploy" ]]; do
  if [[ "$1" == "--push" ]]; then push=1; else deploy=1; fi
  shift
done
if ((deploy && !push)); then echo "--deploy requires --push"; exit 1; fi
if ((push)); then
  [[ "$(git branch --show-current)" == main ]] || { echo "Switch to main after the launch PR is merged"; exit 1; }
  [[ -z "$(git status --porcelain)" ]] || { echo "Commit or stash existing changes first"; exit 1; }
  git pull --ff-only origin main
fi
python_bin="${OPENAPPLY_PYTHON:-.venv/bin/python}"
[[ -x "$python_bin" ]] || { echo "Create .venv and install backend/requirements.txt first"; exit 1; }
"$python_bin" scripts/scrape_static.py "$@"
"$python_bin" site/build.py
"$python_bin" scripts/seo_audit.py
if ((push)); then
  git add -- data/jobs.json data/reports/ data/collections/ data/verified-job-details.json
  if ! git diff --cached --quiet; then
    git commit -m "data: refresh public jobs and scrape report"
    git push origin main
  fi
fi

if ((deploy)); then
  npx --yes wrangler@4.171.0 pages deploy site/dist --project-name openapplybot --branch main
fi
