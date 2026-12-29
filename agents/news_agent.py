#!/usr/bin/env python3
"""
Daily Tech & Local News Gatherer Agent.
Fetches top Tech News and Local News headlines via public RSS/APIs,
stores them in Memory, and formats a crisp headline report for messaging.
"""

import json
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import MemoryManager

HEADERS = {"User-Agent": "NewsGathererAgent/1.0"}


def fetch_rss(url: str, category: str, source_name: str, limit: int = 8) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=12) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            if title:
                items.append(
                    {
                        "category": category,
                        "title": title,
                        "source": source_name,
                        "url": link,
                        "published_at": pub_date,
                    }
                )
    except Exception as e:
        print(f"[{source_name}] RSS fetch skipped: {e}", file=sys.stderr)
    return items


def fetch_hn_headlines(limit: int = 6) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        req = urllib.request.Request(
            f"https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage={limit}",
            headers=HEADERS,
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        for hit in data.get("hits", []):
            title = hit.get("title", "")
            if title:
                items.append(
                    {
                        "category": "tech",
                        "title": title,
                        "source": "Hacker News",
                        "url": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                        "published_at": hit.get("created_at", ""),
                    }
                )
    except Exception as e:
        print(f"[HN News] fetch skipped: {e}", file=sys.stderr)
    return items


def run_news_gather(mm: MemoryManager) -> Dict[str, Any]:
    profile = mm.get_profile()
    local_query = profile.get("local_news_query", "India technology startups")
    eq = urllib.parse.quote_plus(local_query)

    tech_news = []
    tech_news.extend(fetch_hn_headlines(6))
    tech_news.extend(fetch_rss("https://techcrunch.com/feed/", "tech", "TechCrunch", 5))

    local_news = []
    local_news.extend(
        fetch_rss(
            f"https://news.google.com/rss/search?q={eq}&hl=en-IN&gl=IN&ceid=IN:en",
            "local",
            f"Google News ({profile.get('location', 'Local')})",
            6,
        )
    )

    all_news = tech_news + local_news
    inserted = mm.save_news(all_news)

    mm.log_action(
        "news_agent",
        "gather_news",
        "success",
        f"Fetched {len(tech_news)} tech & {len(local_news)} local headlines ({inserted} new).",
    )
    return {
        "tech_headlines": tech_news[:8],
        "local_headlines": local_news[:6],
        "newly_saved": inserted,
    }


def format_headlines_message(news_data: Dict[str, Any]) -> str:
    lines = ["📰 *DAILY TECH & LOCAL HEADLINES*", ""]
    lines.append("💻 *Tech News:*")
    for i, item in enumerate(news_data.get("tech_headlines", [])[:6], 1):
        lines.append(f"{i}. {item['title']} ({item['source']})")
    lines.append("")
    lines.append("📍 *Local & Startup News:*")
    for i, item in enumerate(news_data.get("local_headlines", [])[:5], 1):
        lines.append(f"{i}. {item['title']} ({item['source']})")
    return "\n".join(lines)


if __name__ == "__main__":
    mm = MemoryManager()
    data = run_news_gather(mm)
    print(format_headlines_message(data))
