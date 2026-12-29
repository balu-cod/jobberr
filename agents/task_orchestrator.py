#!/usr/bin/env python3
"""
Permission-Gated Task Orchestrator.
Whenever a user assigns a task:
  1. `plan_task()` prepares the exact execution path (agents, commands, side effects)
     and stores it in Memory with status PENDING_APPROVAL.
  2. `execute_task()` ONLY runs after explicit user permission (--approve or interactive 'yes').
"""

import json
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import BASE_DIR, MemoryManager

AGENTS_DIR = BASE_DIR / "agents"


def build_execution_path(user_request: str) -> List[Dict[str, Any]]:
    req = user_request.lower()
    steps: List[Dict[str, Any]] = []

    if any(k in req for k in ["job", "intern", "hunt", "portal", "apply", "role"]):
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "portal_hunter",
                "description": "Hunt SWE & AI/ML jobs/internships across open portals and generate gated portal links",
                "command": [sys.executable, str(AGENTS_DIR / "portal_hunter.py"), "--hunt"],
                "side_effects": "Network requests to job APIs; writes new jobs to memory.db",
            }
        )
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "job_detail_enricher",
                "description": "Extract skills, classify role type/domain, and score jobs against your profile",
                "command": [sys.executable, str(AGENTS_DIR / "job_detail_enricher.py")],
                "side_effects": "Updates job match scores in memory.db",
            }
        )

    if any(k in req for k in ["skill", "tech", "trend", "context", "learn"]):
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "tech_context_agent",
                "description": "Gather newer tech context, trends, and compute skill gaps",
                "command": [sys.executable, str(AGENTS_DIR / "tech_context_agent.py")],
                "side_effects": "Network requests to Dev.to/HN; writes trends to memory.db",
            }
        )

    if any(k in req for k in ["news", "headline", "local", "brief"]):
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "news_agent",
                "description": "Fetch daily Tech & Local news headlines",
                "command": [sys.executable, str(AGENTS_DIR / "news_agent.py")],
                "side_effects": "Network requests to RSS/HN; writes headlines to memory.db",
            }
        )

    if any(k in req for k in ["algo", "algorithm", "challenge", "practice", "interview", "prep"]):
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "algo_coach",
                "description": "Prepare next algorithm design challenge and starter solution file",
                "command": [sys.executable, str(AGENTS_DIR / "algo_coach.py"), "--next"],
                "side_effects": "Creates starter .py file in challenges/",
            }
        )

    if any(k in req for k in ["report", "digest", "daily", "gmail", "email", "send", "msg", "whatsapp", "telegram", "discord", "slack"]):
        steps.append(
            {
                "step": len(steps) + 1,
                "agent": "notifier",
                "description": "Generate daily Markdown & messaging reports and dispatch configured notifications",
                "command": [sys.executable, str(AGENTS_DIR / "notifier.py"), "--build"],
                "side_effects": "Writes reports in reports/ and dispatches enabled webhooks",
            }
        )

    if not steps:
        steps.append(
            {
                "step": 1,
                "agent": "memory_manager",
                "description": "Inspect current memory state and profile for custom task planning",
                "command": [sys.executable, str(BASE_DIR / "memory" / "memory_manager.py"), "--summary"],
                "side_effects": "Read-only memory inspection",
            }
        )

    return steps


def plan_task(mm: MemoryManager, user_request: str) -> Dict[str, Any]:
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    steps = build_execution_path(user_request)
    mm.save_task_plan(task_id, user_request, steps)
    mm.log_action(
        "task_orchestrator",
        "plan_task",
        "pending_approval",
        f"Prepared {len(steps)}-step path for '{user_request}' (id={task_id}). Waiting for permission.",
    )
    return {
        "task_id": task_id,
        "status": "PENDING_APPROVAL",
        "user_request": user_request,
        "steps": steps,
    }


def execute_task(mm: MemoryManager, task_id: str, approved: bool = False) -> Dict[str, Any]:
    plan = mm.get_task_plan(task_id)
    if not plan:
        return {"error": f"Task plan '{task_id}' not found."}

    if not approved:
        print(f"\n=== PERMISSION REQUIRED FOR {task_id} ===")
        print(f"Request: {plan['user_request']}")
        for s in plan["steps"]:
            print(f"  Step {s['step']} [{s['agent']}]: {s['description']}")
            print(f"    Side effects: {s['side_effects']}")
        ans = input("\nApprove execution of this path? [y/N]: ").strip().lower()
        if ans not in ("y", "yes"):
            mm.update_task_plan_status(task_id, "REJECTED", "User declined permission.")
            mm.log_action("task_orchestrator", "execute_task", "rejected", f"User rejected {task_id}.")
            return {"task_id": task_id, "status": "REJECTED"}

    mm.update_task_plan_status(task_id, "APPROVED")
    results = []
    for s in plan["steps"]:
        proc = subprocess.run(s["command"], capture_output=True, text=True)
        step_ok = proc.returncode == 0
        results.append(
            {
                "step": s["step"],
                "agent": s["agent"],
                "ok": step_ok,
                "stdout": proc.stdout[-800:],
                "stderr": proc.stderr[-400:],
            }
        )
        if not step_ok:
            mm.update_task_plan_status(task_id, "FAILED", f"Failed at step {s['step']} ({s['agent']})")
            mm.log_action("task_orchestrator", "execute_task", "failed", f"{task_id} failed at step {s['step']}.")
            return {"task_id": task_id, "status": "FAILED", "results": results}

    mm.update_task_plan_status(task_id, "EXECUTED", f"Completed all {len(results)} steps.")
    mm.log_action("task_orchestrator", "execute_task", "success", f"Executed {task_id} ({len(results)} steps).")
    return {"task_id": task_id, "status": "EXECUTED", "results": results}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Permission-Gated Task Orchestrator")
    parser.add_argument("--plan", type=str, help="Prepare an execution path for a task (does not execute)")
    parser.add_argument("--execute", type=str, help="Execute a planned task_id (requires permission)")
    parser.add_argument("--approve", action="store_true", help="Explicitly grant permission non-interactively")
    args = parser.parse_args()

    mm = MemoryManager()
    if args.plan:
        print(json.dumps(plan_task(mm, args.plan), indent=2))
    elif args.execute:
        print(json.dumps(execute_task(mm, args.execute, approved=args.approve), indent=2))
    else:
        parser.print_help()
