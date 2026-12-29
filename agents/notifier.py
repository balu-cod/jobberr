#!/usr/bin/env python3
"""
Daily Report Builder & Multi-Channel Notifier.
Builds:
  - reports/daily_YYYY-MM-DD.md (Full job hunt, skill gaps, tech & local news, algo challenge)
  - reports/msg_YYYY-MM-DD.txt  (Compact headline report for WhatsApp/Telegram/Discord/Slack)
Dispatches to enabled webhooks (Telegram, Discord, Slack, WhatsApp Cloud API, SMTP Email)
using environment variables, or outputs ready-to-send payloads for Gmail plugin.
"""

import json
import os
import smtplib
import sys
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agents.portal_hunter import generate_portal_search_links
from memory.memory_manager import BASE_DIR, MemoryManager

REPORTS_DIR = BASE_DIR / "reports"


def build_reports(mm: MemoryManager) -> Dict[str, str]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    profile = mm.get_profile()
    jobs = mm.get_jobs(limit=10)
    tech_news = mm.get_recent_news(category="tech", limit=6)
    local_news = mm.get_recent_news(category="local", limit=5)
    trends = mm.get_recent_tech_context(limit=6)
    algo_stats = mm.get_algo_stats()
    portal_links = generate_portal_search_links(profile)

    # 1. Full Markdown Report
    md_lines: List[str] = [
        f"# Daily Job Hunt & Tech Briefing — {today}",
        "",
        f"**Profile:** {profile.get('name', 'User')} | **Targets:** SWE & AI/ML (Internships + Full-Time) | **Location:** {profile.get('location', 'India')}",
        "",
        "## 1. Top Matched Jobs & Internships",
    ]
    if jobs:
        for i, j in enumerate(jobs[:8], 1):
            md_lines.append(
                f"{i}. **[{j['title']}]({j['url']})** — {j['company']} (`{j['portal']}` | `{j['role_type']}` | `{j['domain']}` | Match: **{j['match_score']}%**)"
            )
    else:
        md_lines.append("_No jobs in memory yet. Run `portal_hunter.py --hunt`._")

    md_lines.extend(["", "## 2. Direct Portal Search Links (LinkedIn, Wellfound, Internshala, YC, Naukri, Indeed, Glassdoor, GitHub)"])
    for query, links in list(portal_links.items())[:2]:
        md_lines.append(f"### {query}")
        md_lines.append(" | ".join(f"[{l['portal']}]({l['url']})" for l in links))

    md_lines.extend(["", "## 3. Newer Tech Context & Trends"])
    for t in trends[:5]:
        md_lines.append(f"- **{t['topic']}** ({t['source']}) — {t['summary']}")

    md_lines.extend(["", "## 4. Daily Tech & Local News Headlines", "### Tech News"])
    for n in tech_news:
        md_lines.append(f"- [{n['title']}]({n['url']}) _({n['source']})_")

    md_lines.extend(["", "### Local News"])
    for n in local_news:
        md_lines.append(f"- [{n['title']}]({n['url']}) _({n['source']})_")

    md_lines.extend(
        [
            "",
            "## 5. Algorithm & Tech Prep Progress",
            f"- Total Attempts: **{algo_stats['total_attempts']}** | Passed: **{algo_stats['passed_attempts']}**",
            "- Run `./scripts/algo_practice.sh` to get today's challenge and test your solution!",
        ]
    )

    md_path = REPORTS_DIR / f"daily_{today}.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # 2. Compact Messaging Headline Report (WhatsApp / Telegram / Discord / Slack)
    msg_lines = [
        f"🚀 *Daily Job Hunt & Tech Brief ({today})*",
        "",
        "💼 *Top Job Matches:*",
    ]
    for i, j in enumerate(jobs[:4], 1):
        msg_lines.append(f"{i}. {j['title']} @ {j['company']} [{j['match_score']}%] - {j['url']}")

    msg_lines.extend(["", "💻 *Tech Headlines:*"])
    for i, n in enumerate(tech_news[:4], 1):
        msg_lines.append(f"{i}. {n['title']}")

    msg_lines.extend(["", "📍 *Local Headlines:*"])
    for i, n in enumerate(local_news[:3], 1):
        msg_lines.append(f"{i}. {n['title']}")

    msg_lines.extend(["", f"🧠 *Algo Prep:* {algo_stats['passed_attempts']}/{algo_stats['total_attempts']} solved. Run `./scripts/algo_practice.sh`!"])

    msg_path = REPORTS_DIR / f"msg_{today}.txt"
    msg_text = "\n".join(msg_lines)
    msg_path.write_text(msg_text, encoding="utf-8")

    mm.log_action("notifier", "build_reports", "success", f"Built {md_path.name} and {msg_path.name}")
    return {"markdown_report": str(md_path), "message_report": str(msg_path), "message_text": msg_text}


def post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str] | None = None) -> None:
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=12) as resp:
        resp.read()


def dispatch_notifications(mm: MemoryManager, message_text: str, md_path: str) -> Dict[str, str]:
    statuses: Dict[str, str] = {}

    # Telegram
    tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
    tg_chat = os.getenv("TELEGRAM_CHAT_ID")
    if tg_token and tg_chat:
        try:
            post_json(f"https://api.telegram.org/bot{tg_token}/sendMessage", {"chat_id": tg_chat, "text": message_text})
            statuses["telegram"] = "sent"
        except Exception as e:
            statuses["telegram"] = f"error: {e}"
    else:
        statuses["telegram"] = "skipped (set TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID)"

    # Discord
    discord_url = os.getenv("DISCORD_WEBHOOK_URL")
    if discord_url:
        try:
            post_json(discord_url, {"content": message_text[:1950]})
            statuses["discord"] = "sent"
        except Exception as e:
            statuses["discord"] = f"error: {e}"
    else:
        statuses["discord"] = "skipped (set DISCORD_WEBHOOK_URL)"

    # Slack
    slack_url = os.getenv("SLACK_WEBHOOK_URL")
    if slack_url:
        try:
            post_json(slack_url, {"text": message_text})
            statuses["slack"] = "sent"
        except Exception as e:
            statuses["slack"] = f"error: {e}"
    else:
        statuses["slack"] = "skipped (set SLACK_WEBHOOK_URL)"

    # WhatsApp Cloud API
    wa_token = os.getenv("WHATSAPP_TOKEN")
    wa_phone_id = os.getenv("WHATSAPP_PHONE_ID")
    wa_to = os.getenv("WHATSAPP_TO")
    if wa_token and wa_phone_id and wa_to:
        try:
            post_json(
                f"https://graph.facebook.com/v19.0/{wa_phone_id}/messages",
                {"messaging_product": "whatsapp", "to": wa_to, "type": "text", "text": {"body": message_text[:4000]}},
                headers={"Authorization": f"Bearer {wa_token}"},
            )
            statuses["whatsapp"] = "sent"
        except Exception as e:
            statuses["whatsapp"] = f"error: {e}"
    else:
        statuses["whatsapp"] = "skipped (set WHATSAPP_TOKEN, WHATSAPP_PHONE_ID, WHATSAPP_TO)"

    # Optional SMTP Email
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    email_to = os.getenv("EMAIL_TO")
    if smtp_user and smtp_pass and email_to:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"Daily Job Hunt & Tech Brief - {datetime.now().strftime('%Y-%m-%d')}"
            msg["From"] = smtp_user
            msg["To"] = email_to
            msg.set_content(Path(md_path).read_text(encoding="utf-8"))
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
                s.login(smtp_user, smtp_pass)
                s.send_message(msg)
            statuses["email_smtp"] = "sent"
        except Exception as e:
            statuses["email_smtp"] = f"error: {e}"
    else:
        statuses["email_smtp"] = "skipped (use Antigravity Gmail plugin or set SMTP_USER/SMTP_PASS/EMAIL_TO)"

    mm.log_action("notifier", "dispatch_notifications", "success", json.dumps(statuses))
    return statuses


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Daily Report & Multi-Channel Notifier")
    parser.add_argument("--build", action="store_true", help="Build daily Markdown & messaging reports")
    parser.add_argument("--send", action="store_true", help="Dispatch to configured webhooks/SMTP")
    args = parser.parse_args()

    mm = MemoryManager()
    built = build_reports(mm)
    output: Dict[str, Any] = {
        "markdown_report": built["markdown_report"],
        "message_report": built["message_report"],
    }
    if args.send:
        output["delivery"] = dispatch_notifications(mm, built["message_text"], built["markdown_report"])
    print(json.dumps(output, indent=2))
