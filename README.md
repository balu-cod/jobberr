# Job Hunt & Tech Prep Agentic System

A hybrid multi-agent system (Python 3.12 + SQLite Memory + Shell Scripts + Antigravity Skill/Schedules) for automating SWE & AI/ML job/internship hunting, tech skill discovery, daily tech & local news briefings, algorithm practice with automated answer checking, and permission-gated task execution.

## Architecture
- `memory/memory_manager.py` — Main Memory Handler (`data/memory.db` + `data/profile.json`) tracking your profile, agent actions, jobs, tech trends, news, algorithm attempts, and task plans.
- `agents/portal_hunter.py` — Hunts open job APIs/feeds (Remotive, Arbeitnow, RemoteOK, Hacker News Who's Hiring), generates deep-linked search URLs for gated portals (LinkedIn, Wellfound, Internshala, YC Work at a Startup, Naukri, Indeed, Glassdoor, GitHub), and supports `--ingest <file.json>`.
- `agents/job_detail_enricher.py` — Classifies role type (`internship`/`entry_level`/`full_time`) and domain (`SWE`/`AI/ML`/`Backend`/`Full-Stack`), extracts required skills, and scores jobs against your profile.
- `agents/tech_context_agent.py` — Gathers trending tech & AI/ML context from Dev.to & Hacker News and computes top missing skill gaps from job listings.
- `agents/news_agent.py` — Fetches daily Tech News & Local News headlines and formats a messaging-ready report.
- `agents/algo_coach.py` — Serves algorithm & AI/ML design challenges (`--next`) and runs an automated Answer Checking Phase (`--check <id>`).
- `agents/task_orchestrator.py` — Prepares an execution path (`--plan "..."`) and executes only with your explicit permission (`--execute <task_id> --approve`).
- `agents/notifier.py` — Builds `reports/daily_YYYY-MM-DD.md` and `reports/msg_YYYY-MM-DD.txt`, and dispatches to Telegram, Discord, Slack, WhatsApp Cloud API, or SMTP Email.
- `scripts/daily_hunt.sh` & `scripts/algo_practice.sh` — One-command shell runners.

## Quick Start
```bash
cd /home/antigravity/job_hunt_system
./scripts/daily_hunt.sh
```

## Optional Notification Env Vars
- **Telegram:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
- **Discord:** `DISCORD_WEBHOOK_URL`
- **Slack:** `SLACK_WEBHOOK_URL`
- **WhatsApp Cloud API:** `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TO`
- **Gmail:** Connect the `gmail` plugin in Antigravity, or set `SMTP_USER`, `SMTP_PASS`, `EMAIL_TO`.
