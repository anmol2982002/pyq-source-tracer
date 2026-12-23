"""Stored answers to past-year questions.

Written in batches, reviewed by a doctor, and only read by students. One file per Learn topic:

    backend/app/answer_content/<topic key>.json     format in docs/ANSWER_GUIDE.md
    backend/app/answer_content/index.json           question text -> [file, answer id]

The index is written by `scripts/content.py check`. Questions are matched by their text, not their
database id, so answers survive a re-index of the papers.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

ANSWER_DIR = Path(__file__).resolve().parent.parent / "answer_content"

_MARKS_RE = re.compile(r"\[[^\]]*\]\s*$")
_CITE_RE = re.compile(r"\s*\[(?:(?:Rosen|Tintinalli)[^\]]*|Std|(?:[A-Z][\w./&;-]*\s){1,4}\d{4})\]")


def question_key(text: str) -> str:
    """Letters and digits only, without the marks, so small typing differences still match."""
    return re.sub(r"[^a-z0-9]+", "", _MARKS_RE.sub("", str(text or "").strip()).lower())


@lru_cache(maxsize=64)
def _load(path: str, _mtime: float) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read(path: Path) -> Any:
    return _load(str(path), path.stat().st_mtime) if path.exists() else None


def has_answer(question: dict[str, Any], content_dir: Path = ANSWER_DIR) -> bool:
    return question_key(question.get("stem")) in (_read(content_dir / "index.json") or {})


def find_answer(question: dict[str, Any], content_dir: Path = ANSWER_DIR) -> Optional[dict[str, Any]]:
    hit = (_read(content_dir / "index.json") or {}).get(question_key(question.get("stem")))
    if not hit:
        return None
    data = _read(content_dir / f"{hit[0]}.json") or {}
    return next((a for a in data.get("answers", []) if a.get("id") == hit[1]), None)


def strip_citations(text: str) -> str:
    return _CITE_RE.sub("", text)


def student_view(answer: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """What a student sees: the answer alone. Citations and checking notes stay in the file."""
    if not answer:
        return None
    keep = {k: answer[k] for k in ("id", "title", "opening", "sections", "traps") if answer.get(k)}

    def clean(v: Any) -> Any:
        if isinstance(v, str):
            return v if v.lstrip().startswith("<svg") else strip_citations(v)
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items() if k != "source_tag"}
        return v

    return clean(keep)


def as_text(node: Any) -> str:
    """Plain text of an answer or a notes section, for the doubt chat."""
    if isinstance(node, str):
        return "" if node.lstrip().startswith("<svg") else node.replace("**", "")
    if isinstance(node, list):
        if node and all(isinstance(x, str) for x in node):
            return " | ".join(as_text(x) for x in node if x)
        return "\n".join(filter(None, (as_text(x) for x in node)))
    if isinstance(node, dict):
        skip = {"type", "id", "svg", "alt", "kind", "to", "source_pages", "to_check", "doctor_checked", "questions", "marks"}
        return "\n".join(filter(None, (as_text(v) for k, v in node.items() if k not in skip)))
    return ""
