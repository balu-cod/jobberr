---
name: job-hunt-orchestrator
description: Operates the hybrid Job Hunt, Tech News, Algorithm Prep, and Memory system in /home/antigravity/job_hunt_system. Enforces permission-before-execution for assigned tasks.
---

# Job Hunt & Tech Prep Orchestrator Skill

## Core Rule: Plan First, Execute Only With Permission
Whenever the user assigns a task to this system:
1. Run `python3 /home/antigravity/job_hunt_system/agents/task_orchestrator.py --plan "<user_request>"` to generate the ordered execution path and save it in Memory (`PENDING_APPROVAL`).
2. Present the generated steps, agents, and side effects to the user and **ask for permission** before running.
3. Only after the user approves, run:
   `python3 /home/antigravity/job_hunt_system/agents/task_orchestrator.py --execute <task_id> --approve`

## Daily Automated Workflow
- Run `/home/antigravity/job_hunt_system/scripts/daily_hunt.sh` to:
  1. Hunt SWE & AI/ML jobs/internships across open portals (`portal_hunter.py --hunt`)
  2. Enrich & score jobs against the user's profile (`job_detail_enricher.py`)
  3. Gather newer tech context & skill gaps (`tech_context_agent.py`)
  4. Fetch Tech & Local news headlines (`news_agent.py`)
  5. Build `reports/daily_YYYY-MM-DD.md` and `reports/msg_YYYY-MM-DD.txt` and dispatch webhooks (`notifier.py --build --send`)
- If the `gmail` plugin is connected, email `reports/daily_YYYY-MM-DD.md` to the user via Gmail.

## Algorithm & Tech Prep
- Serve next challenge: `python3 /home/antigravity/job_hunt_system/agents/algo_coach.py --next`
- Check user's answer: `python3 /home/antigravity/job_hunt_system/agents/algo_coach.py --check <challenge_id> --file <path>`

## Memory & Profile
- View summary: `python3 /home/antigravity/job_hunt_system/memory/memory_manager.py --summary`
- Add skill: `python3 /home/antigravity/job_hunt_system/memory/memory_manager.py --add-skill "<Skill>"`
