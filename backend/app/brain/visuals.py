from __future__ import annotations

import re
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pymupdf

from app.brain.decomposer import extract_anchors, extract_content_tokens
from app.brain.question_intel import extract_subject_tokens
from app.config import LOW_MEMORY_MODE, resolve_book_path
from app.storage.cloud_backup import ensure_book_pdf_from_hf
from app.storage.db import Database

CAPTION_RE = re.compile(
    r"(?:^|\b)(Fig(?:ure)?|Table|Box|Algorithm|Flowchart|Panel)\s+(\d+(?:[\.\-]\d+)*(?:[A-Za-z])?)\b([^\n]{0,200})",
    re.IGNORECASE,
)
REF_MENTION_RE = re.compile(
    r"(?:\(|(?:see|in|per|from|shows?|shown|illustrated|summarized|outlined|refer\s+to|listed\s+in)\s+)"
    r"((?:Fig(?:ure)?|Table|Box|Algorithm|Flowchart)\s+\d+(?:[\.\-]\d+)*)",
    re.IGNORECASE,
)
FLOWCHART_CUE_RE = re.compile(
    r"\b(?:algorithm|flowchart|flow\s+diagram|pathway|resuscitation|decision\s+tree|management\s+protocol|stepwise)\b",
    re.IGNORECASE,
)
TOC_DOTS_RE = re.compile(r"\.{5,}")

_VIS_DOC_LOCK = threading.Lock()
_VIS_DOCS: dict[str, pymupdf.Document] = {}
_PAGE_CANDIDATES_CACHE: OrderedDict[tuple[int, int, str], list[dict[str, Any]]] = OrderedDict()
_MAX_CANDIDATE_CACHE = 512


def _open_doc_locked(file_path: str) -> pymupdf.Document | None:
    """Returns cached PyMuPDF Document; caller must hold `_VIS_DOC_LOCK`."""
    if not file_path or not Path(file_path).exists():
        return None
    doc = _VIS_DOCS.get(file_path)
    if doc is None or doc.is_closed:
        doc = pymupdf.open(file_path)
        _VIS_DOCS[file_path] = doc
    return doc


def _bbox_iou_or_overlap(a: list[float], b: list[float]) -> float:
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_min = max(1e-6, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))
    return inter / area_min


def _union_box(a: list[float], b: list[float]) -> list[float]:
    return [
        round(max(0.0, min(a[0], b[0])), 4),
        round(max(0.0, min(a[1], b[1])), 4),
        round(min(1.0, max(a[2], b[2])), 4),
        round(min(1.0, max(a[3], b[3])), 4),
    ]


def _parse_table_chunk_rows(content: str) -> dict[str, Any] | None:
    """Turns a pipe-formatted ingested table chunk into clean structured {title, headers, rows}."""
    lines = [ln.strip() for ln in (content or "").splitlines() if ln.strip()]
    if len(lines) < 2 or TOC_DOTS_RE.search(content):
        return None

    title = ""
    if "|" not in lines[0]:
        title = lines[0]
        lines = lines[1:]

    pipe_lines = [ln for ln in lines if "|" in ln]
    if not pipe_lines:
        return None

    # Format from pdf_scanner: "TITLE: Col1: Val1 | Col2: Val2" or "Col1 | Col2"
    first_cells = [c.strip() for c in pipe_lines[0].split("|") if c.strip()]
    headers: list[str] = []
    rows: list[list[str]] = []

    if all(":" not in c for c in first_cells) and len(first_cells) >= 2:
        headers = first_cells
        for ln in pipe_lines[1:]:
            cells = [c.strip() for c in ln.split("|")]
            if len(cells) >= 2:
                rows.append(cells[: len(headers)])
    else:
        # Parse Key: Val pairs produced when headers were folded into cells
        for idx, ln in enumerate(pipe_lines):
            # Strip optional leading "TABLE X-Y Title: " prefix once
            cleaned_ln = ln
            if idx == 0 and ":" in cleaned_ln:
                left_seg = cleaned_ln.split(":", 1)[0]
                if len(left_seg) > 25 or re.match(r"^(?:Table|Box)\s+\d+", left_seg, re.I):
                    if not title:
                        title = left_seg.strip()
                    cleaned_ln = cleaned_ln.split(":", 1)[1].strip()
            parts = [p.strip() for p in cleaned_ln.split("|") if p.strip()]
            kv_headers: list[str] = []
            kv_vals: list[str] = []
            for p in parts:
                if ":" in p:
                    h, v = p.split(":", 1)
                    kv_headers.append(re.sub(r"^.*?(?:TABLE|BOX)\s+[\d\.\-]+[^:]{0,40}$", "", h.strip(), flags=re.I) or h.strip())
                    kv_vals.append(v.strip())
                else:
                    kv_vals.append(p)
            if not headers and kv_headers and len(kv_headers) == len(kv_vals):
                headers = kv_headers
            if kv_vals:
                rows.append(kv_vals)

    if len(rows) < 2:
        return None
    if not headers and rows:
        headers = [f"Column {i + 1}" for i in range(len(rows[0]))]
    norm_rows = []
    ncols = max(len(headers), max(len(r) for r in rows))
    while len(headers) < ncols:
        headers.append("")
    for r in rows[:14]:
        padded = r + [""] * (ncols - len(r))
        norm_rows.append(padded[:ncols])
    return {"title": title[:160], "headers": headers[:ncols], "rows": norm_rows}


def _merge_graphic_rects(rects: list[list[float]]) -> list[list[float]]:
    if not rects:
        return []
    ordered = sorted(rects, key=lambda r: (r[1], r[0]))
    merged: list[list[float]] = []
    for r in ordered:
        added = False
        for m in merged:
            # Merge adjacent drawing sub-boxes belonging to the same diagram/flowchart/table frame
            x_close = (min(r[2], m[2]) + 0.025) >= max(r[0], m[0])
            y_close = (min(r[3], m[3]) + 0.025) >= max(r[1], m[1])
            if x_close and y_close:
                m[0], m[1], m[2], m[3] = _union_box(m, r)
                added = True
                break
        if not added:
            merged.append(list(r))
    return merged


def _build_crop_url(book_id: int, pdf_page: int, bbox: list[float]) -> str:
    pad_box = [
        round(max(0.0, bbox[0] - 0.012), 4),
        round(max(0.0, bbox[1] - 0.012), 4),
        round(min(1.0, bbox[2] + 0.012), 4),
        round(min(1.0, bbox[3] + 0.012), 4),
    ]
    qs = urlencode(
        {
            "x0": pad_box[0],
            "y0": pad_box[1],
            "x1": pad_box[2],
            "y1": pad_box[3],
            "dpi": 185,
        }
    )
    return f"/api/books/{book_id}/page/{pdf_page}/crop?{qs}"


def _extract_page_candidates(
    book: dict[str, Any],
    pdf_page: int,
    printed_page: str,
    db_chunks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Detects candidate diagrams, flowcharts, and tables on a single textbook page (cached in memory)."""
    book_id = int(book["id"])
    resolved = resolve_book_path(book)
    if not resolved.exists() and not LOW_MEMORY_MODE:
        ensure_book_pdf_from_hf(book)
        resolved = resolve_book_path(book)
    file_path = str(resolved)
    cache_key = (book_id, pdf_page, file_path)
    with _VIS_DOC_LOCK:
        if cache_key in _PAGE_CANDIDATES_CACHE:
            _PAGE_CANDIDATES_CACHE.move_to_end(cache_key)
            return _PAGE_CANDIDATES_CACHE[cache_key]

    candidates: list[dict[str, Any]] = []

    # 1. Start with DB-extracted table and ocr_figure chunks on this page
    table_chunks = [c for c in db_chunks if c.get("chunk_type") == "table" and not TOC_DOTS_RE.search(c.get("content", ""))]
    ocr_fig_chunks = [c for c in db_chunks if c.get("chunk_type") == "ocr_figure"]

    page_captions: list[dict[str, Any]] = []
    graphic_boxes: list[list[float]] = []
    inner_text_cache: dict[tuple[float, float, float, float], str] = {}

    with _VIS_DOC_LOCK:
        doc = _open_doc_locked(file_path)
        if doc is not None and 1 <= pdf_page <= len(doc):
            pg = doc[pdf_page - 1]
            pw = max(1.0, float(pg.rect.width))
            ph = max(1.0, float(pg.rect.height))
            page_area = pw * ph
            has_flowchart_cue = False

            # Extract normalized captions first (~2 ms) so pure prose pages avoid heavy cluster_drawings()
            try:
                for blk in pg.get_text("blocks"):
                    if len(blk) < 5 or not isinstance(blk[4], str):
                        continue
                    txt = re.sub(r"\s+", " ", blk[4]).strip()
                    if not txt or TOC_DOTS_RE.search(txt):
                        continue
                    if not has_flowchart_cue and FLOWCHART_CUE_RE.search(txt):
                        has_flowchart_cue = True
                    m = CAPTION_RE.search(txt)
                    if m and (m.start() <= 6 or len(txt) <= 220):
                        cap_str = (m.group(1) + " " + m.group(2) + (m.group(3) or "")).strip()
                        cb = [
                            max(0.0, blk[0] / pw),
                            max(0.0, blk[1] / ph),
                            min(1.0, blk[2] / pw),
                            min(1.0, blk[3] / ph),
                        ]
                        page_captions.append(
                            {
                                "label": f"{m.group(1)} {m.group(2)}".strip(),
                                "kind_word": m.group(1).lower(),
                                "caption": cap_str[:220],
                                "bbox": cb,
                            }
                        )
            except Exception:
                pass

            raw_rects: list[list[float]] = []
            # Raster figures/images (~1-4 ms)
            try:
                for info in pg.get_image_info(xrefs=True) or []:
                    bx0, by0, bx1, by1 = info.get("bbox", [0, 0, 0, 0])
                    area_r = max(0.0, (bx1 - bx0) * (by1 - by0)) / page_area
                    if 0.025 <= area_r <= 0.88 and (bx1 - bx0) >= 75 and (by1 - by0) >= 45:
                        raw_rects.append([bx0 / pw, by0 / ph, bx1 / pw, by1 / ph])
            except Exception:
                pass

            # Only run vector cluster_drawings() when page shows figure/flowchart cues, captions, or DB visuals
            if page_captions or has_flowchart_cue or ocr_fig_chunks or table_chunks:
                try:
                    for r in pg.cluster_drawings():
                        area_r = (r.width * r.height) / page_area
                        if 0.025 <= area_r <= 0.88 and r.width >= 75 and r.height >= 45:
                            raw_rects.append([r.x0 / pw, r.y0 / ph, r.x1 / pw, r.y1 / ph])
                except Exception:
                    pass

            graphic_boxes = _merge_graphic_rects(raw_rects)

            # Pre-extract inner text for any uncaptioned/matching graphic boxes while lock is held
            for gb in graphic_boxes:
                key_r = (gb[0], gb[1], gb[2], gb[3])
                try:
                    clip_r = pymupdf.Rect(gb[0] * pw, gb[1] * ph, gb[2] * pw, gb[3] * ph)
                    inner_text_cache[key_r] = re.sub(r"\s+", " ", pg.get_text("text", clip=clip_r))[:650]
                except Exception:
                    inner_text_cache[key_r] = ""

    used_caps: set[int] = set()

    def _nearest_caption(box: list[float], prefer_table: bool | None = None) -> dict[str, Any] | None:
        best_i = -1
        best_dist = 9.0
        for ci, cap in enumerate(page_captions):
            if ci in used_caps:
                continue
            if prefer_table is True and cap["kind_word"] not in {"table", "box"}:
                continue
            if prefer_table is False and cap["kind_word"] in {"table"}:
                continue
            cb = cap["bbox"]
            # Require horizontal column overlap or wide block alignment
            horiz_ov = min(box[2], cb[2]) - max(box[0], cb[0])
            if horiz_ov < -0.05:
                continue
            if cb[1] >= box[1] - 0.09 and cb[3] <= box[3] + 0.09:
                dist = 0.0
            elif cb[3] <= box[1] + 0.015:
                dist = box[1] - cb[3]
            elif cb[1] >= box[3] - 0.015:
                dist = cb[1] - box[3]
            else:
                continue
            if dist <= 0.09 and dist < best_dist:
                best_dist = dist
                best_i = ci
        if best_i >= 0:
            used_caps.add(best_i)
            return page_captions[best_i]
        return None

    # Emit structured + cropped visuals for DB tables
    for tc in table_chunks:
        tb = list(tc.get("bbox") or [0.05, 0.05, 0.95, 0.5])
        if (tb[2] - tb[0]) * (tb[3] - tb[1]) < 0.015:
            continue
        cap = _nearest_caption(tb, prefer_table=True)
        # Union with overlapping graphic border if one wraps the table cleanly
        for gb in graphic_boxes:
            if _bbox_iou_or_overlap(tb, gb) >= 0.45:
                tb = _union_box(tb, gb)
        if cap:
            tb = _union_box(tb, cap["bbox"])
        parsed_tbl = _parse_table_chunk_rows(tc.get("content") or "")
        title = (cap["caption"] if cap else "") or (parsed_tbl["title"] if parsed_tbl else "") or tc["content"].splitlines()[0][:120]
        candidates.append(
            {
                "book_id": book_id,
                "book_title": book.get("title") or "Textbook",
                "pdf_page": pdf_page,
                "printed_page": printed_page or str(pdf_page),
                "kind": "table",
                "label": cap["label"] if cap else "Table",
                "title": re.sub(r"[\x00-\x1f]+", " ", title).strip(),
                "bbox": tb,
                "image_url": _build_crop_url(book_id, pdf_page, tb),
                "search_text": f"{title} {tc.get('content', '')[:900]}",
                "table_data": parsed_tbl,
            }
        )

    # Emit visuals for OCR figures and vector graphic drawing clusters (flowcharts / diagrams / boxes)
    for fc in ocr_fig_chunks:
        fb = list(fc.get("bbox") or [0.1, 0.1, 0.9, 0.6])
        cap = _nearest_caption(fb, prefer_table=False)
        for gb in graphic_boxes:
            if _bbox_iou_or_overlap(fb, gb) >= 0.35:
                fb = _union_box(fb, gb)
        if cap:
            fb = _union_box(fb, cap["bbox"])
        raw_txt = (fc.get("content") or "").replace("[Figure / Diagram Text]:", "").strip()
        title = cap["caption"] if cap else "Textbook Diagram / Figure"
        kind = "flowchart" if FLOWCHART_CUE_RE.search(f"{title} {raw_txt}") else "diagram"
        candidates.append(
            {
                "book_id": book_id,
                "book_title": book.get("title") or "Textbook",
                "pdf_page": pdf_page,
                "printed_page": printed_page or str(pdf_page),
                "kind": kind,
                "label": cap["label"] if cap else kind.title(),
                "title": title[:200],
                "bbox": fb,
                "image_url": _build_crop_url(book_id, pdf_page, fb),
                "search_text": f"{title} {raw_txt[:600]}",
                "table_data": None,
            }
        )

    # Remaining graphic clusters (vector diagrams/flowcharts like ACLS algorithms not in ocr_figure/table)
    for gb in graphic_boxes:
        orig_key = (gb[0], gb[1], gb[2], gb[3])
        if any(_bbox_iou_or_overlap(gb, existing["bbox"]) >= 0.45 for existing in candidates):
            continue
        cap = _nearest_caption(gb, prefer_table=None)
        if not cap:
            # Skip un-captioned tiny borders/backgrounds unless large (>18% of page)
            if (gb[2] - gb[0]) * (gb[3] - gb[1]) < 0.18:
                continue
        else:
            gb = _union_box(gb, cap["bbox"])

        title = cap["caption"] if cap else "Clinical Figure / Algorithm"
        kw = (cap["kind_word"] if cap else "").lower()
        kind = (
            "table"
            if kw in {"table", "box"}
            else "flowchart"
            if kw in {"algorithm", "flowchart"} or FLOWCHART_CUE_RE.search(title)
            else "diagram"
        )
        inner_txt = f"{title} {inner_text_cache.get(orig_key, '')}".strip()
        candidates.append(
            {
                "book_id": book_id,
                "book_title": book.get("title") or "Textbook",
                "pdf_page": pdf_page,
                "printed_page": printed_page or str(pdf_page),
                "kind": kind,
                "label": cap["label"] if cap else kind.title(),
                "title": re.sub(r"[\x00-\x1f]+", " ", title).strip()[:200],
                "bbox": gb,
                "image_url": _build_crop_url(book_id, pdf_page, gb),
                "search_text": inner_txt,
                "table_data": None,
            }
        )

    with _VIS_DOC_LOCK:
        _PAGE_CANDIDATES_CACHE[cache_key] = candidates
        if len(_PAGE_CANDIDATES_CACHE) > _MAX_CANDIDATE_CACHE:
            _PAGE_CANDIDATES_CACHE.popitem(last=False)
    return candidates


def extract_question_visuals(
    question: dict[str, Any],
    mappings: list[dict[str, Any]],
    db: Database,
    max_visuals: int = 6,
) -> tuple[list[dict[str, Any]], dict[int, list[dict[str, Any]]]]:
    """
    Finds topic-relevant textbook diagrams, flowcharts, and tables on the question's matched pages
    (and adjacent Rank #1 continuation page when helpful). Filters out off-topic neighboring tables.
    """
    valid_maps = [m for m in mappings if m.get("match_type") != "not_found" and m.get("book_id") and m.get("pdf_page")]
    if not valid_maps:
        return [], {}

    stem = str(question.get("stem") or question.get("raw_text") or "")
    subject_tokens = [s.lower() for s in extract_subject_tokens(stem)]
    stem_tokens = [t.lower() for t in extract_content_tokens(stem)]
    anchors = [a.lower() for a in extract_anchors(stem)]

    # Explicitly cited Figure / Table / Box references inside the question stem or prose callouts
    explicit_refs: set[str] = set()
    bare_ref_re = re.compile(r"\b(?:Fig(?:ure)?|Table|Box|Algorithm|Flowchart)\s+\d+(?:[\.\-]\d+)*", re.IGNORECASE)
    for rm in bare_ref_re.findall(stem):
        explicit_refs.add(re.sub(r"\s+", " ", rm.lower()).replace("fig.", "figure"))
    for m in valid_maps[:2]:
        prose_src = f"{m.get('matched_quote', '')} {m.get('chunk_content', '')}"
        for rm in REF_MENTION_RE.findall(prose_src):
            explicit_refs.add(re.sub(r"\s+", " ", rm.lower()).replace("fig.", "figure"))

    # Collect target (book_id, pdf_page, mapping_id_list) from strong matches + Rank 1 aspects
    pages_order: list[tuple[int, int]] = []
    map_ids_by_page: dict[tuple[int, int], list[int]] = {}
    rank1 = valid_maps[0]
    r1_conf = float(rank1.get("confidence") or 0.0)
    for mi, m in enumerate(valid_maps[:3]):
        # Only pull Rank 2/3 pages if reasonably close to Rank 1 confidence
        if mi > 0 and float(m.get("confidence") or 0.0) < max(0.70, r1_conf - 0.12):
            continue
        key = (int(m["book_id"]), int(m["pdf_page"]))
        if key not in map_ids_by_page:
            pages_order.append(key)
            map_ids_by_page[key] = []
        if m.get("id"):
            map_ids_by_page[key].append(int(m["id"]))

    # Also include distinct aspect pages in part_breakdown + Rank 1's next page (tables/algorithms often land p+1)
    r1_book = int(rank1["book_id"])
    r1_page = int(rank1["pdf_page"])
    for pb in (rank1.get("part_breakdown") or []):
        if pb.get("book_id") and pb.get("pdf_page"):
            k = (int(pb["book_id"]), int(pb["pdf_page"]))
            if k not in map_ids_by_page:
                pages_order.append(k)
                map_ids_by_page[k] = []

    next_key = (r1_book, r1_page + 1)
    if next_key not in map_ids_by_page:
        pages_order.append(next_key)
        map_ids_by_page[next_key] = []

    book_cache: dict[int, dict[str, Any]] = {}
    all_visuals: list[dict[str, Any]] = []
    by_mapping_id: dict[int, list[dict[str, Any]]] = {}
    seen_keys: set[tuple[int, int, str]] = set()

    for bid, pdf_p in pages_order[:5]:
        if bid not in book_cache:
            b = db.get_book(bid)
            if not b:
                continue
            book_cache[bid] = b
        book = book_cache[bid]
        pr_page = str(int(pdf_p) + int(book.get("page_offset") or 0))
        if int(pr_page) <= 0:
            pr_page = str(pdf_p)

        cands = db.get_precomputed_page_visuals(bid, pdf_p)
        if cands is None:
            chunks = db.get_chunks_in_page_range(bid, pdf_p, pdf_p)
            cands = _extract_page_candidates(book, pdf_p, pr_page, chunks)
        is_exact_mapped_page = bool(map_ids_by_page.get((bid, pdf_p)))

        for c in cands:
            stxt = (c["search_text"] or "").lower()
            lbl_norm = c["label"].lower().replace("fig.", "figure")
            is_explicit_ref = lbl_norm in explicit_refs or any(lbl_norm in er or er in lbl_norm for er in explicit_refs)
            subj_hits = sum(1 for tok in subject_tokens if re.search(rf"\b{re.escape(tok)}", stxt))
            anc_hits = sum(1 for anc in anchors if len(anc) >= 4 and anc in stxt)
            tok_hits = sum(1 for tok in stem_tokens if re.search(rf"\b{re.escape(tok)}", stxt))

            # Strict relevance filter:
            # Keep if explicitly cited ("see Fig 5.1"), strongly matches question subject/anchor tokens,
            # or matches multiple core stem tokens cleanly on an exact mapped page.
            min_subj = 2 if len(subject_tokens) >= 2 and not is_exact_mapped_page else 1
            if is_explicit_ref:
                rel = 1.0
            elif subj_hits >= min_subj or anc_hits >= 1:
                rel = 0.85 if is_exact_mapped_page else 0.72
            elif c["kind"] in {"diagram", "flowchart"} and is_exact_mapped_page and tok_hits >= 2:
                rel = 0.65
            elif tok_hits >= 2 and is_exact_mapped_page:
                rel = 0.60
            else:
                continue

            uniq = (bid, pdf_p, c["label"] + ":" + c["title"][:40])
            if uniq in seen_keys:
                continue
            seen_keys.add(uniq)

            vis_item = {
                "book_id": bid,
                "book_title": book["title"],
                "pdf_page": pdf_p,
                "printed_page": pr_page,
                "kind": c["kind"],
                "label": c["label"],
                "title": c["title"],
                "bbox": c["bbox"],
                "image_url": c["image_url"],
                "table_data": c["table_data"],
                "relevance": rel,
                "is_explicit_ref": is_explicit_ref,
            }
            all_visuals.append(vis_item)
            for mid in map_ids_by_page.get((bid, pdf_p), []):
                by_mapping_id.setdefault(mid, []).append(vis_item)

    all_visuals.sort(key=lambda v: (v["relevance"], 1 if v["kind"] != "table" else 0), reverse=True)
    return all_visuals[:max_visuals], by_mapping_id
