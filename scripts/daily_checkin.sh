#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

if [[ "${1:-}" == "mark" && -n "${2:-}" && -n "${3:-}" ]]; then
    python3 agents/daily_checkin.py --mark-job "$2" "$3"
else
    python3 agents/daily_checkin.py
fi
