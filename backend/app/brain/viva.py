"""Stored viva answers, one Markdown file per question sheet in `backend/app/viva/`.

The format is described in docs/VIVA_GUIDE.md. Answers are written in advance and
checked against the books; nothing is generated when a student opens the page.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from app.brain.summaries import _chapters, _parse

VIVA_DIR = Path(__file__).resolve().parent.parent / "viva"
# Tintinalli's printed page numbers are this many behind the pages of its PDF.
TINTINALLI_OFFSET = 45

_FIELD = re.compile(r"^(sheet|star|say): *(.*)$")


def _split(body: str) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """Notes (the algorithm and its steps) and the questions, both in page order."""
    sections: list[dict[str, str]] = []
    questions: list[dict[str, Any]] = []
    group = ""
    lines: list[str] = []
    fence = 0
    for line in body.split("\n"):
        if re.match(r"^:::\w", line):
            fence += 1
        elif re.match(r"^:::\s*$", line):
            fence = max(0, fence - 1)
        if not fence and (m := re.match(r"^# (.+)$", line)):
            group = m[1].strip()
            lines = []
            continue
        if not fence and (m := re.match(r"^## (Q: )?(.+)$", line)):
            lines = []
            title = m[2].strip()
            if m[1]:
                questions.append({"n": len(questions) + 1, "q": title, "group": group,
                                  "sheet": [], "star": 0, "say": "", "_lines": lines, "_head": True})
            else:
                sections.append({"title": title, "_lines": lines})
            continue
        if questions and questions[-1]["_lines"] is lines and questions[-1]["_head"]:
            q = questions[-1]
            if m := _FIELD.match(line):
                if m[1] == "sheet":
                    q["sheet"] = [s.strip() for s in m[2].split(" || ") if s.strip()]
                elif m[1] == "star":
                    q["star"] = int(m[2])
                else:
                    q["say"] = m[2].strip()
                continue
            q["_head"] = False
        lines.append(line)
    for part in [*sections, *questions]:
        part["body"] = "\n".join(part.pop("_lines")).strip()
        part.pop("_head", None)
    return sections, questions


@lru_cache(maxsize=64)
def _load(path: str, _mtime: int) -> dict[str, Any]:
    meta, body = _parse(Path(path).read_text(encoding="utf-8"))
    sections, questions = _split(body)
    return {
        "id": Path(path).stem,
        "title": meta.get("title", ""),
        "icon": meta.get("icon", "activity"),
        "order": int(meta.get("order", 99)),
        "sheet": meta.get("sheet", ""),
        "chapters": [c.strip() for c in meta.get("chapters", "").split(",") if c.strip()],
        "blurb": meta.get("blurb", ""),
        "keywords": meta.get("keywords", ""),
        "sections": sections,
        "questions": questions,
    }


def _topics() -> list[dict[str, Any]]:
    files = [_load(str(p), p.stat().st_mtime_ns) for p in VIVA_DIR.glob("*.md")]
    return sorted(files, key=lambda t: t["order"])


def list_viva() -> list[dict[str, Any]]:
    """Every topic with its question titles, enough for the topic cards and the search."""
    return [
        {
            **{k: t[k] for k in ("id", "title", "icon", "sheet", "blurb", "keywords")},
            "questions": [{k: q[k] for k in ("n", "q", "group", "sheet", "star")} for q in t["questions"]],
        }
        for t in _topics()
    ]


def rosen_pages() -> list[dict[str, Any]]:
    """Where each chapter's printed pages sit in the PDF.

    A chapter ends where the next one starts: the PDF range in the index runs a page
    or two past the end, over the blank or reference pages between chapters.
    """
    numbered = sorted((c for c in _chapters() if c["first_page"]), key=lambda c: c["first_page"])
    ends = [c["first_page"] - 1 for c in numbered[1:]] + [numbered[-1]["first_page"] + 40]
    return [
        {"id": c["id"], "title": c["title"], "first": c["first_page"], "last": end, "pdf": c["pdf_start"]}
        for c, end in zip(numbered, ends)
    ]


def get_viva(topic_id: str) -> Optional[dict[str, Any]]:
    topic = next((t for t in _topics() if t["id"] == topic_id), None)
    if not topic:
        return None
    text = "\n".join(p["body"] + p.get("say", "") for p in [*topic["sections"], *topic["questions"]])
    cited: set[int] = set()
    for refs in re.findall(r"\{R ([^}]+)\}", text):
        for part in re.split(r"[,;]", re.sub(r";\s*T .*", "", refs)):
            nums = [int(n) for n in re.findall(r"\d+", part)]
            if nums:
                cited.update(range(nums[0], nums[-1] + 1))
    pages = [c for c in rosen_pages() if any(c["first"] <= p <= c["last"] for p in cited)]
    return {**topic, "rosen": pages, "tintinalli_offset": TINTINALLI_OFFSET}
