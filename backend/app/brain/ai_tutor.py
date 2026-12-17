from __future__ import annotations

import re
from typing import Any

from app.brain.llm_verifier import call_llm_with_meta, extract_json_block, is_llm_configured
from app.brain.question_intel import extract_subject_tokens, extract_subtasks
from app.brain.visuals import extract_question_visuals
from app.config import UserSettings
from app.storage.db import Database


def _smart_page_excerpt(raw_text: str, subject_tokens: list[str], limit: int = 6800) -> str:
    """Preserves textbook text around subject mentions so preceding tables don't truncate treatment/later columns."""
    txt = raw_text.strip()
    if len(txt) <= limit:
        return txt
    low = txt.lower()
    positions = [low.find(tok.lower()) for tok in subject_tokens if tok.lower() in low]
    positions = [p for p in positions if p >= 0]
    if positions:
        first_hit = min(positions)
        if first_hit > 1200:
            start = max(0, first_hit - 300)
            return txt[start : start + limit]
    return txt[:limit]


def _resolve_citations(
    raw_cites: list[Any],
    page_lookup: dict[str, dict[str, Any]],
    fallback: dict[str, Any],
) -> list[dict[str, Any]]:
    resolved: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for item in raw_cites or []:
        p_str = ""
        if isinstance(item, dict):
            p_str = str(item.get("printed_page") or item.get("page") or item.get("pdf_page") or "").strip()
        else:
            m = re.search(r"(\d+)", str(item))
            p_str = m.group(1) if m else ""
        matched = page_lookup.get(p_str)
        if not matched and fallback:
            matched = fallback
        if matched:
            key = (int(matched["book_id"]), int(matched["pdf_page"]))
            if key not in seen:
                seen.add(key)
                resolved.append(
                    {
                        "book_id": int(matched["book_id"]),
                        "book_title": matched["book_title"],
                        "pdf_page": int(matched["pdf_page"]),
                        "printed_page": str(matched["printed_page"] or matched["pdf_page"]),
                    }
                )
    return resolved


def _sanitize_tables(
    raw_tables: Any,
    page_lookup: dict[str, dict[str, Any]],
    fallback_cite: dict[str, Any],
) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    if not isinstance(raw_tables, list):
        return cleaned
    for tbl in raw_tables[:4]:
        if not isinstance(tbl, dict):
            continue
        headers = [str(h).strip() for h in (tbl.get("headers") or []) if str(h).strip()]
        raw_rows = tbl.get("rows") or []
        rows: list[list[str]] = []
        if isinstance(raw_rows, list):
            for r in raw_rows[:20]:
                if isinstance(r, (list, tuple)):
                    row_cells = [str(c).strip() for c in r]
                    if any(row_cells):
                        rows.append(row_cells)
        if not headers and rows:
            headers = [f"Col {i + 1}" for i in range(len(rows[0]))]
        if len(headers) < 2 or not rows:
            continue
        col_count = len(headers)
        norm_rows = [
            (r + [""] * (col_count - len(r)))[:col_count]
            for r in rows
        ]
        cleaned.append(
            {
                "title": str(tbl.get("title") or "Clinical Summary Table").strip(),
                "headers": headers,
                "rows": norm_rows,
                "citations": _resolve_citations(tbl.get("citations", []), page_lookup, fallback_cite),
            }
        )
    return cleaned


def _sanitize_flowchart_steps(raw_steps: Any) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    if not isinstance(raw_steps, list):
        return cleaned
    for idx, st in enumerate(raw_steps[:12], start=1):
        if not isinstance(st, dict):
            continue
        title = str(st.get("title") or "").strip()
        detail = str(st.get("detail") or "").strip()
        if not title and not detail:
            continue
        cleaned.append(
            {
                "step": str(st.get("step") or idx).strip(),
                "title": title or f"Step {idx}",
                "detail": detail,
                "branch": str(st.get("branch") or "").strip(),
            }
        )
    return cleaned


def generate_exam_answer(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    settings: UserSettings,
    visuals: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Generates a systematic, exam-oriented structured answer strictly grounded in the matched textbook pages,
    citing exact book pages so the user can jump directly to the PDF proof.
    """
    if not is_llm_configured(settings):
        raise ValueError("No backend AI key configured in .env.")

    valid_maps = [m for m in mappings if m.get("match_type") != "not_found" and m.get("book_id")]
    if not valid_maps:
        raise ValueError("Trace this question to a book page first (or run Deep AI Trace) before generating a grounded exam answer.")

    primary = valid_maps[0]
    context_blocks: list[str] = []
    page_lookup: dict[str, dict[str, Any]] = {}
    fallback_cite = {
        "book_id": int(primary["book_id"]),
        "book_title": primary.get("book_title") or "Reference Book",
        "pdf_page": int(primary["pdf_page"]),
        "printed_page": str(primary.get("printed_page") or primary["pdf_page"]),
    }

    stem_text = str(question.get("stem") or question.get("raw_text") or "")
    required_aspects = extract_subtasks(stem_text)
    subject_tokens = extract_subject_tokens(stem_text)

    # Expand context to (primary_page - 1 .. primary_page + 2) so multi-page protocols & treatment continuations aren't cut off
    adj_pages = db.get_adjacent_pages_context(int(primary["book_id"]), int(primary["pdf_page"]), radius=2)
    min_adj = int(primary["pdf_page"]) - 1
    max_adj = int(primary["pdf_page"]) + 2
    for ap in adj_pages:
        if not (min_adj <= int(ap["pdf_page"]) <= max_adj):
            continue
        pr_p = str(ap.get("printed_page") or ap["pdf_page"])
        info = {
            "book_id": int(primary["book_id"]),
            "book_title": ap.get("book_title") or fallback_cite["book_title"],
            "pdf_page": int(ap["pdf_page"]),
            "printed_page": pr_p,
        }
        page_lookup[pr_p] = info
        page_lookup[str(ap["pdf_page"])] = info
        txt = _smart_page_excerpt(ap.get("raw_text") or "", subject_tokens, limit=6800)
        if txt:
            context_blocks.append(
                f"[SOURCE: {info['book_title']} | Book Page {pr_p} (PDF p.{info['pdf_page']})]\n{txt}"
            )

    # Also include every page discovered via part_breakdown / top aspect sources
    extra_pages: list[tuple[int, int, str, str]] = []
    for pb in (primary.get("part_breakdown") or []):
        if pb.get("book_id") and pb.get("pdf_page"):
            extra_pages.append((int(pb["book_id"]), int(pb["pdf_page"]), str(pb.get("printed_page") or pb["pdf_page"]), str(pb.get("book_title") or fallback_cite["book_title"])))
    for m in valid_maps[1:4]:
        if m.get("book_id") and m.get("pdf_page"):
            extra_pages.append((int(m["book_id"]), int(m["pdf_page"]), str(m.get("printed_page") or m["pdf_page"]), str(m.get("book_title") or fallback_cite["book_title"])))

    seen_book_pages = {(int(primary["book_id"]), int(ap["pdf_page"])) for ap in adj_pages if min_adj <= int(ap["pdf_page"]) <= max_adj}
    for bid, pdf_p, pr_p, btitle in extra_pages:
        if (bid, pdf_p) in seen_book_pages:
            continue
        seen_book_pages.add((bid, pdf_p))
        pg = db.get_page(bid, pdf_p)
        info = {"book_id": bid, "book_title": btitle, "pdf_page": pdf_p, "printed_page": pr_p}
        page_lookup.setdefault(pr_p, info)
        page_lookup.setdefault(str(pdf_p), info)
        txt = _smart_page_excerpt(pg.get("raw_text") if pg else "", subject_tokens, limit=4800)
        if txt:
            context_blocks.append(
                f"[SOURCE: {btitle} | Book Page {pr_p} (PDF p.{pdf_p})]\n{txt}"
            )

    marks_txt = f" ({question['marks_label']} Marks)" if question.get("marks_label") else (
        f" ({int(question['marks'])} Marks)" if question.get("marks") else ""
    )
    opts_txt = ""
    if question.get("options"):
        opts_txt = "\nOptions:\n" + "\n".join(f"({k}) {v}" for k, v in question["options"].items())
    if question.get("correct_answer"):
        opts_txt += f"\nOfficial Answer: ({question['correct_answer']})"

    aspect_lines = "\n".join(f"- {st['label']}" for st in required_aspects)
    checklist_block = (
        f"\nMANDATORY PARTS TO ANSWER COMPLETELY (include a dedicated section for EVERY item below):\n{aspect_lines}\n"
        if required_aspects
        else ""
    )

    if visuals is None:
        try:
            visuals, _ = extract_question_visuals(question, valid_maps, db, max_visuals=4)
        except Exception:
            visuals = []

    visual_lines: list[str] = []
    for v in (visuals or [])[:4]:
        info = {
            "book_id": int(v["book_id"]),
            "book_title": v.get("book_title") or fallback_cite["book_title"],
            "pdf_page": int(v["pdf_page"]),
            "printed_page": str(v.get("printed_page") or v["pdf_page"]),
        }
        page_lookup.setdefault(info["printed_page"], info)
        page_lookup.setdefault(str(info["pdf_page"]), info)
        line = f"- {str(v.get('kind', 'visual')).upper()}: {v.get('title')} [Book p. {info['printed_page']}]"
        td = v.get("table_data")
        if td and td.get("headers") and td.get("rows"):
            preview_rows = [" | ".join(td["headers"])] + [" | ".join(r) for r in td["rows"][:8]]
            line += "\n  Rows: " + " || ".join(preview_rows)
        visual_lines.append(line)
    visuals_block = (
        "\nTEXTBOOK DIAGRAMS / TABLES FOUND ON MATCHED PAGES:\n" + "\n".join(visual_lines) + "\n"
        if visual_lines
        else ""
    )

    prompt = (
        "You are an expert medical/academic board exam tutor. Write a crisp, systematic, high-scoring EXAM-ORIENTED ANSWER "
        "grounded strictly in the textbook pages provided below.\n"
        "Rules:\n"
        "1. Answer EVERY requested directive in full (for example, if the question asks for Clinical Features, Diagnosis AND Treatment, "
        "do NOT omit or abbreviate Treatment — include drugs, dosages, routes, and stepwise protocol from the textbook pages).\n"
        "2. Keep bullets concise, factual, and exam-ready (include exact numbers/doses/thresholds when present in the text).\n"
        "3. Cite the exact Book Page number(s) for each section in `citations`.\n"
        "4. Never invent citations outside the provided sources.\n"
        "5. Include `tables` ONLY when a comparison table, classification/grading, or differential diagnosis genuinely helps exam recall "
        "(use textbook table data when relevant); otherwise return [].\n"
        "6. Include `flowchart_steps` ONLY when the topic involves a stepwise management algorithm, resuscitation sequence, diagnostic workup, "
        "or pathophysiologic cascade (4-8 crisp nodes); otherwise return [].\n"
        f"{checklist_block}\n"
        f"QUESTION{marks_txt}:\n{stem_text}{opts_txt}\n\n"
        f"TEXTBOOK EXCERPTS:\n" + "\n\n---\n\n".join(context_blocks) + f"\n{visuals_block}\n"
        "Respond strictly with valid JSON:\n"
        "{\n"
        '  "summary": "1-2 sentence high-yield core takeaway / definition",\n'
        '  "sections": [\n'
        "    {\n"
        '      "heading": "Section title matching asked part",\n'
        '      "bullets": ["Concise factual bullet point [p. 1432]", "..."],\n'
        '      "citations": ["1432"]\n'
        "    }\n"
        "  ],\n"
        '  "tables": [\n'
        "    {\n"
        '      "title": "Concise table title",\n'
        '      "headers": ["Column 1", "Column 2"],\n'
        '      "rows": [["Cell 1", "Cell 2"]],\n'
        '      "citations": ["1432"]\n'
        "    }\n"
        "  ],\n"
        '  "flowchart_steps": [\n'
        "    {\n"
        '      "step": "1",\n'
        '      "title": "Step action title",\n'
        '      "detail": "Concrete threshold/drug/action [p. 1432]",\n'
        '      "branch": "Optional branch condition e.g. If unstable"\n'
        "    }\n"
        "  ],\n"
        '  "pearls": ["High-yield exam pearl or common pitfall [p. 1433]"],\n'
        '  "citations": ["1432", "1433"]\n'
        "}"
    )

    raw, provider_name, model_name = call_llm_with_meta(prompt, settings, max_tokens=2400)
    if not raw:
        raise RuntimeError("AI provider did not return content.")
    parsed = extract_json_block(raw)
    if not parsed:
        # Clean graceful fallback if model returned prose instead of JSON
        parsed = {
            "summary": "Grounded Exam Summary",
            "sections": [{"heading": "Structured Answer", "bullets": [ln.strip("- •") for ln in raw.splitlines() if ln.strip()][:12], "citations": [fallback_cite["printed_page"]]}],
            "pearls": [],
            "citations": [fallback_cite["printed_page"]],
        }

    resolved_sections = []
    for sec in parsed.get("sections", []):
        if not isinstance(sec, dict):
            continue
        sec_cites = _resolve_citations(sec.get("citations", []), page_lookup, fallback_cite)
        bullets = [str(b).strip() for b in (sec.get("bullets") or []) if str(b).strip()]
        if bullets:
            resolved_sections.append(
                {
                    "heading": str(sec.get("heading") or "Key Points").strip(),
                    "bullets": bullets,
                    "citations": sec_cites,
                }
            )

    resolved_tables = _sanitize_tables(parsed.get("tables"), page_lookup, fallback_cite)
    resolved_flow = _sanitize_flowchart_steps(parsed.get("flowchart_steps"))

    all_cites = _resolve_citations(parsed.get("citations", []), page_lookup, fallback_cite)
    if not all_cites:
        all_cites = [fallback_cite]

    note_payload = {
        "summary": str(parsed.get("summary") or "").strip(),
        "sections": resolved_sections,
        "pearls": [str(p).strip() for p in (parsed.get("pearls") or []) if str(p).strip()],
        "citations": all_cites,
        "tables": resolved_tables,
        "flowchart_steps": resolved_flow,
        "is_edited": False,
        "provider": provider_name,
        "model": model_name,
    }
    if question.get("id"):
        return db.upsert_question_ai_note(int(question["id"]), note_payload)
    return note_payload
