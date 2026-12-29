#!/usr/bin/env python3
"""
Zero-Cost Job Application Assistant.
100% free (no paid APIs or paid LLM tokens):
  - Generates tailored cover letters / cold-application emails from your Memory profile
    (education, skills, and projects) and the target job's matched skills.
  - Extracts any hiring email found in the job description.
  - Optionally saves a Gmail draft (with your permission) or writes to reports/applications/.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import BASE_DIR, MemoryManager

APPS_DIR = BASE_DIR / "reports" / "applications"


def extract_emails(text: str) -> List[str]:
    return sorted(set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text or "")))


def generate_application(mm: MemoryManager, job_id: int) -> Dict[str, Any]:
    profile = mm.get_profile()
    with mm._connect() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return {"error": f"Job ID {job_id} not found."}
        job = dict(row)

    matched = json.loads(job.get("matched_skills_json") or "[]")
    required = json.loads(job.get("required_skills_json") or "[]")
    highlight_skills = matched or profile.get("skills", [])[:6]
    projects = profile.get("projects", [])[:3]

    proj_lines = "\n".join(f"- {p['name']}: {p['summary']}" for p in projects)
    emails_found = extract_emails(job.get("description", ""))

    subject = f"Application: {job['title']} - {profile.get('name', 'Kodimurthi Bhalavardan')}"
    body = (
        f"Dear {job['company']} Hiring Team,\n\n"
        f"I am writing to express my interest in the {job['title']} role at {job['company']}.\n\n"
        f"I am {profile.get('name', 'Kodimurthi Bhalavardan')}, a {profile.get('education', 'B.Tech CSE student')} "
        f"with hands-on experience in {', '.join(highlight_skills[:6])}.\n\n"
        f"Selected projects I have built and shipped:\n"
        f"{proj_lines}\n\n"
        f"GitHub: {profile.get('github', 'https://github.com/balu-cod')}\n"
        f"Location: {profile.get('location', 'India')} (Available for Remote / Relocation)\n\n"
        f"I would welcome the opportunity to discuss how my skills align with your team's goals.\n\n"
        f"Best regards,\n"
        f"{profile.get('name', 'Kodimurthi Bhalavardan')}\n"
        f"{profile.get('notifications', {}).get('email', 'kodimurthybalu@gmail.com')}\n"
    )

    APPS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = APPS_DIR / f"job_{job_id}_application.txt"
    out_file.write_text(f"Subject: {subject}\nPortal: {job['portal']}\nURL: {job['url']}\n\n{body}", encoding="utf-8")

    mm.log_action(
        "apply_assistant",
        "generate_application",
        "success",
        f"Generated zero-cost tailored application for job #{job_id} ({job['title']} @ {job['company']}).",
    )

    return {
        "job_id": job_id,
        "title": job["title"],
        "company": job["company"],
        "portal": job["portal"],
        "apply_url": job["url"],
        "emails_found_in_listing": emails_found,
        "matched_skills": matched,
        "required_skills": required,
        "subject": subject,
        "application_file": str(out_file),
        "body": body,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Zero-Cost Job Application Assistant")
    parser.add_argument("--job-id", type=int, required=True, help="Job ID from memory.db")
    args = parser.parse_args()

    mm = MemoryManager()
    res = generate_application(mm, args.job_id)
    print(json.dumps(res, indent=2))
