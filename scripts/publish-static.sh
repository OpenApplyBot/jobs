#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
deploy=0
while [[ "${1:-}" == "--push" || "${1:-}" == "--deploy" ]]; do
  [[ "$1" != "--deploy" ]] || deploy=1
  shift
done
bash run-scrapers.sh "$@"
if ((deploy)); then bash deploy-cloudflare.sh; fi
