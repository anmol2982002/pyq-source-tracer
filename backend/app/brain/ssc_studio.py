from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any, Optional

import httpx
import pymupdf

from app.brain.llm_verifier import call_llm_with_meta, extract_json_block, is_llm_configured
from app.config import BOOKS_DIR, UserSettings

SSC_BOOKS_DIR = BOOKS_DIR.parent / "ssc_books"
MAX_PAGES_PER_NOTE = 12


def ensure_ssc_directory() -> Path:
    SSC_BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    return SSC_BOOKS_DIR


def resolve_ssc_book_path(book: dict[str, Any]) -> Path:
    raw = Path(str(book.get("file_path") or ""))
    if raw.exists():
        return raw
    alt = ensure_ssc_directory() / str(book.get("filename") or raw.name)
    if alt.exists():
        return alt
    return raw


def parse_page_spec(
    page_spec: str,
    total_pages: int,
    page_offset: int = 0,
    use_printed_pages: bool = False,
    max_pages: int = MAX_PAGES_PER_NOTE,
) -> tuple[list[int], str]:
    """
    Parses inputs like '42', '42-46', '12, 15-17, 20' into sorted unique 1-based PDF pages
    plus a concise human-readable printed page label.
    """
    cleaned = re.sub(r"\b(?:pages?|pg\.?|p\.?)\b", "", (page_spec or "").strip(), flags=re.IGNORECASE)
    cleaned = cleaned.replace("–", "-").replace("—", "-")
    tokens = [t.strip() for t in re.split(r"[,;\s]+", cleaned) if t.strip()]
    if not tokens:
        raise ValueError("Enter at least one page number or range (for example: 42-45 or 12, 14).")

    requested: list[int] = []
    seen: set[int] = set()

    for tok in tokens:
        m_range = re.fullmatch(r"(\d+)\s*-\s*(\d+)", tok)
        if m_range:
            a, b = int(m_range.group(1)), int(m_range.group(2))
            if a > b:
                a, b = b, a
            if (b - a + 1) > max_pages:
                raise ValueError(f"Please select at most {max_pages} pages per study note so zero facts get skipped.")
            for val in range(a, b + 1):
                pdf_p = (val - page_offset) if use_printed_pages else val
                if 1 <= pdf_p <= max(1, total_pages) and pdf_p not in seen:
                    seen.add(pdf_p)
                    requested.append(pdf_p)
        elif tok.isdigit():
            val = int(tok)
            pdf_p = (val - page_offset) if use_printed_pages else val
            if 1 <= pdf_p <= max(1, total_pages) and pdf_p not in seen:
                seen.add(pdf_p)
                requested.append(pdf_p)
        else:
            raise ValueError(f"Could not understand page token '{tok}'. Use numbers like 12 or ranges like 12-16.")

    if not requested:
        mode_lbl = "book pages" if use_printed_pages else "PDF pages"
        raise ValueError(
            f"No valid pages in range (book has {total_pages} PDF pages, offset {page_offset}, parsed as {mode_lbl})."
        )

    if len(requested) > max_pages:
        raise ValueError(f"Selected {len(requested)} pages; please keep each batch to {max_pages} pages or fewer for complete notes.")

    # Format human-readable printed pages label
    pr_nums = [max(1, p + page_offset) for p in requested]
    if pr_nums == list(range(pr_nums[0], pr_nums[-1] + 1)) and len(pr_nums) > 1:
        printed_label = f"p. {pr_nums[0]}–{pr_nums[-1]}"
    elif len(pr_nums) == 1:
        printed_label = f"p. {pr_nums[0]}"
    else:
        printed_label = "pp. " + ", ".join(str(x) for x in pr_nums)

    return requested, printed_label


def _vision_ocr_page_gemini(jpeg_bytes: bytes, settings: UserSettings) -> str:
    if not settings.gemini_api_key:
        return ""
    try:
        model = settings.primary_model or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        b64 = base64.b64encode(jpeg_bytes).decode("ascii")
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Transcribe ALL text, headings, boxes, lists, dates, numbers, and tables visible on this textbook page cleanly in reading order. "
                                "Format tables using markdown pipes (|). Do not skip any bullet or footnote."
                            )
                        },
                        {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                    ]
                }
            ]
        }
        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, params={"key": settings.gemini_api_key}, json=payload)
        if resp.status_code >= 400:
            return ""
        candidates = resp.json().get("candidates") or []
        parts = ((candidates[0].get("content") or {}).get("parts")) or [] if candidates else []
        return "".join(str(p.get("text") or "") for p in parts).strip()
    except Exception:
        return ""


def _extract_ordered_page_text(page: pymupdf.Page, settings: UserSettings) -> tuple[str, bool]:
    blocks = page.get_text("blocks") or []
    pw = max(1.0, float(page.rect.width))
    # Sort two-column or multi-block pages cleanly (left col / header first if split)
    text_blocks = [
        b for b in blocks if len(b) >= 5 and isinstance(b[4], str) and b[4].strip()
    ]
    mid_x = pw * 0.48
    left_side = [b for b in text_blocks if float(b[2]) <= mid_x + pw * 0.08]
    right_side = [b for b in text_blocks if float(b[0]) >= mid_x - pw * 0.08]
    is_two_col = len(left_side) >= 3 and len(right_side) >= 3 and (len(left_side) + len(right_side) >= len(text_blocks) * 0.75)

    if is_two_col:
        full_top = sorted([b for b in text_blocks if b not in left_side and b not in right_side and float(b[1]) < 120], key=lambda b: float(b[1]))
        full_bot = sorted([b for b in text_blocks if b not in left_side and b not in right_side and float(b[1]) >= 120], key=lambda b: float(b[1]))
        ordered = full_top + sorted(left_side, key=lambda b: float(b[1])) + sorted(right_side, key=lambda b: float(b[1])) + full_bot
    else:
        ordered = sorted(text_blocks, key=lambda b: (round(float(b[1]) / 12.0), float(b[0])))

    lines = [re.sub(r"[ \t]+", " ", b[4]).strip() for b in ordered]
    raw = "\n\n".join(ln for ln in lines if ln).strip()

    used_ocr = False
    if len(re.sub(r"\s+", "", raw)) < 85:
        pix = page.get_pixmap(dpi=165, alpha=False)
        jb = pix.tobytes("jpeg", jpg_quality=88)
        ocr_txt = _vision_ocr_page_gemini(jb, settings)
        if not ocr_txt:
            try:
                tp = page.get_textpage_ocr(language="eng", dpi=200)
                ocr_txt = (page.get_text("text", textpage=tp) or "").strip()
            except Exception:
                ocr_txt = ""
        if ocr_txt:
            raw = ocr_txt
            used_ocr = True

    return raw, used_ocr


def extract_pages_content(
    book: dict[str, Any],
    pdf_pages: list[int],
    settings: UserSettings,
) -> tuple[str, list[dict[str, Any]]]:
    pdf_path = resolve_ssc_book_path(book)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file missing on disk: {pdf_path.name}")

    offset = int(book.get("page_offset") or 0)
    page_records: list[dict[str, Any]] = []
    combined_parts: list[str] = []

    doc = pymupdf.open(str(pdf_path))
    try:
        for p in pdf_pages:
            if p < 1 or p > len(doc):
                continue
            txt, used_ocr = _extract_ordered_page_text(doc[p - 1], settings)
            pr_p = p + offset if p + offset > 0 else p
            page_records.append(
                {
                    "pdf_page": p,
                    "printed_page": pr_p,
                    "text": txt,
                    "used_ocr": used_ocr,
                }
            )
            combined_parts.append(f"=== Book p. {pr_p} (PDF p. {p}) ===\n{txt or '[Blank / Diagram only page]'}")
    finally:
        doc.close()

    return "\n\n".join(combined_parts), page_records


def _build_offline_ssc_notes(
    book: dict[str, Any],
    page_spec: str,
    printed_label: str,
    pdf_pages: list[int],
    combined_text: str,
    page_records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Deterministic fallback when AI keys are offline so zero work is lost."""
    sections: list[dict[str, Any]] = []
    one_liners: list[str] = []
    cards: list[dict[str, str]] = []

    for rec in page_records:
        paras = [ln.strip() for ln in rec["text"].splitlines() if len(ln.strip()) > 12]
        if not paras:
            continue
        sections.append(
            {
                "heading": f"Book Page {rec['printed_page']} (PDF p. {rec['pdf_page']})",
                "key_points": paras[:14],
                "highlighted_terms": [],
            }
        )
        for p in paras[:4]:
            if len(p) <= 180:
                one_liners.append(p)

    if one_liners:
        cards.append(
            {
                "front": f"Key revision point from {book['title']} ({printed_label})?",
                "back": one_liners[0],
                "hint": printed_label,
            }
        )

    return {
        "ssc_book_id": int(book["id"]),
        "page_spec": page_spec,
        "pdf_pages": pdf_pages,
        "printed_pages_label": printed_label,
        "title": f"{book['title']} ({printed_label})",
        "subject": str(book.get("subject") or "General Studies"),
        "exam_focus": "Offline Extract (Add AI key for smart tricks & MCQs)",
        "summary": "Extracted complete textbook text cleanly offline because AI service was unavailable.",
        "source_excerpt": combined_text[:20000],
        "notes_sections": sections,
        "tables": [],
        "memory_tricks": [],
        "exam_traps": [],
        "one_liners": one_liners[:12],
        "practice_mcqs": [],
        "flashcards": cards,
        "provider": "offline",
        "model": "text-extractor",
    }


def generate_ssc_cgl_notes(
    book: dict[str, Any],
    page_spec: str,
    use_printed_pages: bool = False,
    extra_focus: str = "",
    settings: Optional[UserSettings] = None,
) -> dict[str, Any]:
    """
    Extracts every fact from the selected SSC textbook pages and synthesizes complete
    SSC CGL Tier 1 & Tier 2 notes, comparison tables, Hinglish/English memory tricks,
    examiner confusion traps, one-liners, Tier 1/2 practice MCQs, and active-recall flashcards.
    """
    settings = settings or UserSettings.load()
    pdf_path = resolve_ssc_book_path(book)
    doc = pymupdf.open(str(pdf_path))
    try:
        total_pages = len(doc)
    finally:
        doc.close()

    pdf_pages, printed_label = parse_page_spec(
        page_spec=page_spec,
        total_pages=total_pages,
        page_offset=int(book.get("page_offset") or 0),
        use_printed_pages=use_printed_pages,
    )
    combined_text, page_records = extract_pages_content(book, pdf_pages, settings)

    if not re.sub(r"\s+", "", combined_text):
        raise ValueError("Selected pages contain no extractable text or scanned content.")

    if not is_llm_configured(settings):
        return _build_offline_ssc_notes(book, page_spec, printed_label, pdf_pages, combined_text, page_records)

    focus_line = f"USER SPECIAL INSTRUCTION: {extra_focus.strip()}\n" if extra_focus.strip() else ""
    prompt = f"""You are an elite SSC CGL Tier 1 & Tier 2 Top-Ranker Mentor and Memory Coach.
A student gave you exact pages from their book: "{book['title']}" ({printed_label}, Subject: {book.get('subject') or 'General'}).
{focus_line}
TASK:
Create COMPLETE, EXHAUSTIVE SSC CGL Tier 1 & Tier 2 study notes strictly grounded in the TEXTBOOK PAGES below.
DO NOT skip dates, Articles, Constitutional Amendments, rulers, battles, committees, schemes, SI units, chemical formulas, biological terms, rivers, passes, grammar rules, or exceptions written in these pages. Wrap critical exam words/dates/numbers inside **bold** markdown.

Also craft high-retention MEMORY TRICKS (`Yad Karne Ki Trick` — catchy Hinglish/English acronyms, absurd vivid mental stories, sound-alike pegs, or order hooks) specifically designed so the student never forgets lists/chronologies/articles in the exam hall!
Include TIER-2 EXAMINER TRAPS (Statement I vs II lookalikes and commonly swapped facts), rapid TIER-1 ONE-LINERS, authentic Tier-1 & Tier-2 MCQs, and ACTIVE RECALL FLASHCARDS.

Return ONLY valid JSON with this exact schema (no prose outside JSON):
{{
  "title": "Descriptive chapter/topic title covering these pages",
  "subject": "Polity | History | Geography | Economics | Physics | Chemistry | Biology | Static GK | Environment | Computer | English | Quant",
  "exam_focus": "Tier 1 + Tier 2 High Yield",
  "summary": "2-3 sentence exam-oriented overview of what SSC asks from these pages.",
  "notes_sections": [
    {{
      "heading": "Subtopic heading (e.g. '42nd Constitutional Amendment (1976) & Mini-Constitution')",
      "key_points": [
        "Complete detailed fact with **exact Article / Year / Name / Value**."
      ],
      "highlighted_terms": ["Article 352", "1976", "Swaran Singh Committee"]
    }}
  ],
  "tables": [
    {{
      "title": "Compact comparison / timeline / classification table when data on these pages compares items",
      "headers": ["Item", "Key Fact / Date / Article", "Exam Hook"],
      "rows": [["...", "...", "..."]]
    }}
  ],
  "memory_tricks": [
    {{
      "target": "What this trick helps memorize (e.g. '11 Fundamental Duties' or 'Tributaries of Indus')",
      "trick_type": "Acronym | Hinglish Hook | Story Chain | Number Peg",
      "mnemonic": "Short memorable trick line",
      "explanation": "Exact word-by-word decoding mapping every part to the textbook facts."
    }}
  ],
  "exam_traps": [
    {{
      "trap_title": "Common SSC Tier-2 / Tier-1 trap",
      "lookalike_a": "Item A + exact fact",
      "lookalike_b": "Item B + exact fact",
      "clarity_rule": "Crystal-clear 1-line rule to never confuse A and B."
    }}
  ],
  "one_liners": [
    "Ultra-crisp 1-line Tier-1 revision bullet with **bolded answer**."
  ],
  "practice_mcqs": [
    {{
      "tier": "Tier 1",
      "question": "Realistic SSC CGL MCQ grounded in these pages (mix direct Tier 1 facts & Tier 2 'Consider the following statements I & II' questions)",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "1-2 sentence explanation citing why right & why traps are wrong."
    }}
  ],
  "flashcards": [
    {{
      "front": "Crisp active-recall question from these pages",
      "back": "Exact exam answer + memory cue",
      "hint": "Optional 2-3 word hint"
    }}
  ]
}}

TEXTBOOK PAGES:
{combined_text[:28000]}
"""

    raw, provider, model = call_llm_with_meta(prompt, settings, max_tokens=4096)
    parsed = extract_json_block(raw or "") if raw else None
    if not parsed:
        # Fallback cleanly without losing user time
        fallback = _build_offline_ssc_notes(book, page_spec, printed_label, pdf_pages, combined_text, page_records)
        fallback["exam_focus"] = "Extracted Text (AI JSON fallback)"
        return fallback

    # Sanitize structured fields safely
    sections = []
    for s in (parsed.get("notes_sections") or []):
        if isinstance(s, dict):
            pts = [str(x).strip() for x in (s.get("key_points") or []) if str(x).strip()]
            if pts:
                sections.append(
                    {
                        "heading": str(s.get("heading") or "Key Concepts").strip(),
                        "key_points": pts,
                        "highlighted_terms": [str(t).strip() for t in (s.get("highlighted_terms") or []) if str(t).strip()],
                    }
                )

    tables = []
    for tb in (parsed.get("tables") or []):
        if isinstance(tb, dict) and tb.get("headers") and tb.get("rows"):
            tables.append(
                {
                    "title": str(tb.get("title") or "Quick Comparison Table").strip(),
                    "headers": [str(h).strip() for h in tb["headers"]],
                    "rows": [[str(c).strip() for c in row] for row in tb["rows"] if isinstance(row, list)],
                }
            )

    tricks = []
    for tr in (parsed.get("memory_tricks") or []):
        if isinstance(tr, dict) and tr.get("mnemonic"):
            tricks.append(
                {
                    "target": str(tr.get("target") or "Memory Hook").strip(),
                    "trick_type": str(tr.get("trick_type") or "Trick").strip(),
                    "mnemonic": str(tr.get("mnemonic") or "").strip(),
                    "explanation": str(tr.get("explanation") or "").strip(),
                }
            )

    traps = []
    for tp in (parsed.get("exam_traps") or []):
        if isinstance(tp, dict) and (tp.get("clarity_rule") or tp.get("lookalike_a")):
            traps.append(
                {
                    "trap_title": str(tp.get("trap_title") or "Confusion Alert").strip(),
                    "lookalike_a": str(tp.get("lookalike_a") or "").strip(),
                    "lookalike_b": str(tp.get("lookalike_b") or "").strip(),
                    "clarity_rule": str(tp.get("clarity_rule") or "").strip(),
                }
            )

    mcqs = []
    for q in (parsed.get("practice_mcqs") or []):
        if isinstance(q, dict) and q.get("question") and isinstance(q.get("options"), list) and len(q["options"]) >= 2:
            cidx = int(q.get("correct_index") or 0)
            cidx = max(0, min(len(q["options"]) - 1, cidx))
            mcqs.append(
                {
                    "tier": str(q.get("tier") or "Tier 1").strip(),
                    "question": str(q["question"]).strip(),
                    "options": [str(o).strip() for o in q["options"][:4]],
                    "correct_index": cidx,
                    "explanation": str(q.get("explanation") or "").strip(),
                }
            )

    cards = []
    for fc in (parsed.get("flashcards") or []):
        if isinstance(fc, dict) and fc.get("front") and fc.get("back"):
            cards.append(
                {
                    "front": str(fc["front"]).strip(),
                    "back": str(fc["back"]).strip(),
                    "hint": str(fc.get("hint") or "").strip(),
                }
            )

    return {
        "ssc_book_id": int(book["id"]),
        "page_spec": page_spec,
        "pdf_pages": pdf_pages,
        "printed_pages_label": printed_label,
        "title": str(parsed.get("title") or f"{book['title']} ({printed_label})").strip(),
        "subject": str(parsed.get("subject") or book.get("subject") or "General Studies").strip(),
        "exam_focus": str(parsed.get("exam_focus") or "Tier 1 + Tier 2").strip(),
        "summary": str(parsed.get("summary") or "").strip(),
        "source_excerpt": combined_text[:28000],
        "notes_sections": sections,
        "tables": tables,
        "memory_tricks": tricks,
        "exam_traps": traps,
        "one_liners": [str(x).strip() for x in (parsed.get("one_liners") or []) if str(x).strip()],
        "practice_mcqs": mcqs,
        "flashcards": cards,
        "provider": provider,
        "model": model,
    }
