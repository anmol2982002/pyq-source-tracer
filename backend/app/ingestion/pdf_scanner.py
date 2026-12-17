from __future__ import annotations

import hashlib
import re
import statistics
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Optional

import pymupdf

from app.brain.embeddings import get_model_hub
from app.config import (
    MIN_IMAGE_AREA_RATIO_FOR_FIGURE_OCR,
    MIN_NATIVE_CHARS_PER_PAGE,
    OCR_RENDER_DPI,
    UserSettings,
)
from app.ingestion.chunker import PageBlock, build_hierarchical_chunks
from app.ingestion.ocr_engine import OcrLine, get_ocr_engine
from app.storage.db import Database


def compute_file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _normalize_header_template(text: str) -> str:
    t = re.sub(r"\s+", " ", text.strip().lower())
    t = re.sub(r"\d+", "#", t)
    return t


def _extract_standalone_page_num(text: str) -> Optional[int]:
    t = text.strip()
    m = re.fullmatch(r"(?:page\s*)?[-–—|\[\(]?\s*(\d{1,4})\s*[-–—|\]\)]?", t, re.IGNORECASE)
    if not m:
        return None
    val = int(m.group(1))
    if 1 <= val <= 3500:
        return val
    return None


def _dehyphenate_join(lines: list[str]) -> str:
    if not lines:
        return ""
    out: list[str] = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if out and out[-1].endswith("-") and len(out[-1]) >= 2 and out[-1][-2].isalpha() and s[0].islower():
            out[-1] = out[-1][:-1] + s
        else:
            out.append(s)
    return " ".join(out)


def _sort_blocks_reading_order(blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Column-aware reading order sorter:
    Detects 2-column layouts while keeping full-width spanning titles/tables in proper vertical order.
    Each block must have normalized bbox [x0, y0, x1, y1].
    """
    if len(blocks) <= 2:
        return sorted(blocks, key=lambda b: (round(b["bbox"][1], 3), b["bbox"][0]))

    left_only = [b for b in blocks if b["bbox"][2] <= 0.51]
    right_only = [b for b in blocks if b["bbox"][0] >= 0.48]
    spanning = [b for b in blocks if b["bbox"][0] < 0.45 and b["bbox"][2] > 0.55]

    is_two_column = len(left_only) >= 3 and len(right_only) >= 3 and len(spanning) <= max(2, len(blocks) * 0.30)
    if not is_two_column:
        return sorted(blocks, key=lambda b: (round(b["bbox"][1], 2), b["bbox"][0]))

    # Partition vertically around full-width spanning elements
    spanning_sorted = sorted(spanning, key=lambda b: b["bbox"][1])
    non_spanning = [b for b in blocks if b not in spanning]

    ordered: list[dict[str, Any]] = []
    prev_y = -1.0
    for sp in spanning_sorted:
        band_top = sp["bbox"][1]
        band = [b for b in non_spanning if prev_y <= ((b["bbox"][1] + b["bbox"][3]) * 0.5) < band_top]
        ordered.extend(_sort_band_two_col(band))
        ordered.append(sp)
        prev_y = sp["bbox"][3]

    tail = [b for b in non_spanning if ((b["bbox"][1] + b["bbox"][3]) * 0.5) >= prev_y]
    ordered.extend(_sort_band_two_col(tail))
    return ordered


def _sort_band_two_col(band: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not band:
        return []
    left = [b for b in band if (b["bbox"][0] + b["bbox"][2]) * 0.5 < 0.50]
    right = [b for b in band if (b["bbox"][0] + b["bbox"][2]) * 0.5 >= 0.50]
    left.sort(key=lambda b: (b["bbox"][1], b["bbox"][0]))
    right.sort(key=lambda b: (b["bbox"][1], b["bbox"][0]))
    return left + right


HEADING_PREFIX_RE = re.compile(
    r"^(?:chapter|unit|part|section|module|lesson|topic|appendix)\s+(?:\d+|[ivxlcdm]+)\b",
    re.IGNORECASE,
)


def _clean_heading_title(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip(" .:-–—\t\n")


def _extract_tables_on_page(page: pymupdf.Page, pw: float, ph: float) -> list[dict[str, Any]]:
    """Extracts structured tables using PyMuPDF find_tables() when present."""
    tables_out: list[dict[str, Any]] = []
    try:
        finder = page.find_tables()
        for tbl in getattr(finder, "tables", []) or []:
            rows = tbl.extract() or []
            clean_rows: list[str] = []
            headers = [re.sub(r"\s+", " ", (c or "")).strip() for c in rows[0]] if rows else []
            for r_idx, row in enumerate(rows):
                cells = [re.sub(r"\s+", " ", (c or "")).strip() for c in row]
                if not any(cells):
                    continue
                if r_idx > 0 and headers and len(headers) == len(cells) and any(headers):
                    pairs = [f"{h}: {v}" if h else v for h, v in zip(headers, cells) if v]
                    if pairs:
                        clean_rows.append(" | ".join(pairs))
                else:
                    clean_rows.append(" | ".join(c for c in cells if c))
            text = "\n".join(clean_rows).strip()
            if len(text) >= 20:
                x0, y0, x1, y1 = tbl.bbox
                tables_out.append(
                    {
                        "text": text,
                        "bbox": [
                            max(0.0, min(1.0, x0 / pw)),
                            max(0.0, min(1.0, y0 / ph)),
                            max(0.0, min(1.0, x1 / pw)),
                            max(0.0, min(1.0, y1 / ph)),
                        ],
                    }
                )
    except Exception:
        pass
    return tables_out


def scan_book_pdf(
    pdf_path: Path,
    db: Database,
    subject: str = "",
    progress_cb: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """
    Deeply scans a book/reference PDF:
    - Native PyMuPDF layout + column-aware reading order + table extraction
    - Automatic OCR fallback for scanned / broken-font pages
    - Figure/diagram OCR on pages with large embedded images
    - Header/footer stripping & printed page offset estimation
    - Embedded TOC or font/regex heading hierarchy extraction
    - Hierarchical parent/child chunking + local ONNX embeddings + FTS5 index
    """
    pdf_path = Path(pdf_path).resolve()
    file_hash = compute_file_hash(pdf_path)
    existing = db.get_book_by_path(str(pdf_path))
    if existing and existing["file_hash"] == file_hash and existing["status"] == "ready":
        return {"book_id": existing["id"], "status": "skipped_unchanged", "title": existing["title"]}

    settings = UserSettings.load()
    doc = pymupdf.open(str(pdf_path))
    total_pages = len(doc)
    meta = doc.metadata or {}
    raw_title = (meta.get("title") or "").strip()
    if not raw_title or raw_title.lower() in {"untitled", "microsoft word", "document"} or len(raw_title) < 3:
        raw_title = pdf_path.stem.replace("_", " ").replace("-", " ").strip()
    author = (meta.get("author") or "").strip()

    book_id = db.create_or_reset_book(
        filename=pdf_path.name,
        file_path=str(pdf_path),
        file_hash=file_hash,
        title=raw_title,
        author=author,
        subject=subject,
        total_pages=total_pages,
        page_offset=0,
    )

    ocr_engine = get_ocr_engine()
    raw_pages_info: list[dict[str, Any]] = []
    all_font_sizes: list[float] = []
    edge_line_counter: Counter[str] = Counter()
    ocr_pages_count = 0

    try:
        with tempfile.TemporaryDirectory(prefix="pyq_book_ocr_") as tmp_dir:
            tmp_path = Path(tmp_dir)

            # Pass 1: Extract raw lines, font stats, words, and run OCR where needed
            for p_idx in range(total_pages):
                pdf_page_num = p_idx + 1
                if progress_cb and (p_idx == 0 or pdf_page_num % 10 == 0 or pdf_page_num == total_pages):
                    progress_cb(f"Scanning {pdf_path.name}: page {pdf_page_num}/{total_pages}")

                page = doc[p_idx]
                rect = page.rect
                pw = max(1.0, float(rect.width))
                ph = max(1.0, float(rect.height))

                text_dict = page.get_text("dict")
                native_blocks: list[dict[str, Any]] = []
                alnum_count = 0
                bad_chars = 0

                for blk in text_dict.get("blocks", []):
                    if blk.get("type") != 0:
                        continue
                    bx0, by0, bx1, by1 = blk["bbox"]
                    blk_lines: list[dict[str, Any]] = []
                    for line in blk.get("lines", []):
                        spans = line.get("spans", [])
                        line_txt = "".join(sp.get("text", "") for sp in spans).strip()
                        if not line_txt:
                            continue
                        alnum_count += sum(1 for ch in line_txt if ch.isalnum())
                        bad_chars += line_txt.count("\ufffd")
                        max_fs = max((float(sp.get("size", 10.0)) for sp in spans), default=10.0)
                        is_bold = any((int(sp.get("flags", 0)) & 16) != 0 or "bold" in (sp.get("font", "").lower()) for sp in spans)
                        all_font_sizes.append(max_fs)

                        lx0, ly0, lx1, ly1 = line["bbox"]
                        norm_l = [
                            max(0.0, min(1.0, lx0 / pw)),
                            max(0.0, min(1.0, ly0 / ph)),
                            max(0.0, min(1.0, lx1 / pw)),
                            max(0.0, min(1.0, ly1 / ph)),
                        ]
                        blk_lines.append(
                            {
                                "text": line_txt,
                                "bbox": norm_l,
                                "font_size": max_fs,
                                "is_bold": is_bold,
                            }
                        )
                        if norm_l[1] < 0.085 or norm_l[3] > 0.915:
                            tmpl = _normalize_header_template(line_txt)
                            if tmpl and len(tmpl) <= 90:
                                edge_line_counter[tmpl] += 1

                    if blk_lines:
                        native_blocks.append(
                            {
                                "bbox": [
                                    max(0.0, min(1.0, bx0 / pw)),
                                    max(0.0, min(1.0, by0 / ph)),
                                    max(0.0, min(1.0, bx1 / pw)),
                                    max(0.0, min(1.0, by1 / ph)),
                                ],
                                "lines": blk_lines,
                            }
                        )

                bad_ratio = bad_chars / max(1, alnum_count + bad_chars)
                needs_full_ocr = alnum_count < MIN_NATIVE_CHARS_PER_PAGE or bad_ratio > 0.22

                page_words: list[list[Any]] = []
                figure_ocr_blocks: list[dict[str, Any]] = []
                is_ocr_page = False

                if needs_full_ocr:
                    is_ocr_page = True
                    ocr_pages_count += 1
                    pix = page.get_pixmap(dpi=OCR_RENDER_DPI, alpha=False)
                    img_path = tmp_path / f"page_{pdf_page_num}.png"
                    pix.save(str(img_path))
                    ocr_lines, _backend = ocr_engine.recognize_image(img_path, pix.width, pix.height)

                    native_blocks = []
                    for ol in ocr_lines:
                        if not ol.text.strip():
                            continue
                        nb = [ol.x0, ol.y0, ol.x1, ol.y1]
                        native_blocks.append(
                            {
                                "bbox": nb,
                                "lines": [
                                    {
                                        "text": ol.text,
                                        "bbox": nb,
                                        "font_size": 11.0,
                                        "is_bold": False,
                                    }
                                ],
                            }
                        )
                        if ol.y0 < 0.085 or ol.y1 > 0.915:
                            tmpl = _normalize_header_template(ol.text)
                            if tmpl and len(tmpl) <= 90:
                                edge_line_counter[tmpl] += 1
                        for w in ol.words:
                            page_words.append([w.text, round(w.x0, 4), round(w.y0, 4), round(w.x1, 4), round(w.y1, 4)])
                else:
                    # Extract exact native word boxes
                    for w in page.get_text("words"):
                        wx0, wy0, wx1, wy1, wtext = w[0], w[1], w[2], w[3], str(w[4]).strip()
                        if wtext:
                            page_words.append(
                                [
                                    wtext,
                                    round(max(0.0, min(1.0, wx0 / pw)), 4),
                                    round(max(0.0, min(1.0, wy0 / ph)), 4),
                                    round(max(0.0, min(1.0, wx1 / pw)), 4),
                                    round(max(0.0, min(1.0, wy1 / ph)), 4),
                                ]
                            )

                    # Check large embedded images (diagrams/charts/scanned tables inside native pages)
                    if settings.enable_figure_ocr:
                        img_infos = page.get_image_info(xrefs=True)
                        page_area = pw * ph
                        for fig_idx, info in enumerate(img_infos or []):
                            ibbox = info.get("bbox")
                            if not ibbox:
                                continue
                            ix0, iy0, ix1, iy1 = ibbox
                            area_ratio = max(0.0, (ix1 - ix0) * (iy1 - iy0)) / page_area
                            if MIN_IMAGE_AREA_RATIO_FOR_FIGURE_OCR <= area_ratio <= 0.94:
                                clip = pymupdf.Rect(ix0, iy0, ix1, iy1) & rect
                                if clip.width < 60 or clip.height < 60:
                                    continue
                                pix = page.get_pixmap(dpi=180, clip=clip, alpha=False)
                                fig_path = tmp_path / f"p{pdf_page_num}_fig{fig_idx}.png"
                                pix.save(str(fig_path))
                                fig_lines, _ = ocr_engine.recognize_image(fig_path, pix.width, pix.height)
                                fig_texts = [fl.text.strip() for fl in fig_lines if fl.text.strip()]
                                if sum(len(t) for t in fig_texts) >= 20:
                                    nx0 = max(0.0, min(1.0, clip.x0 / pw))
                                    ny0 = max(0.0, min(1.0, clip.y0 / ph))
                                    nx1 = max(0.0, min(1.0, clip.x1 / pw))
                                    ny1 = max(0.0, min(1.0, clip.y1 / ph))
                                    figure_ocr_blocks.append(
                                        {
                                            "text": "[Figure / Diagram Text]: " + " ".join(fig_texts),
                                            "bbox": [round(nx0, 4), round(ny0, 4), round(nx1, 4), round(ny1, 4)],
                                        }
                                    )
                                    # Map figure-relative word boxes back to full page normalized coordinates
                                    fw = max(1e-4, nx1 - nx0)
                                    fh = max(1e-4, ny1 - ny0)
                                    for fl in fig_lines:
                                        for fw_box in fl.words:
                                            page_words.append(
                                                [
                                                    fw_box.text,
                                                    round(nx0 + fw_box.x0 * fw, 4),
                                                    round(ny0 + fw_box.y0 * fh, 4),
                                                    round(nx0 + fw_box.x1 * fw, 4),
                                                    round(ny0 + fw_box.y1 * fh, 4),
                                                ]
                                            )

                tables = _extract_tables_on_page(page, pw, ph) if not is_ocr_page else []
                raw_pages_info.append(
                    {
                        "pdf_page": pdf_page_num,
                        "page_label": str(page.get_label() or "").strip(),
                        "width": pw,
                        "height": ph,
                        "is_ocr": is_ocr_page,
                        "blocks": native_blocks,
                        "words": page_words,
                        "tables": tables,
                        "figures": figure_ocr_blocks,
                    }
                )

        # Pass 2: Identify recurring headers/footers & infer printed page offset
        min_repeat = max(3, int(total_pages * 0.25))
        recurring_edges = {tmpl for tmpl, cnt in edge_line_counter.items() if cnt >= min_repeat}

        offset_samples: list[int] = []
        for rp in raw_pages_info:
            pdf_p = rp["pdf_page"]
            lbl = rp["page_label"]
            if lbl.isdigit():
                val = int(lbl)
                if 1 <= val <= 3500:
                    offset_samples.append(val - pdf_p)
            for blk in rp["blocks"]:
                for ln in blk["lines"]:
                    if ln["bbox"][1] < 0.085 or ln["bbox"][3] > 0.915:
                        pnum = _extract_standalone_page_num(ln["text"])
                        if pnum is not None:
                            offset_samples.append(pnum - pdf_p)

        page_offset = 0
        if len(offset_samples) >= 3:
            med = int(round(statistics.median(offset_samples)))
            # Only adopt if tightly consistent
            inliers = [o for o in offset_samples if abs(o - med) <= 1]
            if len(inliers) >= max(3, int(len(offset_samples) * 0.45)):
                page_offset = med

        # Pass 3: Strip headers/footers, sort blocks in reading order, detect headings
        median_font = statistics.median(all_font_sizes) if all_font_sizes else 11.0
        detected_headings: list[dict[str, Any]] = []
        cleaned_pages_db: list[dict[str, Any]] = []

        for rp in raw_pages_info:
            pdf_p = rp["pdf_page"]
            printed_p = rp["page_label"] if rp["page_label"] else str(max(1, pdf_p + page_offset))

            kept_blocks: list[dict[str, Any]] = []
            for blk in rp["blocks"]:
                kept_lines: list[dict[str, Any]] = []
                for ln in blk["lines"]:
                    in_edge = ln["bbox"][1] < 0.085 or ln["bbox"][3] > 0.915
                    if in_edge:
                        if _extract_standalone_page_num(ln["text"]) is not None:
                            continue
                        if _normalize_header_template(ln["text"]) in recurring_edges:
                            continue
                    kept_lines.append(ln)
                if kept_lines:
                    kept_blocks.append({"bbox": blk["bbox"], "lines": kept_lines})

            sorted_blocks = _sort_blocks_reading_order(kept_blocks)
            rp["sorted_blocks"] = sorted_blocks

            page_text_parts: list[str] = []
            for blk in sorted_blocks:
                blk_txt = _dehyphenate_join([l["text"] for l in blk["lines"]])
                if blk_txt:
                    page_text_parts.append(blk_txt)

                # Heading detection fallback if PDF lacks TOC
                if len(blk["lines"]) <= 2 and 3 <= len(blk_txt) <= 130:
                    max_fs = max(l["font_size"] for l in blk["lines"])
                    is_bold = all(l["is_bold"] for l in blk["lines"])
                    looks_like_chapter = bool(HEADING_PREFIX_RE.match(blk_txt))
                    if looks_like_chapter or max_fs >= median_font * 1.22 or (is_bold and max_fs >= median_font * 1.08 and not blk_txt.endswith(".")):
                        lvl = 1 if (looks_like_chapter or max_fs >= median_font * 1.38) else 2
                        detected_headings.append(
                            {
                                "level": lvl,
                                "title": _clean_heading_title(blk_txt),
                                "start_pdf_page": pdf_p,
                            }
                        )

            for tb in rp["tables"]:
                page_text_parts.append(tb["text"])
            for fg in rp["figures"]:
                page_text_parts.append(fg["text"])

            cleaned_pages_db.append(
                {
                    "pdf_page": pdf_p,
                    "printed_page": printed_p,
                    "width": rp["width"],
                    "height": rp["height"],
                    "is_ocr": rp["is_ocr"],
                    "raw_text": "\n\n".join(page_text_parts),
                    "words": rp["words"],
                }
            )
            rp["printed_page"] = printed_p

        # Pass 4: Build Sections tree (prefer embedded TOC, fallback to detected headings)
        toc = doc.get_toc() or []
        sections_data: list[dict[str, Any]] = []
        if toc:
            stack: list[tuple[int, int]] = []  # (level, temp_idx)
            for item in toc:
                lvl, title, p_num = int(item[0]), _clean_heading_title(str(item[1])), max(1, int(item[2]))
                if not title:
                    continue
                while stack and stack[-1][0] >= lvl:
                    stack.pop()
                parent_idx = stack[-1][1] if stack else None
                idx = len(sections_data)
                sections_data.append(
                    {
                        "parent_temp_idx": parent_idx,
                        "level": lvl,
                        "title": title,
                        "start_pdf_page": min(total_pages, p_num),
                        "end_pdf_page": total_pages,
                    }
                )
                stack.append((lvl, idx))
        elif detected_headings:
            stack = []
            seen_titles: set[tuple[str, int]] = set()
            for dh in detected_headings:
                key = (dh["title"].lower(), dh["start_pdf_page"])
                if key in seen_titles or len(dh["title"]) < 3:
                    continue
                seen_titles.add(key)
                lvl = dh["level"]
                while stack and stack[-1][0] >= lvl:
                    stack.pop()
                parent_idx = stack[-1][1] if stack else None
                idx = len(sections_data)
                sections_data.append(
                    {
                        "parent_temp_idx": parent_idx,
                        "level": lvl,
                        "title": dh["title"],
                        "start_pdf_page": dh["start_pdf_page"],
                        "end_pdf_page": total_pages,
                    }
                )
                stack.append((lvl, idx))

        if not sections_data:
            sections_data = [
                {
                    "parent_temp_idx": None,
                    "level": 1,
                    "title": raw_title,
                    "start_pdf_page": 1,
                    "end_pdf_page": total_pages,
                }
            ]

        # Compute end_pdf_page for each section based on next sibling/ancestor section
        for i, sec in enumerate(sections_data):
            end_p = total_pages
            for j in range(i + 1, len(sections_data)):
                if sections_data[j]["level"] <= sec["level"]:
                    end_p = max(sec["start_pdf_page"], sections_data[j]["start_pdf_page"] - 1)
                    break
            sec["end_pdf_page"] = max(sec["start_pdf_page"], end_p)

        db.insert_pages(book_id, cleaned_pages_db)
        temp_to_db_sec = db.insert_sections(book_id, sections_data)

        # Helper to find active breadcrumb & section_id for a given pdf_page
        def section_for_page(pdf_p: int) -> tuple[Optional[int], str]:
            active_chain: list[tuple[int, str]] = []
            for idx, sec in enumerate(sections_data):
                if sec["start_pdf_page"] <= pdf_p <= sec["end_pdf_page"]:
                    active_chain.append((temp_to_db_sec[idx], sec["title"]))
            if not active_chain:
                return None, raw_title
            deepest_id = active_chain[-1][0]
            titles = [raw_title]
            for _, t in active_chain[-2:]:
                if t != raw_title and t not in titles:
                    titles.append(t)
            return deepest_id, " > ".join(titles)

        # Pass 5: Convert sorted blocks + tables + figures into PageBlocks -> Hierarchical Chunks
        page_blocks: list[PageBlock] = []
        for rp in raw_pages_info:
            pdf_p = rp["pdf_page"]
            printed_p = rp["printed_page"]
            sec_id, breadcrumb = section_for_page(pdf_p)
            for blk in rp["sorted_blocks"]:
                txt = _dehyphenate_join([l["text"] for l in blk["lines"]])
                if txt:
                    page_blocks.append(
                        PageBlock(
                            pdf_page=pdf_p,
                            printed_page=printed_p,
                            section_id=sec_id,
                            breadcrumb=breadcrumb,
                            text=txt,
                            chunk_type="text",
                            bbox=[round(x, 4) for x in blk["bbox"]],
                        )
                    )
            for tb in rp["tables"]:
                page_blocks.append(
                    PageBlock(
                        pdf_page=pdf_p,
                        printed_page=printed_p,
                        section_id=sec_id,
                        breadcrumb=breadcrumb,
                        text=tb["text"],
                        chunk_type="table",
                        bbox=[round(x, 4) for x in tb["bbox"]],
                    )
                )
            for fg in rp["figures"]:
                page_blocks.append(
                    PageBlock(
                        pdf_page=pdf_p,
                        printed_page=printed_p,
                        section_id=sec_id,
                        breadcrumb=breadcrumb,
                        text=fg["text"],
                        chunk_type="ocr_figure",
                        bbox=[round(x, 4) for x in fg["bbox"]],
                    )
                )

        parents, children = build_hierarchical_chunks(page_blocks)
        if progress_cb:
            progress_cb(f"Embedding {len(children)} chunks for {raw_title}...")

        hub = get_model_hub()
        texts_to_embed = [f"Context: {c['breadcrumb']}\n{c['content']}" for c in children]

        def _emb_progress(done_cnt: int, tot_cnt: int) -> None:
            if progress_cb:
                pct = int((done_cnt / max(1, tot_cnt)) * 100)
                progress_cb(f"Embedding {raw_title}: {done_cnt:,} / {tot_cnt:,} chunks ({pct}%)")

        embeddings = hub.embed_documents(texts_to_embed, progress_cb=_emb_progress) if (texts_to_embed and hub.is_available()) else None

        chunk_count = db.insert_parent_and_child_chunks(book_id, parents, children, embeddings)
        db.finalize_book(
            book_id=book_id,
            status="ready",
            total_pages=total_pages,
            page_offset=page_offset,
            ocr_pages_count=ocr_pages_count,
            chunk_count=chunk_count,
        )
        return {
            "book_id": book_id,
            "status": "ready",
            "title": raw_title,
            "total_pages": total_pages,
            "ocr_pages": ocr_pages_count,
            "chunks": chunk_count,
            "page_offset": page_offset,
        }
    except Exception as exc:
        db.finalize_book(book_id=book_id, status="error", total_pages=total_pages, error_msg=str(exc))
        raise
    finally:
        doc.close()
