#!/usr/bin/env bash
# Local-only by default; publishing requires --publish.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
[[ "$root" != *$'\n'* && "$root" != *'"'* ]] || { echo "Unsupported repository path"; exit 1; }
mode=""
case "${1:-}" in
  "") ;;
  --publish) mode="--push --deploy" ;;
  *) echo "Usage: bash scripts/install-timer.sh [--publish]"; exit 1 ;;
esac
dir="$HOME/.config/systemd/user"
mkdir -p "$dir"
cat > "$dir/openapplybot.service" <<EOF
[Unit]
Description=OpenApplyBot local scraping and optional publishing
[Service]
Type=oneshot
WorkingDirectory=$root
Environment=PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/bin/bash "$root/scripts/publish-static.sh" $mode
TimeoutStartSec=4h
EOF
cat > "$dir/openapplybot.timer" <<'EOF'
[Unit]
Description=Daily OpenApplyBot refresh
[Timer]
OnCalendar=*-*-* 20:00:00
Persistent=true
Unit=openapplybot.service
[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now openapplybot.timer
systemctl --user list-timers openapplybot.timer
echo "Timer installed. Schedule is local system time; laptop must be running or catch up next session."
