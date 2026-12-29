#!/usr/bin/env python3
"""
Daily Interactive Check-In Agent.
Presents today's personalized briefing from Memory:
  - Top new matched jobs & internships (with IDs to mark applied/saved/ignored)
  - Top skill gaps & trending tech context
  - Daily Tech & Local News headlines
  - Today's Algorithm Challenge (auto-prepared)
  - Any pending task plans awaiting user permission
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.algo_coach import prepare_challenge
from agents.tech_context_agent import compute_skill_gaps
from memory.memory_manager import MemoryManager


def get_pending_tasks(mm: MemoryManager) -> list[Dict[str, Any]]:
    with mm._connect() as conn:
        rows = conn.execute(
            "SELECT task_id, user_request, created_at FROM task_plans WHERE status = 'PENDING_APPROVAL' ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def build_checkin(mm: MemoryManager) -> Dict[str, Any]:
    today = datetime.now().strftime("%Y-%m-%d")
    profile = mm.get_profile()
    new_jobs = mm.get_jobs(status="new", limit=6)
    skill_gaps = compute_skill_gaps(mm)[:5]
    tech_news = mm.get_recent_news(category="tech", limit=4)
    local_news = mm.get_recent_news(category="local", limit=3)
    challenge = prepare_challenge(mm)
    pending_tasks = get_pending_tasks(mm)
    algo_stats = mm.get_algo_stats()

    mm.log_action("daily_checkin", "present_briefing", "success", f"Prepared daily check-in for {today}")
    return {
        "date": today,
        "user": profile.get("name", "User"),
        "top_new_jobs": [
            {
                "id": j["id"],
                "title": j["title"],
                "company": j["company"],
                "portal": j["portal"],
                "role_type": j["role_type"],
                "domain": j["domain"],
                "match_score": j["match_score"],
                "url": j["url"],
            }
            for j in new_jobs
        ],
        "top_skill_gaps": skill_gaps,
        "tech_headlines": [{"title": n["title"], "source": n["source"]} for n in tech_news],
        "local_headlines": [{"title": n["title"], "source": n["source"]} for n in local_news],
        "todays_challenge": {
            "id": challenge["id"],
            "title": challenge["title"],
            "difficulty": challenge["difficulty"],
            "topic": challenge["topic"],
            "solution_file": challenge["solution_file"],
        },
        "algo_progress": {
            "passed": algo_stats["passed_attempts"],
            "total": algo_stats["total_attempts"],
        },
        "pending_tasks": pending_tasks,
    }


def print_pretty(data: Dict[str, Any]) -> None:
    print(f"\n=== DAILY CHECK-IN ({data['date']}) — Hi {data['user']}! ===\n")
    print("1. TOP NEW JOB & INTERNSHIP MATCHES:")
    for j in data["top_new_jobs"]:
        print(f"   [#{j['id']}] {j['title']} @ {j['company']} ({j['portal']} | {j['role_type']} | {j['match_score']}%)")
        print(f"         {j['url']}")
    if not data["top_new_jobs"]:
        print("   No new jobs. Run ./scripts/daily_hunt.sh to fetch fresh listings.")

    print("\n2. TOP SKILL GAPS IN CURRENT LISTINGS:")
    for g in data["top_skill_gaps"]:
        print(f"   - {g['skill']} (mentioned in {g['demand_count']} roles)")

    print("\n3. DAILY TECH & LOCAL HEADLINES:")
    for n in data["tech_headlines"]:
        print(f"   [Tech] {n['title']} ({n['source']})")
    for n in data["local_headlines"]:
        print(f"   [Local] {n['title']} ({n['source']})")

    ch = data["todays_challenge"]
    print(f"\n4. TODAY'S ALGORITHM CHALLENGE ({data['algo_progress']['passed']}/{data['algo_progress']['total']} solved):")
    print(f"   [{ch['difficulty']}] {ch['title']} ({ch['topic']})")
    print(f"   Edit: {ch['solution_file']}")
    print(f"   Test: ./scripts/algo_practice.sh check {ch['id']}")

    if data["pending_tasks"]:
        print("\n5. TASKS AWAITING YOUR PERMISSION:")
        for t in data["pending_tasks"]:
            print(f"   - {t['task_id']}: {t['user_request']}")
            print(f"     Approve: python3 agents/task_orchestrator.py --execute {t['task_id']}")
    print("")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Daily Check-In Agent")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of formatted text")
    parser.add_argument("--mark-job", nargs=2, metavar=("JOB_ID", "STATUS"), help="Update job status (new|saved|applied|ignored)")
    args = parser.parse_args()

    mm = MemoryManager()
    if args.mark_job:
        jid, status = int(args.mark_job[0]), args.mark_job[1]
        mm.update_job_status(jid, status)
        mm.log_action("daily_checkin", "mark_job", "success", f"Marked job #{jid} as {status}")
        print(f"Job #{jid} marked as '{status}'.")
    else:
        checkin = build_checkin(mm)
        if args.json:
            print(json.dumps(checkin, indent=2))
        else:
            print_pretty(checkin)
