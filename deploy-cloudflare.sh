#!/usr/bin/env bash
set -euo pipefail
exec bash "$(dirname "$0")/scripts/operator.sh" deploy "$@"
