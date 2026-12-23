"""Stored chapter summaries of Rosen's Emergency Medicine.

Each summary is one Markdown file, `backend/app/summaries/ch-<id>.md`, with a short
header. A chapter without a file is listed as not written yet; nothing is generated.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

SUMMARIES_DIR = Path(__file__).resolve().parent.parent / "summaries"
WORDS_PER_MINUTE = 180


def _path(chapter_id: str) -> Path:
    return SUMMARIES_DIR / f"ch-{chapter_id}.md"


def _parse(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError("summary has no header")
    meta: dict[str, str] = {}
    for line in m[1].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, m[2].strip()


@lru_cache(maxsize=512)
def _load(path: str, _mtime: int) -> dict[str, Any]:
    meta, body = _parse(Path(path).read_text(encoding="utf-8"))
    headings = [
        re.sub(r"\s*\{p [^}]*\}\s*$", "", h).strip()
        for h in re.findall(r"^## (.+)$", body, re.M)
    ]
    words = len(re.findall(r"\w+", body))
    return {
        "body": body,
        "blurb": meta.get("blurb", ""),
        "authors": meta.get("authors", ""),
        "pages": meta.get("pages", ""),
        "keywords": meta.get("keywords", ""),
        "headings": headings,
        "minutes": max(1, round(words / WORDS_PER_MINUTE)),
    }


def _summary(chapter_id: str) -> Optional[dict[str, Any]]:
    p = _path(chapter_id)
    if not p.exists():
        return None
    return _load(str(p), p.stat().st_mtime_ns)


def _chapters() -> list[dict[str, Any]]:
    return json.loads((SUMMARIES_DIR / "index.json").read_text(encoding="utf-8"))


def list_summaries() -> list[dict[str, Any]]:
    """Every chapter of the book, in order, with whether its summary is written."""
    out = []
    for ch in _chapters():
        s = _summary(ch["id"])
        row = {k: ch[k] for k in ("id", "title", "part", "section")}
        row["ready"] = s is not None
        if s:
            row.update({k: s[k] for k in ("blurb", "keywords", "headings", "minutes")})
        out.append(row)
    return out


def get_summary(chapter_id: str) -> Optional[dict[str, Any]]:
    ch = next((c for c in _chapters() if c["id"] == chapter_id), None)
    s = _summary(chapter_id) if ch else None
    if not ch or not s:
        return None
    return {**ch, **s}
