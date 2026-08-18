#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found. Install Python 3.8+ and retry." >&2
  exit 1
fi
cmd="${1:-}"
case "$cmd" in
  on|off|toggle|status)
    python3 "$SCRIPT_DIR/omo_switch.py" "$cmd"
    ;;
  *)
    echo "Usage: omo-toggle.sh [on|off|toggle|status]"
    echo "  off    = disable OMO (build/plan, LITE mode)"
    echo "  on     = enable  OMO (Sisyphus/Atlas, FULL mode)"
    echo "  toggle = flip current state"
    echo "  status = show current state"
    exit 1
    ;;
esac
