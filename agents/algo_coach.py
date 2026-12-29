#!/usr/bin/env python3
"""
Algorithm & Tech Interview Prep Agent.
1. Serves algorithm & AI/ML design challenges and generates starter files.
2. Runs an automated Answer Checking Phase against test cases in a sandboxed subprocess,
   measures runtime, provides feedback, and logs results in Memory.
"""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memory.memory_manager import BASE_DIR, MemoryManager

CHALLENGES_DIR = BASE_DIR / "challenges"

CHALLENGES: List[Dict[str, Any]] = [
    {
        "id": "two_sum_stream",
        "title": "Two Sum Pair Finder",
        "difficulty": "Easy",
        "topic": "Arrays & Hashing",
        "prompt": (
            "Given a list of integers `nums` and an integer `target`, return indices `[i, j]` "
            "(with `i < j`) of the two numbers such that they add up to `target`.\n"
            "Target Time Complexity: O(n), Space Complexity: O(n)."
        ),
        "func_name": "solve",
        "starter_code": (
            "def solve(nums: list[int], target: int) -> list[int]:\n"
            "    # Write your O(n) algorithm here\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
            {"args": [[3, 2, 4], 6], "expected": [1, 2]},
            {"args": [[3, 3], 6], "expected": [0, 1]},
            {"args": [[-1, -2, -3, -4, -5], -8], "expected": [2, 4]},
        ],
        "hint": "Use a hash map storing value -> index as you iterate.",
    },
    {
        "id": "longest_unique_substring",
        "title": "Longest Substring Without Repeating Characters",
        "difficulty": "Medium",
        "topic": "Sliding Window",
        "prompt": (
            "Given a string `s`, find the length of the longest substring without repeating characters.\n"
            "Target Time Complexity: O(n), Space Complexity: O(min(n, charset))."
        ),
        "func_name": "solve",
        "starter_code": (
            "def solve(s: str) -> int:\n"
            "    # Design your sliding window algorithm here\n"
            "    pass\n"
        ),
        "tests": [
            {"args": ["abcabcbb"], "expected": 3},
            {"args": ["bbbbb"], "expected": 1},
            {"args": ["pwwkew"], "expected": 3},
            {"args": [""], "expected": 0},
            {"args": ["dvdf"], "expected": 3},
        ],
        "hint": "Track the last seen index of each character and move the left pointer forward.",
    },
    {
        "id": "top_k_rag_similarity",
        "title": "Top-K Cosine Similarity Retriever (AI/ML Core)",
        "difficulty": "Medium",
        "topic": "AI/ML & Vector Search",
        "prompt": (
            "Given a `query` vector (list of floats), a list of `docs` vectors (list of list of floats), "
            "and an integer `k`, return the indices of the top `k` most similar documents sorted by "
            "descending cosine similarity (tie-break by smaller index).\n"
            "If a vector has zero norm, treat its cosine similarity as 0.0."
        ),
        "func_name": "solve",
        "starter_code": (
            "import math\n\n"
            "def solve(query: list[float], docs: list[list[float]], k: int) -> list[int]:\n"
            "    # Compute cosine similarity and return top k indices\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [[1.0, 0.0], [[1.0, 0.0], [0.0, 1.0], [0.8, 0.6]], 2], "expected": [0, 2]},
            {"args": [[0.0, 0.0], [[1.0, 2.0], [3.0, 4.0]], 1], "expected": [0]},
            {"args": [[1.0, 1.0], [[2.0, 2.0], [1.0, 0.0], [1.0, 1.0]], 2], "expected": [0, 2]},
        ],
        "hint": "cos(a, b) = dot(a, b) / (norm(a) * norm(b)). Sort with key (-score, idx).",
    },
    {
        "id": "course_schedule_dag",
        "title": "Course Schedule Dependency Checker",
        "difficulty": "Medium",
        "topic": "Graphs & Topological Sort",
        "prompt": (
            "There are `num_courses` courses labeled 0 to num_courses-1. "
            "Given `prerequisites` as pairs `[course, prereq]`, return `True` if you can finish all courses "
            "(i.e., no cycle in the dependency graph), else `False`.\n"
            "Target Time Complexity: O(V + E)."
        ),
        "func_name": "solve",
        "starter_code": (
            "from collections import deque\n\n"
            "def solve(num_courses: int, prerequisites: list[list[int]]) -> bool:\n"
            "    # Use Kahn's BFS topological sort or 3-color DFS\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [2, [[1, 0]]], "expected": True},
            {"args": [2, [[1, 0], [0, 1]]], "expected": False},
            {"args": [4, [[1, 0], [2, 1], [3, 2]]], "expected": True},
            {"args": [3, [[0, 1], [1, 2], [2, 0]]], "expected": False},
        ],
        "hint": "Count in-degrees; enqueue 0-indegree nodes and pop until queue is empty.",
    },
    {
        "id": "valid_parentheses",
        "title": "Balanced Brackets Validator",
        "difficulty": "Easy",
        "topic": "Stacks",
        "prompt": (
            "Given a string `s` containing just `(`, `)`, `{`, `}`, `[`, `]`, "
            "return `True` if the input string is valid, else `False`.\n"
            "Target Time Complexity: O(n), Space Complexity: O(n)."
        ),
        "func_name": "solve",
        "starter_code": (
            "def solve(s: str) -> bool:\n"
            "    # Use a stack to match opening and closing brackets\n"
            "    pass\n"
        ),
        "tests": [
            {"args": ["()[]{}"], "expected": True},
            {"args": ["(]"], "expected": False},
            {"args": ["([{}])"], "expected": True},
            {"args": ["(("], "expected": False},
        ],
        "hint": "Push opening brackets onto a stack; on closing bracket, verify top matches.",
    },
    {
        "id": "merge_intervals",
        "title": "Merge Overlapping Intervals",
        "difficulty": "Medium",
        "topic": "Sorting & Intervals",
        "prompt": (
            "Given an array of `intervals` where `intervals[i] = [start, end]`, "
            "merge all overlapping intervals and return the sorted non-overlapping intervals.\n"
            "Target Time Complexity: O(n log n)."
        ),
        "func_name": "solve",
        "starter_code": (
            "def solve(intervals: list[list[int]]) -> list[list[int]]:\n"
            "    # Sort by start time and merge overlapping ranges\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]]},
            {"args": [[[1, 4], [4, 5]]], "expected": [[1, 5]]},
            {"args": [[[5, 7], [1, 3]]], "expected": [[1, 3], [5, 7]]},
        ],
        "hint": "Sort intervals by start; compare current start with last merged end.",
    },
    {
        "id": "softmax_stable",
        "title": "Numerically Stable Softmax (AI/ML Core)",
        "difficulty": "Easy",
        "topic": "AI/ML Math & Numerical Stability",
        "prompt": (
            "Given a list of logits `x` (list of floats), return the softmax probabilities "
            "rounded to 4 decimal places each. Must handle large logits without overflow.\n"
            "Hint: subtract max(x) before exponentiating."
        ),
        "func_name": "solve",
        "starter_code": (
            "import math\n\n"
            "def solve(x: list[float]) -> list[float]:\n"
            "    # Implement max-shifted softmax and round each element to 4 decimals\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [[1.0, 2.0, 3.0]], "expected": [0.09, 0.2447, 0.6652]},
            {"args": [[1000.0, 1000.0]], "expected": [0.5, 0.5]},
            {"args": [[0.0, 0.0, 0.0]], "expected": [0.3333, 0.3333, 0.3333]},
        ],
        "hint": "m = max(x); exps = [math.exp(v - m) for v in x]; s = sum(exps).",
    },
    {
        "id": "lru_cache_ops",
        "title": "LRU Cache Simulator",
        "difficulty": "Medium",
        "topic": "System Design & OrderedDict",
        "prompt": (
            "Simulate an LRU Cache of given `capacity` over a list of `ops`: "
            "each op is `['put', key, val]` or `['get', key]`. "
            "Return a list of results for every `'get'` op (`-1` if missing)."
        ),
        "func_name": "solve",
        "starter_code": (
            "from collections import OrderedDict\n\n"
            "def solve(capacity: int, ops: list[list]) -> list[int]:\n"
            "    # Use OrderedDict (move_to_end / popitem) for O(1) get and put\n"
            "    pass\n"
        ),
        "tests": [
            {"args": [2, [["put", 1, 1], ["put", 2, 2], ["get", 1], ["put", 3, 3], ["get", 2], ["get", 3]]], "expected": [1, -1, 3]},
            {"args": [1, [["put", 1, 10], ["put", 2, 20], ["get", 1], ["get", 2]]], "expected": [-1, 20]},
        ],
        "hint": "OrderedDict.move_to_end(key) marks recently used; popitem(last=False) evicts LRU.",
    },
]


def get_challenge(challenge_id: Optional[str] = None) -> Dict[str, Any]:
    if challenge_id:
        for ch in CHALLENGES:
            if ch["id"] == challenge_id:
                return ch
        raise ValueError(f"Unknown challenge ID: {challenge_id}")
    return CHALLENGES[0]


def prepare_challenge(mm: MemoryManager, challenge_id: Optional[str] = None) -> Dict[str, Any]:
    CHALLENGES_DIR.mkdir(parents=True, exist_ok=True)
    if not challenge_id:
        stats = mm.get_algo_stats()
        idx = stats["total_attempts"] % len(CHALLENGES)
        ch = CHALLENGES[idx]
    else:
        ch = get_challenge(challenge_id)

    sol_path = CHALLENGES_DIR / f"{ch['id']}_solution.py"
    if not sol_path.exists():
        sol_path.write_text(ch["starter_code"], encoding="utf-8")

    mm.log_action(
        "algo_coach",
        "prepare_challenge",
        "success",
        f"Prepared challenge '{ch['title']}' ({ch['difficulty']}) at {sol_path}",
    )
    return {
        "id": ch["id"],
        "title": ch["title"],
        "difficulty": ch["difficulty"],
        "topic": ch["topic"],
        "prompt": ch["prompt"],
        "solution_file": str(sol_path),
        "sample_test": ch["tests"][0],
    }


def check_solution(mm: MemoryManager, challenge_id: str, solution_path: str) -> Dict[str, Any]:
    ch = get_challenge(challenge_id)
    sol_file = Path(solution_path).resolve()
    if not sol_file.exists():
        return {"passed": False, "error": f"Solution file not found: {sol_file}"}

    harness = f"""
import json, sys, time
sys.path.insert(0, {str(sol_file.parent)!r})
import importlib.util
spec = importlib.util.spec_from_file_location("user_sol", {str(sol_file)!r})
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
fn = getattr(mod, {ch['func_name']!r})

tests = {json.dumps(ch['tests'])}
results = []
start = time.perf_counter()
for i, t in enumerate(tests):
    try:
        actual = fn(*t["args"])
        ok = (actual == t["expected"])
        results.append({{"test": i + 1, "ok": ok, "expected": t["expected"], "actual": actual}})
    except Exception as e:
        results.append({{"test": i + 1, "ok": False, "error": str(e)}})
elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
print(json.dumps({{"results": results, "runtime_ms": elapsed_ms}}))
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tf:
        tf.write(harness)
        harness_path = tf.name

    try:
        proc = subprocess.run(
            [sys.executable, harness_path],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0:
            feedback = f"Runtime/Syntax Error: {proc.stderr.strip()}"
            mm.log_algo_attempt(ch["id"], ch["title"], ch["difficulty"], False, 0, len(ch["tests"]), 0.0, feedback)
            return {"passed": False, "error": feedback}

        data = json.loads(proc.stdout.strip())
        results = data["results"]
        tests_passed = sum(1 for r in results if r["ok"])
        tests_total = len(results)
        all_passed = tests_passed == tests_total
        feedback = (
            "All test cases passed! Great job."
            if all_passed
            else f"{tests_passed}/{tests_total} passed. Hint: {ch['hint']}"
        )
        mm.log_algo_attempt(
            ch["id"],
            ch["title"],
            ch["difficulty"],
            all_passed,
            tests_passed,
            tests_total,
            data["runtime_ms"],
            feedback,
        )
        mm.log_action(
            "algo_coach",
            "check_solution",
            "success" if all_passed else "partial",
            f"Checked {ch['id']}: {tests_passed}/{tests_total} tests passed ({data['runtime_ms']} ms).",
        )
        return {
            "challenge_id": ch["id"],
            "passed": all_passed,
            "tests_passed": tests_passed,
            "tests_total": tests_total,
            "runtime_ms": data["runtime_ms"],
            "feedback": feedback,
            "details": results,
        }
    except subprocess.TimeoutExpired:
        feedback = "Time Limit Exceeded (>5s). Check for infinite loops or suboptimal complexity."
        mm.log_algo_attempt(ch["id"], ch["title"], ch["difficulty"], False, 0, len(ch["tests"]), 5000.0, feedback)
        return {"passed": False, "error": feedback}
    finally:
        Path(harness_path).unlink(missing_ok=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Algorithm & Tech Prep Coach")
    parser.add_argument("--list", action="store_true", help="List all challenges")
    parser.add_argument("--next", action="store_true", help="Prepare next challenge")
    parser.add_argument("--challenge", type=str, help="Prepare specific challenge ID")
    parser.add_argument("--check", type=str, help="Check solution for challenge ID")
    parser.add_argument("--file", type=str, help="Path to solution .py file")
    parser.add_argument("--stats", action="store_true", help="Show attempt stats")
    args = parser.parse_args()

    mm = MemoryManager()
    if args.list:
        print(json.dumps([{"id": c["id"], "title": c["title"], "difficulty": c["difficulty"], "topic": c["topic"]} for c in CHALLENGES], indent=2))
    elif args.check:
        sol_file = args.file or str(CHALLENGES_DIR / f"{args.check}_solution.py")
        print(json.dumps(check_solution(mm, args.check, sol_file), indent=2))
    elif args.stats:
        print(json.dumps(mm.get_algo_stats(), indent=2))
    else:
        print(json.dumps(prepare_challenge(mm, args.challenge), indent=2))
