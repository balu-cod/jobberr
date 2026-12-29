#!/usr/bin/env python3
"""
Main Memory Handler for the Job Hunt & Tech Prep Agentic System.
Manages user profile ("about me"), agent action logs, discovered jobs,
tech context/skills, news headlines, algorithm challenge history, and
permission-gated task plans.
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "memory.db"
PROFILE_PATH = DATA_DIR / "profile.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MemoryManager:
    def __init__(self, db_path: Path = DB_PATH, profile_path: Path = PROFILE_PATH):
        self.db_path = Path(db_path)
        self.profile_path = Path(profile_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS agent_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT,
                    details_json TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    portal TEXT NOT NULL,
                    external_id TEXT,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    location TEXT,
                    role_type TEXT,
                    domain TEXT,
                    url TEXT NOT NULL UNIQUE,
                    description TEXT,
                    required_skills_json TEXT,
                    matched_skills_json TEXT,
                    missing_skills_json TEXT,
                    match_score INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'new',
                    discovered_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tech_context (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    url TEXT UNIQUE,
                    summary TEXT,
                    relevance_score INTEGER DEFAULT 0,
                    discovered_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS news_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    source TEXT NOT NULL,
                    url TEXT UNIQUE,
                    published_at TEXT,
                    fetched_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS algo_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    challenge_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    passed INTEGER NOT NULL,
                    tests_passed INTEGER NOT NULL,
                    tests_total INTEGER NOT NULL,
                    runtime_ms REAL,
                    feedback TEXT,
                    attempted_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS task_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL UNIQUE,
                    user_request TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
                    result_summary TEXT,
                    created_at TEXT NOT NULL,
                    executed_at TEXT
                );
                """
            )

    # ---- Profile ("About Me") ----
    def get_profile(self) -> Dict[str, Any]:
        if not self.profile_path.exists():
            return {}
        with open(self.profile_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def update_profile(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        profile = self.get_profile()
        profile.update(updates)
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.profile_path, "w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2)
        self.log_action("memory_manager", "update_profile", "success", f"Updated keys: {list(updates.keys())}")
        return profile

    def add_skill(self, skill: str) -> Dict[str, Any]:
        profile = self.get_profile()
        skills = profile.get("skills", [])
        if skill not in skills:
            skills.append(skill)
            profile["skills"] = skills
            return self.update_profile({"skills": skills})
        return profile

    # ---- Agent Action Logging ----
    def log_action(
        self,
        agent_name: str,
        action: str,
        status: str,
        summary: str = "",
        details: Optional[Dict[str, Any]] = None,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO agent_actions (agent_name, action, status, summary, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    agent_name,
                    action,
                    status,
                    summary,
                    json.dumps(details or {}),
                    utc_now(),
                ),
            )
            return cur.lastrowid

    def get_recent_actions(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_actions ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    # ---- Jobs ----
    def upsert_job(self, job: Dict[str, Any]) -> bool:
        """Insert job if URL not seen before. Returns True if newly inserted."""
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM jobs WHERE url = ?", (job["url"],)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE jobs SET
                        role_type = COALESCE(?, role_type),
                        domain = COALESCE(?, domain),
                        required_skills_json = COALESCE(?, required_skills_json),
                        matched_skills_json = COALESCE(?, matched_skills_json),
                        missing_skills_json = COALESCE(?, missing_skills_json),
                        match_score = COALESCE(?, match_score)
                    WHERE url = ?
                    """,
                    (
                        job.get("role_type"),
                        job.get("domain"),
                        json.dumps(job.get("required_skills", [])),
                        json.dumps(job.get("matched_skills", [])),
                        json.dumps(job.get("missing_skills", [])),
                        job.get("match_score", 0),
                        job["url"],
                    ),
                )
                return False
            conn.execute(
                """
                INSERT INTO jobs (
                    portal, external_id, title, company, location, role_type, domain,
                    url, description, required_skills_json, matched_skills_json,
                    missing_skills_json, match_score, status, discovered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.get("portal", "unknown"),
                    job.get("external_id", ""),
                    job["title"],
                    job["company"],
                    job.get("location", "Remote"),
                    job.get("role_type", "unknown"),
                    job.get("domain", "SWE"),
                    job["url"],
                    job.get("description", ""),
                    json.dumps(job.get("required_skills", [])),
                    json.dumps(job.get("matched_skills", [])),
                    json.dumps(job.get("missing_skills", [])),
                    job.get("match_score", 0),
                    job.get("status", "new"),
                    utc_now(),
                ),
            )
            return True

    def get_jobs(self, status: Optional[str] = None, limit: int = 25) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM jobs WHERE status = ? ORDER BY match_score DESC, id DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM jobs ORDER BY match_score DESC, id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def update_job_status(self, job_id: int, status: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))

    # ---- Tech Context ----
    def save_tech_context(self, items: List[Dict[str, Any]]) -> int:
        inserted = 0
        with self._connect() as conn:
            for item in items:
                try:
                    conn.execute(
                        """
                        INSERT INTO tech_context (topic, category, source, url, summary, relevance_score, discovered_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["topic"],
                            item.get("category", "trend"),
                            item.get("source", "web"),
                            item.get("url"),
                            item.get("summary", ""),
                            item.get("relevance_score", 0),
                            utc_now(),
                        ),
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    pass
        return inserted

    def get_recent_tech_context(self, limit: int = 15) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tech_context ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    # ---- News ----
    def save_news(self, items: List[Dict[str, Any]]) -> int:
        inserted = 0
        with self._connect() as conn:
            for item in items:
                try:
                    conn.execute(
                        """
                        INSERT INTO news_items (category, title, source, url, published_at, fetched_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item["category"],
                            item["title"],
                            item["source"],
                            item.get("url"),
                            item.get("published_at", ""),
                            utc_now(),
                        ),
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    pass
        return inserted

    def get_recent_news(self, category: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if category:
                rows = conn.execute(
                    "SELECT * FROM news_items WHERE category = ? ORDER BY id DESC LIMIT ?",
                    (category, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM news_items ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    # ---- Algorithm Attempts ----
    def log_algo_attempt(
        self,
        challenge_id: str,
        title: str,
        difficulty: str,
        passed: bool,
        tests_passed: int,
        tests_total: int,
        runtime_ms: float,
        feedback: str,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO algo_attempts (
                    challenge_id, title, difficulty, passed,
                    tests_passed, tests_total, runtime_ms, feedback, attempted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    challenge_id,
                    title,
                    difficulty,
                    1 if passed else 0,
                    tests_passed,
                    tests_total,
                    runtime_ms,
                    feedback,
                    utc_now(),
                ),
            )
            return cur.lastrowid

    def get_algo_stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM algo_attempts").fetchone()[0]
            passed = conn.execute("SELECT COUNT(*) FROM algo_attempts WHERE passed = 1").fetchone()[0]
            recent = conn.execute(
                "SELECT challenge_id, title, difficulty, passed, tests_passed, tests_total, attempted_at FROM algo_attempts ORDER BY id DESC LIMIT 10"
            ).fetchall()
            return {
                "total_attempts": total,
                "passed_attempts": passed,
                "recent": [dict(r) for r in recent],
            }

    # ---- Task Plans (Permission-gated Execution) ----
    def save_task_plan(self, task_id: str, user_request: str, steps: List[Dict[str, Any]]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO task_plans (task_id, user_request, steps_json, status, created_at)
                VALUES (?, ?, ?, 'PENDING_APPROVAL', ?)
                """,
                (task_id, user_request, json.dumps(steps), utc_now()),
            )

    def get_task_plan(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM task_plans WHERE task_id = ?", (task_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["steps"] = json.loads(d["steps_json"])
            return d

    def update_task_plan_status(self, task_id: str, status: str, result_summary: str = "") -> None:
        with self._connect() as conn:
            executed_at = utc_now() if status in ("EXECUTED", "FAILED") else None
            conn.execute(
                """
                UPDATE task_plans
                SET status = ?, result_summary = ?, executed_at = COALESCE(?, executed_at)
                WHERE task_id = ?
                """,
                (status, result_summary, executed_at, task_id),
            )

    def summary(self) -> Dict[str, Any]:
        with self._connect() as conn:
            return {
                "profile_name": self.get_profile().get("name", "User"),
                "skills_count": len(self.get_profile().get("skills", [])),
                "total_jobs": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
                "new_jobs": conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'new'").fetchone()[0],
                "tech_topics": conn.execute("SELECT COUNT(*) FROM tech_context").fetchone()[0],
                "news_items": conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0],
                "algo_attempts": conn.execute("SELECT COUNT(*) FROM algo_attempts").fetchone()[0],
                "pending_tasks": conn.execute("SELECT COUNT(*) FROM task_plans WHERE status = 'PENDING_APPROVAL'").fetchone()[0],
                "logged_actions": conn.execute("SELECT COUNT(*) FROM agent_actions").fetchone()[0],
            }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Memory Handler CLI")
    parser.add_argument("--summary", action="store_true", help="Print memory summary")
    parser.add_argument("--profile", action="store_true", help="Print user profile")
    parser.add_argument("--actions", type=int, default=0, help="Show N recent agent actions")
    parser.add_argument("--add-skill", type=str, help="Add a skill to user profile")
    args = parser.parse_args()

    mm = MemoryManager()
    if args.add_skill:
        p = mm.add_skill(args.add_skill)
        print(f"Skills now: {p['skills']}")
    if args.profile:
        print(json.dumps(mm.get_profile(), indent=2))
    if args.actions > 0:
        print(json.dumps(mm.get_recent_actions(args.actions), indent=2))
    if args.summary or not any([args.profile, args.actions, args.add_skill]):
        print(json.dumps(mm.summary(), indent=2))
