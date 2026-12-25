"""
Writes the exam answer for one past question.

The writer model only ever sees passages approved in evidence.py. Every point it writes must name the
passage it came from; points that do not, or that carry a number the books do not have, are removed.
Tables, flowcharts and figures are never written by the model: it can only place real ones from the books.

Length: a 5-mark answer should fill about two handwritten pages of the answer sheet, other marks in proportion.
`extend_exam_answer` brings an answer already stored up to that length without changing a word of it.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from app.brain.evidence import BACKGROUND_PART, Evidence, clean_text, gather_evidence, named_figure, plan_question, retrieve_candidates
from app.brain.llm_verifier import call_llm_json, call_llm_with_meta, extract_json_block, is_llm_configured
from app.brain.tracer import SourceTracer
from app.brain.visuals import VISUAL_REF_RE
from app.config import UserSettings
from app.storage.db import Database

ANSWER_SCHEMA_VERSION = 4
# A student writes about 150 words on a page, so 5 marks = 2 pages = 300 words, and a chart or table that has to
# be drawn takes the room of about 40 words
WORDS_PER_MARK = 60
FIGURE_WORDS = 40
MAX_ANSWER_WORDS = 1000
MAX_EXTENSIONS = 2
LONG_ENOUGH = 0.85  # of the target; below this a stored answer is extended
MIN_CITED_SHARE = 0.6

SOURCE_TAG_RE = re.compile(r"\[\s*((?:[SF]\d+)(?:\s*[,;&]\s*[SF]\d+)*)\s*\]")
CITATION_RE = re.compile(r"\[[^\]]*p{1,2}\.\s?\d[^\]]*\]")
NUMBER_RE = re.compile(r"(?<![A-Za-z\d.])\d+(?:[.,]\d+)*(?!\d)")
# Now and then a model drops a stray word of another script into an English sentence
FOREIGN_RE = re.compile(r"\s*[\u0400-\u06ff\u0900-\u0dff\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+")
UNIT_AFTER_RE = re.compile(
    r"^\s*(?:-|–|to)?\s*(?:%|°|mm|cm|kg|mg|mcg|µg|μg|g\b|mL|dL|L\b|mEq|mmol|unit|IU|J\b|joule|milli|micro|"
    r"min|hour|hr|h\b|sec|s\b|day|week|month|year|beat|breath|/)",
    re.IGNORECASE,
)


def _question_marks(question: dict[str, Any]) -> Optional[float]:
    for raw in (question.get("marks"), question.get("marks_label")):
        m = re.search(r"\d+(?:\.\d+)?", str(raw or ""))
        if m:
            return float(m.group(0))
    return None


def _answer_size(question: dict[str, Any], n_parts: int) -> tuple[int, int]:
    """(target words, most book figures/tables) for the marks on offer."""
    marks = _question_marks(question)
    if marks is None:
        return min(600, 120 + 90 * n_parts), 3
    words = int(max(70, min(MAX_ANSWER_WORDS, marks * WORDS_PER_MARK)))
    return words, 1 if marks <= 2 else 2 if marks <= 4 else 3 if marks <= 7 else 5


def _word_count(text: str) -> int:
    return len(CITATION_RE.sub("", SOURCE_TAG_RE.sub("", text)).split())


def written_size(note: dict[str, Any]) -> int:
    """How much a student has to write for this answer, in words, with a share for each chart or table drawn."""
    text = [str(note.get("summary") or "")]
    for sec in note.get("sections") or []:
        text += [str(sec.get("heading") or ""), *map(str, sec.get("bullets") or [])]
    drawn = {(f.get("book_id"), str(f.get("label")).lower()) for f in note.get("figures") or []}
    return _word_count(" ".join(text)) + FIGURE_WORDS * len(drawn)


def _missing_visuals(note: dict[str, Any]) -> list[tuple[int, int, str, str]]:
    """(section, bullet, kind, number) for every "Box 66.3" the answer mentions but does not show."""
    shown = " | ".join(f"{f.get('label')} {f.get('title')}".lower() for f in note.get("figures") or [])
    out = []
    for si, sec in enumerate(note.get("sections") or []):
        for bi, bullet in enumerate(sec.get("bullets") or []):
            for kind, number in VISUAL_REF_RE.findall(str(bullet)):
                if not re.search(rf"(?<!\d){re.escape(number.lower())}(?!\d)", shown):
                    out.append((si, bi, kind, number))
    return out


KEEP_HYPHEN_RE = re.compile(r"\b(?:alpha|beta|post|pre|non|anti|high|low|long|short|left|right|well|self|follow|multi)-$", re.IGNORECASE)


def join_wrapped_lines(bullets: list[str]) -> list[str]:
    """Text pasted from the PDF breaks at every printed line; puts the lines of one sentence back into one point."""
    out: list[str] = []
    for line in (str(b).strip() for b in bullets):
        if not line:
            continue
        prev = out[-1] if out else ""
        runs_on = line[:1].islower() and not re.search(r"[.;:!?\])]$", prev)
        if runs_on and re.search(r"[a-z]-$", prev):
            out[-1] = (prev if KEEP_HYPHEN_RE.search(prev) else prev[:-1]) + line
        elif runs_on and len(prev) >= 45:
            out[-1] = f"{prev} {line}"
        else:
            out.append(line)
    return out


def is_garbled(note: dict[str, Any]) -> bool:
    """True when the AI's raw reply was stored in place of an answer, so there is nothing worth keeping."""
    text = " ".join(str(b) for s in note.get("sections") or [] for b in s.get("bullets") or [])
    return bool(re.search(r"```|\"(?:summary|sections|heading|bullets)\"\s*:", f"{note.get('summary') or ''} {text}"))


def needs_extension(question: dict[str, Any], note: dict[str, Any]) -> bool:
    """True for a stored answer that is too short for its marks, shows nothing from the books, or names a table it lacks."""
    if note.get("is_edited"):
        return False
    target, _ = _answer_size(question, len(note.get("sections") or []) or 1)
    if int(note.get("schema_version") or 0) >= ANSWER_SCHEMA_VERSION:
        # Written to the full length already; one more try if it fell short, then the books simply have no more
        return written_size(note) < 0.8 * target and int(note.get("times_extended", 1)) < MAX_EXTENSIONS
    small = (_question_marks(question) or 5) <= 2
    return (
        written_size(note) < LONG_ENOUGH * target
        or bool(_missing_visuals(note))
        or (not small and not note.get("figures"))
    )


def show_named_visuals(note: dict[str, Any], db: Database) -> dict[str, Any]:
    """
    An answer must never send the reader to a table that is not there. Each "Box 66.3" it names is placed under the
    point that names it; if the books' own box cannot be found, the mention goes instead.
    """
    note = {**note, "sections": [{**s, "bullets": list(s.get("bullets") or [])} for s in note.get("sections") or []]}
    note["figures"] = list(note.get("figures") or [])
    for si, bi, kind, number in _missing_visuals(note):
        sec = note["sections"][si]
        fig = None
        for c in [*(sec.get("citations") or []), *(note.get("citations") or [])]:
            fig = c.get("book_id") and named_figure(kind, number, int(c["book_id"]), int(c["pdf_page"]), db)
            if fig:
                break
        if fig:
            if not any(f.get("label") == fig["label"] and f.get("book_id") == fig["book_id"] for f in note["figures"]):
                note["figures"].append(
                    {**{k: v for k, v in fig.items() if k != "text"}, "section": si, "heading": sec.get("heading") or ""}
                )
            continue
        bullet = str(sec["bullets"][bi])
        aside = re.sub(r"\s*[(\[][^()\[\]]*" + re.escape(number) + r"[^()\[\]]*[)\]]", "", bullet)
        # A mention in brackets can go by itself; a point that is about the table says nothing without it
        sec["bullets"][bi] = aside if number not in aside else ""
    for sec in note["sections"]:
        sec["bullets"] = [b for b in sec["bullets"] if b.strip()]
    keep = [s for s in note["sections"] if s["bullets"] or any(f.get("heading") == s.get("heading") for f in note["figures"])]
    note["sections"] = keep
    return note


def _numbers(text: str) -> set[str]:
    out: set[str] = set()
    for m in NUMBER_RE.finditer(text):
        val = re.sub(r",(?=\d{3}\b)", "", m.group(0))
        out.add(val.rstrip("0").rstrip(".") if "." in val else val)
    return out


def _unsupported_numbers(point: str, known: set[str]) -> set[str]:
    """Numbers in a point that appear nowhere in the evidence. Small bare counts ("2 lines") are ignored."""
    plain = SOURCE_TAG_RE.sub("", point)
    missing: set[str] = set()
    for m in NUMBER_RE.finditer(plain):
        val = next(iter(_numbers(m.group(0))), "")
        if not val or val in known:
            continue
        small_count = val.isdigit() and int(val) <= 10 and not UNIT_AFTER_RE.match(plain[m.end():])
        if not small_count:
            missing.add(val)
    return missing


def _on_page(src: dict[str, Any], point: str) -> dict[str, Any]:
    """For a passage that runs over a page break, the page that holds this point."""
    pages = src.get("pages")
    if not pages:
        return src
    words = set(re.findall(r"[a-z]{4,}|\d+", SOURCE_TAG_RE.sub("", point).lower()))
    best = max(pages, key=lambda p: len(words & set(re.findall(r"[a-z]{4,}|\d+", clean_text(p["text"]).lower()))))
    return {**src, "pdf_page": best["pdf_page"], "printed_page": best["printed_page"], "pages": None}


def _cite(point: str, sources: dict[str, dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Swaps [S3] for the real page, e.g. [Rosen p. 1652]. The model never gets to write a page number itself."""
    used: list[dict[str, Any]] = []
    for group in SOURCE_TAG_RE.findall(point):
        for sid in re.findall(r"[SF]\d+", group):
            src = sources.get(sid)
            src = src and _on_page(src, point)
            if src and src not in used:
                used.append(src)
    text = re.sub(r"\s+([.;,])", r"\1", SOURCE_TAG_RE.sub("", point)).strip()
    text = re.sub(r"\[(?:Rosen|Tintinalli|AI|Guideline)[^\]]*\]", "", text).strip()
    tags = list(dict.fromkeys(f"[{s['book']} p. {s['printed_page']}]" for s in used))
    return (f"{text} {' '.join(tags[:2])}".strip(), used)


def _citation(src: dict[str, Any]) -> dict[str, Any]:
    return {k: src[k] for k in ("book_id", "book_title", "pdf_page", "printed_page")}


def _writer_prompt(
    question: dict[str, Any], ev: Evidence, words: int, max_figs: int, current: Optional[dict[str, Any]] = None
) -> str:
    stem = str(question.get("stem") or question.get("raw_text") or "")
    marks = _question_marks(question)
    options = question.get("options") or {}
    options_txt = "\nOptions:\n" + "\n".join(f"({k}) {v}" for k, v in options.items()) if options else ""
    if options and question.get("correct_answer"):
        options_txt += f"\nOfficial answer: ({question['correct_answer']})"
    parts = "\n".join(f"{i}. {p['ask']}" for i, p in enumerate(ev.plan.parts, start=1))
    passages = "\n\n".join(f"[{p['id']}] {p['section']}\n{p['text']}" for p in ev.passages)
    figures = "\n".join(f"[{f['id']}] {f['title']} | contents: {f['text'][:1700]}" for f in ev.figures) or "(none)"
    if current:
        have = "\n".join(
            f"## {sec.get('heading')}\n" + "\n".join(f"- {CITATION_RE.sub('', str(b)).strip()}" for b in sec.get("bullets") or [])
            for sec in current.get("sections") or []
        )
        placed = "; ".join(str(f.get("title")) for f in current.get("figures") or []) or "none"
        task = (
            "You are a postgraduate student writing a top-scoring answer in the MD/DNB Emergency Medicine theory exam.\n"
            "The answer below is correct but too short for its marks. Write only what must be ADDED to it.\n\n"
        )
        length = (
            f"- Add about {words} words, never above {int(words * 1.3)}. "
            if words >= 30
            else "- The text is long enough: add no points, only place a book table or flowchart if one fits. "
        )
        length += (
            "First add what an examiner would miss: a part not yet covered, steps of management in order with doses, "
            "criteria, indications, contraindications, complications.\n"
            "- Never repeat, reword or contradict a point already there.\n"
            "- In sections, list every heading of the finished answer in the order it should be read. Copy an existing "
            "heading exactly to add under it (points may be []); a new heading is a new section.\n"
        )
        shown = f"\nANSWER SO FAR (already placed from the books: {placed}):\n{current.get('summary') or ''}\n{have}\n"
    else:
        task = (
            "You are a postgraduate student writing a top-scoring answer in the MD/DNB Emergency Medicine theory exam.\n"
            "Write what earns marks for THIS question and nothing else.\n\n"
        )
        length = (
            f"- About {words} words in all (book tables not counted), never below {int(words * 0.85)} if the passages allow, "
            f"and never above {int(words * 1.2)}. This fills the answer sheet for these marks: too short loses marks, "
            "too long cannot be written in time. Give each part its own section and a fair share.\n"
        )
        shown = ""
    return (
        task +
        f"QUESTION{f' ({marks:g} marks)' if marks else ''}:\n{stem}{options_txt}\n"
        + (f"(Earlier part of the same question, for context only: {ev.plan.context})\n" if ev.plan.context else "")
        + f"\nPARTS TO ANSWER, IN THIS ORDER:\n{parts}\n{shown}\n"
        "WHAT TO INCLUDE\n"
        "- Obey the command word: enumerate = a list; define = a definition; differentiate/versus = matched points on both "
        "sides under the same feature; management = steps in the order they are done, with doses.\n"
        "- Leave out anything not asked: no background, epidemiology, tips or neighbouring topics. "
        "The passages often contain text on other drugs, diseases or ages; ignore it.\n"
        + length +
        "- If the passages give what a standard guideline recommends for this (AHA/ACC, Surviving Sepsis, ATLS, GINA and "
        "so on), write that recommendation and name the guideline.\n"
        "- Plain, exam-style English. No jargon, and spell out an abbreviation the first time.\n"
        "- Short points a student can reproduce. Start a point with a **bold** key term; bold the doses and cut-offs.\n"
        "- After a key term go straight to the fact; do not start by repeating the term.\n"
        "- Do not say the same thing twice.\n\n"
        "BOOK FACTS ONLY\n"
        "- Use only the passages and tables below. Do not add facts, doses or numbers from memory.\n"
        "- End every point with the id of its source, e.g. [S2]. Points without one are deleted.\n"
        "- If the passages do not cover something that was asked, name it in not_in_books instead of filling the gap.\n\n"
        "TABLES AND FIGURES\n"
        "- Never create a table, flowchart or diagram. You may only place the book ones listed below, by id, "
        "in the section they belong to.\n"
        f"- Place at most {max_figs}, and only those a student should copy or draw for this question. If a standard "
        "flowchart or algorithm for this very topic is listed, place it first.\n"
        "- Never write a table, box or figure number in a point, and never tell the reader to see one.\n"
        "- The reader sees the placed table itself, so do not type out its rows. Management is the exception: always write "
        "the main steps in order as points, even beside a treatment table, because a table alone does not answer it.\n"
        "- A table goes under the part it answers: a treatment table never sits under evaluation.\n\n"
        f"PASSAGES:\n{passages}\n\nBOOK TABLES AND FIGURES:\n{figures}\n\n"
        "Return only JSON:\n"
        "{\n"
        '  "opening": "one-sentence definition or direct answer with its source id, or empty if the question needs none",\n'
        '  "sections": [{"heading": "short heading that matches a part", "points": ["**Key term:** fact [S1]"], "figures": ["F1"]}],\n'
        '  "recall": ["3-5 very short revision lines taken from the answer above"],\n'
        '  "not_in_books": []\n'
        "}"
    )


def _repeats_table(point: str, table_text: str) -> bool:
    """True when a point only copies a row of the book table shown beside it."""
    words = [w for w in re.findall(r"[a-z]{4,}|\d+", SOURCE_TAG_RE.sub("", point).lower())]
    low = table_text.lower()
    return bool(table_text and words) and sum(1 for w in words if w[:7] in low) >= 0.88 * len(words)


def _parse_draft(data: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for sec in data.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        points = [FOREIGN_RE.sub("", str(p)).strip() for p in (sec.get("points") or sec.get("bullets") or []) if str(p).strip()]
        figs = [str(f).strip(" []") for f in (sec.get("figures") or [])]
        heading = re.sub(r"^\s*(?:\d+|[a-z])[.)]\s+", "", str(sec.get("heading") or "")).strip() or "Key points"
        if points or figs:
            out.append({"heading": heading[:1].upper() + heading[1:], "points": points, "figures": figs})
    return out


def _off_topic_points(
    question: dict[str, Any], ev: Evidence, sections: list[dict[str, Any]], settings: UserSettings
) -> set[tuple[int, Any]]:
    """A second reader marks points the question did not ask for. It can only remove, never add."""
    titles = {f["id"]: f["title"] for f in ev.figures}
    numbered: dict[str, tuple[int, Any]] = {}
    lines: list[str] = []
    for si, sec in enumerate(sections, 1):
        lines.append(f"## {sec['heading']}")
        for pi, p in enumerate(sec["points"], 1):
            numbered[f"{si}.{pi}"] = (si, pi)
            lines.append(f"{si}.{pi} {p}")
        for fid in sec["figures"]:
            if fid in titles:
                numbered[f"{si}.{fid}"] = (si, fid)
                lines.append(f"{si}.{fid} (printed table or figure) {titles[fid]}")
    if len(numbered) < 3 and not any(isinstance(k, str) for _, k in numbered.values()):
        return set()
    listing = "\n".join(lines)
    prompt = (
        "You are marking an MD/DNB Emergency Medicine answer. List only the points that would earn no marks because "
        "the question does not ask for them, or because they repeat an earlier point.\n"
        "If a point helps answer any part, even indirectly, leave it out of the list. Most answers need no removals.\n"
        "List a printed table or figure if its title is not about the subject asked.\n\n"
        f"QUESTION:\n{question.get('stem') or question.get('raw_text')}\n"
        "PARTS ASKED:\n" + "\n".join(f"- {p['ask']}" for p in ev.plan.parts) + f"\n\nANSWER:\n{listing}\n\n"
        'Return only JSON: {"remove": ["2.3"]}'
    )
    try:
        data, _, _ = call_llm_json(prompt, settings, max_tokens=1200, light=True, small=True)
    except Exception:
        return set()
    drop = {numbered[str(x).strip()] for x in (data.get("remove") or []) if str(x).strip() in numbered}
    # A reader that rejects a large share of the points has misread the question; keep them
    points = {d for d in drop if isinstance(d[1], int)}
    n_points = sum(isinstance(k, int) for _, k in numbered.values())
    return drop if len(points) <= n_points * 0.4 else drop - points


def extend_exam_answer(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    current: dict[str, Any],
    db: Database,
    settings: UserSettings,
    tracer: Optional[SourceTracer] = None,
) -> dict[str, Any]:
    """Adds to a stored answer: missing book tables and flowcharts, and points until it is long enough for its marks."""
    done = int(current.get("times_extended", 1)) if int(current.get("schema_version") or 0) >= ANSWER_SCHEMA_VERSION else 0
    current = {**show_named_visuals(current, db), "times_extended": done + 1}
    return generate_exam_answer(question, mappings, db, settings, tracer, current=current)


def _same_point(point: str, others: list[str]) -> bool:
    """True when a new point says nothing that is not already there. A new number (a dose, a cut-off) is something new."""
    def _words(text: str) -> set[str]:
        return {w[:7] for w in re.findall(r"[a-z]{4,}|\d+", CITATION_RE.sub("", text).lower())}

    words = _words(point)
    numbers = {w for w in words if w.isdigit()}
    return bool(words) and any(numbers <= _words(o) and len(words & _words(o)) >= 0.6 * len(words) for o in others)


def _merge_additions(current: dict[str, Any], added: dict[str, Any]) -> dict[str, Any]:
    """The stored answer word for word, with the new points under their headings and new sections in their place."""
    def _key(h: Any) -> str:
        return re.sub(r"[^a-z0-9]+", " ", str(h or "").lower()).strip()

    old = {_key(s.get("heading")): s for s in current.get("sections") or []}
    have = [str(b) for s in old.values() for b in s.get("bullets") or []] + [str(current.get("summary") or "")]
    out: list[dict[str, Any]] = []
    renamed: dict[str, str] = {}
    for sec in added["sections"]:
        base = old.pop(_key(sec["heading"]), None)
        fresh = [b for b in sec["bullets"] if not _same_point(b, have)]
        has_figure = any(f["heading"] == sec["heading"] for f in added["figures"])
        if not base and not fresh and not has_figure:
            continue
        base = base or {"heading": sec["heading"], "bullets": [], "citations": []}
        renamed[sec["heading"]] = base["heading"]
        cites = {(c.get("book_id"), c.get("pdf_page")): c for c in [*(base.get("citations") or []), *sec["citations"]]}
        out.append({**base, "bullets": [*(base.get("bullets") or []), *fresh], "citations": list(cites.values())})
    # A heading the writer forgot goes back where it was
    order = [_key(s.get("heading")) for s in current.get("sections") or []]
    for key, sec in old.items():
        before = set(order[: order.index(key)])
        at = max((i + 1 for i, s in enumerate(out) if _key(s["heading"]) in before), default=0)
        out.insert(at, sec)
    where = {s["heading"]: i for i, s in enumerate(out)}
    figures = [*(current.get("figures") or [])]
    seen = {(f.get("book_id"), f.get("pdf_page"), str(f.get("label")).lower()) for f in figures}
    for f in added["figures"]:
        if (f["book_id"], f["pdf_page"], str(f["label"]).lower()) not in seen:
            figures.append({**f, "heading": renamed.get(f["heading"], f["heading"])})
    figures = [{**f, "section": where.get(f.get("heading"), f.get("section") or 0)} for f in figures]
    cites = {(c.get("book_id"), c.get("pdf_page")): c for c in [*(current.get("citations") or []), *added["citations"]]}
    return {
        **{k: v for k, v in current.items() if k not in {"question_id", "created_at", "updated_at", "extras"}},
        "schema_version": ANSWER_SCHEMA_VERSION,
        "summary": current.get("summary") or added["summary"],
        "quick_revision": current.get("quick_revision") or added["quick_revision"],
        "sections": out,
        "figures": figures,
        "citations": list(cites.values()),
        "books_used": list(dict.fromkeys([*(current.get("books_used") or []), *added["books_used"]])),
        "verification": added["verification"],
    }


def _clean_point(text: str) -> str:
    """Drops a second bullet mark and the comma left behind when a source tag is moved."""
    return re.sub(r",\s*(?=\.)", "", re.sub(r"^\s*[-•]\s+", "", text))


def _heading_words(heading: Any) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(heading or "").lower())) - {"of", "the", "and", "in", "a", "an", "for", "to"}


def _background_heading(bullets: list[str]) -> str:
    """The background section is named after what the books actually gave for it."""
    text = " ".join(m.group(1) for m in (re.match(r"\s*\*\*(.+?)\*\*", str(b)) for b in bullets) if m).lower()
    found = [name for name, cue in (
        ("definition", r"defin"), ("causes", r"caus|risk|precipit|trigger|etiolog"),
        ("types", r"type|classif"), ("complications", r"complicat"),
    ) if re.search(cue, text)] or ["background"]
    return (found[0] if len(found) == 1 else ", ".join(found[:-1]) + " and " + found[-1]).capitalize()


def _tidy_sections(base: dict[str, Any], note: dict[str, Any]) -> dict[str, Any]:
    """Joins a new section to the stored one it belongs to and puts a definition first. Stored text is not touched."""
    stored = {str(s.get("heading")) for s in base.get("sections") or []}
    stored_text = " ".join(str(b) for s in base.get("sections") or [] for b in s.get("bullets") or [])
    out: list[dict[str, Any]] = [dict(s) for s in note.get("sections") or []]
    new_name: dict[str, str] = {}
    for sec in [s for s in out if str(s.get("heading")) not in stored]:
        heading = str(sec.get("heading"))
        if heading.lower().startswith(BACKGROUND_PART.lower()):
            sec["heading"] = new_name[heading] = _background_heading(sec["bullets"])
            if sec["heading"].startswith("Definition") and not re.search(r"\*\*[^*]*defin|\bis defined as\b", stored_text, re.I):
                out.remove(sec)
                out.insert(0, sec)
            continue
        words = _heading_words(heading)
        twin = next((s for s in out if str(s.get("heading")) in stored and words and words <= _heading_words(s["heading"])), None)
        if twin:
            cites = {(c.get("book_id"), c.get("pdf_page")): c for c in [*(twin.get("citations") or []), *(sec.get("citations") or [])]}
            twin.update(bullets=[*twin["bullets"], *sec["bullets"]], citations=list(cites.values()))
            new_name[heading] = str(twin["heading"])
            out.remove(sec)
    where = {str(s["heading"]): i for i, s in enumerate(out)}
    before = [str(s.get("heading")) for s in note.get("sections") or []]
    figures = []
    for f in note.get("figures") or []:
        at = int(f.get("section") or 0)
        heading = str(f.get("heading") or (before[at] if at < len(before) else ""))
        heading = new_name.get(heading, heading)
        figures.append({**f, "heading": heading, "section": where.get(heading, 0)})
    return {**note, "sections": out, "figures": figures}


def tidy_extension(
    question: dict[str, Any], base: dict[str, Any], note: dict[str, Any], settings: UserSettings
) -> dict[str, Any]:
    """Reads the finished answer as a whole and takes out added points that repeat or make no sense there."""
    note = _tidy_sections(base, note)
    stored = {str(b) for s in base.get("sections") or [] for b in s.get("bullets") or []}
    lines: list[str] = []
    added: dict[str, str] = {}
    if note.get("summary"):
        lines.append(f"Opening line: {note['summary']}")
    for si, sec in enumerate(note["sections"], 1):
        lines.append(f"## {sec['heading']}")
        for bi, b in enumerate(sec["bullets"], 1):
            text = CITATION_RE.sub("", str(b)).strip()
            if str(b) in stored:
                lines.append(f"- {text}")
            else:
                added[f"{si}.{bi}"] = str(b)
                lines.append(f"- NEW {si}.{bi}: {text}")
    if not added:
        return note
    prompt = (
        "You are checking an MD/DNB Emergency Medicine answer before students learn it. "
        "Points marked NEW were added later. List the NEW points that must come out because:\n"
        "- every fact in them is already in another point, even if worded differently or split differently "
        "(when two NEW points repeat each other, list only the poorer one); or\n"
        "- they cannot be understood on their own (\"these agents\", \"this class\" with nothing named) or say nothing useful; or\n"
        "- they contradict another point or are about something the question does not concern.\n"
        "Keep a point that adds a fact, a dose, a number or a step. Short background (definition, causes, complications) is wanted.\n\n"
        f"QUESTION:\n{question.get('stem') or question.get('raw_text')}\n\nANSWER:\n" + "\n".join(lines) +
        '\n\nReturn only JSON: {"remove": ["2.3"]}'
    )
    data, _, _ = call_llm_json(prompt, settings, max_tokens=1500, light=True, small=True)
    drop = {added[k] for k in (str(x).replace("NEW", "").strip() for x in data.get("remove") or []) if k in added}
    if len(drop) > max(2, len(added) * 0.6):
        return note  # it has misread the answer
    with_figure = {str(f.get("heading")) for f in note.get("figures") or []}
    trimmed = [{**s, "bullets": [b for b in s["bullets"] if str(b) not in drop]} for s in note["sections"]]
    return _tidy_sections(base, {**note, "sections": [s for s in trimmed if s["bullets"] or str(s["heading"]) in with_figure]})


def generate_exam_answer(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    settings: UserSettings,
    tracer: Optional[SourceTracer] = None,
    current: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    if not is_llm_configured(settings):
        raise ValueError("No backend AI key configured in .env.")

    broader = bool(current) and int(current.get("times_extended") or 0) >= MAX_EXTENSIONS
    ev = gather_evidence(question, mappings, db, settings, tracer, broader=broader)
    if not ev.passages and not ev.figures:
        raise ValueError("Rosen and Tintinalli do not cover this question, so no answer was written.")

    words, max_figs = _answer_size(question, len(ev.plan.parts))
    if current and not ev.judged:
        raise RuntimeError("The relevance check is unavailable, so the stored answer was left as it is.")
    if current:
        shown = {(f.get("book_id"), str(f.get("label")).lower()) for f in current.get("figures") or []}
        ev.figures = [f for f in ev.figures if (f["book_id"], str(f["label"]).lower()) not in shown]
        max_figs = max(0, max_figs - len(shown))
        will_draw = FIGURE_WORDS * min(1, max_figs, len(ev.figures))
        # A fifth more than is missing, because the checks below always take some of it out
        words = int(max(0, words - written_size(current) - will_draw) * 1.2)
        if words < 30:
            words = 0
    adding_words = bool(current) and words > 0
    sources = {x["id"]: x for x in [*ev.passages, *ev.figures]}
    figures = {f["id"]: f for f in ev.figures}

    def _check(data: dict[str, Any]) -> Optional[str]:
        points = [p for sec in _parse_draft(data) for p in sec["points"]]
        if not points and not any(sec["figures"] for sec in _parse_draft(data)):
            return "empty answer" if not current or adding_words else None
        cited = sum(1 for p in points if _cite(p, sources)[1])
        if points and cited < len(points) * MIN_CITED_SHARE:
            return "points are not tied to the book passages"
        length = _word_count(" ".join(points))
        too_long = length > max(words * 1.35, words + 50)
        too_short = length < words * 0.6 and sum(len(p["text"].split()) for p in ev.passages) > 3 * words
        if too_long or too_short:
            wrong_length.append((abs(length - words), data))
            return f"{length} words is too {'long' if too_long else 'short'} for the marks"
        return None

    # A draft that misses the length goes to the next model; if all do, the closest is used
    wrong_length: list[tuple[int, dict[str, Any]]] = []
    try:
        data, provider, model = call_llm_json(
            _writer_prompt(question, ev, words, max_figs, current), settings, max_tokens=max(1800, words * 6), validate=_check
        )
    except RuntimeError:
        if not wrong_length:
            raise
        data, provider, model = min(wrong_length, key=lambda d: d[0])[1], "", ""

    known = _numbers(" ".join([str(question.get("stem") or "")] + [f"{s.get('title', '')} {s['text']}" for s in sources.values()]))

    def _grounded(point: str) -> bool:
        return bool(_cite(point, sources)[1]) and not _unsupported_numbers(point, known)

    draft = _parse_draft(data)
    removed = 0
    for sec in draft:
        kept = [p for p in sec["points"] if _grounded(p)]
        removed += len(sec["points"]) - len(kept)
        tables = " ".join(figures[f]["text"] for f in sec["figures"] if f in figures and figures[f]["kind"] == "table")
        copied = [p for p in kept if _repeats_table(p, tables)]
        # One line that overlaps the table is normal; several mean the table was typed out again
        sec["points"] = [p for p in kept if p not in copied] if len(copied) >= 3 else kept
    off_topic = _off_topic_points(question, ev, draft, settings)
    removed += len(off_topic)

    sections: list[dict[str, Any]] = []
    placed: list[dict[str, Any]] = []
    all_cites: dict[tuple[int, int], dict[str, Any]] = {}
    for si, sec in enumerate(draft, 1):
        bullets: list[str] = []
        cites: dict[tuple[int, int], dict[str, Any]] = {}
        for pi, point in enumerate(sec["points"], 1):
            if (si, pi) in off_topic:
                continue
            text, used = _cite(point, sources)
            bullets.append(_clean_point(text))
            for u in used:
                cites[(u["book_id"], u["pdf_page"])] = _citation(u)
        sec_figs = [f for f in dict.fromkeys(sec["figures"]) if f in figures and (si, f) not in off_topic and f not in {x["id"] for x in placed}]
        sec_figs = sec_figs[: max(0, max_figs - len({x["id"] for x in placed}))]
        if not bullets and not sec_figs:
            continue
        for fid in sec_figs:
            for part in [figures[fid], *figures[fid].get("continued", [])]:
                placed.append({**part, "section": len(sections), "heading": sec["heading"]})
            cites[(figures[fid]["book_id"], figures[fid]["pdf_page"])] = _citation(figures[fid])
        all_cites.update(cites)
        sections.append({"heading": sec["heading"], "bullets": bullets, "citations": list(cites.values())})
    if not sections and not current:
        raise RuntimeError("The AI reply could not be matched to the books. Please try again.")

    # "Draw and label ..." needs the drawing even if the writer forgot to place it
    drawn = placed or (current or {}).get("figures")
    if not drawn and sections and ev.figures and re.search(r"\b(?:draw|diagram|label|algorithm|flow\s*chart)\b", str(question.get("stem") or ""), re.I):
        placed.append({**ev.figures[0], "section": 0, "heading": sections[0]["heading"]})

    opening = str(data.get("opening") or data.get("summary") or "").strip()
    opening = _cite(opening, sources)[0] if opening and _grounded(opening) else ""
    recall = [SOURCE_TAG_RE.sub("", str(x)).replace(" .", ".").strip() for x in (data.get("recall") or [])]
    recall = [x for x in recall if x and not _unsupported_numbers(x, known)][:5]

    note: dict[str, Any] = {
        "schema_version": ANSWER_SCHEMA_VERSION,
        "summary": opening,
        "quick_revision": recall,
        "sections": sections,
        "figures": [{k: v for k, v in f.items() if k not in {"text", "part", "continued"}} for f in placed],
        "not_in_books": [str(x).strip() for x in (data.get("not_in_books") or []) if str(x).strip()][:4],
        "tables": [],
        "flowchart_steps": [],
        "pearls": [],
        "citations": list(all_cites.values()),
        "books_used": list(dict.fromkeys(_book_of(c, sources) for c in all_cites.values())),
        "verification": {"relevance_checked": ev.judged, "points_removed": removed},
        "is_edited": False,
        "provider": provider,
        "model": model,
    }
    if current:
        merged = _merge_additions(current, note)
        try:
            note = tidy_extension(question, current, merged, settings)
        except Exception as exc:
            raise RuntimeError(f"The added points could not be checked, so the stored answer was left as it is ({exc}).") from exc
    note = show_named_visuals(note, db)
    if question.get("id"):
        return db.upsert_question_ai_note(int(question["id"]), note)
    return note


def _book_of(cite: dict[str, Any], sources: dict[str, dict[str, Any]]) -> str:
    return next((s["book"] for s in sources.values() if s["book_id"] == cite["book_id"]), "Reference")


def generate_topic_quiz(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    settings: UserSettings,
    ai_note: Optional[dict[str, Any]] = None,
    count: int = 5,
    difficulty: str = "mixed",
    tracer: Optional[SourceTracer] = None,
) -> dict[str, Any]:
    """
    Generates an active-recall MCQ quiz testing deep understanding of the specific topic behind `question`,
    grounded in dual-textbook passages + clinical pearls. Every MCQ carries a concept_tag for weak-area diagnostics.
    """
    if not is_llm_configured(settings):
        raise ValueError("No backend AI key configured in .env.")

    count = max(3, min(10, int(count or 5)))
    diff_clean = str(difficulty or "mixed").strip().lower()
    if diff_clean not in {"mixed", "core", "tricky"}:
        diff_clean = "mixed"

    stem_text = str(question.get("stem") or question.get("raw_text") or "")
    passages, _ = retrieve_candidates(question, plan_question(question, db, settings), mappings, db, tracer)
    books_used = list(dict.fromkeys(p["book"] for p in passages[:8]))

    note_hint = ""
    if ai_note and isinstance(ai_note, dict):
        parts = [str(ai_note.get("summary") or "")]
        for sec in (ai_note.get("sections") or [])[:4]:
            parts.append(f"{sec.get('heading')}: " + "; ".join((sec.get("bullets") or [])[:3]))
        note_hint = "\nKEY SUMMARY ALREADY TAUGHT:\n" + "\n".join(parts)[:2400]

    diff_desc = {
        "core": "Focus on essential high-yield core facts, first-line diagnosis, and must-know management.",
        "tricky": "Focus on challenging clinical vignettes, lookalike differentials, contraindications, subtle exceptions, and dosing traps.",
        "mixed": "Mix 2 foundational core questions, 2 clinical application vignettes, and 1–2 tricky trap/next-best-step questions.",
    }[diff_clean]

    excerpts_str = "\n\n---\n\n".join(
        f"[{p['book']} p. {p['printed_page']}] {p['section']}\n{p['text']}" for p in passages[:8]
    ) or "(No direct textbook excerpt available — ground in current standard Emergency Medicine references.)"

    prompt = (
        "You are an expert board-exam MCQ writer (MD/DNB Emergency Medicine).\n"
        f"Create EXACTLY {count} distinct, high-value, single-best-answer MCQs testing true mastery of the TOPIC behind this exam question.\n"
        f"{diff_desc}\n\n"
        "Rules:\n"
        "- Do NOT simply repeat the original question verbatim; test different angles of the topic "
        "(e.g., Pathophysiology, Diagnosis/Criteria, Drug Dosing/Antidote, Management/Next Step, Differential/Trap, Complications/Disposition).\n"
        "- Make all 4 options realistic, parallel, and plausible (no joke options or 'all of the above').\n"
        "- Keep `concept_tag` short (1–2 words, reuse consistent tags across related items so weak areas aggregate clearly).\n"
        "- Write crisp `explanation` naming the decisive clue + why the closest distractor is wrong.\n"
        "- Set `source_tag` to exact short page e.g. `Rosen p. 1652` ONLY if directly supported by excerpts, else `Clinical Knowledge`.\n\n"
        f"SOURCE QUESTION:\n{stem_text}\n"
        f"{note_hint}\n\n"
        f"TEXTBOOK EXCERPTS:\n{excerpts_str}\n\n"
        "Respond strictly with valid JSON:\n"
        "{\n"
        '  "topic": "Short 2-5 word topic name e.g. SIADH & Hyponatremia",\n'
        '  "questions": [\n'
        "    {\n"
        '      "concept_tag": "Diagnosis",\n'
        '      "difficulty": "core|applied|tricky",\n'
        '      "question": "Realistic vignette or concept question stem",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "correct_index": 0,\n'
        '      "explanation": "Concise rationale + why the top distractor fails",\n'
        '      "study_tip": "1-line takeaway to remember if missed",\n'
        '      "source_tag": "Rosen p. 1652 or Clinical Knowledge"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    raw, provider_name, model_name = call_llm_with_meta(
        prompt, settings, max_tokens=3200, json_mode=True
    )
    if not raw:
        raise RuntimeError("AI provider did not return quiz content.")
    parsed = extract_json_block(raw)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("questions"), list):
        raise RuntimeError("AI returned an invalid quiz format. Please try again.")

    clean_qs: list[dict[str, Any]] = []
    for idx, item in enumerate(parsed["questions"][:count]):
        if not isinstance(item, dict):
            continue
        q_txt = str(item.get("question") or "").strip()
        opts = [str(o).strip() for o in (item.get("options") or []) if str(o).strip()]
        if not q_txt or len(opts) < 4:
            continue
        opts = opts[:4]
        try:
            c_idx = int(item.get("correct_index", 0))
        except (TypeError, ValueError):
            c_idx = 0
        c_idx = max(0, min(3, c_idx))
        clean_qs.append(
            {
                "id": f"q{idx + 1}",
                "concept_tag": str(item.get("concept_tag") or "Core Concept").strip()[:28],
                "difficulty": str(item.get("difficulty") or "core").strip().lower(),
                "question": q_txt,
                "options": opts,
                "correct_index": c_idx,
                "explanation": str(item.get("explanation") or "").strip(),
                "study_tip": str(item.get("study_tip") or "").strip(),
                "source_tag": str(item.get("source_tag") or "Clinical Knowledge").strip(),
            }
        )

    if len(clean_qs) < 2:
        raise RuntimeError("Could not generate enough valid MCQs. Please retry.")

    quiz_payload = {
        "topic": str(parsed.get("topic") or "Topic Mastery Quiz").strip(),
        "difficulty": diff_clean,
        "questions": clean_qs,
        "last_attempt": {},
        "provider": provider_name,
        "model": model_name,
        "books_used": books_used,
    }
    if question.get("id"):
        return db.upsert_question_quiz(int(question["id"]), quiz_payload)
    return quiz_payload
