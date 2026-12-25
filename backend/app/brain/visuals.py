from __future__ import annotations

import re
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pymupdf

from app.config import LOW_MEMORY_MODE, resolve_book_path
from app.storage.cloud_backup import ensure_book_pdf_from_hf
from app.storage.db import Database

CAPTION_RE = re.compile(
    r"(?:^|\b)(Fig(?:ure|\.)?|Table|Box|Algorithm|Flowchart|Panel)\s+(\d+(?:[\.\-]\d+)*(?:[A-Za-z])?)\b([^\n]{0,200})",
    re.IGNORECASE,
)
FLOWCHART_CUE_RE = re.compile(
    r"\b(?:algorithm|flow\s?chart|flow\s+diagram|pathway|resuscitation|decision\s+tree|management|guidelines?|protocol|stepwise|"
    r"approach\s+to)\b",
    re.IGNORECASE,
)
TOC_DOTS_RE = re.compile(r"\.{5,}")
# "Figure 7-3), making detection..." is a sentence that mentions a figure, not the figure's caption
PROSE_CAPTION_RE = re.compile(
    r"^(?:Fig(?:ure|\.)?|Table|Box|Algorithm|Flowchart)\s*[\d.\-]*[A-Za-z]?\s*(?:[),;\]]|(?:and|or|to|is|are|was|can|may|"
    r"outlines|shows|provides|describes|summarizes|illustrates|lists|presents|depicts|demonstrates|details|contains|"
    r"includes|gives|displays|compares|offers|reviews|highlights|represents|defines|suggests)\b(?-i:\s+[a-z(]))",
    re.IGNORECASE,
)

FOOTNOTE_RE = re.compile(r"^(?:[*†‡§¶]|[A-Z][A-Za-z]*[A-Z0-9][\w\-]*,\s+[A-Za-z][^.]{3,90}[;.]|[a-e]\s?[A-Z]|Abbreviations?\b|Data from|Adapted|Modified|Note|Source|Reproduced|From )")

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


def _page_panels(pg: pymupdf.Page, pw: float, ph: float) -> list[list[float]]:
    """Shaded blocks on the page. Both books print every table and box on its own shaded panel."""
    panels: list[list[float]] = []
    try:
        drawings = pg.get_drawings()
    except Exception:
        return []
    for g in drawings:
        fill, r = g.get("fill"), g["rect"]
        if not fill or min(fill) > 0.985 or r.width < 0.18 * pw or r.height < 0.008 * ph:
            continue
        if r.width * r.height > 0.93 * pw * ph:  # page background
            continue
        panels.append([max(0.0, r.x0 / pw), max(0.0, r.y0 / ph), min(1.0, r.x1 / pw), min(1.0, r.y1 / ph)])
    return panels


def _table_panel_box(cap: list[float], panels: list[list[float]], blocks: list[Any], pw: float, ph: float) -> list[float] | None:
    """Exact frame of the table under a caption: its title bar, the panels stacked below it, and its footnote."""
    cx, cy = (cap[0] + min(cap[2], cap[0] + 0.12)) / 2, (cap[1] + cap[3]) / 2
    seed = [p for p in panels if p[0] - 0.01 <= cx <= p[2] + 0.01 and p[1] - 0.012 <= cy <= p[3]]
    seed += [p for p in panels if p not in seed and p[0] - 0.02 <= cx <= p[2] and 0 <= p[1] - cap[3] <= 0.02]
    if not seed:
        return None
    box = list(min(seed, key=lambda p: abs(p[1] - cap[1])))
    grew = True
    while grew:
        grew = False
        for p in panels:
            same_column = abs(p[0] - box[0]) <= 0.015 and abs(p[2] - box[2]) <= 0.015
            if same_column and p[3] > box[3] + 0.002 and p[1] <= box[3] + 0.012:
                box[3], grew = p[3], True
    if box[3] - box[1] < 0.035:
        return None  # only a title bar
    box = _union_box(box, cap) if cap[2] <= box[2] + 0.02 else box
    for b in blocks:
        x0, y0, x1, y1, txt = b[0] / pw, b[1] / ph, b[2] / pw, b[3] / ph, str(b[4]).strip()
        if box[0] - 0.01 <= x0 and x1 <= box[2] + 0.02 and -0.006 <= y0 - box[3] <= 0.014 and y1 - y0 <= 0.07:
            if FOOTNOTE_RE.match(txt):
                box[3] = min(1.0, y1 + 0.005)  # room for letters that hang below the line
    return box


def _figure_frame(
    cap: list[float],
    drawings: list[list[float]],
    texts: list[list[float]],
    barriers: list[list[float]],
) -> list[float] | None:
    """
    Whole figure printed above a Rosen caption. Its charts are many separate shapes and loose labels, so taking
    only the nearest shape would cut the chart; this takes everything from the caption up to the next caption or table.
    """
    if cap[3] - cap[1] > 2.5 * (cap[2] - cap[0]):  # printed sideways: the chart fills the page
        box = list(cap)
        for d in drawings:
            if d[1] > 0.05:  # not the tab with the page number
                box = _union_box(box, d)
        return box
    wide = cap[0] < 0.42 and cap[2] > 0.58
    lo, hi = (0.0, 1.0) if wide else (0.0, 0.515) if cap[2] <= 0.58 else (0.485, 1.0)

    def _in_column(b: list[float]) -> bool:
        return b[0] >= lo and b[2] <= hi

    top = max([0.045] + [b[3] for b in barriers if b[3] <= cap[1] + 0.005 and min(b[2], hi) - max(b[0], lo) > 0.05])
    shapes = [d for d in drawings if _in_column(d) and d[1] >= top - 0.004 and d[3] <= cap[1] + 0.012]
    if not shapes:
        return None
    box = list(cap)
    # Upwards from the caption, stopping at a gap: anything beyond it belongs to the text above
    for d in sorted(shapes, key=lambda b: b[3], reverse=True):
        if box[1] - d[3] <= (0.13 if box[1] == cap[1] else 0.06):
            box = _union_box(box, d)
    if cap[1] - box[1] < 0.045:
        return None
    for t in texts:
        if _in_column(t) and t[1] >= box[1] - 0.012 and t[3] <= cap[1] + 0.005:
            box = _union_box(box, t)
    return box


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
    framed_tables: list[tuple[dict[str, Any], list[float], str]] = []
    framed_figures: list[tuple[dict[str, Any], list[float], str]] = []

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
                    if m and m.start() <= 6:
                        cap_str = (m.group(1) + " " + m.group(2) + (m.group(3) or "")).strip()
                        if PROSE_CAPTION_RE.match(cap_str):
                            continue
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

            table_caps = [c for c in page_captions if c["kind_word"] in {"table", "box"}]
            if table_caps:
                panels = _page_panels(pg, pw, ph)
                text_blocks = [b for b in pg.get_text("blocks") if len(b) >= 5 and isinstance(b[4], str)]
                for cap in table_caps:
                    box = _table_panel_box(cap["bbox"], panels, text_blocks, pw, ph)
                    if box and not any(_bbox_iou_or_overlap(box, fb) >= 0.9 for _, fb, _ in framed_tables):
                        clip = pymupdf.Rect(box[0] * pw, box[1] * ph, box[2] * pw, box[3] * ph)
                        framed_tables.append((cap, box, re.sub(r"\s+", " ", pg.get_text("text", clip=clip)).strip()))

            # Rosen ("Fig. 66.1") always prints the caption under the figure
            fig_caps = [c for c in page_captions if re.match(r"Fig\.?\s", c["caption"])]
            if fig_caps:
                shapes: list[list[float]] = []
                try:
                    rects = [tuple(i["bbox"]) for i in pg.get_image_info()] + [tuple(r) for r in pg.cluster_drawings()]
                    rects += [tuple(d["rect"]) for d in pg.get_drawings()]
                    for x0, y0, x1, y1 in rects:
                        page_rule = y1 - y0 < 3 and x1 - x0 > 0.4 * pw and (y0 < 0.09 * ph or y1 > 0.94 * ph)
                        if not page_rule and (x1 - x0) * (y1 - y0) <= 0.93 * page_area and max(x1 - x0, y1 - y0) >= 6:
                            shapes.append([max(0.0, x0 / pw), max(0.0, y0 / ph), min(1.0, x1 / pw), min(1.0, y1 / ph)])
                except Exception:
                    pass
                texts = [[b[0] / pw, b[1] / ph, b[2] / pw, b[3] / ph] for b in pg.get_text("blocks") if b[6] == 0]
                for cap in fig_caps:
                    barriers = [c["bbox"] for c in page_captions if c is not cap] + [b for _, b, _ in framed_tables]
                    box = _figure_frame(cap["bbox"], shapes, texts, barriers)
                    if box:
                        clip = pymupdf.Rect(box[0] * pw, box[1] * ph, box[2] * pw, cap["bbox"][1] * ph)
                        framed_figures.append((cap, box, re.sub(r"\s+", " ", pg.get_text("text", clip=clip)).strip()))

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

    # Tables and boxes framed by their own printed panel: exact crop and clean text
    for cap, box, txt in framed_tables:
        used_caps.add(page_captions.index(cap))
        candidates.append(
            {
                "book_id": book_id,
                "book_title": book.get("title") or "Textbook",
                "pdf_page": pdf_page,
                "printed_page": printed_page or str(pdf_page),
                "kind": "table",
                "label": cap["label"],
                "title": cap["caption"][:200],
                "bbox": box,
                "image_url": _build_crop_url(book_id, pdf_page, box),
                "search_text": txt[:2400],
                "table_data": None,
            }
        )

    for cap, box, txt in framed_figures:
        used_caps.add(page_captions.index(cap))
        candidates.append(
            {
                "book_id": book_id,
                "book_title": book.get("title") or "Textbook",
                "pdf_page": pdf_page,
                "printed_page": printed_page or str(pdf_page),
                "kind": "flowchart" if FLOWCHART_CUE_RE.search(cap["caption"]) else "diagram",
                "label": cap["label"],
                "title": cap["caption"][:200],
                "bbox": box,
                "image_url": _build_crop_url(book_id, pdf_page, box),
                "search_text": f"{cap['caption']} {txt[:2400]}",
                "table_data": None,
            }
        )

    # Tables found at indexing time that have no such panel
    for tc in table_chunks:
        tb = list(tc.get("bbox") or [0.05, 0.05, 0.95, 0.5])
        if any(_bbox_iou_or_overlap(tb, box) >= 0.3 for _, box, _ in framed_figures):
            continue  # boxes of a flowchart read as a table
        if any(_bbox_iou_or_overlap(tb, box) >= 0.3 for _, box, _ in framed_tables):
            continue
        if (tb[2] - tb[0]) * (tb[3] - tb[1]) < 0.015:
            continue
        cap = _nearest_caption(tb, prefer_table=True)
        # Union with overlapping graphic border if one wraps the table cleanly
        other_caps = [c["bbox"] for c in page_captions if c is not cap]
        for gb in graphic_boxes:
            if _bbox_iou_or_overlap(tb, gb) < 0.45:
                continue
            # A frame that also holds another table's caption would pull that table into this crop
            if any(_bbox_iou_or_overlap(oc, gb) >= 0.5 and _bbox_iou_or_overlap(oc, tb) < 0.5 for oc in other_caps):
                continue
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
        if any(_bbox_iou_or_overlap(fb, box) >= 0.3 for _, box, _ in framed_figures):
            continue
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


_CAPTIONS: dict[str, list[tuple[int, int, str]]] = {}


def book_captions(db: Database) -> list[tuple[int, int, str]]:
    """Every printed table, box and figure caption, read once per run. Sentences that only mention one are left out."""
    key = str(db.db_path)
    if key not in _CAPTIONS:
        _CAPTIONS[key] = [c for c in db.list_captions() if not PROSE_CAPTION_RE.match(c[2])]
    return _CAPTIONS[key]


VISUAL_REF_RE = re.compile(r"\b(Box|Table|Fig(?:ure|s?\.)?)\s*(\d+[.\-]\d+)", re.IGNORECASE)


def find_visual(db: Database, book: dict[str, Any], kind: str, number: str, near: int) -> dict[str, Any] | None:
    """The printed item a passage calls "Box 66.3", looked for in the chapter around the page that names it."""
    word, number = kind.lower()[:3], number.replace("\u2011", "-").rstrip(".")
    pages = {
        p for b, p, cap in book_captions(db)
        if b == int(book["id"]) and abs(p - near) <= 30 and re.match(rf"{word}\w*\.?\s+{re.escape(number)}(?![\d])", cap, re.IGNORECASE)
    }
    for p in sorted(pages, key=lambda x: abs(x - near)):
        for c in page_visual_candidates(db, book, p):
            label = str(c["label"]).lower()
            if label.startswith(word) and label.split()[-1].rstrip(".") == number.lower():
                return c
    return None


def page_visual_candidates(db: Database, book: dict[str, Any], pdf_page: int) -> list[dict[str, Any]]:
    """Every real table/figure on one textbook page (precomputed in the cloud copy, detected locally)."""
    book_id = int(book["id"])
    cands = db.get_precomputed_page_visuals(book_id, pdf_page)
    if cands is None:
        printed = pdf_page + int(book.get("page_offset") or 0)
        chunks = db.get_chunks_in_page_range(book_id, pdf_page, pdf_page)
        cands = _extract_page_candidates(book, pdf_page, str(printed if printed > 0 else pdf_page), chunks)
    # Precomputed rows may predate the caption check, so apply it here too
    return [c for c in cands if not PROSE_CAPTION_RE.match(str(c.get("title") or ""))]
