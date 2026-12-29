# Jobberr — Hybrid Multi-Agent Job Hunt & Tech Prep System

A **100% free, zero-API-cost** hybrid multi-agent system (Python 3.12 + SQLite Memory + Shell Scripts + Antigravity Skill & Daily Schedule) for automating SWE & AI/ML job/internship hunting, tech skill discovery, daily tech & local news briefings, algorithm practice with automated answer checking, zero-cost tailored job applications, and permission-gated task execution.

---

## Framework Visualization

### 1. System Architecture

```mermaid
flowchart TB
    User["User (CLI / Antigravity / Daily 9 AM IST)"]

    subgraph Entry["Entrypoints & Orchestration"]
        DH["scripts/daily_hunt.sh"]
        DC["scripts/daily_checkin.sh"]
        AP["scripts/algo_practice.sh"]
        TO["agents/task_orchestrator.py\n(Plan -> Permission -> Execute)"]
        SK[".agent/skills/job-hunt-orchestrator/SKILL.md"]
    end

    subgraph Agents["Specialized Agents (100% Free / Stdlib)"]
        PH["portal_hunter.py\n(Remotive, Arbeitnow, RemoteOK, HN + Gated Links)"]
        JE["job_detail_enricher.py\n(Role Type, Domain, Skills, Match Score)"]
        TC["tech_context_agent.py\n(Dev.to, HN Trends & Skill Gaps)"]
        NA["news_agent.py\n(TechCrunch, HN & Local Google News RSS)"]
        AC["algo_coach.py\n(DSA & AI/ML Challenges + Sandbox Checker)"]
        AA["apply_assistant.py\n(Zero-Cost Tailored Applications)"]
    end

    subgraph Memory["Main Memory Handler"]
        MM["memory/memory_manager.py"]
        DB[("data/memory.db\n(Jobs, Actions, News, Trends, Algo, Plans)")]
        PR["data/profile.json\n(Skills, Projects, Education, Locations)"]
    end

    subgraph Outputs["Reports & Multi-Channel Delivery"]
        NT["agents/notifier.py"]
        MD["reports/daily_YYYY-MM-DD.md"]
        MSG["reports/msg_YYYY-MM-DD.txt"]
        APP["reports/applications/job_ID.txt"]
        CH["Gmail / Telegram / Discord / Slack / WhatsApp"]
    end

    User --> Entry
    SK --> TO
    DH --> PH --> JE --> TC --> NA --> NT
    DC --> MM
    DC --> AC
    AP --> AC
    TO --> Agents

    Agents <--> MM
    MM <--> DB
    MM <--> PR

    AA --> APP
    NT --> MD
    NT --> MSG
    NT --> CH
```

### 2. Permission-Gated Execution & Daily Loop

```mermaid
sequenceDiagram
    actor User
    participant Orch as "task_orchestrator.py"
    participant Mem as "memory_manager.py"
    participant Agents as "Hunter / Enricher / News / Tech"
    participant Notify as "notifier.py"

    User->>Orch: Assign task ("hunt AI internships & send digest")
    Orch->>Mem: Save plan (status = PENDING_APPROVAL)
    Orch-->>User: Present ordered steps & side effects
    User->>Orch: Grant permission (--approve / yes)
    Orch->>Mem: Update status = APPROVED
    Orch->>Agents: Execute pipeline steps
    Agents->>Mem: Log actions, jobs, trends & headlines
    Agents->>Notify: Build daily_YYYY-MM-DD.md & msg_YYYY-MM-DD.txt
    Notify-->>User: Deliver via Gmail / Messaging / CLI
    Orch->>Mem: Update status = EXECUTED
```

---

## Core Components

| Component | File | Purpose |
| :--- | :--- | :--- |
| **Memory Handler** | `memory/memory_manager.py` | Central SQLite (`data/memory.db`) + `data/profile.json` store for profile, projects, action logs, jobs, trends, news, algo attempts, and task plans |
| **Portal Hunter** | `agents/portal_hunter.py` | Fetches open SWE & AI/ML jobs/internships (Remotive, Arbeitnow, RemoteOK, HN) + generates deep-links for LinkedIn, Wellfound, Internshala, YC, Naukri, Indeed, Glassdoor, GitHub |
| **Job Enricher** | `agents/job_detail_enricher.py` | Classifies `role_type` & `domain`, extracts required skills, and computes profile match scores (0–100) |
| **Tech Context** | `agents/tech_context_agent.py` | Gathers trending tech/AI topics (Dev.to, HN) and computes top missing skills from job listings |
| **News Agent** | `agents/news_agent.py` | Fetches daily Tech News (HN, TechCrunch) & Local News (Google News RSS) headlines |
| **Algo Coach** | `agents/algo_coach.py` | Serves 8-day rotating DSA & AI/ML design challenges (`--next`) and runs sandboxed test verification (`--check`) |
| **Apply Assistant** | `agents/apply_assistant.py` | Zero-cost generator for tailored cover letters & cold-application emails from Memory (`--job-id <ID>`) |
| **Task Orchestrator** | `agents/task_orchestrator.py` | Prepares execution paths (`--plan "..."`) and executes only after explicit permission (`--execute <id> --approve`) |
| **Daily Check-In** | `agents/daily_checkin.py` | Unified daily dashboard for matches, skill gaps, headlines, algo challenge, and pending approvals |
| **Notifier** | `agents/notifier.py` | Builds Markdown & messaging reports and dispatches to Gmail, Telegram, Discord, Slack, or WhatsApp |

---

## Quick Start

```bash
cd /home/antigravity/job_hunt_system

# Run the full daily hunt, news, tech context & report pipeline
./scripts/daily_hunt.sh

# Open your interactive daily check-in dashboard
./scripts/daily_checkin.sh

# Practice today's algorithm challenge & verify your solution
./scripts/algo_practice.sh
./scripts/algo_practice.sh check two_sum_stream

# Generate a zero-cost tailored application for job #14
python3 agents/apply_assistant.py --job-id 14

# Mark a job as applied
./scripts/daily_checkin.sh mark 14 applied
```

## Optional Notification Env Vars (All Free)
- **Gmail:** Connect the `gmail` plugin in Antigravity, or set `SMTP_USER`, `SMTP_PASS`, `EMAIL_TO`.
- **Telegram:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
- **Discord:** `DISCORD_WEBHOOK_URL`
- **Slack:** `SLACK_WEBHOOK_URL`
- **WhatsApp Cloud API:** `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TO`
