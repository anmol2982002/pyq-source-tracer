from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Optional

import numpy as np
from rapidfuzz import fuzz

from app.brain.decomposer import STOPWORDS, strip_exam_boilerplate
from app.brain.embeddings import get_model_hub
from app.storage.db import Database

CLINICAL_FRAMING_RE = re.compile(
    r"\b(?:"
    r"clinical\s+features?|diagnostic\s+(?:criteria|evaluation|workup|studies|approach|algorithm)|"
    r"differential\s+diagnosis|laboratory\s+(?:evaluation|investigations?|findings?)|"
    r"emergency\s+(?:department|room|management|treatment|evaluation|care)|"
    r"\bED\b|management\s+of|treatment\s+(?:modalities\s+for|of)|approach\s+to|"
    r"pathophysiology|mechanism\s+of\s+action|indications?\s+(?:and|for|of)|"
    r"contraindications?\s*(?:to|of|and)?|complications?\s+of|causes?\s+(?:and|of|for)|"
    r"role\s+of|evaluation\s+and|evaluation\s+of|assessment\s+and|investigations?|"
    r"stabilize\s+and\s+treat|treat\s+a\s+patient|patient\s+with|in\s+adults?|in\s+children|"
    r"classification\s+and|classifications?\s+of|types?\s+of|anatomy\s+of|"
    r"optimal\s+management|stepwise\s+management|write\s+about|write\s+on|"
    r"different\s+types?\s+of|commonly\s+used|focusing\s+on|this\s+patient|"
    r"possible\s+differential|line\s+of\s+assessment|principles?\s+of"
    r")\b",
    re.IGNORECASE,
)

GENERIC_MEDICAL_FILLER = STOPWORDS | {
    "acute", "chronic", "severe", "mild", "moderate", "management", "treatment",
    "diagnosis", "diagnostic", "clinical", "features", "approach", "evaluation",
    "patient", "patients", "case", "syndrome", "disease", "disorder", "injury",
    "injuries", "fracture", "fractures", "poisoning", "toxicity", "therapy",
    "drug", "drugs", "test", "tests", "findings", "criteria", "algorithm",
    "guidelines", "protocol", "technique", "indications", "complications",
    "causes", "mechanism", "adult", "child", "year", "old", "male", "female",
    "presents", "history", "examination", "discuss", "describe", "explain",
    "enumerate", "outline", "mention", "write", "differentiate", "versus",
}


def _question_embed_text(q: dict[str, Any]) -> str:
    """Extracts core topical essence for repeat matching, stripping exam & clinical template noise."""
    stem = strip_exam_boilerplate(str(q.get("stem") or ""))
    stmts = [str(s).strip() for s in (q.get("statements") or []) if str(s).strip()]
    parts = [stem] if stem else []
    parts.extend(stmts)
    ans = str(q.get("correct_answer") or "").upper()
    opts = q.get("options") or {}
    if ans and ans in opts:
        val = str(opts[ans]).strip()
        if len(val.split()) >= 2:
            parts.append(val)
    raw = " ".join(parts).strip() or str(q.get("raw_text") or q.get("stem") or "")
    stripped = CLINICAL_FRAMING_RE.sub(" ", raw)
    stripped = re.sub(r"[\[\]\(\),:;.\-]+", " ", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    return stripped if len(stripped.split()) >= 2 else raw


def _same_parent_question(qa: dict[str, Any], qb: dict[str, Any]) -> bool:
    pa, pb = qa.get("paper_id"), qb.get("paper_id")
    if pa is None or pb is None or pa != pb:
        return False
    na = re.sub(r"[a-zA-Z]+$", "", str(qa.get("question_num") or "")).strip()
    nb = re.sub(r"[a-zA-Z]+$", "", str(qb.get("question_num") or "")).strip()
    return bool(na and nb and na == nb)


def _distinctive_tokens(text: str) -> set[str]:
    toks = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return {t for t in toks if len(t) >= 3 and t not in GENERIC_MEDICAL_FILLER}


def ensure_question_embeddings(db: Database, force_recompute: bool = False) -> int:
    hub = get_model_hub()
    if not hub.is_available():
        return 0
    if force_recompute:
        # Clear existing question embeddings if schema/algorithm upgraded
        with db.session() as conn:
            conn.execute("UPDATE questions SET embedding = NULL")
    missing = db.get_unembedded_questions()
    if not missing:
        return 0
    texts = [_question_embed_text(q) for q in missing]
    vecs = hub.embed_documents(texts, batch_size=32)
    id_to_vec = {int(q["id"]): vecs[i] for i, q in enumerate(missing)}
    db.update_question_embeddings(id_to_vec)
    return len(missing)


def _classify_pair(dense_sim: float, text_a: str, text_b: str, sim_threshold: float = 0.78) -> Optional[tuple[str, float]]:
    toks_a = _distinctive_tokens(text_a)
    toks_b = _distinctive_tokens(text_b)
    shared = toks_a & toks_b
    min_len = max(1, min(len(toks_a), len(toks_b)))
    tok_overlap = len(shared) / min_len
    fuzzy_set = fuzz.token_set_ratio(text_a.lower(), text_b.lower())

    # Require substantive topic-word overlap unless semantic similarity is very high (paraphrase)
    if not shared and dense_sim < 0.87:
        return None
    if len(shared) == 1 and tok_overlap < 0.34 and dense_sim < 0.84:
        return None

    if dense_sim >= 0.87 or (dense_sim >= 0.78 and fuzzy_set >= 82 and tok_overlap >= 0.5):
        return "exact_repeat", fuzzy_set / 100.0
    if (dense_sim >= sim_threshold and (tok_overlap >= 0.35 or dense_sim >= 0.84)) or (
        dense_sim >= 0.72 and fuzzy_set >= 72 and tok_overlap >= 0.5
    ):
        return "similar_concept", fuzzy_set / 100.0
    return None


def find_similar_pyqs(
    question: dict[str, Any],
    db: Database,
    exclude_question_id: Optional[int] = None,
    sim_threshold: float = 0.78,
    limit: int = 12,
) -> dict[str, Any]:
    """
    Finds how many times this question (or closely related concept) has appeared in stored PYQs.
    """
    ensure_question_embeddings(db)
    q_ids, mat = db.load_question_vectors()
    q_text = _question_embed_text(question)
    q_vec = None
    if mat is not None and len(q_ids) > 0 and exclude_question_id is not None:
        try:
            q_vec = mat[q_ids.index(int(exclude_question_id))]
        except ValueError:
            q_vec = None
    if q_vec is None:
        hub = get_model_hub()
        if not hub.is_available():
            # Low-memory cloud fallback for brand-new adhoc questions using rapid lexical overlap
            cand_qs = db.list_questions(limit=2500)
            scored_lex: list[tuple[float, dict[str, Any]]] = []
            for other in cand_qs:
                if int(other["id"]) == exclude_question_id or _same_parent_question(question, other):
                    continue
                other_text = _question_embed_text(other)
                fuzz_s = fuzz.token_set_ratio(q_text.lower(), other_text.lower()) / 100.0
                if fuzz_s >= 0.72:
                    scored_lex.append((fuzz_s, other))
            scored_lex.sort(key=lambda x: x[0], reverse=True)
            matches: list[dict[str, Any]] = []
            exact_count = 0
            for sim_s, other in scored_lex[:limit]:
                rel_type = "exact_repeat" if sim_s >= 0.88 else "similar_concept"
                if rel_type == "exact_repeat":
                    exact_count += 1
                matches.append(
                    {
                        "question_id": int(other["id"]),
                        "question_num": other.get("question_num", ""),
                        "year": other.get("year"),
                        "exam_name": other.get("exam_name", ""),
                        "paper_name": other.get("paper_name", ""),
                        "paper_filename": other.get("paper_filename", ""),
                        "marks": other.get("marks"),
                        "marks_label": other.get("marks_label", ""),
                        "stem": other.get("stem", ""),
                        "similarity": round(sim_s, 3),
                        "fuzzy_overlap": round(sim_s, 3),
                        "relation_type": rel_type,
                    }
                )
            total_occ = len(matches) + (1 if exclude_question_id is not None else 0)
            return {"total_occurrences": total_occ, "exact_repeats": exact_count, "matches": matches}
        if mat is None or len(q_ids) == 0:
            return {"total_occurrences": 1 if exclude_question_id else 0, "exact_repeats": 0, "matches": []}
        q_vec = hub.embed_documents([q_text])[0]
    if mat is None or len(q_ids) == 0:
        return {"total_occurrences": 1 if exclude_question_id else 0, "exact_repeats": 0, "matches": []}
    sims = mat @ q_vec

    cand_indices = [i for i, s in enumerate(sims) if float(s) >= 0.68]
    cand_indices.sort(key=lambda i: float(sims[i]), reverse=True)
    cand_qids = [q_ids[i] for i in cand_indices[:35] if q_ids[i] != exclude_question_id]
    if not cand_qids:
        return {"total_occurrences": 1 if exclude_question_id else 0, "exact_repeats": 0, "matches": []}

    q_map = db.get_questions_by_ids(cand_qids)
    sim_by_id = {q_ids[i]: float(sims[i]) for i in cand_indices}

    matches: list[dict[str, Any]] = []
    exact_count = 0
    for qid in cand_qids:
        other = q_map.get(qid)
        if not other or _same_parent_question(question, other):
            continue
        other_text = _question_embed_text(other)
        dense_sim = sim_by_id[qid]
        rel = _classify_pair(dense_sim, q_text, other_text, sim_threshold=sim_threshold)
        if not rel:
            continue
        rel_type, fuzzy_norm = rel
        if rel_type == "exact_repeat":
            exact_count += 1

        matches.append(
            {
                "question_id": qid,
                "question_num": other.get("question_num", ""),
                "year": other.get("year"),
                "exam_name": other.get("exam_name", ""),
                "paper_name": other.get("paper_name", ""),
                "paper_filename": other.get("paper_filename", ""),
                "marks": other.get("marks"),
                "marks_label": other.get("marks_label", ""),
                "stem": other.get("stem", ""),
                "similarity": round(dense_sim, 3),
                "fuzzy_overlap": round(fuzzy_norm, 3),
                "relation_type": rel_type,
            }
        )
        if len(matches) >= limit:
            break

    total_occ = len(matches) + (1 if exclude_question_id is not None else 0)
    return {
        "total_occurrences": total_occ,
        "exact_repeats": exact_count,
        "matches": matches,
    }


def compute_repeat_clusters(db: Database, sim_threshold: float = 0.78) -> dict[str, Any]:
    """
    Computes tight topic/question repeat clusters using greedy clique-constrained clustering
    (prevents transitive chaining across unrelated topics sharing boilerplate words).
    """
    ensure_question_embeddings(db)
    q_ids, mat = db.load_question_vectors()
    n = len(q_ids)
    if mat is None or n == 0:
        return {"repeat_counts": {}, "clusters": []}

    sim_mat = mat @ mat.T
    np.fill_diagonal(sim_mat, 0.0)

    rows, cols = np.where(sim_mat >= 0.71)
    candidate_qids = sorted({q_ids[i] for i in rows.tolist()})
    q_map = db.get_questions_by_ids(candidate_qids) if candidate_qids else {}
    q_texts = {qid: _question_embed_text(q) for qid, q in q_map.items()}

    adj: dict[int, set[int]] = defaultdict(set)
    for r, c in zip(rows.tolist(), cols.tolist()):
        if r >= c:
            continue
        qa, qb = q_ids[r], q_ids[c]
        if qa not in q_texts or qb not in q_texts or _same_parent_question(q_map[qa], q_map[qb]):
            continue
        if _classify_pair(float(sim_mat[r, c]), q_texts[qa], q_texts[qb], sim_threshold=sim_threshold):
            adj[r].add(c)
            adj[c].add(r)

    # Greedy average-link / near-clique clustering ordered by highest degree
    assigned: set[int] = set()
    components: list[list[int]] = []
    repeat_counts: dict[int, int] = {qid: 1 for qid in q_ids}

    for seed in sorted(adj.keys(), key=lambda i: len(adj[i]), reverse=True):
        if seed in assigned:
            continue
        comp = [seed]
        # Candidate neighbors sorted by similarity to seed
        neighbors = sorted(
            [nb for nb in adj[seed] if nb not in assigned],
            key=lambda nb: float(sim_mat[seed, nb]),
            reverse=True,
        )
        for nb in neighbors:
            # Must connect directly to >= 65% of current cluster members
            links = sum(1 for m in comp if nb in adj[m])
            if links / len(comp) >= 0.65:
                comp.append(nb)

        if len(comp) >= 2:
            assigned.update(comp)
            components.append(comp)
            for member_idx in comp:
                repeat_counts[q_ids[member_idx]] = len(comp)

    clusters_out: list[dict[str, Any]] = []
    for comp in sorted(components, key=len, reverse=True)[:30]:
        items = []
        years: list[int] = []
        total_marks = 0.0
        for idx in comp:
            q = q_map.get(q_ids[idx])
            if not q:
                continue
            if q.get("year"):
                years.append(int(q["year"]))
            if q.get("marks"):
                total_marks += float(q["marks"])
            items.append(
                {
                    "question_id": q["id"],
                    "year": q.get("year"),
                    "exam_name": q.get("exam_name", ""),
                    "paper_name": q.get("paper_name", ""),
                    "question_num": q.get("question_num", ""),
                    "marks": q.get("marks"),
                    "marks_label": q.get("marks_label", ""),
                    "stem": q.get("stem", ""),
                }
            )
        if len(items) < 2:
            continue
        items.sort(key=lambda x: (x.get("year") or 0), reverse=True)
        top_maps = db.get_question_mappings(items[0]["question_id"])
        source_info = None
        if top_maps and top_maps[0].get("match_type") != "not_found":
            source_info = {
                "book_id": top_maps[0].get("book_id"),
                "book_title": top_maps[0].get("book_title"),
                "pdf_page": top_maps[0].get("pdf_page"),
                "printed_page": top_maps[0].get("printed_page"),
            }
        clusters_out.append(
            {
                "count": len(items),
                "total_marks": round(total_marks, 1) if total_marks else None,
                "years": sorted(set(years)),
                "representative_stem": items[0]["stem"],
                "source": source_info,
                "questions": items,
            }
        )

    return {"repeat_counts": repeat_counts, "clusters": clusters_out}
