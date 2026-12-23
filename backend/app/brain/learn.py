"""Learn section: one list of topics, each with our own notes.

Students see subjects and topics, never the two textbooks as separate shelves. Which chapters of
Rosen's and Tintinalli's feed a topic is recorded in `learn_topics.json`; every chapter of both books
appears there exactly once. Notes are plain JSON files named after the topic, so they ship with the app
and survive a re-index of the books:

    backend/app/learn_content/<topic key>.json     e.g. chest-pain.json

A notes file holds (every key is optional except `sections`):

    {
      "summary": "One or two sentences. **bold** is supported everywhere.",
      "quick_revision": ["..."],
      "sections": [
        {"heading": "Management", "bullets": ["..."], "blocks": [<block>, ...]}
      ],
      "mnemonics": [{"title", "hook", "breakdown"}],
      "traps": [{"trap", "truth"}],
      "pearls": ["..."],
      "sources": [{"tag", "detail", "url"}]
    }

A block is one visual, placed after its section's bullets:

    {"type": "table", "title", "headers": [], "rows": [[]]}
    {"type": "flowchart", "title", "steps": [{"title", "detail", "branch"}]}
    {"type": "decision_tree", "title", "nodes": [{"id", "label", "detail", "kind", "branches": [{"cond", "to"}]}]}
    {"type": "mindmap", "title", "root", "branches": [{"label", "items": []}]}
    {"type": "timeline", "title", "phases": [{"time", "title", "actions": []}]}
    {"type": "drugs", "items": [{"drug", "route", "dose", "role", "caution"}]}
    {"type": "scoring", "name", "cutoff", "items": [{"criterion", "points"}]}
    {"type": "figure", "title", "svg": "<svg viewBox=...>", "caption", "alt"}   our own drawing, never a copied one

`guideline_changes`: [{"topic", "book", "now", "source"}] is shown as "What has changed since the books".
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from app.storage.db import Database

LEARN_CONTENT_DIR = Path(__file__).resolve().parent.parent / "learn_content"
LEARN_TOPICS_PATH = Path(__file__).resolve().parent.parent / "learn_topics.json"

_CHAPTER_RE = re.compile(r"^(e?\d+[a-z]?)\s*(?:[-–—:.]\s*)?\s+(.+)$", re.I)
_GROUP_RE = re.compile(r"^section\s+\d+\s*[:.\-–—]?\s*", re.I)


def book_slug(title: str) -> str:
    """"Rosen's Emergency Medicine ..." -> "rosen"."""
    words = str(title or "").strip().split()
    first = re.sub(r"['’]s?$", "", words[0]) if words else ""
    return re.sub(r"[^a-z0-9]+", "-", first.lower()).strip("-") or "book"


def _chapter_entry(sec: dict[str, Any], page_offset: int) -> dict[str, Any]:
    raw = re.sub(r"\*+$", "", str(sec["title"] or "")).strip()
    m = _CHAPTER_RE.match(raw)
    num, title = (m.group(1).lower(), m.group(2).strip()) if m else ("", raw)
    key = num or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or str(sec["id"])
    return {
        "id": int(sec["id"]),
        "key": key,
        "num": num,
        "title": title,
        "start_page": int(sec["start_pdf_page"]) + page_offset,
        "end_page": int(sec["end_pdf_page"]) + page_offset,
    }


def _clean_group_title(title: str) -> str:
    # "Enviroment" is a typo in Rosen's embedded table of contents.
    return _GROUP_RE.sub("", str(title or "").strip()).replace("Enviroment", "Environment") or "Chapters"


def list_book_chapters(db: Database) -> list[dict[str, Any]]:
    """Every indexed book with its chapters grouped by textbook section."""
    out: list[dict[str, Any]] = []
    with db.session() as conn:
        books = [dict(r) for r in conn.execute("SELECT id, title, page_offset FROM books ORDER BY title").fetchall()]
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, book_id, parent_id, level, title, start_pdf_page, end_pdf_page FROM sections "
                "WHERE level <= 3 ORDER BY book_id, start_pdf_page, id"
            ).fetchall()
        ]
    children: dict[int, list[dict[str, Any]]] = {}
    for r in rows:
        if r["parent_id"] is not None:
            children.setdefault(int(r["parent_id"]), []).append(r)

    for book in books:
        slug = book_slug(book["title"])
        offset = int(book["page_offset"] or 0)
        groups: list[dict[str, Any]] = []

        def add_group(title: str, part: str, chapters: list[dict[str, Any]]) -> None:
            entries = [_chapter_entry(c, offset) for c in chapters]
            if entries:
                groups.append({"title": title, "part": part, "chapters": entries})

        for top in (r for r in rows if r["book_id"] == book["id"] and r["parent_id"] is None):
            kids = children.get(int(top["id"]), [])
            title = str(top["title"] or "").strip()
            if re.match(r"^part\b", title, re.I):
                part = re.sub(r"^part\s+[ivxlc\d]+\s*[:.\-–—]?\s*", "", title, flags=re.I)
                for sec in kids:
                    add_group(_clean_group_title(sec["title"]), part, children.get(int(sec["id"]), []))
            elif title.lower().startswith("e section"):
                add_group("Online chapters", "", kids)
            else:
                add_group(_clean_group_title(title), "", kids)
        out.append({"id": int(book["id"]), "slug": slug, "title": book["title"], "groups": groups})
    return out


@lru_cache(maxsize=1)
def topic_tree() -> list[dict[str, Any]]:
    """Subjects > groups > topics, as written in learn_topics.json."""
    return json.loads(LEARN_TOPICS_PATH.read_text(encoding="utf-8"))["units"]


def _chapter_index(db: Database) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (book["slug"], c["key"]): {**c, "book_id": book["id"], "book_title": book["title"]}
        for book in list_book_chapters(db)
        for group in book["groups"]
        for c in group["chapters"]
    }


def _topic_chapters(topic: dict[str, Any], index: dict[tuple[str, str], dict[str, Any]]) -> list[dict[str, Any]]:
    refs = [(slug, key) for slug in ("rosen", "tintinalli") for key in topic.get(slug, [])]
    return [index[r] for r in refs if r in index]


def list_learn_units(db: Database, content_dir: Path = LEARN_CONTENT_DIR) -> list[dict[str, Any]]:
    """The topic list. `chapter_ids` ties past questions, which are traced to a chapter, to a topic."""
    index = _chapter_index(db)
    ready = {p.stem for p in content_dir.glob("*.json")}
    return [
        {
            "key": unit["key"],
            "groups": [
                {
                    "title": g["title"],
                    "icon": g["icon"],
                    "topics": [
                        {
                            "key": t["key"],
                            "title": t["title"],
                            "chapter_ids": [c["id"] for c in _topic_chapters(t, index)],
                            "has_notes": t["key"] in ready,
                        }
                        for t in g["topics"]
                    ],
                }
                for g in unit["groups"]
            ],
        }
        for unit in topic_tree()
    ]


def get_learn_topic(db: Database, key: str, content_dir: Path = LEARN_CONTENT_DIR) -> Optional[dict[str, Any]]:
    """One topic with its notes (None when they are not written yet) and the chapters behind it."""
    for unit in topic_tree():
        for group in unit["groups"]:
            for topic in group["topics"]:
                if topic["key"] != key:
                    continue
                # The path is built from the matched topic, never from raw request input.
                path = content_dir / f"{topic['key']}.json"
                return {
                    "key": topic["key"],
                    "title": topic["title"],
                    "unit": unit["key"],
                    "chapters": [
                        {k: c[k] for k in ("book_id", "book_title", "num", "title")}
                        for c in _topic_chapters(topic, _chapter_index(db))
                    ],
                    "notes": json.loads(path.read_text(encoding="utf-8")) if path.exists() else None,
                }
    return None
