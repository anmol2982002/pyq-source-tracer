#!/usr/bin/env python3
"""Save a Rosen chapter as plain text with its printed page numbers.

Used when writing the stored chapter summaries: every fact is checked against
this text (or the PDF page itself when a table or figure is garbled).

  .venv/bin/python scripts/rosen_text.py 4 out_dir     one chapter
  .venv/bin/python scripts/rosen_text.py --index       rebuild the chapter list
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "backend" / "app" / "summaries" / "index.json"


def open_book() -> pymupdf.Document:
    return pymupdf.open(next((ROOT / "books_pdfs").glob("Rosen*.pdf")))


def clean(text: str) -> str:
    text = text.replace("\u00ad\n", "").replace("\u00ad", "").replace("-\u2011", "-")
    return re.sub(r"[ \t]+", " ", text)


def printed(page: pymupdf.Page) -> str:
    for line in page.get_text().split("\n")[:4]:
        if re.fullmatch(r"\d{1,4}(\.e\d+)?|e\d+", line.strip()):
            return line.strip()
    return "?"


def chapter_list(doc: pymupdf.Document) -> list[dict]:
    """Every chapter with its part, section and PDF page range, from the bookmarks."""
    toc = [(lvl, clean(t).replace("\r", " ").strip(), pg) for lvl, t, pg in doc.get_toc()]
    part = section = ""
    out: list[dict] = []
    for lvl, title, pg in toc:
        title = re.sub(r"\s+", " ", title)
        if lvl == 1:
            part = title
            section = ""
        elif lvl == 2 and title.startswith("Section"):
            section = title
        m = re.match(r"^(e?\d+)\s*-\s*(.+?)\*?$", title)
        if m and ((lvl in (3, 4) and not m[1].startswith("e")) or (lvl == 2 and m[1].startswith("e"))):
            out.append({"id": m[1], "title": m[2].strip(), "part": part, "section": section, "pdf_start": pg})
    # The bookmarks list chapter 50 after 51, so put the pages back in order.
    out.sort(key=lambda c: c["pdf_start"])
    for a, b in zip(out, out[1:]):
        a["pdf_end"] = max(a["pdf_start"], b["pdf_start"] - 1)
    out[-1]["pdf_end"] = doc.page_count
    return out


def chapter_text(doc: pymupdf.Document, ch: dict) -> str:
    parts = [f"# Rosen chapter {ch['id']}: {ch['title']}"]
    for n in range(ch["pdf_start"] - 1, ch["pdf_end"]):
        page = doc[n]
        label = printed(page)
        # Pages numbered 23.e1, 23.e2 ... hold only references and self-test questions.
        if ".e" in label:
            continue
        body = clean(page.get_text(flags=pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_DEHYPHENATE))
        parts.append(f"\n===== printed page {label} (PDF {n + 1}) =====\n{body}")
    return "\n".join(parts)


def write_index(doc: pymupdf.Document, chapters: list[dict]) -> None:
    """The app's chapter list. Printed page numbers let a page reference open the right PDF page."""
    for ch in chapters:
        label = printed(doc[ch["pdf_start"] - 1])
        ch["first_page"] = int(label) if label.isdigit() else None
        ch["part"] = re.sub(r"^Part [IVX]+: ", "", ch["part"]).replace("e Section", "Online chapters")
        ch["section"] = re.sub(r"^Section \d+:\s*", "", ch["section"]).replace("Enviroment", "Environment")
        if not ch["section"]:
            ch["section"] = ch["part"]
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    rows = ",\n".join("  " + json.dumps(c, ensure_ascii=False) for c in chapters)
    INDEX.write_text(f"[\n{rows}\n]\n", encoding="utf-8")
    print(f"{INDEX}: {len(chapters)} chapters")


def main() -> None:
    doc = open_book()
    chapters = chapter_list(doc)
    if sys.argv[1:2] == ["--index"]:
        write_index(doc, chapters)
        return
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    ch = next(c for c in chapters if c["id"] == sys.argv[1])
    path = out / f"rosen-{ch['id']}.txt"
    path.write_text(chapter_text(doc, ch), encoding="utf-8")
    print(path, path.stat().st_size)


if __name__ == "__main__":
    main()
