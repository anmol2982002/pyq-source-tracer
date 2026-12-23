"""
Writes the exam answer for one past question.

The writer model only ever sees passages approved in evidence.py. Every point it writes must name the
passage it came from; points that do not, or that carry a number the books do not have, are removed.
Tables, flowcharts and figures are never written by the model: it can only place real ones from the books.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from app.brain.evidence import Evidence, clean_text, gather_evidence, plan_question, retrieve_candidates
from app.brain.llm_verifier import call_llm_json, call_llm_with_meta, extract_json_block, is_llm_configured
from app.brain.tracer import SourceTracer
from app.config import UserSettings
from app.storage.db import Database

ANSWER_SCHEMA_VERSION = 3
WORDS_PER_MARK = 40
MIN_CITED_SHARE = 0.6

SOURCE_TAG_RE = re.compile(r"\[\s*((?:[SF]\d+)(?:\s*[,;&]\s*[SF]\d+)*)\s*\]")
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
    words = int(max(70, min(850, marks * WORDS_PER_MARK)))
    return words, 1 if marks <= 2 else 2 if marks <= 4 else 3 if marks <= 7 else 5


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


def _writer_prompt(question: dict[str, Any], ev: Evidence, words: int, max_figs: int) -> str:
    stem = str(question.get("stem") or question.get("raw_text") or "")
    marks = _question_marks(question)
    options = question.get("options") or {}
    options_txt = "\nOptions:\n" + "\n".join(f"({k}) {v}" for k, v in options.items()) if options else ""
    if options and question.get("correct_answer"):
        options_txt += f"\nOfficial answer: ({question['correct_answer']})"
    parts = "\n".join(f"{i}. {p['ask']}" for i, p in enumerate(ev.plan.parts, start=1))
    passages = "\n\n".join(f"[{p['id']}] {p['section']}\n{p['text']}" for p in ev.passages)
    figures = "\n".join(f"[{f['id']}] {f['title']} | contents: {f['text'][:1700]}" for f in ev.figures) or "(none)"
    return (
        "You are a postgraduate student writing a top-scoring answer in the MD/DNB Emergency Medicine theory exam.\n"
        "Write what earns marks for THIS question and nothing else.\n\n"
        f"QUESTION{f' ({marks:g} marks)' if marks else ''}:\n{stem}{options_txt}\n"
        + (f"(Earlier part of the same question, for context only: {ev.plan.context})\n" if ev.plan.context else "")
        + f"\nPARTS TO ANSWER, IN THIS ORDER:\n{parts}\n\n"
        "WHAT TO INCLUDE\n"
        "- Obey the command word: enumerate = a list; define = a definition; differentiate/versus = matched points on both "
        "sides under the same feature; management = steps in the order they are done, with doses.\n"
        "- Leave out anything not asked: no background, epidemiology, tips or neighbouring topics. "
        "The passages often contain text on other drugs, diseases or ages; ignore it.\n"
        f"- About {words} words in all (book tables not counted), and never above {int(words * 1.25)}. "
        "Give each part its own section and a fair share; a thin part loses marks.\n"
        "- Short points a student can reproduce. Start a point with a **bold** key term; bold the doses and cut-offs.\n"
        "- Do not say the same thing twice.\n\n"
        "BOOK FACTS ONLY\n"
        "- Use only the passages and tables below. Do not add facts, doses or numbers from memory.\n"
        "- End every point with the id of its source, e.g. [S2]. Points without one are deleted.\n"
        "- If the passages do not cover something that was asked, name it in not_in_books instead of filling the gap.\n\n"
        "TABLES AND FIGURES\n"
        "- Never create a table, flowchart or diagram. You may only place the book ones listed below, by id, "
        "in the section they belong to.\n"
        f"- Place at most {max_figs}, and only those a student should copy or draw for this question.\n"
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
) -> set[tuple[int, int]]:
    """A second reader marks points the question did not ask for. It can only remove, never add."""
    numbered = {f"{si}.{pi}": (si, pi) for si, sec in enumerate(sections, 1) for pi in range(1, len(sec["points"]) + 1)}
    if len(numbered) < 3:
        return set()
    listing = "\n".join(
        f"## {sec['heading']}\n" + "\n".join(f"{si}.{pi} {p}" for pi, p in enumerate(sec["points"], 1))
        for si, sec in enumerate(sections, 1)
    )
    prompt = (
        "You are marking an MD/DNB Emergency Medicine answer. List only the points that would earn no marks because "
        "the question does not ask for them, or because they repeat an earlier point.\n"
        "If a point helps answer any part, even indirectly, leave it out of the list. Most answers need no removals.\n\n"
        f"QUESTION:\n{question.get('stem') or question.get('raw_text')}\n"
        "PARTS ASKED:\n" + "\n".join(f"- {p['ask']}" for p in ev.plan.parts) + f"\n\nANSWER:\n{listing}\n\n"
        'Return only JSON: {"remove": ["2.3"]}'
    )
    try:
        data, _, _ = call_llm_json(prompt, settings, max_tokens=400, light=True)
    except Exception:
        return set()
    drop = {numbered[str(x).strip()] for x in (data.get("remove") or []) if str(x).strip() in numbered}
    # A reader that rejects a large share has misread the question; keep the draft
    return drop if len(drop) <= len(numbered) * 0.4 else set()


def generate_exam_answer(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    settings: UserSettings,
    tracer: Optional[SourceTracer] = None,
) -> dict[str, Any]:
    if not is_llm_configured(settings):
        raise ValueError("No backend AI key configured in .env.")

    ev = gather_evidence(question, mappings, db, settings, tracer)
    if not ev.passages and not ev.figures:
        raise ValueError("Rosen and Tintinalli do not cover this question, so no answer was written.")

    words, max_figs = _answer_size(question, len(ev.plan.parts))
    sources = {x["id"]: x for x in [*ev.passages, *ev.figures]}
    figures = {f["id"]: f for f in ev.figures}

    def _check(data: dict[str, Any]) -> Optional[str]:
        points = [p for sec in _parse_draft(data) for p in sec["points"]]
        if not points and not any(sec["figures"] for sec in _parse_draft(data)):
            return "empty answer"
        cited = sum(1 for p in points if _cite(p, sources)[1])
        if points and cited < len(points) * MIN_CITED_SHARE:
            return "points are not tied to the book passages"
        length = len(SOURCE_TAG_RE.sub("", " ".join(points)).split())
        if length > max(words * 1.4, words + 50):
            too_long.append((length, data))
            return f"{length} words is too long to write in the exam"
        return None

    # A draft no student could write in the time goes to the next model; if all overrun, the shortest is used
    too_long: list[tuple[int, dict[str, Any]]] = []
    try:
        data, provider, model = call_llm_json(
            _writer_prompt(question, ev, words, max_figs), settings, max_tokens=max(1800, words * 6), validate=_check
        )
    except RuntimeError:
        if not too_long:
            raise
        data, provider, model = min(too_long, key=lambda d: d[0])[1], "", ""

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
            bullets.append(text)
            for u in used:
                cites[(u["book_id"], u["pdf_page"])] = _citation(u)
        sec_figs = [f for f in dict.fromkeys(sec["figures"]) if f in figures and f not in {x["id"] for x in placed}]
        sec_figs = sec_figs[: max(0, max_figs - len({x["id"] for x in placed}))]
        if not bullets and not sec_figs:
            continue
        for fid in sec_figs:
            for part in [figures[fid], *figures[fid].get("continued", [])]:
                placed.append({**part, "section": len(sections), "heading": sec["heading"]})
            cites[(figures[fid]["book_id"], figures[fid]["pdf_page"])] = _citation(figures[fid])
        all_cites.update(cites)
        sections.append({"heading": sec["heading"], "bullets": bullets, "citations": list(cites.values())})
    if not sections:
        raise RuntimeError("The AI reply could not be matched to the books. Please try again.")

    # "Draw and label ..." needs the drawing even if the writer forgot to place it
    if not placed and ev.figures and re.search(r"\b(?:draw|diagram|label|algorithm|flow\s*chart)\b", str(question.get("stem") or ""), re.I):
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
