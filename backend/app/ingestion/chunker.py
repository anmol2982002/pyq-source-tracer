from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

from app.config import CHILD_MAX_WORDS, CHILD_TARGET_WORDS, PARENT_TARGET_WORDS

ABBREV_PATTERN = re.compile(
    r"(?:Art|Sec|Ch|Fig|Dr|Mr|Mrs|Ms|Prof|No|Vol|pp|viz|etc|e\.g|i\.e|vs|cf|St|Sr|Jr)\.$",
    re.IGNORECASE,
)


def normalize_text_for_match(text: str) -> str:
    text = text.lower()
    text = re.sub(r"-\s+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    """Splits text into sentences while avoiding common academic/legal abbreviations."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    # Split candidate boundaries after . ? ! followed by space and uppercase/digit/quote
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", text)
    merged: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if merged and ABBREV_PATTERN.search(merged[-1]):
            merged[-1] = merged[-1] + " " + part
        else:
            merged.append(part)
    return merged


@dataclass
class PageBlock:
    pdf_page: int
    printed_page: str
    section_id: Optional[int]
    breadcrumb: str
    text: str
    chunk_type: str  # text | table | ocr_figure
    bbox: list[float]


def _merge_bbox(bboxes: list[list[float]]) -> list[float]:
    if not bboxes:
        return [0.0, 0.0, 1.0, 1.0]
    return [
        round(min(b[0] for b in bboxes), 4),
        round(min(b[1] for b in bboxes), 4),
        round(max(b[2] for b in bboxes), 4),
        round(max(b[3] for b in bboxes), 4),
    ]


def build_hierarchical_chunks(
    blocks: list[PageBlock],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Creates two-level hierarchical chunks:
      - Parent chunks (~360 words): broad section/page context windows for reasoning.
      - Child chunks (~70-130 words, sentence-aligned with 1-sentence overlap): precise retrieval units.
    """
    parents: list[dict[str, Any]] = []
    children: list[dict[str, Any]] = []

    # Separate figure/table OCR blocks vs continuous prose blocks
    prose_blocks = [b for b in blocks if b.chunk_type == "text" and b.text.strip()]
    special_blocks = [b for b in blocks if b.chunk_type != "text" and b.text.strip()]

    # Group prose blocks into parent windows respecting section changes
    cur_blocks: list[PageBlock] = []
    cur_words = 0
    cur_section: Optional[int] = None

    def flush_parent() -> None:
        nonlocal cur_blocks, cur_words
        if not cur_blocks:
            return
        full_text = "\n".join(b.text.strip() for b in cur_blocks if b.text.strip())
        first = cur_blocks[0]
        last = cur_blocks[-1]
        p_idx = len(parents)
        parents.append(
            {
                "section_id": first.section_id,
                "pdf_page": first.pdf_page,
                "end_pdf_page": last.pdf_page,
                "printed_page": first.printed_page,
                "chunk_type": "text",
                "breadcrumb": first.breadcrumb,
                "content": full_text,
                "normalized_content": normalize_text_for_match(full_text),
                "bbox": _merge_bbox([b.bbox for b in cur_blocks if b.pdf_page == first.pdf_page]),
            }
        )

        # Split each block into sentence units tagged with the block's page & bbox
        sent_items: list[tuple[str, PageBlock]] = []
        for b in cur_blocks:
            for s in split_sentences(b.text):
                sent_items.append((s, b))

        if not sent_items:
            cur_blocks = []
            cur_words = 0
            return

        # Sliding sentence-aligned child chunks
        i = 0
        while i < len(sent_items):
            acc_sents: list[str] = []
            acc_blocks: list[PageBlock] = []
            w_count = 0
            j = i
            while j < len(sent_items):
                s_text, s_blk = sent_items[j]
                sw = len(s_text.split())
                if acc_sents and w_count + sw > CHILD_MAX_WORDS:
                    break
                acc_sents.append(s_text)
                acc_blocks.append(s_blk)
                w_count += sw
                j += 1
                if w_count >= CHILD_TARGET_WORDS:
                    break

            child_text = " ".join(acc_sents).strip()
            c_first = acc_blocks[0]
            c_last = acc_blocks[-1]
            children.append(
                {
                    "parent_temp_idx": p_idx,
                    "section_id": c_first.section_id,
                    "pdf_page": c_first.pdf_page,
                    "end_pdf_page": c_last.pdf_page,
                    "printed_page": c_first.printed_page,
                    "chunk_type": "text",
                    "breadcrumb": c_first.breadcrumb,
                    "content": child_text,
                    "normalized_content": normalize_text_for_match(child_text),
                    "bbox": _merge_bbox([b.bbox for b in acc_blocks if b.pdf_page == c_first.pdf_page]),
                }
            )
            if j >= len(sent_items):
                break
            # Overlap 1 sentence when multiple sentences were consumed
            i = max(i + 1, j - 1) if (j - i) > 1 else j

        cur_blocks = []
        cur_words = 0

    for blk in prose_blocks:
        w = len(blk.text.split())
        if cur_blocks and (blk.section_id != cur_section or cur_words + w > PARENT_TARGET_WORDS):
            # Keep single-block continuity if current parent is very tiny and section didn't change
            if blk.section_id != cur_section or cur_words >= 120:
                flush_parent()
        cur_blocks.append(blk)
        cur_words += w
        cur_section = blk.section_id
    flush_parent()

    # Add special blocks (diagram/figure OCR or extracted tables) as both parent & child
    for sb in special_blocks:
        p_idx = len(parents)
        parents.append(
            {
                "section_id": sb.section_id,
                "pdf_page": sb.pdf_page,
                "end_pdf_page": sb.pdf_page,
                "printed_page": sb.printed_page,
                "chunk_type": sb.chunk_type,
                "breadcrumb": sb.breadcrumb,
                "content": sb.text.strip(),
                "normalized_content": normalize_text_for_match(sb.text),
                "bbox": sb.bbox,
            }
        )
        children.append(
            {
                "parent_temp_idx": p_idx,
                "section_id": sb.section_id,
                "pdf_page": sb.pdf_page,
                "end_pdf_page": sb.pdf_page,
                "printed_page": sb.printed_page,
                "chunk_type": sb.chunk_type,
                "breadcrumb": sb.breadcrumb,
                "content": sb.text.strip(),
                "normalized_content": normalize_text_for_match(sb.text),
                "bbox": sb.bbox,
            }
        )

    return parents, children
