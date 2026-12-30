#!/usr/bin/env python3
"""
Portal Job Hunting Agent.
1. Fetches live SWE & AI/ML jobs/internships from open public APIs/feeds
   (Arbeitnow, Remotive, RemoteOK, Hacker News Who's Hiring).
2. Generates targeted deep-link search URLs for gated portals
   (LinkedIn, Wellfound, Internshala, YC Work at a Startup, Naukri, Indeed, Glassdoor, GitHub).
3. Supports ingesting exported JSON job lists into the Memory Handler.
"""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import MemoryManager

HEADERS = {"User-Agent": "JobHuntAgent/1.0 (+https://github.com/antigravity)"}

SWE_AI_KEYWORDS = [
    "software", "engineer", "developer", "backend", "frontend", "full stack",
    "fullstack", "python", "react", "node", "ai", "ml", "machine learning",
    "deep learning", "data scientist", "llm", "intern", "internship", "new grad",
    "junior", "graduate",
]


def fetch_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def is_relevant(title: str, tags_or_desc: str = "") -> bool:
    text = f"{title} {tags_or_desc}".lower()
    return any(kw in text for kw in SWE_AI_KEYWORDS)


def hunt_remotive(limit: int = 25) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    try:
        data = fetch_json("https://remotive.com/api/remote-jobs?category=software-dev&limit=40")
        for item in data.get("jobs", []):
            title = item.get("title", "")
            tags = " ".join(item.get("tags", []))
            if not is_relevant(title, tags):
                continue
            jobs.append(
                {
                    "portal": "Remotive",
                    "external_id": str(item.get("id", "")),
                    "title": title,
                    "company": item.get("company_name", "Unknown"),
                    "location": item.get("candidate_required_location", "Remote"),
                    "url": item.get("url", ""),
                    "description": item.get("description", "")[:4000],
                }
            )
            if len(jobs) >= limit:
                break
    except Exception as e:
        print(f"[Remotive] fetch skipped: {e}", file=sys.stderr)
    return jobs


def hunt_arbeitnow(limit: int = 25) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    try:
        data = fetch_json("https://www.arbeitnow.com/api/job-board-api")
        for item in data.get("data", []):
            title = item.get("title", "")
            tags = " ".join(item.get("tags", []))
            if not is_relevant(title, tags):
                continue
            jobs.append(
                {
                    "portal": "Arbeitnow",
                    "external_id": item.get("slug", ""),
                    "title": title,
                    "company": item.get("company_name", "Unknown"),
                    "location": item.get("location", "Remote"),
                    "url": item.get("url", ""),
                    "description": item.get("description", "")[:4000],
                }
            )
            if len(jobs) >= limit:
                break
    except Exception as e:
        print(f"[Arbeitnow] fetch skipped: {e}", file=sys.stderr)
    return jobs


def hunt_jobicy(limit: int = 20) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    try:
        data = fetch_json("https://jobicy.com/api/v2/remote-jobs?count=25")
        for item in data.get("jobs", []):
            title = item.get("jobTitle", "")
            industry = " ".join(item.get("jobIndustry", [])) if isinstance(item.get("jobIndustry"), list) else str(item.get("jobIndustry", ""))
            if not title or not is_relevant(title, industry):
                continue
            jobs.append(
                {
                    "portal": "Jobicy",
                    "external_id": str(item.get("id", "")),
                    "title": title,
                    "company": item.get("companyName", "Unknown"),
                    "location": item.get("jobGeo", "Remote"),
                    "url": item.get("url", ""),
                    "description": item.get("jobDescription", "")[:4000],
                }
            )
            if len(jobs) >= limit:
                break
    except Exception as e:
        print(f"[Jobicy] fetch skipped: {e}", file=sys.stderr)
    return jobs


def hunt_hn_hiring(limit: int = 15) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    try:
        data = fetch_json(
            "https://hn.algolia.com/api/v1/search_by_date?query=Ask%20HN%3A%20Who%20is%20hiring&tags=story&hitsPerPage=3"
        )
        hits = data.get("hits", [])
        if not hits:
            return jobs
        story_id = hits[0]["objectID"]
        story = fetch_json(f"https://hn.algolia.com/api/v1/items/{story_id}")
        for child in story.get("children", [])[:80]:
            text = child.get("text") or ""
            if not text or not is_relevant(text[:250]):
                continue
            first_line = text.split("<p>")[0].replace("&#x27;", "'")[:120]
            company = first_line.split("|")[0].strip() if "|" in first_line else "HN Startup"
            jobs.append(
                {
                    "portal": "HackerNews",
                    "external_id": str(child.get("id", "")),
                    "title": first_line,
                    "company": company[:60],
                    "location": "Remote / Global",
                    "url": f"https://news.ycombinator.com/item?id={child.get('id')}",
                    "description": text[:4000],
                }
            )
            if len(jobs) >= limit:
                break
    except Exception as e:
        print(f"[HackerNews] fetch skipped: {e}", file=sys.stderr)
    return jobs


def generate_portal_search_links(profile: Dict[str, Any]) -> Dict[str, List[Dict[str, str]]]:
    """Generate ready-to-open search URLs for gated/interactive portals."""
    queries = [
        "Software Engineer Intern",
        "AI ML Engineer Intern",
        "Junior Software Engineer",
        "Machine Learning Engineer",
    ]
    location = profile.get("location", "India")
    links: Dict[str, List[Dict[str, str]]] = {}

    for q in queries:
        eq = urllib.parse.quote_plus(q)
        el = urllib.parse.quote_plus(location)
        links[q] = [
            {
                "portal": "LinkedIn",
                "url": f"https://www.linkedin.com/jobs/search/?keywords={eq}&location={el}&f_TPR=r86400",
            },
            {
                "portal": "Wellfound",
                "url": f"https://wellfound.com/jobs?query={eq}",
            },
            {
                "portal": "Internshala",
                "url": f"https://internshala.com/internships/keywords-{urllib.parse.quote(q.lower().replace(' ', '-'))}/",
            },
            {
                "portal": "YC Work at a Startup",
                "url": f"https://www.workatastartup.com/jobs?query={eq}",
            },
            {
                "portal": "Naukri",
                "url": f"https://www.naukri.com/{q.lower().replace(' ', '-')}-jobs-in-{location.lower().replace(' ', '-')}",
            },
            {
                "portal": "Indeed",
                "url": f"https://in.indeed.com/jobs?q={eq}&l={el}&fromage=3",
            },
            {
                "portal": "Glassdoor",
                "url": f"https://www.glassdoor.co.in/Job/jobs.htm?sc.keyword={eq}",
            },
            {
                "portal": "GitHub",
                "url": f"https://github.com/search?q={eq}+hiring+OR+internship&type=repositories",
            },
        ]
    return links


def run_hunt(mm: MemoryManager) -> Dict[str, Any]:
    profile = mm.get_profile()
    all_jobs: List[Dict[str, Any]] = []
    all_jobs.extend(hunt_remotive())
    all_jobs.extend(hunt_arbeitnow())
    all_jobs.extend(hunt_jobicy())
    all_jobs.extend(hunt_hn_hiring())

    new_count = 0
    for job in all_jobs:
        if job.get("url") and mm.upsert_job(job):
            new_count += 1

    portal_links = generate_portal_search_links(profile)
    summary = f"Fetched {len(all_jobs)} listings across open portals; {new_count} newly added."
    mm.log_action(
        "portal_hunter",
        "hunt_jobs",
        "success",
        summary,
        {"fetched": len(all_jobs), "new": new_count},
    )
    return {
        "fetched": len(all_jobs),
        "new_jobs": new_count,
        "portal_search_links": portal_links,
    }


def ingest_file(mm: MemoryManager, file_path: str) -> int:
    with open(file_path, "r", encoding="utf-8") as f:
        items = json.load(f)
    added = 0
    for item in items:
        if item.get("url") and mm.upsert_job(item):
            added += 1
    mm.log_action("portal_hunter", "ingest_file", "success", f"Ingested {added} new jobs from {file_path}")
    return added


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Portal Job Hunter Agent")
    parser.add_argument("--hunt", action="store_true", help="Run live hunt across open portals")
    parser.add_argument("--links", action="store_true", help="Print targeted search links for all portals")
    parser.add_argument("--ingest", type=str, help="Ingest a JSON file of job listings")
    args = parser.parse_args()

    mm = MemoryManager()
    if args.ingest:
        n = ingest_file(mm, args.ingest)
        print(f"Ingested {n} new jobs.")
    if args.hunt:
        res = run_hunt(mm)
        print(json.dumps({"fetched": res["fetched"], "new_jobs": res["new_jobs"]}, indent=2))
    if args.links:
        print(json.dumps(generate_portal_search_links(mm.get_profile()), indent=2))
    if not any([args.hunt, args.links, args.ingest]):
        res = run_hunt(mm)
        print(json.dumps({"fetched": res["fetched"], "new_jobs": res["new_jobs"]}, indent=2))
