#!/usr/bin/env python3
"""Batch tool for writing Golden Hour's stored answers and Learn notes.

    python3 scripts/content.py                     progress, and the next batch of each kind
    python3 scripts/content.py next [questions|viva|notes]
    python3 scripts/content.py show Q3.2-1         everything needed to write one batch
    python3 scripts/content.py find sepsis         find batches about something, and chapters in both books
    python3 scripts/content.py read rosen 22       save a chapter's text with printed page numbers
    python3 scripts/content.py check Q3.2-1        check a batch, write the doctor's copy, update the plan
    python3 scripts/content.py approve questions   record that the user approved the style of a kind

A notes batch is one Learn topic: its notes and the answers to every past question linked to it. It is finished
only when both are written. The question batches hold what no topic covers yet.

Batches are fixed in docs/batches.json, and every bank question is in docs/questions.json. Progress is
worked out from the saved files, so nothing has to be ticked by hand. The app database and the books are only read, never changed.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / ".venv" / "bin" / "python"
sys.path.insert(0, str(ROOT / "backend"))

BATCHES = ROOT / "docs" / "batches.json"
QUESTIONS = ROOT / "docs" / "questions.json"
PLAN = ROOT / "docs" / "BATCH_PLAN.md"
HANDOVER = ROOT / "CLAUDE.md"
TOPICS = ROOT / "backend" / "app" / "learn_topics.json"
MARKS = ("<!-- progress:start -->", "<!-- progress:end -->")
REVIEW = ROOT / "docs" / "review"
READING = ROOT / "data" / "reading"
DB_PATH = ROOT / "data" / "index" / "tracer.db"
ANSWERS = "backend/app/answer_content"
KINDS = {"questions": "Past-year questions", "viva": "Viva topics", "notes": "Learn topics (notes and their past questions)"}
BOOK_IDS = {"tintinalli": 1, "rosen": 2}
BLOCKS = {
    "table": ("headers", "rows"), "flowchart": ("steps",), "decision_tree": ("nodes",),
    "mindmap": ("root", "branches"), "timeline": ("phases",), "drugs": ("items",), "scoring": ("name", "items"),
    "figure": ("title", "svg", "caption"),
}
PAGE_TAG = re.compile(r"\b(Tintinalli|Rosen)(?:'s)?,? pp?\.\s*([\d.e]+(?:\s*[-–,]\s*[\d.e]+)*)")
WORDS_PER_MARK = 50   # 180 minutes for 100 marks is 1.8 minutes a mark: nobody writes more by hand
CHATTY = re.compile(r"^(?:step \d|why|how|what|when|where|then)\b|:\s", re.I)
MARKED = re.compile(r"\[\D*(\d+)[^\]]*\]")
POINTER = re.compile(r"\b(?:see|refer to)\s+(?:Q\s?\d+|question\s+\d+|viva answers|chapter\s+\d+|detailed notes)", re.I)


# ---------- reading the data ----------

def connect() -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


class _ReadOnly:
    @contextmanager
    def session(self):
        con = connect()
        try:
            yield con
        finally:
            con.close()


def chapters(slug: str) -> list[dict]:
    from app.brain.learn import list_book_chapters

    book = next(b for b in list_book_chapters(_ReadOnly()) if b["slug"] == slug)
    groups = next(v for v in book.values() if isinstance(v, list))
    return [c for g in groups for c in g["chapters"]]


def load() -> dict:
    return json.loads(BATCHES.read_text())


def find_batch(plan: dict, batch_id: str) -> dict:
    for b in plan["batches"]:
        if batch_id.lower() in (b["id"].lower(), b.get("key")):
            return b
    sys.exit(f"No batch called {batch_id}. Run: python3 scripts/content.py")


def worth(bank: dict, ref: str) -> tuple[int | None, str]:
    """Marks a question part carries, and where that comes from. University papers print few marks but have a fixed pattern."""
    q = bank[ref]
    parts = [r for r in bank if bank[r]["number"] == q["number"]]
    if own := MARKED.findall(q["text"]):
        alone = len(parts) > 1 and not any(MARKED.search(bank[r]["text"]) for r in parts if r != ref)
        return int(own[-1]), "printed; may be for the whole question" if alone else "printed"
    if whole := MARKED.findall(q["stem"]):
        return max(1, round(int(whole[-1]) / len(parts))), f"{whole[-1]} marks shared by {len(parts)} parts"
    if any(MARKED.search(bank[r]["text"]) for r in parts):
        return None, "not printed for this part"
    # KUHS: one 20-mark essay and eight others. TNMGR papers II to IV: two of 15 and ten of 7. Both make 100.
    for board, n in (("KUHS", 10), ("TNMGR", 7)):
        if q["asked"].startswith(board):
            return max(1, round(n / len(parts))), f"not printed; from the {board} paper pattern"
    return None, "not printed"


def marks_line(bank: dict, ref: str) -> str:
    n, why = worth(bank, ref)
    return f"{n} marks, {why}: aim for {40 * n} words, never over {WORDS_PER_MARK * n}" if n else f"marks {why}: treat as 5"


def words_of(a: dict) -> int:
    """Words the student would write: no citations, no drawings."""
    from app.brain.answers import as_text, strip_citations

    body = [{**s, "blocks": [x for x in s.get("blocks", []) if x.get("type") != "figure"]} for s in a.get("sections", [])]
    text = strip_citations(as_text([{"o": a.get("opening", "")}, *body])).replace("|", " ")
    return len(re.findall(r"\S*\w\S*", text))


def check_exam_form(a: dict) -> tuple[list[str], list[str]]:
    """A written answer must fit its marks, and every heading must answer something the question asked."""
    errors, warnings = [], []
    heads = [s.get("heading", "") for s in a.get("sections", [])]
    asks = a.get("asks") or []
    if not asks:
        errors.append("'asks' is missing: list each thing the question asks and the headings that answer it")
    used = {h for x in asks for h in x.get("under", [])}
    for x in asks:
        if not x.get("under") or [h for h in x["under"] if h not in heads]:
            errors.append(f"'{x.get('part')}' has no matching heading")
    if asks and (spare := [h for h in heads if h not in used]):
        errors.append(f"headings that answer nothing asked: {spare}")
    if a.get("traps"):
        errors.append("has traps: nobody writes them in an exam. Put them in the notes")
    if odd := [h for h in heads if CHATTY.search(h)]:
        warnings.append(f"use exam headings, not teaching ones: {odd}")
    if not isinstance(a.get("marks"), int):
        errors.append("'marks' is missing: use the number `show` prints")
        return errors, warnings
    n, top = words_of(a), WORDS_PER_MARK * a["marks"]
    if n > top:
        errors.append(f"{n} words for {a['marks']} marks; {top} is the most a student can write in the time")
    elif n < top / 2:
        warnings.append(f"only {n} words for {a['marks']} marks: is a scoring point missing?")
    bullets = [x for s in a.get("sections", []) for x in s.get("bullets", [])]
    if long := [x for x in bullets if len(re.sub(r"\[[^\]]*\]", "", x).split()) > 35]:
        warnings.append(f"{len(long)} point(s) over 35 words, starting \"{long[0][:40]}\": split them")
    figures = sum(x.get("type") == "figure" for s in a.get("sections", []) for x in s.get("blocks", []))
    if a["marks"] <= 5 and figures > 1:
        errors.append(f"{figures} drawings for {a['marks']} marks: keep the one worth drawing")
    return errors, warnings


def expected(b: dict) -> list:
    if b["kind"] == "questions":
        return b["questions"]
    return list(range(1, len(b["items"]) + 1)) if b["kind"] == "viva" else [b["key"]]


def saved(b: dict) -> dict | None:
    f = ROOT / b["file"]
    return json.loads(f.read_text()) if f.exists() else None


def covered(b: dict, data: dict) -> list:
    if b["kind"] == "notes":
        return [b["key"]] if data.get("sections") and data.get("complete", True) else []
    field = "questions" if b["kind"] == "questions" else "viva_items"
    return [i for a in data.get("answers", []) for i in a.get(field, [])]


def answers_of(b: dict) -> dict | None:
    """The part of a Learn topic that answers its past questions, treated as a question batch."""
    if b["kind"] != "notes" or not b["asked"]:
        return None
    return {"id": b["id"], "kind": "questions", "title": b["title"], "questions": b["asked"], "file": f"{ANSWERS}/{b['key']}.json"}


def answer_files() -> dict[str, dict]:
    out = {}
    for f in sorted((ROOT / ANSWERS).glob("*.json")):
        try:
            out[f.stem] = json.loads(f.read_text())
        except ValueError:
            continue  # check() reports it
    out.pop("index", None)
    return out


def answered() -> dict[str, list[dict]]:
    """Question code -> its answers, wherever they are saved."""
    out: dict[str, list[dict]] = {}
    for data in answer_files().values():
        for a in data.get("answers", []):
            for ref in a.get("questions", []):
                out.setdefault(ref, []).append(a)
    return out


def write_index() -> None:
    """Question text -> answer, for the app. Text survives a re-index of the papers; database ids may not."""
    from app.brain.answers import question_key

    bank = json.loads(QUESTIONS.read_text())
    with connect() as con:
        stems = dict(con.execute("select id, stem from questions").fetchall())
    index = {}
    for name, data in answer_files().items():
        for a in data.get("answers", []):
            for ref in a.get("questions", []):
                q = bank[ref]
                texts = [stems.get(i, "") for i in q["app_ids"]] + [f"{q['stem']} {q['text']}"]
                index.update({question_key(t): [name, a["id"]] for t in texts if question_key(t)})
    (ROOT / ANSWERS).mkdir(parents=True, exist_ok=True)
    (ROOT / ANSWERS / "index.json").write_text(json.dumps(index, indent=0, sort_keys=True) + "\n")


def status(b: dict) -> str:
    try:
        data = saved(b)
    except ValueError:
        return "file is broken"
    if b["kind"] == "viva":
        done = {i: [a] for a in (data or {}).get("answers", []) for i in a.get("viva_items", [])}
    else:
        done = answered()
    want = b["asked"] if b["kind"] == "notes" else expected(b)
    parts = [a for ref in want for a in done.get(ref, [])]
    have = sum(ref in done for ref in want)
    if b["kind"] == "notes":
        ready = bool(data and covered(b, data))
        if not ready and not data and not have:
            return "draft exists" if b.get("draft") else ""
        if not ready or have < len(want):
            return f"started (notes {'written' if ready else 'not finished'}, {have} of {len(want)} questions answered)"
        parts.append(data)
    elif not have:
        return "draft exists" if b.get("draft") else ""
    elif have < len(want):
        return f"started ({have} of {len(want)})"
    return "doctor checked" if all(p.get("doctor_checked") for p in parts) else "written"


def is_open(b: dict) -> bool:
    return status(b) not in ("written", "doctor checked")


def next_batch(plan: dict, kind: str | None = None) -> dict | None:
    kind = kind or plan.get("focus")  # what the owner is working through now
    return next((b for b in plan["batches"] if (not kind or b["kind"] == kind) and is_open(b)), None)


# ---------- book pages ----------

def open_book(slug: str):
    import pymupdf

    with connect() as con:
        path = Path(con.execute("select file_path from books where id = ?", (BOOK_IDS[slug],)).fetchone()[0])
    return pymupdf.open(path if path.exists() else ROOT / "books_pdfs" / path.name)


def _own_label(page) -> str:
    """The number printed in the outer corner of a page, or '' if none was found."""
    w, h = page.rect.width, page.rect.height
    words = [(x[4].strip(), *x[:4]) for x in page.get_text("words")]
    corner, online = [], []
    for t, x0, y0, x1, y1 in words:
        if not (y0 < h * 0.06 or y1 > h * 0.94):
            continue
        if re.fullmatch(r"\d{1,4}\.e\d+", t):
            online.append(t)
        elif re.fullmatch(r"e\d{1,3}|\d{1,4}", t) and y1 - y0 < h * 0.03 and (x0 < w * 0.12 or x1 > w * 0.88):
            corner.append((min(y0, h - y1), t))  # nearest the edge of the page wins
    return (online or [t for _, t in sorted(corner)] or [""])[0]


def printed_label(doc, pdf: int, slug: str) -> str:
    """The printed number of a PDF page. A missing one is worked out only if both neighbours agree."""
    if slug == "tintinalli":  # checked: always 45 behind the PDF page
        return str(pdf - 45)
    if own := _own_label(doc[pdf - 1]):
        return own
    if 1 < pdf < len(doc):
        before, after = _own_label(doc[pdf - 2]), _own_label(doc[pdf])
        if before.isdigit() and after.isdigit() and int(after) - int(before) == 2:
            return str(int(before) + 1)
    return ""


def split_pages(text: str) -> list[str]:
    """'334-336, 340' -> ['334', '335', '336', '340']."""
    out: list[str] = []
    for part in re.split(r"\s*,\s*", text.strip().rstrip(".")):
        ends = re.split(r"\s*[-–]\s*", part.rstrip("."))
        if len(ends) == 2 and all(e.isdigit() for e in ends) and 0 < int(ends[1]) - int(ends[0]) < 60:
            out += [str(n) for n in range(int(ends[0]), int(ends[1]) + 1)]
        else:
            out += [e for e in ends if e]
    return out


# ---------- checking ----------

def check_svg(bl: dict) -> list[str]:
    """A figure is put into the page as it is, so it may hold shapes and text only."""
    import xml.etree.ElementTree as ET

    svg, title = bl["svg"].strip(), bl["title"]
    if not svg.startswith("<svg"):
        return [f"figure '{title}' must start with <svg"]
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return [f"figure '{title}' is not valid SVG: {e}"]
    out = [] if root.get("viewBox") else [f"figure '{title}' has no viewBox, so it cannot scale on a phone"]
    allowed = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan"}
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in allowed:
            out.append(f"figure '{title}' uses <{tag}>; allowed: {', '.join(sorted(allowed))}")
        for a in el.attrib:
            if a.lower().startswith("on") or a.split("}")[-1] in ("href", "style", "fill", "stroke"):
                out.append(f"figure '{title}' uses the attribute {a.split('}')[-1]}; use the f- classes so dark mode works")
    return sorted(set(out))


def check(b: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    try:
        data = saved(b)
    except ValueError as e:
        return [f"{b['file']} is not valid JSON: {e}"], []
    if data is None:
        # A question batch needs no file of its own when the topics already answer all of it.
        left = [i for i in expected(b) if i not in answered()] if b["kind"] == "questions" else [b["title"]]
        return ([f"{b['file']} has not been written yet: {left}"] if left else []), []

    want, have = expected(b), covered(b, data)
    done = set(have) | (set(answered()) if b["kind"] == "questions" else set())
    if missing := [i for i in want if i not in done]:
        errors.append(f"not answered yet: {missing}")
    if extra := sorted({i for i in have if i not in want}):
        errors.append(f"not part of this batch: {extra}")
    if twice := sorted({i for i in have if have.count(i) > 1}):
        errors.append(f"answered more than once: {twice}")
    if b["kind"] == "questions" and (both := sorted(i for i, a in answered().items() if i in want and len(a) > 1)):
        errors.append(f"answered in two files: {both}")
    ids = [a.get("id") for a in data.get("answers", [])]
    if len(ids) != len(set(ids)):
        errors.append("two answers have the same id")
    if not data.get("sources"):
        errors.append("the file lists no sources")

    parts = [data] if b["kind"] == "notes" else data.get("answers", [])
    bank = json.loads(QUESTIONS.read_text()) if b["kind"] == "questions" else {}
    books: dict = {}
    for p in parts:
        name = b["title"] if b["kind"] == "notes" else p.get("id") or p.get("title") or "?"
        for key in ("sections", "source_pages", "to_check", "doctor_checked"):
            if key not in p:
                errors.append(f"{name}: '{key}' is missing")
        if b["kind"] != "notes":
            for key in ("id", "title", "opening"):
                if not p.get(key):
                    errors.append(f"{name}: '{key}' is missing")
        if b["kind"] == "questions":
            form = check_exam_form(p)
            errors += [f"{name}: {x}" for x in form[0]]
            warnings += [f"{name}: {x}" for x in form[1]]
            for ref in p.get("questions", []):
                n, why = worth(bank, ref) if ref in bank else (None, "")
                if n and n != p.get("marks"):
                    warnings.append(f"{name}: [{ref}] is worth {n} ({why}), but the answer is sized for {p.get('marks')}")
        for s in p.get("sections", []):
            for bl in s.get("blocks", []):
                need = BLOCKS.get(bl.get("type"))
                if need is None:
                    errors.append(f"{name}: the app cannot draw a '{bl.get('type')}' block")
                elif lost := [k for k in need if not bl.get(k)]:
                    errors.append(f"{name}: a {bl['type']} block has no {', '.join(lost)}")
                elif bl["type"] == "figure":
                    errors += [f"{name}: {x}" for x in check_svg(bl)]
                elif bl["type"] != "table" and not all(isinstance(x, dict) for x in bl[need[-1]]):
                    errors.append(f"{name}: the {bl['type']} would be drawn blank, its {need[-1]} must be objects, not plain text")
                elif bl["type"] == "table" and any(len(r) != len(bl["headers"]) for r in bl["rows"]):
                    errors.append(f"{name}: table '{bl.get('title', '')}' has rows of the wrong width")

        text = json.dumps({k: v for k, v in p.items() if k not in ("source_pages", "sources")}, ensure_ascii=False)
        if m := POINTER.search(text):
            errors.append(f"{name}: sends the student elsewhere (\"{m.group()}\")")
        plain = re.sub(r"<svg.*?</svg>", "", text).replace("**", "")
        if m := re.search(r"(?<!\w)\*[^*\n]{1,80}\*(?!\w)", plain):
            errors.append(f"{name}: single asterisks are shown as they are (\"{m.group()}\"); use **bold** or none")
        listed = set()
        for s in p.get("source_pages", []):
            slug, pdf, printed = s.get("book"), s.get("pdf"), str(s.get("printed", ""))
            if slug not in BOOK_IDS or not isinstance(pdf, int):
                errors.append(f"{name}: source page {s} needs book, pdf and printed")
                continue
            listed.add((slug, printed))
            doc = books.setdefault(slug, None) or open_book(slug)
            books[slug] = doc
            real = printed_label(doc, pdf, slug) if 0 < pdf <= len(doc) else "no such page"
            if real and real != printed:
                errors.append(f"{name}: {slug} PDF page {pdf} is printed page {real}, not {printed}")
            elif not real:
                warnings.append(f"{name}: look at {slug} PDF page {pdf} to confirm it is printed page {printed}")
        for book, pages in PAGE_TAG.findall(text):
            for page in split_pages(pages):
                if (book.lower(), page) not in listed:
                    errors.append(f"{name}: cites {book} p. {page}, which is not in source_pages")
        if not p.get("source_pages"):
            warnings.append(f"{name}: no book page is listed")
        if (n := text.count("[Std]")):
            warnings.append(f"{name}: {n} [Std] line(s) for the doctor to check")
    if part := answers_of(b):
        more_errors, more_warnings = check(part)
        errors += more_errors
        warnings += more_warnings
    return sorted(set(errors), key=errors.index), warnings


# ---------- readable copy for the doctor ----------

def block_md(b: dict) -> list[str]:
    cell = lambda v: str(v if v is not None else "").replace("|", "\\|").replace("\n", "<br>")

    def table(head, rows):
        return ["| " + " | ".join(map(cell, head)) + " |", "|" + " --- |" * len(head)] + [
            "| " + " | ".join(map(cell, r)) + " |" for r in rows
        ]

    t, out = b.get("type"), []
    if b.get("title") or b.get("name"):
        out += [f"**{b.get('title') or b.get('name')}**", ""]
    if t == "table":
        out += table(b["headers"], b["rows"])
    elif t == "drugs":
        keys = ("drug", "route", "dose", "role", "caution")
        out += table([k.capitalize() for k in keys], [[i.get(k, "") for k in keys] for i in b["items"]])
    elif t == "scoring":
        out += table(["Criterion", "Points"], [[i.get("criterion"), i.get("points")] for i in b["items"]])
        out += ["", f"Cut-off: {b['cutoff']}"] if b.get("cutoff") else []
    elif t == "flowchart":
        for n, s in enumerate(b["steps"], 1):
            out.append(f"{n}. **{s.get('title', '')}** {s.get('detail', '')}" + (f" → *{s['branch']}*" if s.get("branch") else ""))
    elif t == "decision_tree":
        names = {n["id"]: n.get("label", "") for n in b["nodes"]}
        for n in b["nodes"]:
            out.append(f"- **{n.get('label', '')}** {n.get('detail', '')}")
            out += [f"  - {x.get('cond', '')} → {names.get(x.get('to'), x.get('to'))}" for x in n.get("branches", [])]
    elif t == "mindmap":
        out.append(f"- **{b['root']}**")
        out += [f"  - **{x.get('label', '')}:** {'; '.join(x.get('items', []))}" for x in b["branches"]]
    elif t == "figure":
        out.append(f"*[Drawing in the app]* {b['caption']}")
    elif t == "timeline":
        out += [f"- **{x.get('time', '')}: {x.get('title', '')}.** {'; '.join(x.get('actions', []))}" for x in b["phases"]]
    return out + [""]


def review_md(b: dict, data: dict) -> str:
    out = [f"# {b['title']}", "", f"Batch {b['id']}. Made from `{b['file']}`; make corrections there, not here.", ""]
    parts = [data] if b["kind"] == "notes" else data["answers"]
    bank = json.loads(QUESTIONS.read_text())
    for p in parts:
        if b["kind"] != "notes":
            marks = f" ({p['marks']} marks)" if p.get("marks") else ""
            out += [f"## {p.get('title', '')}{marks}", ""]
            for ref in p.get("questions", []):
                out += [f"**Question:** {bank[ref]['stem']} {bank[ref]['text']} *({bank[ref]['asked']})*".replace("  ", " "), ""]
        for key in ("opening", "summary"):
            out += [p[key], ""] if p.get(key) else []
        if p.get("quick_revision"):
            out += ["**Quick revision**", ""] + [f"- {x}" for x in p["quick_revision"]] + [""]
        for s in p.get("sections", []):
            out += [f"### {s.get('heading', '')}", ""]
            out += [f"{f'{n}.' if s.get('ordered') else '-'} {x}" for n, x in enumerate(s.get("bullets", []), 1)] + ([""] if s.get("bullets") else [])
            for bl in s.get("blocks", []):
                out += block_md(bl)
        lists = (
            ("What has changed since the book", "guideline_changes", lambda x: f"**{x.get('topic', '')}:** the book says {x.get('book', '')}. Now: {x.get('now', '')} [{x.get('source', '')}]"),
            ("Mnemonics", "mnemonics", lambda x: f"**{x.get('title', '')}** {x.get('hook', '')} {x.get('breakdown', '')}"),
            ("Traps", "traps", lambda x: f"**{x.get('trap', '')}** {x.get('truth', '')}"),
            ("Pearls", "pearls", str),
            ("Likely follow-up questions", "followups", lambda x: f"**{x.get('q', '')}** {x.get('a', '')}"),
            ("For the doctor to check", "to_check", lambda x: f"[ ] {x}"),
        )
        for title, key, fmt in lists:
            if p.get(key):
                out += [f"### {title}", ""] + [f"- {fmt(x)}" for x in p[key]] + [""]
    out += ["## Sources", ""] + [f"- **{s.get('tag', '')}:** {s.get('detail', '')} {s.get('url', '')}".rstrip() for s in data.get("sources", [])]
    return "\n".join(out) + "\n"


# ---------- the plan people read ----------

def write_plan(plan: dict) -> None:
    out = [
        "# Batch plan", "",
        "This page is written by `scripts/content.py`. Do not edit it: it is replaced after every batch.", "",
        "To start one, open a new Claude Code chat in this folder and say **\"do the next batch\"**, or name one: **\"do batch Q10.3-1\"**, **\"next viva\"**, **\"write the notes for chest pain\"**. One batch per chat.", "",
        "| Kind | Batches | Written | Doctor checked | Next |", "| --- | --- | --- | --- | --- |",
    ]
    for kind, label in KINDS.items():
        bs = [b for b in plan["batches"] if b["kind"] == kind]
        st = [status(b) for b in bs]
        nxt = next_batch(plan, kind)
        done = st.count("doctor checked")
        out.append(f"| {label} | {len(bs)} | {st.count('written') + done} | {done} | {nxt['id'] if nxt else 'finished'} |")
    out += ["", "Batches are listed in the suggested order. \"Draft exists\" means a sample document already covers it and has to be checked and converted.", ""]
    phase = None
    for b in plan["batches"]:
        if b["phase"] != phase:
            phase = b["phase"]
            out += [f"## {phase}", "", "| Batch | Content | Size | Status |", "| --- | --- | --- | --- |"]
        size = {"questions": lambda: f"{b['count']} questions ({b['first']}–{b['last']}), {len(b['questions'])} parts",
                "viva": lambda: f"{len(b['items'])} topics", "notes": lambda: f"{sum(c['pages'] for c in b['chapters'])} pages to read, {len(b['asked'])} past questions"}[b["kind"]]()
        out.append(f"| {b['id']} | {b['title']} | {size} | {status(b)} |")
        if b is plan["batches"][-1] or plan["batches"][plan["batches"].index(b) + 1]["phase"] != phase:
            out.append("")
    out += ["## Still to decide", ""] + [f"- {x}" for x in plan.get("open_points", [])] + [""]
    PLAN.write_text("\n".join(out))
    write_progress(plan)


def write_progress(plan: dict) -> None:
    """Keep the progress part of CLAUDE.md true, so a new chat knows where the work stands."""
    text = HANDOVER.read_text() if HANDOVER.exists() else ""
    if not all(m in text for m in MARKS):
        print("  note:  CLAUDE.md has no progress markers, so its progress part was not updated")
        return
    from datetime import date

    out = [f"Updated {date.today():%d %B %Y} by `scripts/content.py check`. Do not edit this part by hand.", "",
           "| Work | Done | Doctor checked | Next |", "| --- | --- | --- | --- |"]
    for kind, label in KINDS.items():
        st = [status(b) for b in plan["batches"] if b["kind"] == kind]
        checked = st.count("doctor checked")
        nxt = next_batch(plan, kind)
        here = " **(working on this now)**" if plan.get("focus") == kind else ""
        out.append(f"| {label}{here} | {st.count('written') + checked} of {len(st)} | {checked} | {nxt['id'] if nxt else 'finished'} |")

    notes = {b["key"]: b for b in plan["batches"] if b["kind"] == "notes"}
    subjects = json.loads(TOPICS.read_text())["units"]
    lines = []
    for u in subjects:
        done = [t for g in u["groups"] for t in g["topics"] if status(notes[t["key"]]) in ("written", "doctor checked")] if u.get("groups") else []
        if done:
            lines.append(f"- {u['key'].replace('-', ' ').capitalize()}: " + ", ".join(f"{t['title']}{' ✓' if status(notes[t['key']]) == 'doctor checked' else ''}" for t in done))
    out += ["", "**Topics finished** (✓ = doctor checked):", ""] + (lines or ["- none yet"])
    bank = json.loads(QUESTIONS.read_text())
    linked = {ref for b in notes.values() for ref in b["asked"]}
    done = set(answered())
    out += ["", f"**Past questions answered:** {len(done & set(bank))} of {len(bank)} parts. "
                f"{len(linked)} belong to a Learn topic and are written with it; the other {len(bank) - len(linked)} are in the `Q` batches."]
    others = [b["id"] for b in plan["batches"] if b["kind"] != "notes" and not is_open(b)]
    out += ["", "**Question and viva batches finished:** " + (", ".join(others) or "none yet")]
    if part := [f"{b['id']} ({status(b)})" for b in plan["batches"] if status(b).startswith(("started", "file"))
                # a question batch that topics have partly answered is not unfinished work
                and (b["kind"] != "questions" or (ROOT / b["file"]).exists())]:
        out += ["", "**Finish these first, they were left part-way:** " + ", ".join(part)]
    queue = [b for b in plan["batches"] if b["kind"] == (plan.get("focus") or "notes") and is_open(b)][:8]
    out += ["", "**Next in order:** " + ", ".join(b["id"] for b in queue)]
    start, end = MARKS
    HANDOVER.write_text(text[: text.index(start) + len(start)] + "\n" + "\n".join(out) + "\n" + text[text.index(end):])


# ---------- commands ----------

def cmd_status(plan: dict, *_):
    for kind, label in KINDS.items():
        bs = [b for b in plan["batches"] if b["kind"] == kind]
        left = [b for b in bs if is_open(b)]
        ok = "approved" if plan["style_approved"][kind] else "not approved yet"
        print(f"{label}: {len(bs) - len(left)} of {len(bs)} batches written, style {ok}" + (f", next {left[0]['id']}" if left else ""))
    if b := next_batch(plan):
        print(f"\nNext overall: {b['id']}, {b['title']}. Run: python3 scripts/content.py show {b['id']}")


def cmd_next(plan: dict, kind: str | None = None, *_):
    if kind and kind not in KINDS:
        sys.exit("Choose questions, viva or notes.")
    b = next_batch(plan, kind)
    if not b:
        sys.exit("Every batch is written.")
    cmd_show(plan, b["id"])


def cmd_show(plan: dict, batch_id: str, *_):
    b = find_batch(plan, batch_id)
    ok = plan["style_approved"][b["kind"]]
    print(f"BATCH {b['id']}: {b['title']}  [{KINDS[b['kind']]}]")
    print(f"Status:  {status(b) or 'not started'}")
    print(f"Save to: {b['file']}")
    print(f"Sample:  {plan['samples'][b['kind']]}")
    if b.get("draft"):
        print(f"Draft:   {b['draft']} (check every fact again while converting)")
    print("Style:   " + ("approved, write the whole batch" if ok else "NOT approved yet: show the user one finished answer first and wait for their OK"))
    if b.get("note"):
        print(f"Note:    {b['note']}")
    data = saved(b)
    done = set(answered()) if b["kind"] != "viva" else set(covered(b, data)) if data else set()
    print()
    if b["kind"] == "viva":
        print(f"The doctor's list, in the doctor's order. Original: {b['source']}\n")
        for n, item in enumerate(b["items"], 1):
            print(f"{'done ' if n in done else ''}{n}. {item}")
    elif b["kind"] == "notes":
        print("Read every one of these chapters in full:")
        for c in b["chapters"]:
            print(f"   python3 scripts/content.py read {c['book']} {c['key']}   # {c['title']}, {c['pages']} pages")
        if b["asked"]:
            bank = json.loads(QUESTIONS.read_text())
            part = answers_of(b)
            ok = plan["style_approved"]["questions"]
            print(f"\nPast questions of this topic. Answer every one in {part['file']}")
            print("(docs/ANSWER_GUIDE.md, format A" + ("" if ok else "; style NOT approved yet") + "). The notes must cover them too:")
            for ref in b["asked"]:
                q = bank[ref]
                print(f"   {'done ' if ref in done else ''}[{ref}] ({q['asked']}; {marks_line(bank, ref)}) {(q['stem'] + ' ' if q['stem'] else '') + q['text']}")
    else:
        bank, shown = json.loads(QUESTIONS.read_text()), None
        for ref in b["questions"]:
            q = bank[ref]
            if q["number"] != shown:
                shown = q["number"]
                print(f"\n{shown}  ({q['asked']}; PDF page {q['page']})" + (f"\n   {q['stem']}" if q["stem"] else ""))
            print(f"   {'done ' if ref in done else ''}[{ref}] ({marks_line(bank, ref)}) {q['text']}")
        print("\nThe code in square brackets goes in the answer's `questions` list. Marks printed only after the last part may be for the whole question.")


def cmd_find(plan: dict, *words):
    word = " ".join(words).lower()
    bank = json.loads(QUESTIONS.read_text())
    for b in plan["batches"]:
        texts = [bank[r]["stem"] + " " + bank[r]["text"] for r in b["questions"]] if b["kind"] == "questions" else b.get("items", [])
        n = sum(word in t.lower() for t in texts)
        if n or word in b["title"].lower():
            print(f"batch {b['id']}: {b['title']}" + (f" ({n} of {len(texts)} mention it)" if texts else "") + f"  {status(b)}")
    print()
    for slug in BOOK_IDS:
        for c in chapters(slug):
            if word in c["title"].lower():
                print(f"{slug} {c['key']}: {c['title']}")


def cmd_read(plan: dict, slug: str, key: str, *_):
    slug = slug.lower().replace("'s", "")
    if slug not in BOOK_IDS:
        sys.exit("Choose rosen or tintinalli.")
    ch = next((c for c in chapters(slug) if c["key"] == key.lower()), None)
    if not ch:
        sys.exit(f"No chapter {key} in {slug}. Try: python3 scripts/content.py find <word>")
    doc = open_book(slug)
    offset = 45 if slug == "tintinalli" else 0
    first, last = ch["start_page"] + offset, ch["end_page"] + offset
    out, unread = [f"{slug} chapter {ch['key']}: {ch['title']}"], []
    with connect() as con:
        for r in con.execute("select pdf_page, raw_text from pages where book_id = ? and pdf_page between ? and ? order by pdf_page", (BOOK_IDS[slug], first, last)):
            label = printed_label(doc, r["pdf_page"], slug)
            if not label:
                unread.append(r["pdf_page"])
            out.append(f"\n===== PDF page {r['pdf_page']} | printed page {label or 'NOT FOUND, look at the PDF'} =====\n{r['raw_text']}")
    READING.mkdir(parents=True, exist_ok=True)
    f = READING / f"{slug}-{ch['key']}.txt"
    f.write_text("\n".join(out))
    print(f"{f}\n{ch['title']}: PDF pages {first}-{last}, {sum(len(x.split()) for x in out)} words. Read the whole file.")
    if unread:
        print(f"No printed number found on PDF pages {unread}")


def cmd_check(plan: dict, batch_id: str | None = None, *_):
    todo = [find_batch(plan, batch_id)] if batch_id else [b for b in plan["batches"] if (ROOT / b["file"]).exists()]
    bad = 0
    for b in todo:
        errors, warnings = check(b)
        bad += bool(errors)
        print(f"{b['id']}: {'PROBLEMS' if errors else 'passed'}")
        for e in errors:
            print(f"  fix:   {e}")
        for w in warnings:
            print(f"  note:  {w}")
        try:
            data = saved(b)
            if data:
                REVIEW.mkdir(parents=True, exist_ok=True)
                text = review_md(b, data)
                if (part := answers_of(b)) and (answers := saved(part)):
                    text += "\n---\n\n" + review_md({**part, "title": f"Past questions: {b['title']}"}, answers)
                (REVIEW / f"{b['id']}.md").write_text(text)
                print(f"  doctor's copy: docs/review/{b['id']}.md")
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            print(f"  doctor's copy not written: {e!r}")
    write_index()
    write_plan(plan)
    if not todo:
        print("Nothing has been written yet.")
    sys.exit(1 if bad else 0)


def cmd_approve(plan: dict, kind: str, *_):
    if kind not in KINDS:
        sys.exit("Choose questions, viva or notes.")
    plan["style_approved"][kind] = True
    BATCHES.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    write_plan(plan)
    print(f"Recorded: the style for {kind} is approved.")


COMMANDS = {"status": cmd_status, "next": cmd_next, "show": cmd_show, "find": cmd_find, "read": cmd_read, "check": cmd_check, "approve": cmd_approve}

if __name__ == "__main__":
    args = sys.argv[1:] or ["status"]
    if args[0] not in COMMANDS:
        sys.exit(__doc__)
    if PY.exists() and Path(sys.prefix) != PY.parent.parent:  # use the project's own Python
        import os

        os.execv(PY, [str(PY), "-W", "ignore", __file__, *args])
    try:
        COMMANDS[args[0]](load(), *args[1:])
    except TypeError:
        if len(args) > 1:
            raise
        sys.exit(__doc__)
