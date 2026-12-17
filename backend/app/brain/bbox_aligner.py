from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz

from app.brain.decomposer import STOPWORDS, extract_content_tokens
from app.ingestion.chunker import split_sentences


def _norm_tok(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", t.lower())


def _is_heading_fragment(text: str) -> bool:
    """Detects short ALL-CAPS or heading-only strings (e.g. 'DIAGNOSIS', 'CLINICAL FEATURES')."""
    stripped = re.sub(r"[^A-Za-z0-9 ]+", " ", text).strip()
    words = stripped.split()
    if not words:
        return True
    toks = extract_content_tokens(stripped)
    alpha_chars = [ch for ch in stripped if ch.isalpha()]
    upper_ratio = (sum(1 for ch in alpha_chars if ch.isupper()) / max(1, len(alpha_chars))) if alpha_chars else 0.0
    if len(words) <= 5 and upper_ratio >= 0.72:
        return True
    if len(toks) < 4 and len(words) <= 5:
        return True
    return False


def _clean_sentence_list(chunk_content: str) -> list[str]:
    """Returns verbatim sentences from chunk, preferring substantive prose over bare ALL-CAPS headings."""
    raw_sents = [s.strip() for s in split_sentences(chunk_content) if s.strip()]
    if not raw_sents:
        return []
    substantive = [s for s in raw_sents if not _is_heading_fragment(s)]
    return substantive if substantive else raw_sents


def select_best_quote(
    query_text: str,
    chunk_content: str,
    anchors: list[str] | None = None,
    max_sentences: int = 2,
) -> str:
    """Picks the 1-2 contiguous substantive sentences inside a chunk that best support the query."""
    sents = _clean_sentence_list(chunk_content)
    if not sents:
        return chunk_content[:260].strip()
    if len(sents) <= max_sentences:
        return " ".join(sents)

    q_tokens = set(extract_content_tokens(query_text))
    anchor_lows = [a.lower() for a in (anchors or []) if a]

    best_score = -9.0
    best_window = sents[0]
    upper_win = min(max_sentences, len(sents))
    for win_len in range(1, upper_win + 1):
        for i in range(len(sents) - win_len + 1):
            cand = " ".join(sents[i : i + win_len])
            c_tokens = set(extract_content_tokens(cand))
            if not c_tokens:
                continue
            overlap = len(q_tokens & c_tokens) / max(1, len(q_tokens))
            # Avoid 1-word token_set_ratio inflation by dampening short strings
            raw_fuzzy = fuzz.token_set_ratio(query_text.lower(), cand.lower()) / 100.0
            length_scale = min(1.0, len(c_tokens) / 8.0)
            fuzzy = raw_fuzzy * (0.45 + 0.55 * length_scale)

            cand_low = cand.lower()
            anchor_hits = sum(1 for a in anchor_lows if a in cand_low)
            anchor_bonus = min(0.35, anchor_hits * 0.12)
            heading_penalty = 0.55 if _is_heading_fragment(cand) else 0.0
            multi_sent_bonus = 0.02 * (win_len - 1)
            score = (0.48 * overlap) + (0.36 * fuzzy) + anchor_bonus + multi_sent_bonus - heading_penalty
            if score > best_score:
                best_score = score
                best_window = cand

    return best_window.strip()


def select_aspect_quote(
    aspect_label: str,
    aspect_cues: list[str],
    subject_tokens: list[str],
    chunk_content: str,
    anchors: list[str] | None = None,
    max_sentences: int = 2,
) -> tuple[str, float]:
    """Selects the substantive 1-2 sentence quote inside a chunk matching a specific question aspect."""
    sents = _clean_sentence_list(chunk_content)
    if not sents:
        return chunk_content[:260].strip(), 0.0

    cue_lows = [c.lower() for c in aspect_cues if c]
    subj_lows = [s.lower() for s in subject_tokens if s]
    anchor_lows = [a.lower() for a in (anchors or []) if a]
    label_low = aspect_label.lower()

    best_score = -9.0
    best_window = sents[0]
    upper_win = min(max_sentences, len(sents))
    for win_len in range(1, upper_win + 1):
        for i in range(len(sents) - win_len + 1):
            cand = " ".join(sents[i : i + win_len])
            if _is_heading_fragment(cand):
                continue
            cand_low = cand.lower()
            c_tokens = set(extract_content_tokens(cand))
            if len(c_tokens) < 4:
                continue

            cue_hits = sum(1 for c in cue_lows if c in cand_low)
            subj_hits = sum(1 for s in subj_lows if s in cand_low)
            anchor_hits = sum(1 for a in anchor_lows if a in cand_low)
            heading_bonus = 0.22 if any(w in cand_low[:60] for w in re.findall(r"[a-z]{4,}", label_low)) else 0.0
            # Penalize unrelated interpolated table fragments lacking subject tokens when other sentences exist
            table_noise_pen = 0.35 if ("table " in cand_low and subj_hits == 0 and anchor_hits == 0) else 0.0

            cue_score = min(1.0, cue_hits / 3.0)
            subj_score = min(1.0, subj_hits / max(1, min(2, len(subj_lows)))) if subj_lows else 0.4
            anc_bonus = min(0.25, anchor_hits * 0.1)
            score = (0.52 * cue_score) + (0.30 * subj_score) + heading_bonus + anc_bonus - table_noise_pen + (0.04 * (win_len - 1))
            if score > best_score:
                best_score = score
                best_window = cand

    return best_window.strip(), max(0.0, best_score)


def dedupe_highlight_boxes(boxes: list[list[float]], max_boxes: int = 56) -> list[list[float]]:
    """Deduplicates overlapping normalized highlight boxes across merged aspect quotes without merging columns."""
    if not boxes:
        return []
    deduped: list[list[float]] = []
    for b in boxes:
        is_dup = False
        for e in deduped:
            ix0, iy0 = max(b[0], e[0]), max(b[1], e[1])
            ix1, iy1 = min(b[2], e[2]), min(b[3], e[3])
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                min_area = max(1e-6, min((b[2] - b[0]) * (b[3] - b[1]), (e[2] - e[0]) * (e[3] - e[1])))
                if inter / min_area >= 0.72:
                    e[0] = min(e[0], b[0])
                    e[1] = min(e[1], b[1])
                    e[2] = max(e[2], b[2])
                    e[3] = max(e[3], b[3])
                    is_dup = True
                    break
        if not is_dup:
            deduped.append([round(float(x), 4) for x in b])
    return deduped[:max_boxes]


def merge_line_boxes(word_boxes: list[list[float]]) -> list[list[float]]:
    """Merges adjacent matched word boxes on the same line/column into clean highlight rectangles."""
    if not word_boxes:
        return []
    # Sort top-to-bottom, left-to-right
    sorted_b = sorted(word_boxes, key=lambda b: (round((b[1] + b[3]) * 0.5, 3), b[0]))
    merged: list[list[float]] = []

    for b in sorted_b:
        if not merged:
            merged.append(list(b))
            continue
        prev = merged[-1]
        prev_cy = (prev[1] + prev[3]) * 0.5
        cur_cy = (b[1] + b[3]) * 0.5
        line_h = max(0.01, min(prev[3] - prev[1], b[3] - b[1]))
        same_line = abs(cur_cy - prev_cy) <= max(0.009, line_h * 0.48)
        # Keep horizontal gap strictly narrower than 2-column textbook gutter (~0.02+)
        close_horizontally = (b[0] <= prev[2] + 0.016) and (b[0] >= prev[0] - 0.015)
        if same_line and close_horizontally:
            prev[0] = min(prev[0], b[0])
            prev[1] = min(prev[1], b[1])
            prev[2] = max(prev[2], b[2])
            prev[3] = max(prev[3], b[3])
        else:
            merged.append(list(b))

    return [[round(x, 4) for x in box] for box in merged]


def align_quote_to_page_words(
    quote: str,
    page_words: list[list[Any]],
    fallback_bbox: list[float],
) -> list[list[float]]:
    """
    Aligns a matched quote against page word coordinates [word, x0, y0, x1, y1],
    handling hyphenated wraps and minor OCR character discrepancies.
    """
    if not quote or not page_words:
        return [fallback_bbox] if fallback_bbox else []

    q_toks = [_norm_tok(t) for t in quote.split()]
    q_toks = [t for t in q_toks if t]
    if not q_toks:
        return [fallback_bbox] if fallback_bbox else []

    p_norms = [_norm_tok(str(w[0])) for w in page_words]
    n_page = len(page_words)
    n_q = len(q_toks)

    # Fast exact/anchor start search: collect candidate start indices where first meaningful token matches
    anchor_offsets = [idx for idx, t in enumerate(q_toks[:8]) if len(t) >= 4 and t not in STOPWORDS]
    if not anchor_offsets:
        anchor_offsets = [0]

    candidate_starts: set[int] = set()
    for a_off in anchor_offsets[:3]:
        target = q_toks[a_off]
        for p_idx, pt in enumerate(p_norms):
            if not pt:
                continue
            if pt == target or (len(target) >= 5 and fuzz.ratio(pt, target) >= 82):
                candidate_starts.add(max(0, p_idx - a_off - 1))

    if not candidate_starts and n_page <= 600:
        candidate_starts = set(range(0, n_page, max(1, n_q // 4)))

    best_score = 0.0
    best_span: list[int] = []

    for start in sorted(candidate_starts):
        pi = start
        qi = 0
        matched_indices: list[int] = []
        misses = 0
        max_steps = min(n_page, start + n_q + 14)

        while pi < max_steps and qi < n_q:
            qt = q_toks[qi]
            pt = p_norms[pi]
            if not pt:
                pi += 1
                continue

            if pt == qt or (len(qt) >= 4 and fuzz.ratio(pt, qt) >= 80):
                matched_indices.append(pi)
                pi += 1
                qi += 1
                misses = 0
                continue

            # Check hyphenation split across two page tokens: p[pi] + p[pi+1] == qt
            if pi + 1 < n_page and (pt + p_norms[pi + 1]) == qt:
                matched_indices.extend([pi, pi + 1])
                pi += 2
                qi += 1
                misses = 0
                continue

            # Allow brief skip in page words (e.g. footnote number / stray glyph) or quote token
            misses += 1
            if misses > 4:
                break
            if pi + 1 < max_steps and p_norms[pi + 1] == qt:
                pi += 1
            else:
                qi += 1

        coverage = len(matched_indices) / max(1, n_q)
        if coverage > best_score and len(matched_indices) >= min(3, n_q):
            best_score = coverage
            best_span = matched_indices

    if best_score >= 0.45 and best_span:
        boxes = [
            [float(page_words[idx][1]), float(page_words[idx][2]), float(page_words[idx][3]), float(page_words[idx][4])]
            for idx in best_span
        ]
        return merge_line_boxes(boxes)

    return [fallback_bbox] if fallback_bbox else []
