#!/usr/bin/env python3
"""
Writes the exam answer for every PYQ Bank question that has none
================================================================
Does what the "Write answer" button does, for one question after another. Start it and leave it: when the AI's
limit is reached or the internet drops, it waits and carries on by itself until every answer is written.
Answers you edited are never touched. Each answer is saved as soon as it is written, so you can also stop with
Ctrl+C (or restart the laptop) and run it again to continue. The app may be open or closed meanwhile.

Usage:
  .venv/bin/python scripts/generate_answers.py              all questions without an answer
  .venv/bin/python scripts/generate_answers.py --limit 20   only the next 20
  .venv/bin/python scripts/generate_answers.py --extend     only answers already written: add the book tables and
                                                            flowcharts and bring them to full length, keeping their text
  .venv/bin/python scripts/generate_answers.py --status     only show how many are left
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import threading
import time
from collections import Counter, deque
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Any, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.brain.ai_tutor import extend_exam_answer, generate_exam_answer, is_garbled, needs_extension  # noqa: E402
from app.brain.frequency import compute_repeat_clusters  # noqa: E402
from app.brain.llm_verifier import is_llm_configured  # noqa: E402
from app.brain.tracer import SourceTracer  # noqa: E402
from app.config import DATA_DIR, DB_PATH, UserSettings  # noqa: E402
from app.storage.cloud_backup import restore_hf_edits_snapshot  # noqa: E402
from app.storage.db import Database  # noqa: E402

LOG_PATH = DATA_DIR / "generate_answers.log"
RETRY_WAITS = (30, 90, 180)  # seconds; long enough for a per-minute limit or a busy spell to pass
LIMIT_RE = re.compile(r"429|503|quota|exhaust|overload|rate.?limit|timed? ?out|connect|unavailable", re.IGNORECASE)
DAY_LIMIT_RE = re.compile(r"per.?day|daily", re.IGNORECASE)
KEY_RE = re.compile(r"HTTP 40[13]|api key not valid|api_key_invalid|permission.?denied", re.IGNORECASE)
HOLD_DAY_LIMIT = 30 * 60  # check again this often until the daily limit resets
HOLD_OTHER = 10 * 60  # AI overloaded, or no internet
MAX_TRIES = 3  # per question, not counting times when nothing was getting through
NOTE_FIELDS_NOT_COPIED = {"question_id", "created_at", "updated_at"}


def note_state(note: Optional[dict[str, Any]], question: dict[str, Any]) -> str:
    """missing | short | recheck | done"""
    if not note:
        return "missing"
    if note.get("is_edited"):
        return "done"
    if is_garbled(note):
        return "recheck"
    if needs_extension(question, note):
        return "short"
    if int(note.get("schema_version") or 0) < 3:
        return "done"  # written before the relevance check existed
    # Written while the relevance check was unavailable, so it may hold extra content
    return "done" if (note.get("verification") or {}).get("relevance_checked") else "recheck"


def same_question_key(q: dict[str, Any], db: Database) -> Optional[tuple[str, str]]:
    """Papers repeat questions word for word; those can share one answer if the marks match too."""
    if db.get_sibling_parts(q):
        return None  # "Differentiate it from ..." means something else in every paper
    words = re.sub(r"[^a-z0-9]+", " ", str(q.get("stem") or "").lower()).strip()
    return (words, str(q.get("marks") or q.get("marks_label") or "")) if words else None


def log(line: str) -> None:
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {line}\n")


class Runner:
    def __init__(self, db: Database, settings: UserSettings, waits: tuple[int, ...] = RETRY_WAITS) -> None:
        self.db, self.settings, self.waits = db, settings, waits
        self.tracer = SourceTracer(db)
        self.stop = threading.Event()

    def write(self, qid: int) -> tuple[str, str]:
        """(result, detail) where result is written | not_covered | failed | limit | bad_key | stopped."""
        question = self.db.get_question(qid)
        if not question:
            return "failed", "question no longer exists"
        error = ""
        for pause in (0, *self.waits):
            if error and not LIMIT_RE.search(error):
                pause = min(pause, 2)  # a bad reply, not a limit: just ask again
            if self.stop.wait(pause):
                return "stopped", error
            # Written or edited in the app while this script was running
            stored = self.db.get_question_ai_note(qid)
            state = note_state(stored, question)
            if state == "done":
                return "written", "already there"
            maps = self.db.get_question_mappings(qid)
            try:
                if state == "short":
                    note = extend_exam_answer(question, maps, stored, self.db, self.settings, tracer=self.tracer)
                else:
                    note = generate_exam_answer(question, maps, self.db, self.settings, tracer=self.tracer)
            except ValueError as exc:
                return "not_covered", str(exc)
            except Exception as exc:
                error = re.sub(r"\s+", " ", str(exc))[:600]
                if KEY_RE.search(error):
                    return "bad_key", error
                if DAY_LIMIT_RE.search(error):
                    return "limit", error  # used up for today; waiting minutes will not help
                continue
            if note_state(note, question) in {"done", "short"}:  # short: the books had no more, or --extend comes next
                return "written", str(note.get("model") or "")
            error = "relevance check unavailable"
        return ("limit" if LIMIT_RE.search(error) else "failed"), error


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Write the exam answer for every PYQ Bank question that has none.")
    ap.add_argument("--limit", type=int, default=0, help="stop after this many questions")
    ap.add_argument("--extend", action="store_true",
                    help="only add to answers already written that are too short or lack the book table (never edited ones)")
    ap.add_argument("--workers", type=int, default=2, help="questions written at the same time (default 2)")
    ap.add_argument("--status", action="store_true", help="only show how many are left")
    args = ap.parse_args(argv)

    db = Database(DB_PATH)
    if not args.status:
        restore_hf_edits_snapshot(db)  # answers written or edited on the live site come first
    questions = db.list_questions(limit=1_000_000)
    by_id = {int(q["id"]): q for q in questions}
    states = {qid: note_state(db.get_question_ai_note(qid), q) for qid, q in by_id.items()}
    count = Counter(states.values())
    print(f"{len(questions)} questions: {count['done']} answered, {count['missing']} without an answer, "
          f"{count['short']} to extend, {count['recheck']} to check again")
    if args.status:
        return 0

    settings = UserSettings.load()
    settings.strong_models_only = bool(settings.gemini_api_key)
    if not is_llm_configured(settings):
        print("No AI key found in .env.")
        return 1

    wanted = {"short", "recheck"} if args.extend else {"missing", "recheck"}
    if args.extend:  # 5-mark questions first, they are the most common
        questions = sorted(questions, key=lambda q: abs(float(q.get("marks") or 5) - 5))
    # Same question, same marks: written once, then copied
    groups: dict[Any, list[int]] = {}
    ready: dict[Any, int] = {}
    for q in questions:
        qid = int(q["id"])
        key = (None if args.extend else same_question_key(q, db)) or qid
        if states[qid] in wanted:
            groups.setdefault(key, []).append(qid)
        elif states[qid] == "done" and not (db.get_question_ai_note(qid) or {}).get("is_edited"):
            ready.setdefault(key, qid)

    def copy_to(source: int, targets: list[int]) -> int:
        note = {k: v for k, v in (db.get_question_ai_note(source) or {}).items() if k not in NOTE_FIELDS_NOT_COPIED}
        copied = 0
        for t in targets:
            if note and note_state(db.get_question_ai_note(t), by_id[t]) != "done":
                db.upsert_question_ai_note(t, dict(note))
                copied += 1
        return copied

    copied = sum(copy_to(ready[k], groups.pop(k)) for k in list(groups) if k in ready)
    repeats = compute_repeat_clusters(db)["repeat_counts"]
    todo = sorted(groups.values(), key=lambda g: -repeats.get(g[0], 1))  # most asked first
    if args.limit:
        todo = todo[: args.limit]
    if copied:
        print(f"{copied} filled from the same question in another paper")
    if not todo:
        print("Nothing left to write.")
        return 0
    print(f"Writing {len(todo)} answers for {sum(map(len, todo))} questions. Leave this window open; Ctrl+C stops, and running it again continues.\n", flush=True)
    if sys.platform == "darwin":  # keep the Mac awake until this script ends
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])

    runner = Runner(db, settings)
    labels = {int(q["id"]): str(q.get("stem") or "")[:60] for q in questions}
    tally: Counter[str] = Counter()
    tries: Counter[int] = Counter()
    written_at_last_try: dict[int, int] = {}
    queue = deque(todo)
    running: dict[Future, list[int]] = {}
    hold = 0.0
    problem = ""
    session_start, session_done = time.time(), 0

    def give_up(result: str, qid: int, detail: str) -> None:
        tally[result] += 1
        log(f"{result}  question {qid}  {labels[qid]}  {detail}")

    def collect(fut: Future, group: list[int]) -> None:
        nonlocal copied, hold, problem, session_done
        qid = group[0]
        try:
            result, detail = fut.result()
            if result == "written":
                copied += copy_to(qid, group[1:])
        except Exception as exc:  # e.g. the database was busy
            result, detail = "failed", str(exc)[:300]
        if result == "stopped":
            return
        if result == "bad_key":
            problem = detail
            runner.stop.set()
            return
        if result in {"failed", "limit"}:
            # A failure while nothing gets through says nothing about the question itself
            if result == "failed" or tally["written"] > written_at_last_try.get(qid, 0):
                tries[qid] += 1
            written_at_last_try[qid] = tally["written"]
            log(f"retry  question {qid}  {labels[qid]}  {detail}")
            if result == "limit":
                hold = max(hold, HOLD_DAY_LIMIT if DAY_LIMIT_RE.search(detail) else HOLD_OTHER)
            if tries[qid] < MAX_TRIES:
                queue.append(group)  # again after the others
                return
            give_up("failed", qid, detail)
        elif result == "not_covered":
            give_up(result, qid, detail)
        else:
            tally["written"] += 1
        session_done += 1
        done = tally["written"] + tally["failed"] + tally["not_covered"]
        left = (time.time() - session_start) / session_done * (len(todo) - done) / 60
        eta = f"{left / 60:.1f} h" if left >= 90 else f"{left:.0f} min"
        mark = {"written": "ok", "not_covered": "not in the books"}.get(result, "FAILED")
        print(f"[{done}/{len(todo)}] {mark}  {labels[qid]}  (about {eta} left at this speed)", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        try:
            while (queue or running) and not (runner.stop.is_set() and not running):
                if hold and not running:
                    until = time.strftime("%a %H:%M", time.localtime(time.time() + hold))
                    print(f"  The AI limit is reached, or there is no internet. Waiting, next try {until}.", flush=True)
                    runner.stop.wait(hold)
                    hold = 0.0
                while queue and not hold and len(running) < max(1, args.workers) and not runner.stop.is_set():
                    group = queue.popleft()
                    running[pool.submit(runner.write, group[0])] = group
                if running:
                    finished, _ = wait(running, return_when=FIRST_COMPLETED)
                    for fut in finished:
                        collect(fut, running.pop(fut))
        except KeyboardInterrupt:
            # Answers still being written are dropped, not half saved; the next run writes them
            print(f"\nStopped. {tally['written']} written, all saved. Run the same command again to continue.", flush=True)
            os._exit(130)

    print(f"\nWritten: {tally['written']}   Copied to repeats: {copied}   "
          f"Not in the books: {tally['not_covered']}   Failed: {tally['failed']}")
    if problem:
        print(f"Stopped: the AI key in .env was refused. {problem}")
    if tally["failed"] or tally["not_covered"]:
        print(f"Reasons are in {LOG_PATH}")
    return 1 if problem else 0


if __name__ == "__main__":
    raise SystemExit(main())
