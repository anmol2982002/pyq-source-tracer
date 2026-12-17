from __future__ import annotations

import math
import re
import threading
from collections import defaultdict
from typing import Any, Optional

import numpy as np
from rapidfuzz import fuzz

from app.brain.bbox_aligner import (
    align_quote_to_page_words,
    dedupe_highlight_boxes,
    select_aspect_quote,
    select_best_quote,
)
from app.brain.decomposer import (
    DecomposedQuestion,
    build_safe_fts_queries,
    decompose_question,
    extract_content_tokens,
)
from app.brain.embeddings import get_model_hub
from app.brain.llm_verifier import generate_hyde_textbook_query, verify_and_explain_candidates
from app.brain.question_intel import extract_subject_tokens, extract_subtasks
from app.config import (
    DENSE_TOP_K,
    LEXICAL_TOP_K,
    MAX_SOURCES_PER_QUESTION,
    RERANK_CANDIDATES,
    RRF_K,
    WEAK_MATCH_THRESHOLD,
    UserSettings,
)
from app.storage.db import Database


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _calibrated_rerank_score(logit: float) -> float:
    # Calibrated empirically for Xenova/ms-marco-MiniLM-L-12-v2:
    # -11..-8 = noise, -3..0 = conceptual/paraphrased match, +2..+9 = strong direct match
    return _sigmoid((logit + 3.0) / 2.2)


def _calibrated_dense_score(cosine: float) -> float:
    # Calibrated empirically for BAAI/bge-base-en-v1.5:
    # <=0.45 = noise, 0.58..0.78+ = strong semantic match
    return max(0.0, min(1.0, (cosine - 0.45) / (0.78 - 0.45)))


def _longest_common_word_run(a_tokens: list[str], b_tokens: list[str]) -> int:
    if not a_tokens or not b_tokens:
        return 0
    b_set_starts: dict[str, list[int]] = defaultdict(list)
    for j, t in enumerate(b_tokens):
        b_set_starts[t].append(j)
    best = 0
    for i, t in enumerate(a_tokens):
        for j in b_set_starts.get(t, []):
            k = 0
            while i + k < len(a_tokens) and j + k < len(b_tokens) and a_tokens[i + k] == b_tokens[j + k]:
                k += 1
            if k > best:
                best = k
    return best


class VectorCache:
    """In-memory L2-normalized chunk vector matrix refreshed lazily when DB changes."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self._lock = threading.Lock()
        self._chunk_ids: list[int] = []
        self._matrix: Optional[np.ndarray] = None
        self._dirty = True

    def invalidate(self) -> None:
        with self._lock:
            self._dirty = True

    def get_vectors(self, book_ids: Optional[list[int]] = None) -> tuple[list[int], Optional[np.ndarray]]:
        if book_ids:
            return self.db.load_retrieval_vectors(book_ids=book_ids)
        with self._lock:
            if self._dirty:
                self._chunk_ids, self._matrix = self.db.load_retrieval_vectors()
                self._dirty = False
            return self._chunk_ids, self._matrix


class SourceTracer:
    """
    Core Brain:
      1. Decompose question (strip boilerplate, isolate statements/options/anchors)
      2. Multi-query hybrid retrieval (FTS5 BM25 + Dense BGE embeddings + RRF)
      3. Cross-encoder reranking + calibrated score fusion
      4. Multi-part attribution (maps individual statements/options across books/pages)
      5. Quote selection & word-level PDF bounding-box alignment
      6. Optional grounded LLM verification when configured
    """

    def __init__(self, db: Database) -> None:
        self.db = db
        self.vec_cache = VectorCache(db)

    def invalidate_cache(self) -> None:
        self.vec_cache.invalidate()

    def _hybrid_candidates(
        self,
        queries: list[tuple[str, float]],
        fts_exprs: list[str],
        anchors: list[str],
        book_ids: Optional[list[int]] = None,
    ) -> tuple[dict[int, float], dict[int, float], dict[int, float]]:
        """
        Returns (rrf_scores, best_dense_sim, best_bm25_score) keyed by chunk_id.
        """
        hub = get_model_hub()
        rrf_scores: dict[int, float] = defaultdict(float)
        best_dense: dict[int, float] = defaultdict(float)
        best_bm25: dict[int, float] = defaultdict(float)

        # 1. Dense retrieval across all queries in one batched ONNX pass (skipped in LOW_MEMORY_MODE)
        if hub.is_available() and queries:
            chunk_ids, mat = self.vec_cache.get_vectors(book_ids=book_ids)
            if mat is not None and len(chunk_ids) > 0:
                q_texts = [q[0] for q in queries]
                q_vecs = hub.embed_queries(q_texts)
                sims_matrix = q_vecs @ mat.T  # shape (num_queries, num_chunks)
                for qi, (_qt, weight) in enumerate(queries):
                    sims = sims_matrix[qi]
                    k = min(DENSE_TOP_K, len(sims))
                    top_indices = np.argpartition(sims, -k)[-k:]
                    top_indices = top_indices[np.argsort(sims[top_indices])[::-1]]
                    for rank, idx in enumerate(top_indices, start=1):
                        cid = chunk_ids[int(idx)]
                        sim_val = float(sims[int(idx)])
                        if sim_val > best_dense[cid]:
                            best_dense[cid] = sim_val
                        rrf_scores[cid] += weight / (RRF_K + rank)

        # 2. Lexical FTS5 BM25 retrieval
        for f_idx, f_expr in enumerate(fts_exprs):
            weight = 1.0 if f_idx == 0 else 0.75
            hits = self.db.search_fts(f_expr, book_ids=book_ids, limit=LEXICAL_TOP_K)
            for rank, (cid, bm25_score) in enumerate(hits, start=1):
                if bm25_score > best_bm25[cid]:
                    best_bm25[cid] = bm25_score
                rrf_scores[cid] += weight / (RRF_K + rank)

        # 3. Extra query-specific FTS5 passes for substantive sub-queries
        for qt, weight in queries[1:]:
            toks = extract_content_tokens(qt)
            if toks:
                expr = " OR ".join(toks[:10])
                hits = self.db.search_fts(expr, book_ids=book_ids, limit=20)
                for rank, (cid, bm25_score) in enumerate(hits, start=1):
                    if bm25_score > best_bm25[cid]:
                        best_bm25[cid] = bm25_score
                    rrf_scores[cid] += (weight * 0.65) / (RRF_K + rank)

        return rrf_scores, best_dense, best_bm25

    def _compute_lexical_and_anchor_signal(
        self,
        query_text: str,
        anchors: list[str],
        chunk_text: str,
    ) -> dict[str, Any]:
        q_tokens = extract_content_tokens(query_text)
        c_tokens = extract_content_tokens(chunk_text)
        q_set = set(q_tokens)
        c_set = set(c_tokens)
        overlap = sorted(q_set & c_set)
        token_recall = len(overlap) / max(1, len(q_set))

        fuzzy_set = fuzz.token_set_ratio(query_text.lower(), chunk_text.lower()) / 100.0
        common_run = _longest_common_word_run(q_tokens, c_tokens)

        chunk_low = chunk_text.lower()
        matched_anchors = [a for a in anchors if a.lower() in chunk_low]
        anchor_ratio = len(matched_anchors) / max(1, len(anchors)) if anchors else 0.0

        lex_score = min(1.0, (0.45 * token_recall) + (0.35 * fuzzy_set) + (0.20 * anchor_ratio))
        return {
            "lex_score": lex_score,
            "token_recall": token_recall,
            "fuzzy_set": fuzzy_set,
            "common_run": common_run,
            "matched_anchors": matched_anchors,
            "matched_tokens": overlap[:12],
        }

    def _build_local_explanation(
        self,
        match_type: str,
        confidence: float,
        chunk: dict[str, Any],
        lex_info: dict[str, Any],
        part_breakdown: list[dict[str, Any]],
    ) -> str:
        if match_type == "not_found":
            return (
                "No uploaded book/PDF matched this question above the confidence threshold. "
                "This topic may be from an un-uploaded book, current affairs, or outside the current library."
            )

        parts: list[str] = []
        type_labels = {
            "direct_verbatim": "Direct textual source",
            "paraphrased": "Paraphrased / reworded source",
            "conceptual": "Conceptual foundation",
            "multi_part": "Multi-part / cross-passage source",
            "visual_table": "Table / figure / diagram source",
        }
        parts.append(
            f"{type_labels.get(match_type, 'Matched source')} ({round(confidence * 100)}% confidence) "
            f"in {chunk['book_title']}, {chunk['breadcrumb']} (Book p. {chunk['printed_page'] or chunk['pdf_page']})."
        )
        if lex_info["matched_anchors"]:
            parts.append("Exact anchors matched: " + ", ".join(lex_info["matched_anchors"][:5]) + ".")
        elif lex_info["matched_tokens"]:
            parts.append("Key terms aligned: " + ", ".join(lex_info["matched_tokens"][:7]) + ".")

        if len(part_breakdown) >= 2:
            distinct_locs = {f"{p['book_title']} p.{p['printed_page'] or p['pdf_page']}" for p in part_breakdown}
            if len(distinct_locs) >= 2:
                summary = "; ".join(
                    f"{p['part_label'].replace('_', ' ').title()} → {p['book_title']} p.{p['printed_page'] or p['pdf_page']} ({round(p['confidence']*100)}%)"
                    for p in part_breakdown[:4]
                )
                parts.append(f"Part-wise origin: {summary}.")
        return " ".join(parts)

    def trace_question(
        self,
        question: dict[str, Any],
        book_ids: Optional[list[int]] = None,
        save_to_db: bool = True,
        force_ai: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Finds the top source locations in indexed PDFs for a question,
        returning ranked mappings with quotes, page numbers, and highlight bounding boxes.
        When force_ai=True (or enable_llm_verifier=True), applies 2-stage AI paraphrase rescue.
        """
        settings = UserSettings.load()
        hub = get_model_hub()
        decomp: DecomposedQuestion = decompose_question(question)

        queries: list[tuple[str, float]] = [(decomp.clean_core_query, 1.0)]
        for sq in decomp.sub_queries[:5]:
            if sq.text != decomp.clean_core_query:
                queries.append((sq.text, sq.weight * 0.65))

        fts_exprs = list(decomp.fts_queries)
        hyde = generate_hyde_textbook_query(decomp.clean_core_query, settings, force=force_ai)
        if hyde:
            queries.append((hyde, 0.95))
            fts_exprs.extend(build_safe_fts_queries(hyde, []))

        rrf_scores, best_dense, best_bm25 = self._hybrid_candidates(
            queries=queries,
            fts_exprs=fts_exprs,
            anchors=decomp.anchors,
            book_ids=book_ids,
        )

        if not rrf_scores:
            empty_mapping = [
                {
                    "rank": 1,
                    "target_part": "overall",
                    "book_id": None,
                    "section_id": None,
                    "chunk_id": None,
                    "pdf_page": 1,
                    "printed_page": "",
                    "match_type": "not_found",
                    "confidence": 0.0,
                    "score_breakdown": {},
                    "matched_quote": "",
                    "highlight_boxes": [],
                    "explanation": "No indexed book chunks are available yet. Add PDFs to books_pdfs/ and scan them first.",
                    "part_breakdown": [],
                }
            ]
            if save_to_db and question.get("id"):
                self.db.replace_question_mappings(int(question["id"]), empty_mapping)
            return empty_mapping

        ranked_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)[:RERANK_CANDIDATES]
        chunks_map = self.db.get_chunks_by_ids(ranked_cids)
        ordered_cands = [chunks_map[cid] for cid in ranked_cids if cid in chunks_map]

        # Cross-encoder rerank on core query (or FTS5 + lexical scoring when in LOW_MEMORY_MODE)
        has_models = hub.is_available()
        if has_models:
            rerank_docs = [f"{c['breadcrumb']} — {c['content']}" for c in ordered_cands]
            rerank_logits = hub.rerank(decomp.clean_core_query, rerank_docs)
            if hyde:
                hyde_logits = hub.rerank(hyde, rerank_docs)
                rerank_logits = [max(a, b * 0.95) for a, b in zip(rerank_logits, hyde_logits)]
        else:
            rerank_logits = [0.0 for _ in ordered_cands]

        # Fetch parent chunk content for richer verification/display
        parent_ids = list({int(c["parent_chunk_id"]) for c in ordered_cands if c.get("parent_chunk_id")})
        parents_map = self.db.get_chunks_by_ids(parent_ids) if parent_ids else {}

        scored_cands: list[dict[str, Any]] = []
        for cand, logit in zip(ordered_cands, rerank_logits):
            cid = int(cand["id"])
            lex = self._compute_lexical_and_anchor_signal(
                decomp.clean_core_query, decomp.anchors, cand["content"]
            )
            if has_models:
                rr_norm = _calibrated_rerank_score(logit)
                dense_cos = best_dense.get(cid, 0.0)
                if dense_cos == 0.0:
                    dense_cos = 0.42
                dense_norm = _calibrated_dense_score(dense_cos)
                conf = (0.50 * rr_norm) + (0.32 * dense_norm) + (0.18 * lex["lex_score"])
                if lex["matched_anchors"] and rr_norm >= 0.35:
                    conf = min(0.99, conf + 0.05)
            else:
                rrf_norm = min(1.0, rrf_scores.get(cid, 0.0) * 42.0)
                rr_norm = round(0.55 * lex["lex_score"] + 0.45 * rrf_norm, 4)
                dense_cos = 0.0
                dense_norm = rr_norm
                conf = min(0.95, (0.62 * lex["lex_score"]) + (0.38 * rrf_norm))
                if lex["matched_anchors"]:
                    conf = min(0.96, conf + 0.06)

            cand_enriched = dict(cand)
            if cand.get("parent_chunk_id") and int(cand["parent_chunk_id"]) in parents_map:
                cand_enriched["parent_content"] = parents_map[int(cand["parent_chunk_id"])]["content"]
            else:
                cand_enriched["parent_content"] = cand["content"]
            cand_enriched["confidence"] = round(conf, 4)
            cand_enriched["lex_info"] = lex
            cand_enriched["score_breakdown"] = {
                "rerank_logit": round(logit, 3),
                "rerank_norm": round(rr_norm, 3),
                "dense_cos": round(dense_cos, 3),
                "dense_norm": round(dense_norm, 3),
                "lex_score": round(lex["lex_score"], 3),
                "bm25": round(best_bm25.get(cid, 0.0), 3),
                "rrf": round(rrf_scores.get(cid, 0.0), 4),
            }
            scored_cands.append(cand_enriched)

        scored_cands.sort(key=lambda x: x["confidence"], reverse=True)

        # Grounded LLM verifier upgrade when enabled or forced via AI Deep Trace
        llm_res = verify_and_explain_candidates(question, scored_cands, settings, force=force_ai)
        if llm_res and llm_res.get("found") is False and scored_cands[0]["confidence"] < 0.65:
            scored_cands[0]["confidence"] = min(scored_cands[0]["confidence"], WEAK_MATCH_THRESHOLD - 0.05)

        if llm_res and llm_res.get("found") and llm_res.get("primary_chunk_id"):
            pid = int(llm_res["primary_chunk_id"])
            for i, c in enumerate(scored_cands):
                if int(c["id"]) == pid:
                    c["llm_override"] = llm_res
                    c["ai_enhanced"] = True
                    c["confidence"] = max(c["confidence"], float(llm_res.get("confidence", c["confidence"])))
                    if i > 0:
                        scored_cands.insert(0, scored_cands.pop(i))
                    break

        # Check out-of-scope / not_found gate
        top = scored_cands[0]
        if top["confidence"] < WEAK_MATCH_THRESHOLD:
            not_found_map = [
                {
                    "rank": 1,
                    "target_part": "overall",
                    "book_id": None,
                    "section_id": None,
                    "chunk_id": None,
                    "pdf_page": 1,
                    "printed_page": "",
                    "match_type": "not_found",
                    "confidence": round(top["confidence"], 4),
                    "score_breakdown": top["score_breakdown"],
                    "matched_quote": "",
                    "highlight_boxes": [],
                    "explanation": self._build_local_explanation("not_found", top["confidence"], top, top["lex_info"], []),
                    "part_breakdown": [],
                }
            ]
            if save_to_db and question.get("id"):
                self.db.replace_question_mappings(int(question["id"]), not_found_map)
            return not_found_map

        page_cache: dict[tuple[int, int], list[list[Any]]] = {}

        def _page_words(bid: int, pdf_p: int) -> list[list[Any]]:
            key = (bid, pdf_p)
            if key not in page_cache:
                pg = self.db.get_page(bid, pdf_p)
                page_cache[key] = pg["words"] if pg else []
            return page_cache[key]

        # Part-by-part & multi-aspect attribution:
        # 1) Explicit statements/options (MCQs) via scored_cands
        # 2) Multi-directive stems ("Clinical Features, Diagnosis and Treatment") searched across topic neighborhood
        part_breakdown: list[dict[str, Any]] = []
        aspect_chunk_refs: dict[int, dict[str, Any]] = {}
        sub_parts = [sq for sq in decomp.sub_queries if sq.part_label != "stem"]
        stem_str = str(question.get("stem") or decomp.clean_core_query)
        stem_aspects = extract_subtasks(stem_str)
        subject_tokens = extract_subject_tokens(stem_str)

        if len(sub_parts) >= 2 and scored_cands:
            for sq in sub_parts[:6]:
                sub_logits = (
                    hub.rerank(sq.text, [f"{c['breadcrumb']} — {c['content']}" for c in scored_cands[:14]])
                    if has_models
                    else [0.0 for _ in scored_cands[:14]]
                )
                best_idx = 0
                best_sub_conf = -1.0
                best_sub_lex: dict[str, Any] = {}
                for idx, (cand, s_logit) in enumerate(zip(scored_cands[:14], sub_logits)):
                    s_lex = self._compute_lexical_and_anchor_signal(sq.text, decomp.anchors, cand["content"])
                    if has_models:
                        s_rr = _calibrated_rerank_score(s_logit)
                        s_conf = (0.65 * s_rr) + (0.35 * s_lex["lex_score"])
                    else:
                        s_conf = s_lex["lex_score"]
                    if s_conf > best_sub_conf:
                        best_sub_conf = s_conf
                        best_idx = idx
                        best_sub_lex = s_lex
                if best_sub_conf >= WEAK_MATCH_THRESHOLD:
                    win = scored_cands[best_idx]
                    quote = select_best_quote(sq.text, win["content"], decomp.anchors, max_sentences=2)
                    boxes = align_quote_to_page_words(
                        quote, _page_words(int(win["book_id"]), int(win["pdf_page"])), win["bbox"]
                    )
                    part_breakdown.append(
                        {
                            "part_label": sq.part_label,
                            "part_text": sq.text,
                            "book_id": win["book_id"],
                            "book_title": win["book_title"],
                            "pdf_page": win["pdf_page"],
                            "printed_page": win["printed_page"],
                            "chunk_id": win["id"],
                            "confidence": round(best_sub_conf, 3),
                            "quote": quote,
                            "highlight_boxes": boxes,
                            "matched_tokens": best_sub_lex.get("matched_tokens", []),
                        }
                    )
        elif len(stem_aspects) >= 1 and stem_aspects[0]["label"] != "Core Concept & Overview":
            # Build local topic pool: top book page window (-1 .. +2) + top global chunks
            win_book_id = int(top["book_id"])
            win_pdf_page = int(top["pdf_page"])
            local_chunks = self.db.get_chunks_in_page_range(win_book_id, win_pdf_page - 1, win_pdf_page + 2)
            pool_by_id: dict[int, dict[str, Any]] = {}
            subj_lows = [s.lower() for s in subject_tokens]
            anchor_lows = [a.lower() for a in decomp.anchors]

            # Propagate active ALL-CAPS subsection heading (e.g. CLINICAL FEATURES, DIAGNOSIS, TREATMENT)
            # across sequential reading-order chunks so body paragraphs right after a heading carry its identity.
            active_heading = ""
            heading_pat = re.compile(
                r"(?:^|\n)\s*(INTRODUCTION(?:\s+AND\s+\w+)?|EPIDEMIOLOGY|PATHOPHYSIOLOGY|ETIOLOGY|CAUSES|"
                r"CLINICAL\s+FEATURES?|CLINICAL\s+MANIFESTATIONS?|DIAGNOSIS|DIFFERENTIAL\s+DIAGNOSIS|"
                r"EVALUATION|INVESTIGATIONS?|TREATMENT|MANAGEMENT|PHARMACOLOG\w*\s+THERAPY|"
                r"INDICATIONS?|CONTRAINDICATIONS?|COMPLICATIONS?|DISPOSITION(?:\s+AND\s+FOLLOW-UP)?)\s*(?:\n|$)"
            )
            chunk_headings: dict[int, str] = {}
            for lc in local_chunks:
                txt = lc.get("content") or ""
                # Ignore headings inside interleaved TABLE blocks
                if lc.get("chunk_type") == "table" or txt.lstrip().startswith("TABLE "):
                    chunk_headings[int(lc["id"])] = active_heading
                    continue
                # Ignore running page headers ("CHAPTER 225: ...") unless an actual chapter start ("INTRODUCTION AND...")
                if re.search(r"\bINTRODUCTION(?:\s+AND\s+\w+)?\b", txt):
                    active_heading = ""
                # Record heading active BEFORE trailing heading switch at the very end of the chunk
                all_matches = list(heading_pat.finditer(txt))
                if all_matches:
                    # If first heading appears near top (within first 80 chars), it labels this chunk;
                    # if last heading appears at very end, it labels the NEXT chunk.
                    first_m = all_matches[0]
                    if first_m.start() <= 80:
                        active_heading = first_m.group(1).strip()
                    chunk_headings[int(lc["id"])] = active_heading
                    last_m = all_matches[-1]
                    if last_m.end() >= len(txt) - 6:
                        active_heading = last_m.group(1).strip()
                    elif len(all_matches) > 1 or first_m.start() > 80:
                        active_heading = last_m.group(1).strip()
                else:
                    chunk_headings[int(lc["id"])] = active_heading

            for lc in local_chunks:
                txt_low = (lc.get("content") or "").lower()
                par_low = (lc.get("parent_content") or "").lower()
                in_content = any(st in txt_low for st in subj_lows) or any(an in txt_low for an in anchor_lows)
                in_parent = any(st in par_low for st in subj_lows)
                if lc.get("chunk_type") == "table" and not in_content:
                    continue
                if subj_lows and not (in_content or in_parent):
                    continue
                lc_copy = dict(lc)
                lc_copy["_active_heading"] = chunk_headings.get(int(lc["id"]), "")
                pool_by_id[int(lc["id"])] = lc_copy

            for gc in scored_cands[:6]:
                gid = int(gc["id"])
                if gid not in pool_by_id:
                    pool_by_id[gid] = gc

            aspect_pool = list(pool_by_id.values())
            if aspect_pool:
                subj_phrase = " ".join(subject_tokens[:5]) or decomp.clean_core_query
                for asp in stem_aspects[:5]:
                    asp_query = f"{asp['label']} of {subj_phrase}"
                    asp_label_words = [w for w in re.findall(r"[a-z]{4,}", asp["label"].lower()) if w != "investigations"]
                    cue_lows = [cu.lower() for cu in asp["cues"]]

                    # Fast deterministic pre-scoring across aspect_pool so CPU cross-encoder only scores top 8 per aspect
                    pre_scored: list[tuple[float, dict[str, Any], str, list[str], float, float, bool, float]] = []
                    for cand in aspect_pool:
                        a_quote, q_sc = select_aspect_quote(
                            asp["label"],
                            asp["cues"],
                            subject_tokens,
                            cand["content"],
                            decomp.anchors,
                            max_sentences=2,
                        )
                        txt_low = (cand.get("content") or "").lower()
                        act_hd = (cand.get("_active_heading") or "").lower()
                        cue_hits = [cu.strip() for cu in cue_lows if cu.strip() in txt_low]
                        cue_ratio = min(1.0, len(cue_hits) / 4.0)
                        subj_in_cand = any(st in txt_low for st in subj_lows) if subj_lows else True
                        same_book_bonus = 0.08 if int(cand["book_id"]) == win_book_id else 0.0
                        pre_page_pen = -0.14 if (int(cand["book_id"]) == win_book_id and int(cand["pdf_page"]) < win_pdf_page) else 0.0
                        subj_bonus = 0.12 if subj_in_cand else -0.15
                        heading_match = any(w in act_hd for w in asp_label_words)
                        heading_bonus = 0.42 if heading_match else 0.0
                        incidental_pen = -0.20 if ("complication of the treatment" in txt_low and not heading_match) else 0.0

                        base_sc = (
                            (0.30 * cue_ratio)
                            + (0.28 * min(1.0, q_sc))
                            + same_book_bonus
                            + pre_page_pen
                            + subj_bonus
                            + heading_bonus
                            + incidental_pen
                        )
                        if not cue_hits and not heading_match and q_sc < 0.18:
                            base_sc *= 0.65
                        pre_scored.append((base_sc, cand, a_quote, cue_hits[:8], q_sc, heading_bonus, heading_match, float(cand.get("confidence", 0.5))))

                    pre_scored.sort(key=lambda it: (it[0] + 0.15 * it[7]), reverse=True)
                    shortlist = pre_scored[:8]
                    shortlist_docs = [
                        f"{it[1].get('breadcrumb', '')} {it[1].get('_active_heading', '')} — {it[1]['content']}"
                        for it in shortlist
                    ]
                    asp_logits = hub.rerank(asp_query, shortlist_docs) if has_models else [0.0 for _ in shortlist_docs]

                    scored_hits: list[tuple[float, float, dict[str, Any], str, list[str]]] = []
                    for (base_sc, cand, a_quote, cue_hits, q_sc, _hb, heading_match, _cc), a_logit in zip(shortlist, asp_logits):
                        a_rr = _calibrated_rerank_score(a_logit) if has_models else min(1.0, q_sc)
                        raw_score = (0.42 * a_rr) + base_sc
                        disp_conf = min(0.99, max(0.0, raw_score / 1.25 if heading_match else raw_score))
                        scored_hits.append((raw_score, disp_conf, cand, a_quote, cue_hits))

                    scored_hits.sort(key=lambda item: item[0], reverse=True)
                    if not scored_hits or scored_hits[0][1] < 0.42:
                        continue

                    # Keep best hit plus at most one strong adjacent-page continuation hit for this aspect
                    chosen_pages: set[tuple[int, int]] = set()
                    best_raw = scored_hits[0][0]
                    for idx_hit, (h_raw, h_conf, h_cand, h_quote, h_tokens) in enumerate(scored_hits):
                        if idx_hit > 0:
                            if h_conf < 0.56 or h_raw < best_raw - 0.35:
                                continue
                            if (int(h_cand["book_id"]), int(h_cand["pdf_page"])) in chosen_pages:
                                continue
                            if int(h_cand["book_id"]) != int(scored_hits[0][2]["book_id"]) or abs(int(h_cand["pdf_page"]) - int(scored_hits[0][2]["pdf_page"])) > 2:
                                continue
                        pg_key = (int(h_cand["book_id"]), int(h_cand["pdf_page"]))
                        chosen_pages.add(pg_key)
                        boxes = align_quote_to_page_words(
                            h_quote, _page_words(pg_key[0], pg_key[1]), h_cand["bbox"]
                        )
                        # Enrich chunk metadata if it came from local neighborhood
                        if "confidence" not in h_cand:
                            lex_h = self._compute_lexical_and_anchor_signal(
                                decomp.clean_core_query, decomp.anchors, h_cand["content"]
                            )
                            h_cand = dict(h_cand)
                            h_cand["confidence"] = round(max(0.76, h_conf), 4)
                            h_cand["lex_info"] = lex_h
                            h_cand["score_breakdown"] = {
                                "rerank_logit": 0.0,
                                "rerank_norm": round(h_conf, 3),
                                "dense_cos": 0.68,
                                "dense_norm": 0.70,
                                "lex_score": round(lex_h["lex_score"], 3),
                                "bm25": 0.0,
                                "rrf": 0.0,
                            }
                        aspect_chunk_refs[int(h_cand["id"])] = h_cand
                        part_breakdown.append(
                            {
                                "part_label": asp["label"],
                                "part_text": asp_query,
                                "book_id": h_cand["book_id"],
                                "book_title": h_cand["book_title"],
                                "pdf_page": h_cand["pdf_page"],
                                "printed_page": h_cand["printed_page"],
                                "chunk_id": int(h_cand["id"]),
                                "confidence": round(h_conf, 3),
                                "quote": h_quote,
                                "highlight_boxes": boxes,
                                "matched_tokens": h_tokens,
                                "section_title": h_cand.get("section_title") or "",
                            }
                        )
                        if len(chosen_pages) >= 2:
                            break

        # Re-score pages when multiple distinct stem aspects co-locate on a page (ranks Treatment/Diagnosis/Features page #1)
        page_aspect_labels: dict[tuple[int, int], list[str]] = defaultdict(list)
        page_aspect_items: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
        for pb in part_breakdown:
            pk = (int(pb["book_id"]), int(pb["pdf_page"]))
            page_aspect_items[pk].append(pb)
            if pb["part_label"] not in page_aspect_labels[pk]:
                page_aspect_labels[pk].append(pb["part_label"])

        if page_aspect_labels:
            for c in scored_cands:
                pk = (int(c["book_id"]), int(c["pdf_page"]))
                n_asp = len(page_aspect_labels.get(pk, []))
                if n_asp >= 2:
                    c["confidence"] = min(0.99, round(c["confidence"] + min(0.11, 0.045 * n_asp), 4))
            scored_cands.sort(key=lambda x: x["confidence"], reverse=True)

        # Deduplicate overlapping chunks on the exact same (book_id, pdf_page)
        final_cands: list[dict[str, Any]] = []
        seen_pages: set[tuple[int, int]] = set()

        # If one page covers >=2 requested stem aspects strongly, include promoted local chunks as eligible candidates
        candidate_stream = list(scored_cands)
        existing_cids = {int(c["id"]) for c in candidate_stream}
        for cid, ac in aspect_chunk_refs.items():
            if cid not in existing_cids:
                pk = (int(ac["book_id"]), int(ac["pdf_page"]))
                n_asp = len(page_aspect_labels.get(pk, []))
                ac = dict(ac)
                ac["confidence"] = min(0.98, round(max(ac.get("confidence", 0.78), 0.78 + min(0.11, 0.045 * n_asp)), 4))
                candidate_stream.append(ac)
        candidate_stream.sort(key=lambda x: x["confidence"], reverse=True)

        for c in candidate_stream:
            if c["confidence"] < WEAK_MATCH_THRESHOLD and len(final_cands) >= 1:
                continue
            key = (int(c["book_id"]), int(c["pdf_page"]))
            if key in seen_pages:
                continue
            seen_pages.add(key)
            final_cands.append(c)
            if len(final_cands) >= MAX_SOURCES_PER_QUESTION:
                break

        # Also ensure distinct pages discovered in part_breakdown appear in final results if missing
        for pb in part_breakdown:
            key = (int(pb["book_id"]), int(pb["pdf_page"]))
            if key not in seen_pages and len(final_cands) < MAX_SOURCES_PER_QUESTION + 1:
                match_cand = next((c for c in candidate_stream if int(c["id"]) == int(pb["chunk_id"])), None)
                if match_cand is None and int(pb["chunk_id"]) in aspect_chunk_refs:
                    match_cand = aspect_chunk_refs[int(pb["chunk_id"])]
                if match_cand is not None:
                    seen_pages.add(key)
                    final_cands.append(match_cand)

        # Re-sort final candidates if a promoted local page covers more requested aspects (e.g. p.1477 covering Clinical Features + Diagnosis + Treatment)
        if page_aspect_labels:
            def _rank_key(c: dict[str, Any]) -> tuple[int, float]:
                pk = (int(c["book_id"]), int(c["pdf_page"]))
                n_asp = len(page_aspect_labels.get(pk, []))
                same_book = 1 if int(c["book_id"]) == int(top["book_id"]) else 0
                if c.get("llm_override"):
                    return (99, float(c["confidence"]))
                return (n_asp * 2 + same_book, float(c["confidence"]))

            final_cands.sort(key=_rank_key, reverse=True)

        # Hydrate quotes, highlight bounding boxes, match types, and explanations
        mappings_out: list[dict[str, Any]] = []
        distinct_part_pages = {(p["book_id"], p["pdf_page"]) for p in part_breakdown}

        for rank, cand in enumerate(final_cands, start=1):
            bid = int(cand["book_id"])
            pdf_p = int(cand["pdf_page"])
            page_words = _page_words(bid, pdf_p)

            llm_ov = cand.get("llm_override")
            page_aspects = page_aspect_items.get((bid, pdf_p), [])
            if llm_ov and llm_ov.get("verbatim_quote") and fuzz.partial_ratio(
                llm_ov["verbatim_quote"].lower(), cand.get("parent_content", cand["content"]).lower()
            ) >= 80:
                quote = llm_ov["verbatim_quote"].strip()
                base_boxes = align_quote_to_page_words(quote, page_words, cand["bbox"])
            elif page_aspects:
                # Merge all aspect quotes & exact word bounding boxes on this page so NO asked part is un-highlighted!
                seen_q: list[str] = []
                all_boxes: list[list[float]] = []
                for pa in page_aspects:
                    pq = (pa.get("quote") or "").strip()
                    if pq and pq not in seen_q:
                        seen_q.append(pq)
                    for b in (pa.get("highlight_boxes") or []):
                        all_boxes.append(b)
                quote = " … ".join(seen_q[:3]) if seen_q else select_best_quote(
                    hyde or decomp.clean_core_query, cand["content"], decomp.anchors, max_sentences=2
                )
                base_boxes = dedupe_highlight_boxes(all_boxes)
                if not base_boxes:
                    base_boxes = align_quote_to_page_words(quote, page_words, cand["bbox"])
            else:
                quote = select_best_quote(
                    hyde or decomp.clean_core_query,
                    cand["content"],
                    decomp.anchors,
                    max_sentences=2,
                )
                base_boxes = align_quote_to_page_words(quote, page_words, cand["bbox"])

            boxes = base_boxes
            score_bd = dict(cand["score_breakdown"])
            if (bid, pdf_p) in page_aspect_labels:
                score_bd["covered_aspects"] = list(page_aspect_labels[(bid, pdf_p)])

            lex = cand["lex_info"]
            if llm_ov and llm_ov.get("match_type") in {
                "direct_verbatim", "paraphrased", "conceptual", "multi_part", "visual_table"
            }:
                m_type = llm_ov["match_type"]
            elif cand["chunk_type"] in {"ocr_figure", "table"}:
                m_type = "visual_table"
            elif lex["common_run"] >= 5 or (lex["fuzzy_set"] >= 0.65 and lex["token_recall"] >= 0.45):
                m_type = "direct_verbatim"
            elif rank == 1 and (len(distinct_part_pages) >= 2 or len({p["part_label"] for p in part_breakdown}) >= 2):
                m_type = "multi_part"
            elif cand["score_breakdown"]["dense_norm"] >= 0.45 and lex["token_recall"] >= 0.25:
                m_type = "paraphrased"
            else:
                m_type = "conceptual"

            explanation = (
                llm_ov["explanation"].strip()
                if llm_ov and llm_ov.get("explanation")
                else self._build_local_explanation(
                    m_type,
                    cand["confidence"],
                    cand,
                    lex,
                    part_breakdown if rank == 1 else [],
                )
            )

            mappings_out.append(
                {
                    "rank": rank,
                    "target_part": "overall",
                    "book_id": bid,
                    "book_title": cand["book_title"],
                    "book_filename": cand.get("book_title"),
                    "section_id": cand.get("section_id"),
                    "section_title": cand.get("section_title"),
                    "chunk_id": int(cand["id"]),
                    "chunk_breadcrumb": cand["breadcrumb"],
                    "chunk_content": cand["content"],
                    "parent_content": cand.get("parent_content", cand["content"]),
                    "pdf_page": pdf_p,
                    "printed_page": cand["printed_page"],
                    "match_type": m_type,
                    "confidence": cand["confidence"],
                    "score_breakdown": score_bd,
                    "matched_quote": quote,
                    "highlight_boxes": boxes,
                    "explanation": explanation,
                    "part_breakdown": part_breakdown if rank == 1 else [],
                    "verified_status": "unreviewed",
                    "ai_enhanced": bool(cand.get("ai_enhanced")),
                }
            )

        if save_to_db and question.get("id"):
            self.db.replace_question_mappings(int(question["id"]), mappings_out)
        return mappings_out
