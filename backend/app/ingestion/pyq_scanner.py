from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Optional

import pymupdf

from app.brain.frequency import ensure_question_embeddings
from app.ingestion.ocr_engine import get_ocr_engine
from app.ingestion.pdf_scanner import _sort_blocks_reading_order, compute_file_hash
from app.storage.db import Database

KNOWN_EXAMS_RE = re.compile(
    r"\b(DNB|NBE|INI[\s\-]?CET|NEET[\s\-]?PG|NEET[\s\-]?SS|FMGE|USMLE|MRCP|MCEM|FRCEM|"
    r"UPSC|CSE|Prelims|Mains|CDS|NDA|CAPF|GATE|NEET|JEE|CAT|SSC|CGL|CHSL|IBPS|RBI|UGC\s*NET|CSIR|CLAT|CUET)\b",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")

# NBE / Board Exam header & question metadata patterns
NBE_Q_NUM_RE = re.compile(r"Question\s*Number\s*:\s*(\d{1,3})\b", re.IGNORECASE)
NBE_Q_ID_RE = re.compile(r"Question\s*Id\s*:\s*(\d+)", re.IGNORECASE)
NBE_SUBJECTIVE_RE = re.compile(r"Question\s*Type\s*:\s*SUBJECTIVE|Consider\s*As\s*Subjective\s*:\s*Yes", re.IGNORECASE)
NBE_CREATION_YEAR_RE = re.compile(r"Creation\s*Date\s*[:\n\s]+(19[89]\d|20[0-3]\d)-\d{2}-\d{2}", re.IGNORECASE)
NBE_PAPER_NAME_RE = re.compile(r"(?:Question\s*Paper\s*Name|Subject\s*Name)\s*:\s*\n?\s*(.+)", re.IGNORECASE)
PAPER_NUM_RE = re.compile(r"\bPaper\s*[-–]?\s*(\d{1,2})\b", re.IGNORECASE)

NBE_META_LINE_RE = re.compile(
    r"^(?:"
    r"National\s+Board\s+of\s+Examinations|"
    r"Question\s*Number\s*:|Question\s*Id\s*:|Question\s*Type\s*:|Consider\s*As|"
    r"Subjective\s*:\s*(?:Yes|No)|Calculator\s*:|Response\s*Time\s*:|Think\s*Time\s*:|"
    r"Minimum\s*Instruction|Time\s*:\s*\d+|Correct\s*Marks\s*:|"
    r"Question\s*Paper\s*Name\s*:|Subject\s*Name\s*:|Creation\s*Date\s*:|Duration\s*:|"
    r"Total\s*Marks\s*:|Display\s*Marks\s*:|Maximum\s*Instruction\s*Time\s*:|Is\s*Section\s*Default\??\s*:|"
    r"Share\s*Answer\s*Key|Actual\s*Answer\s*Key|Group\s*(?:Number|Id|Maximum|Minimum|Marks)|"
    r"Show\s*(?:Attended|Progress)|Edit\s*Attended|Is\s*this\s*Group|Examiner\s*permission|"
    r"Cant\s*View|Section\s*(?:Id|Number|type|Marks)|Mandatory\s*or\s*Optional|Number\s*of\s*Questions|"
    r"Enable\s*Mark|Clear\s*Response|Sub-Section\s*(?:Number|Id)|Question\s*Shuffling|"
    r"(?:Yes|No|null|Offline|Mandatory|\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})$"
    r")",
    re.IGNORECASE,
)

# Standard question start: "1. ...", "Q1. ...", "Q. 1) ..."
Q_START_RE = re.compile(
    r"^\s*(?:(?:Q\.?\s*|Que\.?\s*|Question\s*)(\d{1,3})\s*[\.\):\-]?|(\d{1,3})\s*[\.\)])\s+(.+)$",
    re.IGNORECASE,
)

# Sub-parts inside subjective questions: "a) ... [5]" or "1. a) ... [5]"
SUBPART_START_RE = re.compile(
    r"^\s*(?:(\d{1,2})\s*[\.\)]\s*)?([a-eA-E])\s*[\)\.]\s+(.+)$"
)
MARKS_TAG_RE = re.compile(r"\[\s*\d+(?:\s*\+\s*\d+)*\s*(?:marks?)?\s*\]|\(\s*\d+\s*marks?\s*\)", re.IGNORECASE)

# MCQ options: "(a) ... (b) ..." or "a) ..." or "A. ..."
OPTION_LINE_RE = re.compile(
    r"^\s*(?:\(([a-dA-D1-4])\)|([a-dA-D])\s*[\.\):])\s+(.+)$"
)
INLINE_OPTIONS_RE = re.compile(
    r"(?:^|\s)\(([a-dA-D])\)\s+(.+?)(?=(?:\s+\([a-dA-D]\)\s+)|$)"
)
STMT_LINE_RE = re.compile(
    r"^\s*(?:(\d{1,2})\.|([IVX]{1,4})\.)\s+(.+)$"
)
INLINE_ANS_RE = re.compile(
    r"(?:^|\n)\s*(?:Ans(?:wer)?|Key|Correct\s*Answer)\s*[:\-–]?\s*\(?([a-dA-D1-4])\)?\b",
    re.IGNORECASE,
)
ANS_KEY_HEADER_RE = re.compile(r"^\s*(?:answer\s*key|answers|solutions?\s*key)\b", re.IGNORECASE)
ANS_PAIR_RE = re.compile(r"\b(\d{1,3})\s*[\.\):\-]?\s*\(?([a-dA-D1-4])\)?(?=\s|$|,|;)")


def infer_exam_and_year(text: str, filename: str = "", full_path: str = "") -> tuple[str, Optional[int]]:
    combined = f"{full_path} {filename} {text[:1800]}"
    exam_m = KNOWN_EXAMS_RE.search(combined)
    exam = re.sub(r"\s+", " ", exam_m.group(1).upper()) if exam_m else ""
    creation_m = NBE_CREATION_YEAR_RE.search(text[:2500])
    year_m = YEAR_RE.search(filename) or YEAR_RE.search(full_path) or creation_m or YEAR_RE.search(text[:1800])
    year = int(year_m.group(1)) if year_m else None
    return exam, year


def _classify_question_type(stem: str, statements: list[str], options: dict[str, str], is_subjective: bool = False) -> str:
    if is_subjective:
        return "subjective"
    low = stem.lower()
    if "assertion" in low and "reason" in low:
        return "assertion_reason"
    if "match" in low and ("list" in low or "column" in low):
        return "match_following"
    if len(statements) >= 2 or "consider the following" in low:
        return "multi_statement"
    if options:
        return "mcq"
    return "descriptive"


def _extract_marks(text: str) -> tuple[Optional[float], str]:
    matches = list(
        re.finditer(
            r"\[\s*(\d+(?:\s*\+\s*\d+)*)\s*(?:marks?)?\s*\]|\(\s*(\d+)\s*marks?\s*\)",
            text,
            re.IGNORECASE,
        )
    )
    if not matches:
        return None, ""
    last = matches[-1]
    raw_lbl = (last.group(1) or last.group(2) or "").replace(" ", "")
    if not raw_lbl:
        return None, ""
    try:
        total = sum(float(x) for x in raw_lbl.split("+") if x)
        return total, raw_lbl
    except Exception:
        return None, raw_lbl


def _infer_paper_label(filename: str, header_text: str) -> str:
    m = PAPER_NUM_RE.search(filename) or PAPER_NUM_RE.search(header_text)
    if m:
        return f"Paper {int(m.group(1))}"
    return Path(filename).stem.replace("_", " ").strip()


def parse_question_block(
    raw_text: str,
    question_num: str = "",
    year: Optional[int] = None,
    exam_name: str = "",
    subject: str = "",
    image_path: str = "",
    external_id: str = "",
    force_subjective: bool = False,
) -> dict[str, Any]:
    """Parses a single question text into stem, sub-statements, options, answer, marks, and type."""
    text = raw_text.replace("\xa0", " ").strip()
    marks_val, marks_lbl = _extract_marks(text)
    inline_ans = ""
    if not force_subjective:
        ans_m = INLINE_ANS_RE.search(text)
        if ans_m:
            inline_ans = ans_m.group(1).upper()
            text = INLINE_ANS_RE.sub("", text).strip()

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines:
        m = Q_START_RE.match(lines[0])
        if m:
            if not question_num:
                question_num = m.group(1) or m.group(2) or ""
            lines[0] = m.group(3).strip()

    if force_subjective:
        stem = re.sub(r"\s+", " ", " ".join(lines)).strip()
        if not exam_name or not year:
            inferred_exam, inferred_year = infer_exam_and_year(raw_text)
            exam_name = exam_name or inferred_exam
            year = year or inferred_year
        return {
            "question_num": question_num,
            "year": year,
            "exam_name": exam_name,
            "subject": subject,
            "question_type": "subjective",
            "raw_text": raw_text.strip(),
            "stem": stem,
            "statements": [],
            "options": {},
            "correct_answer": "",
            "marks": marks_val,
            "marks_label": marks_lbl,
            "external_id": external_id,
            "image_path": image_path,
        }

    stem_lines: list[str] = []
    statements: list[str] = []
    options: dict[str, str] = {}
    in_options = False
    last_opt_key: Optional[str] = None
    saw_statement_cue = False

    for ln in lines:
        inline_matches = list(INLINE_OPTIONS_RE.finditer(ln))
        if len(inline_matches) >= 2:
            in_options = True
            for om in inline_matches:
                k = om.group(1).upper()
                options[k] = om.group(2).strip()
                last_opt_key = k
            continue

        opt_m = OPTION_LINE_RE.match(ln)
        if opt_m:
            in_options = True
            k = (opt_m.group(1) or opt_m.group(2)).upper()
            options[k] = opt_m.group(3).strip()
            last_opt_key = k
            continue

        if in_options and last_opt_key:
            if re.search(r"^(?:Which of|Select the|Codes?:)", ln, re.IGNORECASE):
                in_options = False
                stem_lines.append(ln)
            else:
                options[last_opt_key] = (options[last_opt_key] + " " + ln).strip()
            continue

        stmt_m = STMT_LINE_RE.match(ln)
        if stmt_m and (saw_statement_cue or (stmt_m.group(1) in {"1", "2", "3", "4", "5"}) or stmt_m.group(2)):
            statements.append(f"{stmt_m.group(1) or stmt_m.group(2)}. {stmt_m.group(3).strip()}")
            continue

        if re.search(r"(?:following statements|following pairs|consider the following|assertion\s*\(a\)|list\s*[-–]?\s*i)", ln, re.IGNORECASE):
            saw_statement_cue = True
        stem_lines.append(ln)

    stem = re.sub(r"\s+", " ", " ".join(stem_lines)).strip()
    if not stem and statements:
        stem = raw_text.strip()

    if not exam_name or not year:
        inferred_exam, inferred_year = infer_exam_and_year(raw_text)
        exam_name = exam_name or inferred_exam
        year = year or inferred_year

    q_type = _classify_question_type(stem, statements, options)
    return {
        "question_num": question_num,
        "year": year,
        "exam_name": exam_name,
        "subject": subject,
        "question_type": q_type,
        "raw_text": raw_text.strip(),
        "stem": stem,
        "statements": statements,
        "options": options,
        "correct_answer": inline_ans,
        "marks": marks_val,
        "marks_label": marks_lbl,
        "external_id": external_id,
        "image_path": image_path,
    }


def _extract_ordered_lines_from_pdf(pdf_path: Path, progress_cb: Optional[Callable[[str], None]] = None) -> list[str]:
    doc = pymupdf.open(str(pdf_path))
    ocr_engine = get_ocr_engine()
    all_lines: list[str] = []

    try:
        with tempfile.TemporaryDirectory(prefix="pyq_paper_ocr_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            for idx in range(len(doc)):
                if progress_cb and (idx == 0 or (idx + 1) % 5 == 0):
                    progress_cb(f"Reading PYQ PDF {pdf_path.name}: page {idx + 1}/{len(doc)}")
                page = doc[idx]
                pw = max(1.0, float(page.rect.width))
                ph = max(1.0, float(page.rect.height))
                tdict = page.get_text("dict")
                blocks: list[dict[str, Any]] = []
                alnum = 0
                for blk in tdict.get("blocks", []):
                    if blk.get("type") != 0:
                        continue
                    lines_in_blk: list[str] = []
                    for ln in blk.get("lines", []):
                        s = "".join(sp.get("text", "") for sp in ln.get("spans", [])).replace("\xa0", " ").strip()
                        if s:
                            alnum += sum(1 for c in s if c.isalnum())
                            lines_in_blk.append(s)
                    if lines_in_blk:
                        bx0, by0, bx1, by1 = blk["bbox"]
                        blocks.append(
                            {
                                "bbox": [bx0 / pw, by0 / ph, bx1 / pw, by1 / ph],
                                "lines": lines_in_blk,
                            }
                        )

                if alnum < 40:
                    pix = page.get_pixmap(dpi=200, alpha=False)
                    img_p = tmp_path / f"qpage_{idx + 1}.png"
                    pix.save(str(img_p))
                    ocr_lines, _ = ocr_engine.recognize_image(img_p, pix.width, pix.height)
                    blocks = [
                        {"bbox": [ol.x0, ol.y0, ol.x1, ol.y1], "lines": [ol.text]}
                        for ol in ocr_lines
                        if ol.text.strip()
                    ]

                for blk in _sort_blocks_reading_order(blocks):
                    for ln in blk["lines"]:
                        if (blk["bbox"][1] < 0.05 or blk["bbox"][3] > 0.94) and re.fullmatch(r"\d{1,3}", ln.strip()):
                            continue
                        all_lines.append(ln.strip())
    finally:
        doc.close()

    return all_lines


def _split_answer_key_section(lines: list[str]) -> tuple[list[str], dict[str, str]]:
    """Detects an appendix answer key block near the end and maps question_num -> answer."""
    key_start_idx: Optional[int] = None
    start_scan = max(0, len(lines) // 2)
    for i in range(start_scan, len(lines)):
        if ANS_KEY_HEADER_RE.match(lines[i]):
            key_start_idx = i
            break

    if key_start_idx is None:
        return lines, {}

    ans_map: dict[str, str] = {}
    key_text = "\n".join(lines[key_start_idx:])
    for m in ANS_PAIR_RE.finditer(key_text):
        ans_map[m.group(1)] = m.group(2).upper()

    if len(ans_map) >= 3:
        return lines[:key_start_idx], ans_map
    return lines, {}


def _is_outer_question_start(
    line: str,
    prev_lines: list[str],
    last_q_num: Optional[int],
    saw_option_in_current: bool,
) -> Optional[tuple[int, str]]:
    m = Q_START_RE.match(line)
    if not m:
        return None
    has_q_prefix = m.group(1) is not None
    num = int(m.group(1) or m.group(2))
    rest = m.group(3).strip()

    if has_q_prefix:
        return num, rest

    if last_q_num is None:
        return (num, rest) if num == 1 else None

    if saw_option_in_current and num >= last_q_num + 1 and num <= last_q_num + 5:
        return num, rest

    prev_tail = " ".join(prev_lines[-2:]).lower() if prev_lines else ""
    if num <= 6 and (
        prev_tail.endswith(":")
        or "consider the following" in prev_tail
        or "statements" in prev_tail
        or "pairs" in prev_tail
    ) and not saw_option_in_current:
        return None

    if num == last_q_num + 1:
        return num, rest
    if num > last_q_num and num <= last_q_num + 3 and len(prev_lines) >= 2:
        return num, rest

    return None


def _parse_nbe_subjective_lines(
    lines: list[str],
    exam_name: str,
    year: Optional[int],
    subject: str,
) -> list[dict[str, Any]]:
    """
    Parses NBE / medical board subjective papers where each `Question Number : N` contains
    sub-questions `a) ... [5]`, `b) ... [5]`, `c) ... [5]` covering distinct chapters/topics.
    Prepends any shared clinical vignette / intro stem onto every sub-part (`1a`, `1b`, ...).
    """
    raw_groups: list[tuple[str, str, list[str]]] = []
    cur_q_num: Optional[str] = None
    cur_ext_id: str = ""
    cur_lines: list[str] = []
    in_meta_block = False

    for ln in lines:
        qm = NBE_Q_NUM_RE.search(ln)
        if qm:
            if cur_q_num is not None and cur_lines:
                raw_groups.append((cur_q_num, cur_ext_id, cur_lines))
            cur_q_num = qm.group(1)
            idm = NBE_Q_ID_RE.search(ln)
            cur_ext_id = idm.group(1) if idm else ""
            cur_lines = []
            in_meta_block = True
            continue

        if cur_q_num is None:
            continue

        if in_meta_block:
            if not cur_ext_id:
                idm = NBE_Q_ID_RE.search(ln)
                if idm:
                    cur_ext_id = idm.group(1)
            if NBE_META_LINE_RE.match(ln) or re.match(r"^(?:Correct\s*Marks|Minimum\s*Instruction|Subjective\s*:)", ln, re.IGNORECASE):
                continue
            if ln.lower().startswith("dnb ") and len(ln) < 60:
                continue
            in_meta_block = False

        if NBE_META_LINE_RE.match(ln):
            continue
        cur_lines.append(ln)

    if cur_q_num is not None and cur_lines:
        raw_groups.append((cur_q_num, cur_ext_id, cur_lines))

    parsed_out: list[dict[str, Any]] = []
    for q_num, ext_id, q_body_lines in raw_groups:
        shared_preamble_lines: list[str] = []
        subparts: list[tuple[str, list[str]]] = []
        cur_sub_label = ""
        cur_sub_lines: list[str] = []

        for ln in q_body_lines:
            sm = SUBPART_START_RE.match(ln)
            if sm:
                if cur_sub_lines:
                    subparts.append((cur_sub_label, cur_sub_lines))
                cur_sub_label = sm.group(2).lower()
                cur_sub_lines = [sm.group(3).strip()]
            else:
                if cur_sub_label:
                    cur_sub_lines.append(ln)
                else:
                    # Strip leading question number on preamble like "2. A 38-year-old woman..."
                    cleaned_pre = re.sub(r"^\s*\d{1,3}\s*[\.\)]\s+", "", ln).strip()
                    if cleaned_pre:
                        shared_preamble_lines.append(cleaned_pre)

        if cur_sub_lines:
            subparts.append((cur_sub_label, cur_sub_lines))

        valid_subs = [(lbl, ls) for lbl, ls in subparts if lbl and sum(len(x) for x in ls) >= 5]
        preamble_txt = re.sub(r"\s+", " ", " ".join(shared_preamble_lines)).strip()

        if len(valid_subs) >= 1:
            for lbl, ls in valid_subs:
                sub_qnum = f"{q_num}{lbl}"
                body_txt = re.sub(r"\s+", " ", " ".join(ls)).strip()
                combined_txt = f"{preamble_txt} — {body_txt}" if preamble_txt else body_txt
                parsed_out.append(
                    parse_question_block(
                        raw_text=combined_txt,
                        question_num=sub_qnum,
                        year=year,
                        exam_name=exam_name,
                        subject=subject,
                        external_id=f"{ext_id}{lbl}" if ext_id else "",
                        force_subjective=True,
                    )
                )
        else:
            full_body = preamble_txt or re.sub(r"\s+", " ", " ".join(q_body_lines)).strip()
            if full_body:
                parsed_out.append(
                    parse_question_block(
                        raw_text=full_body,
                        question_num=q_num,
                        year=year,
                        exam_name=exam_name,
                        subject=subject,
                        external_id=ext_id,
                        force_subjective=True,
                    )
                )

    return parsed_out


COMPENDIUM_CHAPTER_RE = re.compile(r"^\s*(\d{1,2})\.\s+(.+?)\s*\(\s*\d+\s+questions?\s*\)\s*$", re.IGNORECASE)
COMPENDIUM_TOPIC_RE = re.compile(r"^\s*(\d{1,2}\.\d{1,2})\s+(.+?)\s*\(\s*\d+\s+papers?\s*\)\s*$", re.IGNORECASE)
COMPENDIUM_SOURCE_TAG_RE = re.compile(
    r"(?:\s*(?:—|--)\s*|\s+-\s+)((?:DNB|KUHS|TNMGR|NBE|MUHS|RGUHS|AIIMS)\b[^\n]*)$",
    re.IGNORECASE,
)
COMPENDIUM_ITEM_START_RE = re.compile(r"^\s*(\d{1,3})\.\s+(.+)$")
COMPENDIUM_PREFIX_MARKS_RE = re.compile(
    r"^\s*(?:Long\s+essay|Short\s+essay|Essay|Short\s+notes?)?\s*(\[\s*\d+\s*marks?\s*\])\s*",
    re.IGNORECASE,
)


def _extract_compendium_source_meta(text: str, default_exam: str, default_year: Optional[int]) -> tuple[str, str, Optional[int], str]:
    """Extracts inline exam/year/paper tag (e.g. '— DNB Jun 2025 P-IV') and repeat count cleanly."""
    clean = re.sub(r"\s+", " ", text).strip()
    repeat_badge = ""
    # Strip trailing [2×] / [3x] repeat marker if appended after source tag
    rep_m = re.search(r"\[\s*(\d+)\s*[×x]\s*\]\s*$", clean, re.IGNORECASE)
    if rep_m:
        repeat_badge = f"{rep_m.group(1)}x"
        clean = clean[: rep_m.start()].strip()

    tag_str = ""
    exam = default_exam
    year = default_year
    m = COMPENDIUM_SOURCE_TAG_RE.search(clean)
    if m:
        tag_str = m.group(1).strip()
        clean = clean[: m.start()].strip()
        rep_m2 = re.search(r"\[\s*(\d+)\s*[×x]\s*\]\s*$", clean, re.IGNORECASE)
        if rep_m2:
            clean = clean[: rep_m2.start()].strip()
        ex_m = re.search(r"\b(DNB|KUHS|TNMGR|NBE|MUHS|RGUHS|AIIMS)\b", tag_str, re.IGNORECASE)
        if ex_m:
            exam = ex_m.group(1).upper()
        yr_m = YEAR_RE.search(tag_str)
        if yr_m:
            year = int(yr_m.group(1))
    return clean, exam, year, tag_str or repeat_badge


def _parse_compendium_bank_lines(
    lines: list[str],
    default_exam: str = "",
    default_year: Optional[int] = None,
) -> list[dict[str, Any]]:
    """
    Parses chapter/topic organized medical PYQ compendium PDFs (e.g. MD/DNB Emergency Medicine Question Bank)
    where question numbering resets within each numbered topic (`1.1`, `1.2`, ..., `23.x`) and items carry
    inline paper citations (`— DNB Jun 2025 P-IV`, `— KUHS May 2021 P-I`).
    """
    current_chapter = ""
    current_topic = ""
    seen_topic_or_chapter = False
    skip_until_topic = False

    raw_items: list[tuple[str, str, list[str]]] = []  # (q_num, subject, lines)
    cur_num: Optional[int] = None
    cur_buf: list[str] = []
    last_had_tag = False

    def _flush_item() -> None:
        nonlocal cur_num, cur_buf, last_had_tag
        if cur_num is not None and cur_buf:
            subj = current_topic or current_chapter
            raw_items.append((str(cur_num), subj, cur_buf))
        cur_num = None
        cur_buf = []
        last_had_tag = False

    for ln in lines:
        s = ln.strip()
        if not s:
            continue

        chap_m = COMPENDIUM_CHAPTER_RE.match(s)
        if chap_m:
            _flush_item()
            current_chapter = chap_m.group(2).strip()
            current_topic = ""
            seen_topic_or_chapter = True
            skip_until_topic = False
            continue

        top_m = COMPENDIUM_TOPIC_RE.match(s)
        if top_m:
            _flush_item()
            current_topic = top_m.group(2).strip()
            seen_topic_or_chapter = True
            skip_until_topic = False
            continue

        if re.match(r"^(?:Most-asked\s+topics|Appendix\b|Index\b|ALSO\s+FROM\s+PARAS|Medicine\s+at\s+Your\s+Fingertips|Gireesh\s+Kumar|Order\s+online|MD\s*/\s*DNB\s+Emergency\s+Medicine\s+—|Free\s+download\s+and\s+more)", s, re.IGNORECASE):
            _flush_item()
            if re.match(r"^(?:Most-asked\s+topics|Appendix\b|Index\b)", s, re.IGNORECASE):
                skip_until_topic = True
            continue

        if not seen_topic_or_chapter or skip_until_topic:
            continue
        if s.startswith(("★", "▪", "•")) or re.match(r"^More\s+free\s+study\s+material", s, re.IGNORECASE):
            continue

        # Continuation lines for a source tag like "P-" on previous line + "IV" on next line
        if cur_buf and cur_buf[-1].rstrip().endswith("-") and re.fullmatch(r"(?:I|II|III|IV|V|1|2|3|4)", s):
            cur_buf[-1] = cur_buf[-1].rstrip() + s
            last_had_tag = bool(COMPENDIUM_SOURCE_TAG_RE.search(" ".join(cur_buf)))
            continue

        im = COMPENDIUM_ITEM_START_RE.match(s)
        if im:
            num = int(im.group(1))
            rest = im.group(2).strip()
            is_next_seq = (cur_num is None and num == 1) or (cur_num is not None and num == cur_num + 1)
            is_after_finished_item = cur_num is not None and last_had_tag and num >= cur_num + 1 and num <= cur_num + 3
            if is_next_seq or is_after_finished_item:
                _flush_item()
                cur_num = num
                cur_buf = [rest]
                last_had_tag = bool(COMPENDIUM_SOURCE_TAG_RE.search(rest))
                continue

        if cur_num is not None:
            cur_buf.append(s)
            if COMPENDIUM_SOURCE_TAG_RE.search(s):
                last_had_tag = True

    _flush_item()

    parsed_out: list[dict[str, Any]] = []
    # Match inline sub-questions "a) ... b) ... c) ..." when not MCQ "(a) ... (b)"
    inline_sub_re = re.compile(r"(?:^|\s)([a-e])\)\s+")
    for seq_idx, (q_num, subj, buf) in enumerate(raw_items, start=1):
        joined = re.sub(r"\s+", " ", " ".join(buf)).strip()
        # Extract source tag cleanly before parsing marks/subparts
        body_clean, exam, yr, tag_info = _extract_compendium_source_meta(joined, default_exam, default_year)
        # Move prefix marks like "Essay [20 marks] Stem" cleanly so _extract_marks & stem both stay tidy
        pref_m = COMPENDIUM_PREFIX_MARKS_RE.match(body_clean)
        prefix_marks_tag = ""
        if pref_m:
            prefix_marks_tag = pref_m.group(1)
            body_clean = body_clean[pref_m.end():].strip()

        sub_matches = list(inline_sub_re.finditer(body_clean))
        sub_letters = [m.group(1).lower() for m in sub_matches]
        has_multi_sub = len(sub_matches) >= 2 and "a" in sub_letters and "b" in sub_letters

        if has_multi_sub:
            first_idx = sub_letters.index("a")
            preamble = body_clean[: sub_matches[first_idx].start()].strip(" :-")
            # Collect valid sequential parts starting from 'a'
            part_tuples: list[tuple[str, str]] = []
            for idx_m in range(first_idx, len(sub_matches)):
                start_pos = sub_matches[idx_m].end()
                end_pos = sub_matches[idx_m + 1].start() if idx_m + 1 < len(sub_matches) else len(body_clean)
                part_body = body_clean[start_pos:end_pos].strip()
                if part_body:
                    part_tuples.append((sub_letters[idx_m], part_body))

            for lbl, p_body in part_tuples:
                full_p = f"{preamble} — {p_body}" if preamble else p_body
                if prefix_marks_tag and not MARKS_TAG_RE.search(full_p):
                    full_p = f"{full_p} {prefix_marks_tag}"
                parsed_out.append(
                    parse_question_block(
                        raw_text=full_p,
                        question_num=f"{seq_idx}{lbl}",
                        year=yr,
                        exam_name=exam,
                        subject=subj,
                        external_id=tag_info,
                        force_subjective=True,
                    )
                )
        else:
            # Strip standalone single leading "a) " / "b) " tag preserved from partial splits
            single_clean = re.sub(r"^\s*[a-e]\)\s+", "", body_clean).strip()
            if prefix_marks_tag and not MARKS_TAG_RE.search(single_clean):
                single_clean = f"{single_clean} {prefix_marks_tag}"
            if len(single_clean) >= 8:
                parsed_out.append(
                    parse_question_block(
                        raw_text=single_clean,
                        question_num=str(seq_idx),
                        year=yr,
                        exam_name=exam,
                        subject=subj,
                        external_id=tag_info,
                        force_subjective=True,
                    )
                )

    return parsed_out


def scan_pyq_pdf(
    pdf_path: Path,
    db: Database,
    subject: str = "",
    skip_duplicate_hash: bool = True,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    pdf_path = Path(pdf_path).resolve()
    file_hash = compute_file_hash(pdf_path)
    existing = db.get_pyq_paper_by_path(str(pdf_path))
    if existing and existing["file_hash"] == file_hash and existing["status"] == "ready":
        return {"paper_id": existing["id"], "status": "skipped_unchanged", "filename": pdf_path.name}

    if skip_duplicate_hash:
        dup = db.get_pyq_paper_by_hash(file_hash)
        if dup and dup["file_path"] != str(pdf_path):
            return {
                "paper_id": dup["id"],
                "status": "skipped_duplicate",
                "filename": pdf_path.name,
                "duplicate_of": dup["filename"],
            }

    lines = _extract_ordered_lines_from_pdf(pdf_path, progress_cb=progress_cb)
    header_sample = "\n".join(lines[:60])
    exam_name, year = infer_exam_and_year(header_sample, pdf_path.name, str(pdf_path))
    if year is None:
        try:
            d_meta = pymupdf.open(str(pdf_path))
            cdate = str((d_meta.metadata or {}).get("creationDate") or "")
            d_meta.close()
            ym = re.search(r"(?:D:)?(19[89]\d|20[0-3]\d)", cdate)
            if ym:
                year = int(ym.group(1))
        except Exception:
            pass

    # Infer subject from NBE Subject Name if not provided via folder
    if not subject:
        sm = NBE_PAPER_NAME_RE.search(header_sample)
        if sm:
            cand_s = sm.group(1).strip()
            if cand_s and len(cand_s) < 80:
                subject = cand_s

    paper_id = db.upsert_pyq_paper(
        filename=pdf_path.name,
        file_path=str(pdf_path),
        file_hash=file_hash,
        exam_name=exam_name,
        year=year,
        paper_name=_infer_paper_label(pdf_path.name, header_sample),
    )

    full_joined = "\n".join(lines)
    is_nbe_subjective = bool(NBE_Q_NUM_RE.search(full_joined) and NBE_SUBJECTIVE_RE.search(full_joined))
    compendium_topics = sum(1 for ln in lines[:1200] if COMPENDIUM_TOPIC_RE.match(ln.strip()))
    compendium_chapters = sum(1 for ln in lines[:1200] if COMPENDIUM_CHAPTER_RE.match(ln.strip()))
    has_source_tags = any(COMPENDIUM_SOURCE_TAG_RE.search(ln) for ln in lines[:500])
    is_compendium = (compendium_topics >= 2 or compendium_chapters >= 2) and has_source_tags

    if is_nbe_subjective:
        parsed_questions = _parse_nbe_subjective_lines(lines, exam_name=exam_name, year=year, subject=subject)
    elif is_compendium:
        parsed_questions = _parse_compendium_bank_lines(lines, default_exam=exam_name, default_year=year)
    else:
        q_lines, ans_map = _split_answer_key_section(lines)
        segments: list[tuple[str, list[str]]] = []
        cur_num: Optional[int] = None
        cur_buf: list[str] = []
        saw_option = False

        for ln in q_lines:
            # Handle NBE MCQ papers where Question Number : N wraps MCQs
            nbe_m = NBE_Q_NUM_RE.search(ln)
            if nbe_m:
                if cur_buf:
                    segments.append((str(cur_num or len(segments) + 1), cur_buf))
                cur_num = int(nbe_m.group(1))
                cur_buf = []
                saw_option = False
                continue
            if NBE_META_LINE_RE.match(ln):
                continue

            start = _is_outer_question_start(ln, cur_buf, cur_num, saw_option)
            if start is not None:
                if cur_buf:
                    segments.append((str(cur_num or len(segments) + 1), cur_buf))
                cur_num, _ = start
                cur_buf = [ln]
                saw_option = False
            else:
                if cur_buf:
                    cur_buf.append(ln)
                    if OPTION_LINE_RE.match(ln) or len(list(INLINE_OPTIONS_RE.finditer(ln))) >= 2:
                        saw_option = True

        if cur_buf:
            segments.append((str(cur_num or len(segments) + 1), cur_buf))
        if not segments and q_lines:
            segments.append(("1", q_lines))

        parsed_questions = []
        for q_num, seg_lines in segments:
            raw_q = "\n".join(seg_lines)
            if len(raw_q.strip()) < 15:
                continue
            # Detect subjective short-note block even without NBE header (e.g. marks tags [5] and no 4 options)
            has_marks = bool(MARKS_TAG_RE.search(raw_q))
            parsed = parse_question_block(
                raw_text=raw_q,
                question_num=q_num,
                year=year,
                exam_name=exam_name,
                subject=subject,
                force_subjective=has_marks and len(re.findall(r"(?:^|\s)\([a-dA-D]\)", raw_q)) < 3,
            )
            if not parsed["correct_answer"] and q_num in ans_map:
                parsed["correct_answer"] = ans_map[q_num]
            parsed_questions.append(parsed)

    q_ids = db.insert_questions(paper_id, parsed_questions)
    ensure_question_embeddings(db)
    return {
        "paper_id": paper_id,
        "status": "ready",
        "filename": pdf_path.name,
        "exam_name": exam_name,
        "year": year,
        "questions_extracted": len(q_ids),
    }


def extract_text_from_question_image(image_path: Path) -> str:
    """Runs OCR on an uploaded/cropped question screenshot and orders text cleanly."""
    from PIL import Image

    with Image.open(image_path) as im:
        w, h = im.size
    ocr_lines, _ = get_ocr_engine().recognize_image(image_path, w, h)
    sorted_lines = sorted(ocr_lines, key=lambda l: (round(l.y0, 2), l.x0))
    return "\n".join(l.text for l in sorted_lines if l.text.strip())
