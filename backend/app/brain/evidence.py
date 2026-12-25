"""
Picks the textbook evidence for one exam question.

  1. plan      what exactly is asked, plus the words the books use for it
  2. retrieve  short passages (not whole pages) and the tables/figures printed near them
  3. select    a relevance check that keeps only what an examiner would expect in the answer

Retrieval alone cannot do this: "class IV anti-arrhythmics" shares nearly every word with the pages on
class III. So everything found in step 2 is only a candidate until step 3 approves it.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from app.brain.decomposer import build_safe_fts_queries, extract_anchors, extract_content_tokens, strip_exam_boilerplate
from app.brain.embeddings import get_model_hub
from app.brain.llm_verifier import call_llm_json
from app.brain.question_intel import extract_subtasks
from app.brain.tracer import SourceTracer
from app.brain.visuals import VISUAL_REF_RE, book_captions, find_visual, page_visual_candidates
from app.config import UserSettings
from app.storage.db import Database

log = logging.getLogger(__name__)

MAX_PARTS = 6
MAX_CANDIDATE_PASSAGES = 22
MAX_CANDIDATE_FIGURES = 24
MAX_CAPTION_PAGES = 12
PASSAGES_PER_PART = 16
RERANK_CHARS = 1100
MAX_EVIDENCE_PASSAGES = 14
SELECT_CHARS = 1500
BLOCK_WORDS = 260


def short_book_label(title: str) -> str:
    cleaned = str(title or "").split(":")[0].split("(")[0].strip()
    if "rosen" in cleaned.lower():
        return "Rosen"
    if "tintinalli" in cleaned.lower():
        return "Tintinalli"
    return " ".join(cleaned.split()[:2]) or "Reference"


def clean_text(text: str) -> str:
    """Joins words the PDF split across lines ("result\u00ad ing") and tidies spacing."""
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", re.sub(r"\u00ad\s*", "", text or ""))
    text = re.sub(r"\b([cm]m\s+)H\s?O\s?2\b", r"\1H2O", text)  # subscripts come out of the PDF misplaced
    return re.sub(r"[ \t]+", " ", text).strip()


@dataclass
class QuestionPlan:
    subject: str
    parts: list[dict[str, Any]]  # {"ask": str, "search": [str]}
    context: str = ""


@dataclass
class Evidence:
    plan: QuestionPlan
    passages: list[dict[str, Any]] = field(default_factory=list)
    figures: list[dict[str, Any]] = field(default_factory=list)
    judged: bool = False

    @property
    def books_used(self) -> list[str]:
        return list(dict.fromkeys(p["book"] for p in self.passages))


# ---------------------------------------------------------------- 1. plan


def _fallback_plan(question: dict[str, Any], context: str) -> QuestionPlan:
    stem = str(question.get("stem") or question.get("raw_text") or "")
    core = strip_exam_boilerplate(stem) or stem
    labels = [t["label"] for t in extract_subtasks(stem) if t["label"] != "Core Concept & Overview"]
    parts = [{"ask": f"{label}: {core}", "search": []} for label in labels[:MAX_PARTS]]
    return QuestionPlan(subject=core[:120], parts=parts or [{"ask": core, "search": []}], context=context)


def plan_question(question: dict[str, Any], db: Database, settings: UserSettings) -> QuestionPlan:
    stem = str(question.get("stem") or question.get("raw_text") or "")
    context = " / ".join(db.get_sibling_parts(question))
    context_block = (
        f"\nEARLIER PART OF THE SAME QUESTION (only to understand words like 'it'; do not answer it):\n{context}\n"
        if context
        else ""
    )
    prompt = (
        "You prepare textbook searches for an MD/DNB Emergency Medicine exam question.\n"
        "Work out exactly what the examiner asks, and the terms Rosen's and Tintinalli's would use for it.\n"
        "Rules:\n"
        "- One entry in parts for each thing asked, in the order asked. 'Causes, evaluation and treatment of X' is three "
        "parts, never one. Never add a part that is not asked.\n"
        "- If the question only names a topic (e.g. 'Metabolic acidosis'), use the 3-5 standard headings of a short note.\n"
        "- search: 2-4 short textbook phrases for that part, with synonyms, drug names or section titles "
        "(e.g. 'class IV anti-arrhythmics' -> 'diltiazem verapamil', 'nondihydropyridine calcium channel blockers').\n"
        "- For a clinical case, subject is the condition being tested.\n\n"
        f"QUESTION:\n{stem}\n{context_block}\n"
        'Return only JSON: {"subject": "...", "parts": [{"ask": "...", "search": ["...", "..."]}]}'
    )

    listed = {t["label"] for t in extract_subtasks(stem)}
    comparison = re.search(r"\b(?:vs|versus|differentiate|compare|difference)\b", stem, re.IGNORECASE)
    min_parts = 2 if len(listed) >= 2 and not comparison and re.search(r",|\band\b", stem) else 1

    def _check(data: dict[str, Any]) -> Optional[str]:
        n = sum(1 for p in (data.get("parts") or []) if isinstance(p, dict) and str(p.get("ask") or "").strip())
        return "parts of the question were merged" if n < min_parts else None

    try:
        data, _, _ = call_llm_json(prompt, settings, max_tokens=900, validate=_check, light=True, small=True)
    except Exception:
        return _fallback_plan(question, context)
    parts = [
        {
            "ask": str(p["ask"]).strip()[:240],
            "search": [str(x).strip()[:120] for x in (p.get("search") or []) if str(x).strip()][:4],
        }
        for p in data["parts"]
        if isinstance(p, dict) and str(p.get("ask") or "").strip()
    ]
    return QuestionPlan(subject=str(data.get("subject") or "").strip()[:160], parts=parts[:MAX_PARTS], context=context)


# ---------------------------------------------------------------- 2. retrieve


def _split_blocks(text: str) -> list[str]:
    words = clean_text(text).split()
    return [" ".join(words[i : i + BLOCK_WORDS]) for i in range(0, len(words), BLOCK_WORDS)] or []


def _passage(chunk: dict[str, Any], text: str, key: Any) -> dict[str, Any]:
    crumb = str(chunk.get("breadcrumb") or "").split(" > ")
    return {
        "key": key,
        "book_id": int(chunk["book_id"]),
        "book_title": str(chunk.get("book_title") or ""),
        "book": short_book_label(chunk.get("book_title") or ""),
        "pdf_page": int(chunk["pdf_page"]),
        "printed_page": str(chunk.get("printed_page") or chunk["pdf_page"]),
        "section": " > ".join(crumb[1:][-2:]),
        "text": text,
    }


def _passages_from_hits(db: Database, ranked_ids: list[int], limit: int) -> list[dict[str, Any]]:
    """Turns ranked chunk hits into unique passages (parent chunks locally, page blocks in the cloud copy)."""
    hits = db.get_chunks_by_ids(ranked_ids)
    parent_ids = [int(c["parent_chunk_id"]) for c in hits.values() if c.get("parent_chunk_id")]
    parents = db.get_chunks_by_ids(list(dict.fromkeys(parent_ids)))
    out: dict[Any, dict[str, Any]] = {}
    for cid in ranked_ids:
        chunk = hits.get(cid)
        if not chunk:
            continue
        parent = parents.get(int(chunk["parent_chunk_id"])) if chunk.get("parent_chunk_id") else None
        if cid < 0:  # cloud copy: the hit is a whole page
            for i, block in enumerate(_split_blocks(chunk["content"])):
                out.setdefault((cid, i), _passage(chunk, block, (cid, i)))
        else:
            src = parent or chunk
            out.setdefault(int(src["id"]), _passage(src, clean_text(src["content"]), int(src["id"])))
        if len(out) >= limit:
            break
    return list(out.values())


def _lexical_score(query: str, text: str) -> float:
    toks = extract_content_tokens(query)
    low = text.lower()
    hits = sum(1 for t in toks if re.search(rf"\b{re.escape(t[:7] if len(t) > 8 else t)}", low))
    return hits / max(1, len(toks))


def _rank_for_part(query: str, items: list[dict[str, Any]], docs: list[str], shortlist: int) -> list[dict[str, Any]]:
    """Orders items by relevance to one part: a cheap word-overlap cut first, then the reranker if installed."""
    order = list(range(len(items)))
    if len(order) > shortlist:
        order = sorted(order, key=lambda i: _lexical_score(query, docs[i]), reverse=True)[:shortlist]
    hub = get_model_hub()
    if hub.is_available():
        scores = hub.rerank(query, [docs[i][:RERANK_CHARS] for i in order])
    else:
        scores = [_lexical_score(query, docs[i]) for i in order]
    return [items[i] for _, i in sorted(zip(scores, order), key=lambda t: t[0], reverse=True)]


def _interleave(ranked_lists: list[list[dict[str, Any]]], limit: int, key: Any) -> list[dict[str, Any]]:
    """Takes the next best item for each part in turn, so no asked part is crowded out by another."""
    out: dict[Any, dict[str, Any]] = {}
    for depth in range(max((len(r) for r in ranked_lists), default=0)):
        for row in ranked_lists:
            if depth < len(row) and len(out) < limit:
                out.setdefault(key(row[depth]), row[depth])
    return list(out.values())


def _fts_all_words(phrase: str) -> Optional[str]:
    toks = [re.sub(r"\W", "", t) for t in extract_content_tokens(phrase)]
    toks = [t for t in toks if len(t) >= 2][:5]
    return " AND ".join(toks) if toks else None


def _caption_pages(plan: QuestionPlan, db: Database) -> list[tuple[int, int]]:
    """Pages whose table or figure is captioned with the subject asked: the standard algorithm, criteria or guideline box."""
    generic = {"acute", "emergen", "managem", "treatme", "patient", "diagnos", "evaluat", "approac", "departm"}
    wanted = {t[:7].lower() for t in extract_content_tokens(plan.subject)}
    wanted = wanted - generic or wanted
    if not wanted:
        return []
    extra = {t[:7].lower() for p in plan.parts for t in extract_content_tokens(p["ask"])} - wanted
    scored: list[tuple[float, int, int]] = []
    for book_id, page, caption in book_captions(db):
        words = {w[:7] for w in re.findall(r"[a-z0-9]+", clean_text(caption).lower())}
        share = len(wanted & words) / len(wanted)
        if share >= 0.5:
            chart = bool(re.search(r"algorithm|approach|management|treatment|guideline|criteria|flow ?chart", caption, re.IGNORECASE))
            scored.append((share + 0.25 * chart + 0.1 * len(extra & words), book_id, page))
    scored.sort(key=lambda s: s[0], reverse=True)
    return list(dict.fromkeys((b, p) for _, b, p in scored))[:MAX_CAPTION_PAGES]


def _to_figure(c: dict[str, Any], book: dict[str, Any]) -> dict[str, Any]:
    pdf_page = int(c["pdf_page"])
    return {
        "book_id": int(book["id"]),
        "book_title": str(book["title"]),
        "book": short_book_label(book["title"]),
        "pdf_page": pdf_page,
        "printed_page": str(c.get("printed_page") or pdf_page),
        "kind": c["kind"],
        "label": c["label"],
        "title": clean_text(c["title"]),
        "bbox": c["bbox"],
        "image_url": c["image_url"],
        "text": clean_text(str(c.get("search_text") or "")).replace(clean_text(c["title"]), "").strip(),
    }


def named_figure(kind: str, number: str, book_id: int, near: int, db: Database) -> Optional[dict[str, Any]]:
    """The book's own "Box 66.3", ready to place in an answer."""
    book = db.get_book(book_id)
    found = book and find_visual(db, book, kind, number, near)
    return _to_figure(found, book) if found else None


def retrieve_candidates(
    question: dict[str, Any],
    plan: QuestionPlan,
    mappings: list[dict[str, Any]],
    db: Database,
    tracer: Optional[SourceTracer] = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    tracer = tracer or SourceTracer(db)
    core = strip_exam_boilerplate(str(question.get("stem") or question.get("raw_text") or "")) or plan.subject
    # A page someone corrected by hand is always considered
    pinned = [int(m["chunk_id"]) for m in mappings if m.get("user_edited") and m.get("chunk_id")]

    ranked_lists: list[list[dict[str, Any]]] = []
    if pinned:
        ranked_lists.append(_passages_from_hits(db, pinned, limit=4))
    part_queries = [f"{plan.subject}: {p['ask']}. {'; '.join(p['search'])}" for p in plan.parts]
    core_fts = build_safe_fts_queries(core, extract_anchors(core))
    for part, pq in zip(plan.parts, part_queries):
        queries = [(f"{plan.subject}: {part['ask']}", 1.0), (core, 0.6)] + [(x, 0.8) for x in part["search"]]
        fts = [x for x in map(_fts_all_words, part["search"]) if x] + core_fts
        rrf, _, _ = tracer._hybrid_candidates(queries=queries, fts_exprs=fts, anchors=[])
        found = _passages_from_hits(db, sorted(rrf, key=lambda c: rrf[c], reverse=True)[:60], limit=PASSAGES_PER_PART)
        docs = [f"{p['section']} — {p['text']}" for p in found]
        ranked_lists.append(_rank_for_part(pq, found, docs, shortlist=PASSAGES_PER_PART))
    passages = _interleave(ranked_lists, MAX_CANDIDATE_PASSAGES, key=lambda p: p["key"])
    if not passages:
        return [], []

    # Tables and figures printed on those pages, or on the page beside the strongest ones
    pages: list[tuple[int, int]] = [(p["book_id"], p["pdf_page"]) for p in passages]
    for p in passages[:8]:
        pages += [(p["book_id"], p["pdf_page"] + 1), (p["book_id"], p["pdf_page"] - 1)]
    pages += _caption_pages(plan, db)
    books = {int(b["id"]): b for b in db.list_books()}
    # ... and the ones those passages send the reader to ("listed in Box 66.3"), wherever they are printed
    for p in passages[:12]:
        for kind, number in dict.fromkeys(VISUAL_REF_RE.findall(p["text"])):
            found = find_visual(db, books[p["book_id"]], kind, number, p["pdf_page"]) if p["book_id"] in books else None
            if found:
                pages.append((p["book_id"], int(found["pdf_page"])))
    figures: list[dict[str, Any]] = []
    seen: set[tuple[int, str, str]] = set()
    for book_id, pdf_page in dict.fromkeys(pages):
        book = books.get(book_id)
        if not book or not 1 <= pdf_page <= int(book.get("total_pages") or 10**6):
            continue
        for c in page_visual_candidates(db, book, pdf_page):
            key = (book_id, str(c["label"]).lower(), str(c["title"])[:60].lower())
            # Without a printed caption there is nothing to judge relevance by, or for a student to quote
            if key in seen or not re.search(r"\d", str(c["label"])):
                continue
            seen.add(key)
            figures.append(_to_figure({**c, "pdf_page": pdf_page}, book))
    if figures:
        docs = [f"{f['title']}. {f['text'][:300]}" for f in figures]
        figures = _interleave(
            [_rank_for_part(pq, figures, docs, shortlist=14) for pq in part_queries],
            MAX_CANDIDATE_FIGURES,
            key=lambda f: (f["book_id"], f["pdf_page"], f["title"]),
        )

    for i, p in enumerate(passages, start=1):
        p["id"] = f"S{i}"
    for i, f in enumerate(figures, start=1):
        f["id"] = f"F{i}"
    return passages, figures


# ---------------------------------------------------------------- 3. select


def _select(
    question: dict[str, Any],
    plan: QuestionPlan,
    passages: list[dict[str, Any]],
    figures: list[dict[str, Any]],
    settings: UserSettings,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    stem = str(question.get("stem") or question.get("raw_text") or "")
    parts_txt = "\n".join(f"{i}. {p['ask']}" for i, p in enumerate(plan.parts, start=1))
    pass_txt = "\n\n".join(
        f"[{p['id']}] {p['book']} p. {p['printed_page']} | {p['section']}\n{p['text'][:SELECT_CHARS]}" for p in passages
    )
    fig_txt = "\n".join(
        f"[{f['id']}] {f['kind']} | {f['book']} p. {f['printed_page']} | {f['title']} | "
        f"about {len(f['text'].split())} words | contents: {f['text'][:260]}"
        for f in figures
    ) or "(none)"
    prompt = (
        "You are a strict MD/DNB Emergency Medicine examiner. Choose the textbook material needed to answer ONE exam question.\n"
        "The candidates came from a word search, so many share words with the question but are about something else.\n\n"
        f"QUESTION:\n{stem}\n"
        + (f"(Earlier part, context only: {plan.context})\n" if plan.context else "")
        + f"\nPARTS ASKED:\n{parts_txt}\n\n"
        "PASSAGES: keep one only if it states facts you would write in the answer to a part above.\n"
        "- Same topic is not enough. If treatment is asked, a passage on epidemiology is out.\n"
        "- A sibling drug, class, disease or age group is out (class III when class IV is asked; children when adults are asked).\n"
        "- Prefer passages that together cover every part. Skip one that only repeats another.\n\n"
        "FIGURES AND TABLES: be stricter. Keep one only if a student would copy that table, or draw that figure, "
        "to answer a part above.\n"
        "- Its title must be about the subject asked, not a wider or neighbouring topic that mentions it in a row.\n"
        "- Drop X-rays, scans, ECG strips and clinical photos unless that finding is asked for.\n"
        "- Two on the same thing: keep the more complete one (a full table of causes beats a short list).\n"
        "- The standard algorithm or flowchart, or a guideline or criteria box, for the very condition asked must be kept "
        "when the question asks for its diagnosis, approach or management, or only names the condition or device.\n"
        "- A table that is exactly what a part asks for (its causes, criteria, doses, values, comparison) must be kept. "
        "For differentiate/versus, that is the table setting the two side by side by feature. "
        "If there is none, keeping none is correct.\n\n"
        f"CANDIDATE PASSAGES:\n{pass_txt}\n\nCANDIDATE FIGURES AND TABLES:\n{fig_txt}\n\n"
        'Return only JSON: {"parts": [{"part": 1, "passages": ["S1"], "figures": ["F1"]}]}\n'
        "List the most useful first. Use [] when nothing fits a part."
    )
    by_pid = {p["id"]: p for p in passages}
    by_fid = {f["id"]: f for f in figures}

    def _check(data: dict[str, Any]) -> Optional[str]:
        return None if isinstance(data.get("parts"), list) else "no parts in selection"

    data, _, _ = call_llm_json(prompt, settings, max_tokens=1200, validate=_check, light=True)
    per_part: list[list[str]] = []
    fig_ids: list[str] = []
    for i, row in enumerate(data["parts"]):
        if not isinstance(row, dict):
            continue
        per_part.append([str(x).strip(" []") for x in (row.get("passages") or [])])
        for fid in (str(x).strip(" []") for x in (row.get("figures") or [])):
            if fid in by_fid and fid not in fig_ids:
                fig_ids.append(fid)
                num = row.get("part")
                idx = num - 1 if isinstance(num, int) and 1 <= num <= len(plan.parts) else min(i, len(plan.parts) - 1)
                by_fid[fid]["part"] = plan.parts[idx]["ask"]
    # Round-robin so a cap never removes a whole part's evidence
    keep: list[str] = []
    for depth in range(max((len(r) for r in per_part), default=0)):
        for row_ids in per_part:
            if depth < len(row_ids) and row_ids[depth] in by_pid and row_ids[depth] not in keep:
                keep.append(row_ids[depth])
    return [by_pid[i] for i in keep[:MAX_EVIDENCE_PASSAGES]], _drop_twin_figures([by_fid[i] for i in fig_ids])


def _drop_twin_figures(figs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Of two on the same thing ("Causes of X", "Five Most Common Causes of X") keeps the fuller one."""

    def _topic(f: dict[str, Any]) -> set[str]:
        title = re.sub(r"^\s*\S+\s+[\w.\-]+", "", f["title"])
        return {t[:7] for t in extract_content_tokens(title)}

    kept: list[dict[str, Any]] = []
    for fig in sorted(figs, key=lambda f: len(f["text"]), reverse=True):
        mine = _topic(fig)
        twins = (k for k in kept if k["kind"] == fig["kind"])
        if len(mine) >= 2 and any(len(mine & _topic(k)) >= 0.9 * min(len(mine), len(_topic(k)) or 1) for k in twins):
            continue
        kept.append(fig)
    return [f for f in figs if f in kept]


def _continuation(fig: dict[str, Any], db: Database) -> list[dict[str, Any]]:
    """The rest of a table that runs onto the next page ("TABLE 5-2 ... (Continued)")."""
    book = db.get_book(fig["book_id"])
    if fig["kind"] != "table" or not book:
        return []
    return [
        {**fig, "pdf_page": fig["pdf_page"] + 1, "printed_page": str(c["printed_page"]), "title": clean_text(c["title"]),
         "bbox": c["bbox"], "image_url": c["image_url"], "text": clean_text(c["search_text"])}
        for c in page_visual_candidates(db, book, fig["pdf_page"] + 1)
        if str(c["label"]).lower() == str(fig["label"]).lower()
    ][:1]


def _split_by_page(passage: dict[str, Any], db: Database) -> None:
    """Passages can run over a page break; sorts their sentences by page so each fact is cited on its own page."""
    if not isinstance(passage["key"], int):
        return  # cloud copy: a passage is already part of a single page
    here, after = (db.get_page(passage["book_id"], passage["pdf_page"] + i) for i in (0, 1))
    if not here or not after:
        return

    def _triples(text: str) -> set[tuple[str, ...]]:
        words = re.findall(r"[a-z0-9]+", clean_text(text).lower())
        return set(zip(words, words[1:], words[2:]))

    first, second = _triples(here["raw_text"]), _triples(after["raw_text"])
    split: tuple[list[str], list[str]] = ([], [])
    for sentence in re.split(r"(?<=[.;:])\s+", passage["text"]):
        t = _triples(sentence)
        split[len(t & second) > len(t & first)].append(sentence)
    if split[1]:
        passage["pages"] = [
            {"pdf_page": int(pg["pdf_page"]), "printed_page": str(pg["printed_page"] or pg["pdf_page"]), "text": " ".join(txt)}
            for pg, txt in zip((here, after), split)
        ]


# Asked for only when the parts of the question do not fill its marks
BACKGROUND_PART = "Definition, causes or types, and complications of"


def gather_evidence(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    settings: UserSettings,
    tracer: Optional[SourceTracer] = None,
    broader: bool = False,
) -> Evidence:
    plan = plan_question(question, db, settings)
    if broader:  # the parts asked did not fill the marks, so also look for what opens and closes such an answer
        subject = plan.subject or str(question.get("stem") or "")[:120]
        plan.parts = [*plan.parts[: MAX_PARTS - 1], {
            "ask": f"{BACKGROUND_PART} {subject}, in brief",
            "search": [f"{subject} definition", f"{subject} causes risk factors", f"{subject} complications"],
        }]
    passages, figures = retrieve_candidates(question, plan, mappings, db, tracer)
    if not passages:
        return Evidence(plan=plan)
    try:
        kept, kept_figs = _select(question, plan, passages, figures, settings)
    except Exception as exc:
        log.warning("Relevance check failed, using the best-ranked passages: %s", exc)
        # No relevance check available: the best-ranked passages can still be used because the writer is told
        # to ignore what is off topic, but an unchecked figure would be shown as is, so show none.
        return Evidence(plan=plan, passages=passages[:8])
    for p in kept:
        _split_by_page(p, db)
    for fig in kept_figs:
        fig["continued"] = _continuation(fig, db)
    return Evidence(plan=plan, passages=kept, figures=kept_figs, judged=True)
