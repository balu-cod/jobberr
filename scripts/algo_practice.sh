#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

if [[ "${1:-}" == "check" && -n "${2:-}" ]]; then
    python3 agents/algo_coach.py --check "$2"
else
    python3 agents/algo_coach.py --next
fi
