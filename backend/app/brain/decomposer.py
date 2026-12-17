from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "am",
    "in", "on", "at", "to", "for", "of", "by", "with", "from", "as", "into",
    "about", "that", "this", "these", "those", "which", "who", "whom", "whose",
    "what", "when", "where", "why", "how", "and", "or", "but", "not", "nor",
    "if", "then", "than", "so", "such", "it", "its", "they", "their", "them",
    "he", "she", "his", "her", "we", "our", "you", "your", "can", "could",
    "may", "might", "will", "would", "shall", "should", "must", "has", "have",
    "had", "do", "does", "did", "done", "also", "only", "both", "neither",
    "either", "all", "none", "one", "two", "three", "four", "above", "below",
    "given", "following", "statement", "statements", "correct", "incorrect",
    "true", "false", "option", "options", "code", "codes", "select", "answer",
    "consider", "regarding", "reference", "respect", "context", "pair", "pairs",
    "matched", "correctly", "among", "between", "under", "over", "each", "every",
}

BOILERPLATE_PATTERNS = [
    re.compile(r"\[\s*\d+(?:\s*\+\s*\d+)*\s*\]"),
    re.compile(r"\(\s*\d+\s*marks?\s*\)", re.IGNORECASE),
    re.compile(r"\bwith reference to\b", re.IGNORECASE),
    re.compile(r"\bconsider the following statements?\b[:\-]?", re.IGNORECASE),
    re.compile(r"\bconsider the following pairs?\b[:\-]?", re.IGNORECASE),
    re.compile(r"\bconsider the following\b[:\-]?", re.IGNORECASE),
    re.compile(r"\bwhich of the statements? given above (?:is|are) (?:correct|incorrect)\??", re.IGNORECASE),
    re.compile(r"\bwhich one of the following statements? (?:is|are) (?:correct|incorrect)\??", re.IGNORECASE),
    re.compile(r"\bwhich of the pairs? given above (?:is|are) correctly matched\??", re.IGNORECASE),
    re.compile(r"\bselect the correct answer using the code given below\b[:\-]?", re.IGNORECASE),
    re.compile(r"\bchoose the correct option\b[:\-]?", re.IGNORECASE),
    re.compile(r"\bhow many of the above (?:statements?|pairs?) (?:is|are) correct\??", re.IGNORECASE),
    re.compile(r"^\s*(?:write\s+(?:a\s+)?short\s+notes?\s+on|write\s+briefly\s+about|enumerate\s+and\s+describe|enumerate|describe|discuss|explain|outline\s+the\s+approach\s+to|outline|mention|differentiate\s+between|draw\s+and\s+label)\b[:\-]?\s*", re.IGNORECASE),
]

COMBO_OPTION_RE = re.compile(
    r"^(?:only\s*\d|both\s*\d|\d\s*(?:and|,|&)\s*\d|neither\s*\d|all\s+(?:of\s+the\s+above|three|four)|"
    r"none\s+of\s+the\s+above|only\s+(?:one|two|three|four)|both\s*\(a\)\s*and\s*\(r\)|"
    r"\(?[ar]\)?\s+is\s+(?:true|false))",
    re.IGNORECASE,
)


@dataclass
class SubQuery:
    part_label: str
    text: str
    weight: float = 1.0


@dataclass
class DecomposedQuestion:
    clean_core_query: str
    sub_queries: list[SubQuery] = field(default_factory=list)
    anchors: list[str] = field(default_factory=list)
    content_tokens: list[str] = field(default_factory=list)
    fts_queries: list[str] = field(default_factory=list)


def strip_exam_boilerplate(text: str) -> str:
    cleaned = text
    for pat in BOILERPLATE_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    cleaned = re.sub(r"\b(?:[1-4]|I{1,3}|IV)\s*\.\s*", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,;:-?")
    return cleaned


def extract_content_tokens(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", text.lower())
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if len(tok) < 2 or tok in STOPWORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def extract_anchors(text: str) -> list[str]:
    """Extracts high-signal lexical anchors: years, articles/sections, proper noun phrases, acronyms."""
    anchors: list[str] = []
    seen: set[str] = set()

    def add(val: str) -> None:
        v = re.sub(r"\s+", " ", val).strip(" .,;:()[]{}\"'")
        low = v.lower()
        if len(v) >= 2 and low not in seen and low not in STOPWORDS:
            seen.add(low)
            anchors.append(v)

    # Legal / technical identifiers (Article 32, Section 144, Schedule VII, 73rd Amendment)
    for m in re.finditer(
        r"\b(?:Article|Section|Schedule|Amendment|Act|Part|Rule|Formula|Theorem|Law)\s+[A-Za-z0-9IVX\-]+\b",
        text,
        re.IGNORECASE,
    ):
        add(m.group(0))

    # Multi-word Capitalized Named Entities (ignoring sentence-initial common words)
    for m in re.finditer(r"\b([A-Z][a-zA-Z0-9\-]{1,}(?:\s+(?:of|and|for|the)?\s*[A-Z][a-zA-Z0-9\-]{1,}){0,3})\b", text):
        cand = m.group(1).strip()
        words = cand.split()
        if len(words) >= 2 or (len(cand) >= 3 and cand.isupper()):
            add(cand)

    # Years & numeric constants
    for m in re.finditer(r"\b(?:1[5-9]\d{2}|20[0-3]\d|\d+(?:\.\d+)?%)\b", text):
        add(m.group(0))

    return anchors[:14]


def build_safe_fts_queries(text: str, anchors: list[str]) -> list[str]:
    """Builds safe SQLite FTS5 query expressions (OR-joined terms + quoted anchor phrases)."""
    tokens = extract_content_tokens(text)
    queries: list[str] = []

    if anchors:
        quoted_anchors: list[str] = []
        for anc in anchors[:6]:
            safe = re.sub(r"[^\w\s\-]", " ", anc).strip()
            parts = [p for p in safe.split() if len(p) >= 2]
            if len(parts) >= 2:
                quoted_anchors.append('"' + " ".join(parts) + '"')
            elif parts:
                quoted_anchors.append(parts[0])
        if quoted_anchors:
            queries.append(" OR ".join(quoted_anchors))

    if tokens:
        safe_toks = [re.sub(r"[^\w]", "", t) for t in tokens[:18]]
        safe_toks = [t for t in safe_toks if len(t) >= 2]
        if safe_toks:
            queries.append(" OR ".join(safe_toks))

    return queries


def decompose_question(question: dict[str, Any]) -> DecomposedQuestion:
    stem = str(question.get("stem") or "").strip()
    statements: list[str] = list(question.get("statements") or [])
    options: dict[str, str] = dict(question.get("options") or {})

    clean_stem = strip_exam_boilerplate(stem)
    sub_queries: list[SubQuery] = []

    if clean_stem and len(clean_stem.split()) >= 3:
        sub_queries.append(SubQuery(part_label="stem", text=clean_stem, weight=1.0))

    substantive_parts: list[str] = [clean_stem] if clean_stem else []

    for idx, stmt in enumerate(statements, start=1):
        clean_stmt = re.sub(r"^\s*(?:\d+|[IVX]+)\.\s*", "", str(stmt)).strip()
        if clean_stmt:
            sub_queries.append(SubQuery(part_label=f"statement_{idx}", text=clean_stmt, weight=0.9))
            substantive_parts.append(clean_stmt)

    # Include substantive options (skip code combos like "1 and 2 only")
    substantive_opts: list[str] = []
    for k in sorted(options.keys()):
        val = str(options[k]).strip()
        if not val or COMBO_OPTION_RE.match(val):
            continue
        if len(val.split()) >= 2 or len(val) >= 5:
            substantive_opts.append(val)
            if len(val.split()) >= 4:
                sub_queries.append(SubQuery(part_label=f"option_{k}", text=val, weight=0.65))

    if substantive_opts:
        # Keep options compact in main query so they enrich concepts without drowning stem
        opts_joined = "; ".join(substantive_opts[:6])
        substantive_parts.append(opts_joined)

    core = " ".join(p for p in substantive_parts if p).strip()
    if not core:
        core = str(question.get("raw_text") or stem).strip()

    raw_full = str(question.get("raw_text") or core)
    anchors = extract_anchors(core + " " + raw_full)
    content_tokens = extract_content_tokens(core)
    fts_queries = build_safe_fts_queries(core, anchors)

    return DecomposedQuestion(
        clean_core_query=core,
        sub_queries=sub_queries,
        anchors=anchors,
        content_tokens=content_tokens,
        fts_queries=fts_queries,
    )
