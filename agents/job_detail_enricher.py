#!/usr/bin/env python3
"""
Job Detail Enricher Agent.
Cleans job descriptions, classifies role_type (internship vs full_time) and domain (SWE vs AI/ML),
extracts required technical skills, and scores each job against the user's profile in Memory.
"""

import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import MemoryManager

SKILL_TAXONOMY = [
    "Python", "JavaScript", "TypeScript", "Java", "C++", "Go", "Rust",
    "React", "Next.js", "Node.js", "FastAPI", "Django", "Flask", "Spring Boot",
    "SQL", "PostgreSQL", "MongoDB", "Redis", "GraphQL", "REST APIs",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Linux", "Git", "CI/CD",
    "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "Scikit-learn",
    "NLP", "LLM", "RAG", "LangChain", "Transformers", "Computer Vision",
    "Data Structures & Algorithms", "System Design", "Microservices",
]


def strip_html(raw: str) -> str:
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def classify_role(title: str, desc: str) -> Tuple[str, str]:
    combined = f"{title} {desc[:500]}".lower()
    if any(k in combined for k in ["intern", "internship", "co-op", "trainee"]):
        role_type = "internship"
    elif any(k in combined for k in ["junior", "new grad", "entry", "graduate", "associate"]):
        role_type = "entry_level"
    else:
        role_type = "full_time"

    if any(k in combined for k in ["machine learning", "ai ", "ai/", "ml ", "ml/", "llm", "deep learning", "data scientist", "pytorch", "nlp"]):
        domain = "AI/ML"
    elif any(k in combined for k in ["full stack", "fullstack", "frontend", "react"]):
        domain = "Full-Stack"
    elif any(k in combined for k in ["backend", "api", "distributed", "microservices"]):
        domain = "Backend"
    else:
        domain = "SWE"

    return role_type, domain


def extract_skills(text: str) -> List[str]:
    lowered = text.lower()
    found = []
    for skill in SKILL_TAXONOMY:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, lowered):
            found.append(skill)
    return found


def score_job(
    job_title: str,
    job_desc: str,
    required_skills: List[str],
    user_skills: List[str],
    preferred_locations: List[str],
    job_location: str,
) -> Tuple[int, List[str], List[str]]:
    user_set = {s.lower() for s in user_skills}
    matched = [s for s in required_skills if s.lower() in user_set]
    missing = [s for s in required_skills if s.lower() not in user_set]

    score = 35  # baseline for relevant SWE/AI role
    if required_skills:
        skill_ratio = len(matched) / len(required_skills)
        score += int(skill_ratio * 45)
    else:
        score += 20

    title_lower = job_title.lower()
    if any(k in title_lower for k in ["intern", "junior", "entry", "new grad", "ml", "ai", "software"]):
        score += 10

    loc_lower = (job_location or "").lower()
    if any(loc.lower() in loc_lower for loc in preferred_locations) or "remote" in loc_lower:
        score += 10

    return min(100, score), matched, missing


def enrich_jobs(mm: MemoryManager, limit: int = 100) -> Dict[str, Any]:
    profile = mm.get_profile()
    user_skills = profile.get("skills", [])
    preferred_locations = profile.get("preferred_locations", ["Remote", "India"])

    jobs = mm.get_jobs(limit=limit)
    enriched_count = 0
    for job in jobs:
        clean_desc = strip_html(job.get("description", ""))
        role_type, domain = classify_role(job["title"], clean_desc)
        req_skills = extract_skills(f"{job['title']} {clean_desc}")
        score, matched, missing = score_job(
            job["title"],
            clean_desc,
            req_skills,
            user_skills,
            preferred_locations,
            job.get("location", ""),
        )
        mm.upsert_job(
            {
                "url": job["url"],
                "title": job["title"],
                "company": job["company"],
                "role_type": role_type,
                "domain": domain,
                "required_skills": req_skills,
                "matched_skills": matched,
                "missing_skills": missing,
                "match_score": score,
            }
        )
        enriched_count += 1

    mm.log_action(
        "job_detail_enricher",
        "enrich_jobs",
        "success",
        f"Enriched & scored {enriched_count} job listings against user profile.",
    )
    return {"enriched": enriched_count}


if __name__ == "__main__":
    mm = MemoryManager()
    result = enrich_jobs(mm)
    top_jobs = mm.get_jobs(limit=5)
    print(json.dumps({"enriched": result["enriched"], "top_5": [
        {
            "title": j["title"],
            "company": j["company"],
            "portal": j["portal"],
            "role_type": j["role_type"],
            "domain": j["domain"],
            "match_score": j["match_score"],
            "url": j["url"],
        } for j in top_jobs
    ]}, indent=2))
