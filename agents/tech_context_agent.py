#!/usr/bin/env python3
"""
Tech Skills & Newer Context Gatherer Agent.
Discovers trending technologies, frameworks, and AI/SWE context from Dev.to & Hacker News,
and cross-references missing job skills in Memory to suggest high-ROI learning targets.
"""

import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import MemoryManager

HEADERS = {"User-Agent": "TechContextAgent/1.0"}


def fetch_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def gather_devto_trends(limit: int = 10) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        articles = fetch_json(f"https://dev.to/api/articles?top=1&per_page={limit}")
        for art in articles:
            tags = ", ".join(art.get("tag_list", []))
            items.append(
                {
                    "topic": art.get("title", "Untitled"),
                    "category": "tech_trend",
                    "source": "Dev.to",
                    "url": art.get("url", ""),
                    "summary": f"Tags: {tags} | Reactions: {art.get('public_reactions_count', 0)}",
                    "relevance_score": min(100, 50 + art.get("public_reactions_count", 0) // 10),
                }
            )
    except Exception as e:
        print(f"[Dev.to] fetch skipped: {e}", file=sys.stderr)
    return items


def gather_hn_tech_trends(limit: int = 10) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        data = fetch_json(f"https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage={limit}")
        for hit in data.get("hits", []):
            title = hit.get("title", "")
            if not title:
                continue
            items.append(
                {
                    "topic": title,
                    "category": "tech_trend",
                    "source": "HackerNews",
                    "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                    "summary": f"Points: {hit.get('points', 0)} | Comments: {hit.get('num_comments', 0)}",
                    "relevance_score": min(100, 50 + (hit.get("points", 0) or 0) // 15),
                }
            )
    except Exception as e:
        print(f"[HN Trends] fetch skipped: {e}", file=sys.stderr)
    return items


def compute_skill_gaps(mm: MemoryManager) -> List[Dict[str, Any]]:
    jobs = mm.get_jobs(limit=100)
    counter: Counter = Counter()
    for job in jobs:
        try:
            missing = json.loads(job.get("missing_skills_json") or "[]")
            for sk in missing:
                counter[sk] += 1
        except Exception:
            pass
    return [{"skill": k, "demand_count": v} for k, v in counter.most_common(10)]


def run_tech_context(mm: MemoryManager) -> Dict[str, Any]:
    trends = gather_devto_trends(8) + gather_hn_tech_trends(8)
    inserted = mm.save_tech_context(trends)
    skill_gaps = compute_skill_gaps(mm)

    mm.log_action(
        "tech_context_agent",
        "gather_tech_context",
        "success",
        f"Gathered {len(trends)} tech trends ({inserted} new); identified {len(skill_gaps)} skill gaps.",
    )
    return {
        "trends_fetched": len(trends),
        "new_trends": inserted,
        "top_skill_gaps": skill_gaps,
        "recent_trends": mm.get_recent_tech_context(10),
    }


if __name__ == "__main__":
    mm = MemoryManager()
    res = run_tech_context(mm)
    print(json.dumps(res, indent=2))
