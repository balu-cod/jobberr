#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CRON_LINE="0 9 * * * $BASE_DIR/scripts/daily_hunt.sh >> $BASE_DIR/reports/cron.log 2>&1"

(crontab -l 2>/dev/null | grep -v "daily_hunt.sh"; echo "$CRON_LINE") | crontab -
echo "Installed daily 9:00 AM cron job:"
echo "  $CRON_LINE"
