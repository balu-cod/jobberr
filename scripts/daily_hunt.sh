#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

echo "=== [1/5] Hunting Jobs & Internships Across Portals ==="
python3 agents/portal_hunter.py --hunt

echo "=== [2/5] Enriching Job Details & Computing Profile Match Scores ==="
python3 agents/job_detail_enricher.py

echo "=== [3/5] Gathering Newer Tech Context & Skill Gaps ==="
python3 agents/tech_context_agent.py > /dev/null

echo "=== [4/5] Gathering Daily Tech & Local News Headlines ==="
python3 agents/news_agent.py > /dev/null

echo "=== [5/5] Building Daily Reports & Dispatching Notifications ==="
python3 agents/notifier.py --build --send

TODAY=$(date +%F)
echo ""
echo "Done! Reports generated:"
echo "  - Full Markdown: $BASE_DIR/reports/daily_${TODAY}.md"
echo "  - Headline Msg : $BASE_DIR/reports/msg_${TODAY}.txt"
