from __future__ import annotations

import gzip
import hashlib
import json

import os
import sys
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.brain.frequency import compute_repeat_clusters, find_similar_pyqs
from app.brain.tracer import SourceTracer
from app.ingestion.pdf_scanner import scan_book_pdf
from app.ingestion.pyq_scanner import extract_text_from_question_image, scan_pyq_pdf
from app.storage.db import Database
from fake_ai import FakeAI, find


@pytest.fixture(autouse=True)
def _isolate_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests isolated from developer `.env` secrets or live HF dataset variables."""
    from app import config as cfg

    monkeypatch.setattr(cfg, "ENV_PATH", tmp_path / ".nonexistent.env")
    for var in (
        "SHARE_PASSCODE",
        "ADMIN_SECRET",
        "AUTH_COOKIE_SECRET",
        "REQUIRE_LOCAL_PASSCODE",
        "HF_DATASET_REPO",
        "HF_TOKEN",
        "LOW_MEMORY_MODE",
    ):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(cfg, "LOW_MEMORY_MODE", False)


def _make_sample_book_pdf(out_path: Path) -> Path:
    """Builds a 5-page realistic textbook PDF: preface + TOC chapters + 2-col page + scanned image page."""
    doc = pymupdf.open()

    # Page 1: Preface (offset test: PDF p.1-2 are front matter, PDF p.3 == Book p.1)
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((72, 100), "PREFACE", fontsize=18)
    p1.insert_text((72, 140), "This reference manual covers Constitutional Law, Macroeconomics, and Plant Biology.", fontsize=11)

    # Page 2: Blankish intro
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((72, 100), "HOW TO USE THIS BOOK", fontsize=16)
    p2.insert_text((72, 140), "Read each chapter carefully along with past examination papers.", fontsize=11)

    # Page 3 (Book Page 1): Chapter 1 - Constitutional Remedies
    p3 = doc.new_page(width=595, height=842)
    p3.insert_text((72, 36), "Reference Study Compendium", fontsize=9)
    p3.insert_text((72, 95), "Chapter 1: Fundamental Rights and Remedies", fontsize=16)
    body3 = (
        "Article 32 of the Constitution confers the right to constitutional remedies for the enforcement "
        "of fundamental rights of an aggrieved citizen. Dr. B.R. Ambedkar described Article 32 as the "
        "very heart and soul of the Constitution because rights without remedies are meaningless. "
        "The Supreme Court has the power to issue writs including habeas corpus, mandamus, prohibition, "
        "quo warranto, and certiorari under Article 32. Parliament can also empower any other court to "
        "issue these writs without prejudice to the Supreme Court's jurisdiction."
    )
    p3.insert_textbox(pymupdf.Rect(72, 130, 520, 400), body3, fontsize=11)
    p3.insert_text((290, 810), "1", fontsize=10)

    # Page 4 (Book Page 2): Chapter 2 - Monetary Policy (Two-column layout!)
    p4 = doc.new_page(width=595, height=842)
    p4.insert_text((72, 36), "Reference Study Compendium", fontsize=9)
    p4.insert_text((72, 95), "Chapter 2: Monetary Policy and Banking", fontsize=16)
    col_left = (
        "The Reserve Bank of India acts as the central monetary authority. When domestic inflation rises "
        "above the target band, the Monetary Policy Committee increases the policy repo rate to absorb "
        "excess liquidity from the banking system and cool aggregate demand."
    )
    col_right = (
        "Conversely, during an economic slowdown, the central bank lowers the repo rate and reduces the "
        "Cash Reserve Ratio (CRR) to inject liquidity into commercial banks and stimulate credit growth."
    )
    p4.insert_textbox(pymupdf.Rect(55, 135, 280, 380), col_left, fontsize=11)
    p4.insert_textbox(pymupdf.Rect(315, 135, 540, 380), col_right, fontsize=11)
    p4.insert_text((290, 810), "2", fontsize=10)

    # Page 5 (Book Page 3): Pure Scanned Image Page (zero native text!) about Photosynthesis
    img = Image.new("RGB", (1190, 1684), "white")
    draw = ImageDraw.Draw(img)
    try:
        font_h = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
        font_b = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    except Exception:
        font_h = ImageFont.load_default()
        font_b = ImageFont.load_default()
    draw.text((110, 140), "Chapter 3: Plant Photosynthesis", fill="black", font=font_h)
    draw.text((110, 230), "Photosynthesis takes place inside chloroplasts of green leaves.", fill="black", font=font_b)
    draw.text((110, 280), "Light-dependent reactions occur in the thylakoid membranes where", fill="black", font=font_b)
    draw.text((110, 330), "chlorophyll splits water molecules to release oxygen and form ATP.", fill="black", font=font_b)
    draw.text((110, 380), "The Calvin cycle occurs in the stroma to fix carbon dioxide.", fill="black", font=font_b)
    draw.text((580, 1580), "3", fill="black", font=font_b)

    img_tmp = out_path.parent / "scanned_page5.png"
    img.save(str(img_tmp))
    p5 = doc.new_page(width=595, height=842)
    p5.insert_image(pymupdf.Rect(0, 0, 595, 842), filename=str(img_tmp))

    doc.set_toc(
        [
            [1, "Chapter 1: Fundamental Rights and Remedies", 3],
            [1, "Chapter 2: Monetary Policy and Banking", 4],
            [1, "Chapter 3: Plant Photosynthesis", 5],
        ]
    )
    doc.save(str(out_path))
    doc.close()
    img_tmp.unlink(missing_ok=True)
    return out_path


def _make_pyq_pdf(out_path: Path, text: str) -> Path:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_textbox(pymupdf.Rect(55, 60, 540, 780), text, fontsize=11)
    doc.save(str(out_path))
    doc.close()
    return out_path


def test_full_scan_trace_and_repeat_pipeline(tmp_path: Path):
    db = Database(tmp_path / "test.db")
    book_pdf = _make_sample_book_pdf(tmp_path / "Sample_Compendium.pdf")

    book_res = scan_book_pdf(book_pdf, db, subject="General Studies")
    assert book_res["status"] == "ready"
    assert book_res["total_pages"] == 5
    assert book_res["ocr_pages"] == 1  # Page 5 was pure scanned image!
    assert book_res["page_offset"] == -2  # PDF p.3 == Book p.1
    assert book_res["chunks"] >= 4

    # Check printed page mapping in DB
    pg3 = db.get_page(book_res["book_id"], 3)
    assert pg3 is not None and pg3["printed_page"] == "1"

    pyq_2020_txt = """UPSC Prelims 2020
1. Which Article of the Constitution was described by Dr. B.R. Ambedkar as the heart and soul of the Constitution?
(a) Article 14
(b) Article 21
(c) Article 32
(d) Article 44

2. Consider the following statements:
1. Under Article 32, the Supreme Court can issue writs such as habeas corpus and mandamus.
2. During high inflation, the Reserve Bank of India increases the repo rate to absorb excess liquidity.
Which of the statements given above is/are correct?
(a) 1 only
(b) 2 only
(c) Both 1 and 2
(d) Neither 1 nor 2

3. Where do light-dependent reactions of photosynthesis occur inside chloroplasts to split water molecules?
(a) Stroma
(b) Thylakoid membranes
(c) Cytoplasm
(d) Golgi apparatus

4. What is the exact distance in kilometers between Mars and Jupiter's moon Europa on January 5, 1990?
(a) 10 million km
(b) 500 million km
(c) 700 million km
(d) 900 million km

Answer Key
1. (c)
2. (c)
3. (b)
4. (b)
"""
    pyq_2023_txt = """UPSC Prelims 2023
1. Why did Dr. B.R. Ambedkar call Article 32 the heart and soul of the Indian Constitution?
(a) It provides emergency powers
(b) It guarantees constitutional remedies to enforce fundamental rights
(c) It defines directive principles
(d) It establishes village panchayats
"""
    p2020 = _make_pyq_pdf(tmp_path / "UPSC_2020.pdf", pyq_2020_txt)
    p2023 = _make_pyq_pdf(tmp_path / "UPSC_2023.pdf", pyq_2023_txt)

    r2020 = scan_pyq_pdf(p2020, db)
    r2023 = scan_pyq_pdf(p2023, db)
    assert r2020["questions_extracted"] == 4
    assert r2023["questions_extracted"] == 1

    questions = db.list_questions()
    q_by_key = {(q["year"], q["question_num"]): q for q in questions}
    assert q_by_key[(2020, "1")]["correct_answer"] == "C"
    assert q_by_key[(2020, "2")]["question_type"] == "multi_statement"
    assert len(q_by_key[(2020, "2")]["statements"]) == 2

    tracer = SourceTracer(db)
    for q in questions:
        tracer.trace_question(q, save_to_db=True)

    # Verify Q1 (2020) mapped to Chapter 1 (PDF p.3, Book p.1) with highlight boxes
    m1 = db.get_question_mappings(q_by_key[(2020, "1")]["id"])
    assert m1[0]["pdf_page"] == 3
    assert m1[0]["printed_page"] == "1"
    assert m1[0]["match_type"] in {"direct_verbatim", "paraphrased"}
    assert len(m1[0]["highlight_boxes"]) >= 1

    # Verify Q2 (2020) multi-statement split caught both PDF p.3 (Art 32) and PDF p.4 (Repo rate)!
    m2 = db.get_question_mappings(q_by_key[(2020, "2")]["id"])
    pages_hit = {m["pdf_page"] for m in m2}
    part_pages = {p["pdf_page"] for p in m2[0]["part_breakdown"]}
    assert 3 in (pages_hit | part_pages) and 4 in (pages_hit | part_pages)

    # Verify Q3 (2020) matched the SCANNED OCR page (PDF p.5, Book p.3) with highlight boxes!
    m3 = db.get_question_mappings(q_by_key[(2020, "3")]["id"])
    assert m3[0]["pdf_page"] == 5
    assert m3[0]["match_type"] != "not_found"
    assert len(m3[0]["highlight_boxes"]) >= 1

    # Verify Q4 (2020) out-of-scope rejected as not_found
    m4 = db.get_question_mappings(q_by_key[(2020, "4")]["id"])
    assert m4[0]["match_type"] == "not_found"

    # Verify Repeat Question Intelligence: Q1 (2020) and Q1 (2023) detected as repeats!
    freq = find_similar_pyqs(q_by_key[(2023, "1")], db, exclude_question_id=q_by_key[(2023, "1")]["id"])
    assert freq["total_occurrences"] >= 2
    assert any(m["question_id"] == q_by_key[(2020, "1")]["id"] for m in freq["matches"])

    clusters = compute_repeat_clusters(db)
    assert len(clusters["clusters"]) >= 1
    assert clusters["repeat_counts"][q_by_key[(2023, "1")]["id"]] >= 2

    # Verify Question Screenshot OCR extraction
    q_img_path = tmp_path / "q_crop.png"
    q_img = Image.new("RGB", (900, 180), "white")
    qd = ImageDraw.Draw(q_img)
    try:
        qf = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    except Exception:
        qf = ImageFont.load_default()
    qd.text((30, 50), "Which rate does the central bank raise to curb inflation?", fill="black", font=qf)
    q_img.save(str(q_img_path))
    ocr_q_text = extract_text_from_question_image(q_img_path)
    assert "inflation" in ocr_q_text.lower()

    # Verify NBE/DNB Subjective Paper splitting + shared vignette prepending + marks + duplicate skip
    nbe_txt = """National Board of Examinations
Question Paper Name :
DNB Emergency Medicine Paper1
Creation Date :
2023-10-15 14:11:51

Question Number : 1 Question Id : 999111 Question Type : SUBJECTIVE Consider As Subjective : Yes
1. a) Discuss Article 32 and writ jurisdiction of the Supreme Court. [2+5]
b) Explain light reactions in thylakoid membranes during photosynthesis. [3]

Question Number : 2 Question Id : 999112 Question Type : SUBJECTIVE Consider As Subjective : Yes
2. A patient presents with acute chest pain and elevated inflammatory markers after a high-inflation crisis:
a) Explain how the Reserve Bank of India raises the repo rate during inflation. [5]
b) Discuss liquidity cooling by the Monetary Policy Committee. [5]
"""
    import shutil
    nbe_pdf = _make_pyq_pdf(tmp_path / "DNB_Subjective_Test.pdf", nbe_txt)
    nbe_dup = tmp_path / "DNB_Subjective_Test_copy.pdf"
    shutil.copyfile(nbe_pdf, nbe_dup)
    nbe_res = scan_pyq_pdf(nbe_pdf, db)
    dup_res = scan_pyq_pdf(nbe_dup, db)
    assert dup_res["status"] == "skipped_duplicate"
    assert nbe_res["questions_extracted"] == 4
    assert nbe_res["exam_name"] == "DNB"
    assert nbe_res["year"] == 2023
    nbe_qs = {q["question_num"]: q for q in db.list_questions(paper_id=nbe_res["paper_id"])}
    assert set(nbe_qs.keys()) == {"1a", "1b", "2a", "2b"}
    assert nbe_qs["1a"]["marks"] == 7.0 and nbe_qs["1a"]["marks_label"] == "2+5"
    assert "acute chest pain" in nbe_qs["2a"]["stem"]
    assert "acute chest pain" in nbe_qs["2b"]["stem"]
    for qnum, nq in nbe_qs.items():
        m = tracer.trace_question(nq, save_to_db=True)
        if qnum == "1a":
            assert m[0]["pdf_page"] == 3
        elif qnum == "1b":
            assert m[0]["pdf_page"] == 5
        else:
            assert m[0]["pdf_page"] == 4


def test_question_list_is_kept_until_something_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import app.main as app_main

    test_db = Database(tmp_path / "list.db")
    monkeypatch.setattr(app_main, "db", test_db)
    made = []
    real = app_main.compute_repeat_clusters
    monkeypatch.setattr(app_main, "compute_repeat_clusters", lambda d: made.append(1) or real(d))
    ask = lambda text: {"question_num": "1", "raw_text": text, "stem": text}  # noqa: E731
    qid = test_db.insert_questions(None, [ask("Management of cardiogenic shock")])[0]
    client = TestClient(app_main.app)

    first = client.get("/api/questions?limit=5000")
    again = client.get("/api/questions")
    assert first.json() == again.json() and first.json()[0]["id"] == qid
    assert first.json()[0]["repeat_count"] == 1 and first.json()[0]["domains"]
    assert len(made) == 1, "the comparison must not be repeated for every visit"
    assert client.get("/api/questions", headers={"accept-encoding": "identity"}).json() == first.json()
    assert first.json() == client.get("/api/questions?limit=4999").json(), "kept and fresh lists must agree"
    same = client.get("/api/questions", headers={"if-none-match": first.headers["etag"]})
    assert same.status_code == 304 and not same.content

    test_db.upsert_question_ai_note(qid, {"summary": "Written", "sections": []})
    assert client.get("/api/questions").json()[0]["has_ai_note"] == 1
    test_db.insert_questions(None, [ask("Causes of hypoglycaemia")])
    changed = client.get("/api/questions", headers={"if-none-match": first.headers["etag"]})
    assert changed.status_code == 200 and len(changed.json()) == 2


def test_fastapi_endpoints_smoke(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import app.main as app_main

    test_db = Database(tmp_path / "api_test.db")
    test_tracer = SourceTracer(test_db)
    monkeypatch.setattr(app_main, "db", test_db)
    monkeypatch.setattr(app_main, "tracer", test_tracer)
    monkeypatch.setattr(app_main, "CROPS_DIR", tmp_path / "crops")
    (tmp_path / "crops").mkdir(parents=True, exist_ok=True)

    book_pdf = _make_sample_book_pdf(tmp_path / "Api_Book.pdf")
    b_res = scan_book_pdf(book_pdf, test_db)
    pyq_pdf = _make_pyq_pdf(
        tmp_path / "GATE_2022.pdf",
        "1. Which authority raises the policy repo rate to absorb excess liquidity during inflation?\n"
        "(a) SEBI\n(b) Reserve Bank of India\n(c) NABARD\n(d) Finance Commission\n",
    )
    scan_pyq_pdf(pyq_pdf, test_db)

    client = TestClient(app_main.app)
    assert client.get("/api/health").json()["ok"] is True
    page = client.get("/").text
    assert "Golden Hour" in page
    assert 'id="bootNote"' in page, "the loader writes its messages here"
    # Browsers keep these files on the live site, so each address must carry a mark of the file's content
    for name in ("app.js", "summaries.js", "viva.js", "styles.css", "summaries.css", "viva.css"):
        mark = hashlib.sha256((app_main.FRONTEND_DIR / name).read_bytes()).hexdigest()[:10]
        assert f"/static/{name}?v={mark}" in page
    assert "cache-control" not in client.get("/static/app.js?v=1").headers
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", True)
    assert "immutable" in client.get("/static/app.js?v=1").headers["cache-control"]
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", False)

    # Trace all via endpoint / direct
    qs = client.get("/api/questions").json()
    assert len(qs) == 1
    qid = qs[0]["id"]

    traced = client.post(f"/api/questions/{qid}/trace").json()
    assert traced["mappings"][0]["pdf_page"] == 4
    assert traced["mappings"][0]["id"] > 0
    assert "intel" in traced and len(traced["intel"]["subtasks"]) >= 1
    assert len(traced["intel"]["domains"]) >= 1

    # Verify mapping status endpoint
    mid = traced["mappings"][0]["id"]
    ver = client.patch(f"/api/mappings/{mid}/verify", json={"status": "confirmed"})
    assert ver.status_code == 200 and ver.json()["status"] == "confirmed"

    # Adhoc text trace + repeat check
    adhoc = client.post(
        "/api/trace/adhoc",
        json={"text": "Why does the central bank raise the repo rate when inflation increases?"},
    ).json()
    assert adhoc["mappings"][0]["pdf_page"] == 4
    assert adhoc["frequency"]["total_occurrences"] >= 1
    assert "intel" in adhoc

    # Heatmap, page drawer, PDF stream, static assets, and analytics endpoints
    hm = client.get(f"/api/books/{b_res['book_id']}/heatmap").json()
    assert len(hm["pages"]) >= 1
    pg = client.get(f"/api/books/{b_res['book_id']}/page/4").json()
    assert pg["pyq_summary"]["count"] == 1
    pdf_bytes = client.get(f"/api/books/{b_res['book_id']}/pdf")
    assert pdf_bytes.status_code == 200 and pdf_bytes.content.startswith(b"%PDF")
    img_bytes = client.get(f"/api/books/{b_res['book_id']}/page/4/render?dpi=140")
    assert img_bytes.status_code == 200 and img_bytes.content.startswith(b"\xff\xd8\xff")
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/vendor/pdfjs/pdf.min.mjs").status_code == 200
    analytics = client.get("/api/analytics").json()
    assert analytics["counts"]["books"] == 1
    assert analytics["counts"]["matched"] == 1
    assert len(analytics["domain_breakdown"]) >= 1


def test_ai_tutor_and_paraphrase_rescue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import json
    import app.main as app_main
    import app.brain.llm_verifier as llm_ver

    test_db = Database(tmp_path / "ai_test.db")
    test_tracer = SourceTracer(test_db)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gem-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(app_main, "db", test_db)
    monkeypatch.setattr(app_main, "tracer", test_tracer)

    book_pdf = _make_sample_book_pdf(tmp_path / "Ai_Book.pdf")
    scan_book_pdf(book_pdf, test_db)
    pyq_pdf = _make_pyq_pdf(
        tmp_path / "AI_PYQ.pdf",
        "1. Explain the mechanism of action of central bank liquidity tightening when prices rise.\n",
    )
    scan_pyq_pdf(pyq_pdf, test_db)

    qs = test_db.list_questions()
    qid = qs[0]["id"]
    test_tracer.trace_question(qs[0], save_to_db=True)

    client = TestClient(app_main.app)
    ai_stat = client.get("/api/ai/status")
    assert ai_stat.status_code == 200
    s_json = ai_stat.json()
    assert s_json["enabled"] is True
    assert s_json["primary_model"] == "gemini-2.5-flash"
    assert "api_key" not in json.dumps(s_json).lower()

    # Find chunk on PDF page 4 for grounded verification mock
    p4_chunks = [c for c in test_db.get_chunks_by_ids(list(range(1, 50))).values() if c["pdf_page"] == 4 and c["is_parent"] == 0]
    target_cid = p4_chunks[0]["id"]

    llm_calls = []

    def write(blocks: dict[str, str]) -> dict:
        sid = find(blocks, "repo rate")
        return {
            "opening": f"Central banks raise the policy repo rate to curb inflation [{sid}].",
            "sections": [{"heading": "Mechanism", "points": [f"**Repo rate** rise absorbs excess liquidity [{sid}]"]}],
        }

    # The first model is overloaded, so the next one in line must write the answer
    answer_ai = FakeAI(["Mechanism"], ["repo rate"], write, fail_models=("gemini-2.5-flash",))

    def fake_invoke_single(provider: str, model: str, prompt: str, settings, max_tokens: int = 1600):
        llm_calls.append((provider, model, prompt))
        if "Rewrite the core concept" in prompt:
            return "The Reserve Bank of India raises the policy repo rate during inflation to absorb excess liquidity."
        if "strict academic source attribution verifier" in prompt:
            return json.dumps(
                {
                    "found": True,
                    "primary_chunk_id": target_cid,
                    "match_type": "paraphrased",
                    "confidence": 0.91,
                    "verbatim_quote": "the Monetary Policy Committee increases the policy repo rate to absorb excess liquidity",
                    "explanation": "Explains how central bank rate hikes tighten liquidity during inflation.",
                }
            )
        return answer_ai(provider, model, prompt, settings, max_tokens)

    monkeypatch.setattr(llm_ver, "_invoke_single", fake_invoke_single)

    # Test 2-stage AI Deep Trace rescue
    deep = client.post(f"/api/questions/{qid}/ai-deep-trace")
    assert deep.status_code == 200
    d_json = deep.json()
    assert d_json["mappings"][0]["pdf_page"] == 4
    assert d_json["mappings"][0]["ai_enhanced"] == 1
    assert d_json["mappings"][0]["confidence"] >= 0.90

    # Test grounded Exam Answer generation with fallback + SQLite caching
    ans1 = client.post(f"/api/questions/{qid}/ai-answer")
    assert ans1.status_code == 200
    a_json = ans1.json()
    assert "Central banks" in a_json["summary"]
    assert a_json["model"] == "gemini-3.5-flash"
    assert 4 in [c["pdf_page"] for c in a_json["citations"]]

    calls_before_cache = len(llm_calls)
    ans2 = client.post(f"/api/questions/{qid}/ai-answer")
    assert ans2.status_code == 200
    assert len(llm_calls) == calls_before_cache  # Served from SQLite cache!


def test_multi_aspect_highlighting_and_complete_answer(tmp_path: Path, monkeypatch) -> None:
    """
    Verifies that multi-directive clinical stems ('clinical features, diagnosis and treatment')
    never highlight bare headings alone, merge column-separated highlight boxes for ALL aspects,
    and feed every requested aspect + adjacent pages into grounded AI exam answers.
    """
    from app.brain import llm_verifier as llm_ver
    from app.brain.ai_tutor import generate_exam_answer
    from app.brain.bbox_aligner import select_best_quote
    from app.brain.question_intel import enrich_question_intel
    from app.config import UserSettings

    # 1. Bare ALL-CAPS heading must never beat substantive sentences
    chunk_with_heading = (
        "CLINICAL FEATURES\n"
        "Patients with acute anaphylaxis typically present with urticaria, angioedema, bronchospasm, and hypotension.\n"
        "DIAGNOSIS"
    )
    quote = select_best_quote("clinical features and diagnosis of anaphylaxis", chunk_with_heading, ["anaphylaxis"], max_sentences=2)
    assert quote.upper() != "DIAGNOSIS"
    assert "urticaria" in quote.lower()

    # 2. Build 2-column multi-page PDF with Features + Diagnosis + Treatment across pages 1-2
    pdf_path = tmp_path / "anaphylaxis_textbook.pdf"
    doc = pymupdf.open()
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((45, 70), "ANAPHYLAXIS", fontsize=15)
    p1.insert_text((45, 110), "CLINICAL FEATURES", fontsize=11)
    p1.insert_textbox(
        pymupdf.Rect(45, 125, 275, 360),
        "Anaphylaxis presents with cutaneous hives, mucosal angioedema, inspiratory stridor, "
        "wheezing, and distributive shock within minutes of allergen exposure.",
        fontsize=10,
    )
    p1.insert_text((45, 390), "DIAGNOSIS", fontsize=11)
    p1.insert_textbox(
        pymupdf.Rect(45, 405, 275, 620),
        "Diagnosis of anaphylaxis is clinical based on acute onset involving skin or mucosal tissue "
        "plus respiratory compromise or reduced blood pressure. Serum tryptase levels can help confirm diagnosis.",
        fontsize=10,
    )
    p1.insert_text((310, 110), "TREATMENT", fontsize=11)
    p1.insert_textbox(
        pymupdf.Rect(310, 125, 550, 420),
        "Immediate management of anaphylaxis requires intramuscular epinephrine 0.3 to 0.5 mg "
        "injected into the anterolateral thigh, high-flow oxygen, and isotonic crystalloid fluid boluses.",
        fontsize=10,
    )

    p2 = doc.new_page(width=595, height=842)
    p2.insert_textbox(
        pymupdf.Rect(45, 90, 540, 320),
        "Adjunctive therapy for refractory anaphylaxis includes IV epinephrine infusion, H1 antihistamines, "
        "glucagon for beta-blocked patients, and systemic corticosteroids to reduce biphasic reactions.",
        fontsize=10,
    )
    doc.save(str(pdf_path))
    doc.close()

    db = Database(tmp_path / "multi_aspect.db")
    scan_book_pdf(pdf_path, db, subject="Emergency Medicine")
    qid = db.insert_questions(
        None,
        [
            {
                "question_num": "1a",
                "year": 2024,
                "exam_name": "DNB",
                "question_type": "subjective",
                "stem": "Describe clinical features, diagnosis and treatment of anaphylaxis in emergency department. [5]",
                "raw_text": "Describe clinical features, diagnosis and treatment of anaphylaxis in emergency department. [5]",
                "marks": 5.0,
                "marks_label": "5",
            }
        ],
    )[0]
    q = db.get_question(qid)
    tracer = SourceTracer(db)
    maps = tracer.trace_question(q, save_to_db=True)
    assert maps and maps[0]["match_type"] != "not_found"

    top = maps[0]
    labels = {pb["part_label"] for pb in top["part_breakdown"]}
    assert {"Clinical Features", "Diagnosis / Investigations", "Management / Treatment"}.issubset(labels)
    for pb in top["part_breakdown"]:
        assert pb.get("highlight_boxes"), f"Missing boxes for {pb['part_label']}"

    # Merged highlight boxes on page 1 must NEVER smear across left column & right column gutter!
    for box in top["highlight_boxes"]:
        spans_gutter = (box[0] < 0.44 and box[2] > 0.56)
        assert not spans_gutter, f"Highlight box smeared across columns: {box}"

    intel = enrich_question_intel(q, maps)
    assert all(st["covered"] is True for st in intel["subtasks"])
    assert all(len(st.get("hits", [])) >= 1 for st in intel["subtasks"])

    # The writer is given every asked part, and the treatment that carries on over the page
    def write(blocks: dict[str, str]) -> dict:
        first, second = find(blocks, "tryptase"), find(blocks, "glucagon")
        return {
            "opening": "",
            "sections": [
                {"heading": "Clinical features", "points": [f"**Skin:** hives and angioedema [{first}]"]},
                {"heading": "Diagnosis", "points": [f"**Clinical**, supported by serum tryptase [{first}]"]},
                {"heading": "Treatment", "points": [f"**IM epinephrine 0.3 to 0.5 mg** [{find(blocks, '0.5 mg')}]",
                                                    f"**Glucagon** if beta-blocked [{second}]"]},
            ],
        }

    parts = ["Clinical features", "Diagnosis", "Treatment"]
    fake = FakeAI(parts, ["anaphylaxis"], write)
    monkeypatch.setattr(llm_ver, "_invoke_single", fake)
    settings = UserSettings(gemini_api_key="test-key", groq_api_key="")
    note = generate_exam_answer(q, maps, db, settings)
    prompt = fake.prompts["write"][0]
    assert all(p in prompt for p in parts)
    assert "glucagon" in prompt.lower()
    assert "About 300 words" in prompt
    assert [sec["heading"] for sec in note["sections"]] == parts


def test_permanent_edits_and_sync_preservation(tmp_path: Path, monkeypatch) -> None:
    import json
    from app import main as main_mod
    from app.brain import llm_verifier as llm_ver
    from app.config import UserSettings

    pdf_path = tmp_path / "manual_edit_book.pdf"
    doc = pymupdf.open()
    p1 = doc.new_page(width=595, height=842)
    p1.insert_textbox(
        pymupdf.Rect(50, 90, 540, 260),
        "Acute severe hypoglycemia is treated immediately with IV 50% dextrose 25 to 50 mL or oral glucose if alert.",
        fontsize=11,
    )
    p2 = doc.new_page(width=595, height=842)
    p2.insert_textbox(
        pymupdf.Rect(50, 90, 540, 260),
        "Refractory hypoglycemia due to sulfonylurea toxicity requires octreotide 50 micrograms subcutaneously every 6 hours.",
        fontsize=11,
    )
    doc.save(str(pdf_path))
    doc.close()

    test_db = Database(tmp_path / "edits.db")
    scan_book_pdf(pdf_path, test_db, subject="Emergency Medicine")
    qid = test_db.insert_questions(
        None,
        [
            {
                "question_num": "5",
                "year": 2024,
                "exam_name": "DNB",
                "question_type": "subjective",
                "stem": "Explain treatment of hypoglycemia in the emergency department.",
                "raw_text": "Explain treatment of hypoglycemia in the emergency department.",
                "marks": 5.0,
                "marks_label": "5",
            }
        ],
    )[0]

    monkeypatch.setattr(main_mod, "db", test_db)
    monkeypatch.setattr(main_mod, "tracer", SourceTracer(test_db))
    main_mod._OPEN_DOCS.clear()
    main_mod._PAGE_CROP_CACHE.clear()

    def write(blocks: dict[str, str]) -> dict:
        sid = find(blocks, "dextrose")
        return {
            "opening": f"Dextrose first, then treat the cause [{sid}].",
            "sections": [{"heading": "Initial treatment", "points": [f"**IV 50% dextrose** 25 to 50 mL [{sid}]"]}],
            "recall": ["IV 50% dextrose first"],
        }

    monkeypatch.setattr(llm_ver, "_invoke_single", FakeAI(["Treatment"], ["hypoglycemia"], write))
    monkeypatch.setattr(UserSettings, "load", classmethod(lambda cls: UserSettings(gemini_api_key="test-key", groq_api_key="")))

    client = TestClient(main_mod.app)
    traced = client.post(f"/api/questions/{qid}/trace").json()
    mid = traced["mappings"][0]["id"]

    # Generate structured AI response from the book
    ans_res = client.post(f"/api/questions/{qid}/ai-answer")
    assert ans_res.status_code == 200
    ans_data = ans_res.json()
    assert "25 to 50 mL" in ans_data["sections"][0]["bullets"][0]
    assert ans_data["is_edited"] is False

    # Permanent manual edit on AI response
    edit_ai = client.patch(
        f"/api/questions/{qid}/ai-answer",
        json={
            "summary": "Custom permanent hypoglycemia protocol summary.",
            "sections": [{"heading": "Custom Protocol", "bullets": ["Start 10% dextrose infusion after bolus."]}],
            "pearls": ["Monitor glucose q1h."],
        },
    )
    assert edit_ai.status_code == 200
    edited_ai = edit_ai.json()
    assert edited_ai["is_edited"] is True
    assert edited_ai["summary"] == "Custom permanent hypoglycemia protocol summary."
    assert edited_ai["quick_revision"] == ["IV 50% dextrose first"]  # preserved across section edit

    # Permanent manual edit on Textbook Source moving quote to page 2
    edit_src = client.patch(
        f"/api/mappings/{mid}",
        json={
            "printed_page": "2",
            "matched_quote": "sulfonylurea toxicity requires octreotide 50 micrograms subcutaneously",
            "explanation": "Manually curated sulfonylurea protocol on page 2.",
        },
    )
    assert edit_src.status_code == 200
    updated_detail = edit_src.json()
    top_map = updated_detail["mappings"][0]
    assert top_map["pdf_page"] == 2
    assert top_map["user_edited"] is True
    assert top_map["verified_status"] == "confirmed"
    assert top_map["highlight_boxes"], "Highlight boxes must re-align on edited page"
    assert qid in test_db.get_user_edited_question_ids()

    # Re-open fresh DB instance to confirm true disk persistence
    reloaded_db = Database(tmp_path / "edits.db")
    reloaded_detail = client.get(f"/api/questions/{qid}").json()
    assert reloaded_detail["ai_note"]["summary"] == "Custom permanent hypoglycemia protocol summary."
    assert reloaded_detail["mappings"][0]["pdf_page"] == 2
    assert reloaded_db.get_question_ai_note(qid)["is_edited"] is True


def test_visual_extraction_crop_and_conditional_visibility(tmp_path: Path, monkeypatch) -> None:
    import io
    from app import main as main_mod
    from app.brain import llm_verifier as llm_ver
    from app.config import UserSettings

    pdf_path = tmp_path / "visuals_book.pdf"
    doc = pymupdf.open()

    # Page 1: Pure text topic (no figures/tables)
    p1 = doc.new_page(width=595, height=842)
    p1.insert_textbox(
        pymupdf.Rect(50, 90, 540, 300),
        "Cardiac tamponade causes Beck triad: hypotension, muffled heart sounds, and jugular venous distension.",
        fontsize=11,
    )

    # Page 2: Vector flowchart for Ventricular Fibrillation + on-topic table + unrelated off-topic table
    p2 = doc.new_page(width=595, height=842)
    p2.insert_textbox(
        pymupdf.Rect(45, 50, 540, 120),
        "Ventricular fibrillation cardiac arrest requires immediate unsynchronized defibrillation and CPR.",
        fontsize=10,
    )
    # Draw real vector boxes & arrows in top region so cluster_drawings() detects a figure
    shape = p2.new_shape()
    shape.draw_rect(pymupdf.Rect(60, 160, 260, 220))
    shape.draw_rect(pymupdf.Rect(60, 250, 260, 310))
    shape.draw_line((160, 220), (160, 250))
    shape.finish(color=(0.1, 0.4, 0.35), width=1.5)
    shape.commit()
    p2.insert_text((62, 192), "Start CPR + Shock 200J", fontsize=9)
    p2.insert_text((62, 282), "Epinephrine 1 mg IV q3-5m", fontsize=9)
    p2.insert_text((60, 330), "FIGURE 24-2 Algorithm for ventricular fibrillation management.", fontsize=9.5)

    # Off-topic diabetic foot ulcer table in bottom half (must be filtered out for VF question)
    s2 = p2.new_shape()
    s2.draw_rect(pymupdf.Rect(310, 440, 550, 580))
    s2.draw_line((310, 470), (550, 470))
    s2.draw_line((430, 440), (430, 580))
    s2.finish(color=(0.3, 0.3, 0.3), width=1)
    s2.commit()
    p2.insert_text((312, 430), "TABLE 99-1 Diabetic foot ulcer antibiotics.", fontsize=9.5)
    p2.insert_text((318, 458), "Severity", fontsize=9)
    p2.insert_text((438, 458), "Regimen", fontsize=9)
    p2.insert_text((318, 495), "Mild ulcer", fontsize=9)
    p2.insert_text((438, 495), "Cephalexin", fontsize=9)

    doc.save(str(pdf_path))
    doc.close()

    test_db = Database(tmp_path / "vis.db")
    book_id = scan_book_pdf(pdf_path, test_db, subject="Emergency Medicine")

    q_plain_id, q_algo_id = test_db.insert_questions(
        None,
        [
            {
                "question_num": "1",
                "year": 2024,
                "exam_name": "DNB",
                "question_type": "subjective",
                "stem": "Describe Beck triad in cardiac tamponade.",
                "raw_text": "Describe Beck triad in cardiac tamponade.",
            },
            {
                "question_num": "2",
                "year": 2024,
                "exam_name": "DNB",
                "question_type": "subjective",
                "stem": "Draw the algorithm for management of ventricular fibrillation cardiac arrest.",
                "raw_text": "Draw the algorithm for management of ventricular fibrillation cardiac arrest.",
            },
        ],
    )

    monkeypatch.setattr(main_mod, "db", test_db)
    monkeypatch.setattr(main_mod, "tracer", SourceTracer(test_db))
    main_mod._OPEN_DOCS.clear()
    main_mod._PAGE_CROP_CACHE.clear()
    client = TestClient(main_mod.app)

    def write(blocks: dict[str, str]) -> dict:
        figs = [i for i in blocks if i.startswith("F")]
        text = next(i for i in blocks if i.startswith("S"))
        return {"opening": "", "sections": [{"heading": "Answer", "points": [f"**Key point** [{text}]"], "figures": figs}]}

    monkeypatch.setattr(UserSettings, "load", classmethod(lambda cls: UserSettings(gemini_api_key="k", groq_api_key="")))
    monkeypatch.setattr(llm_ver, "_invoke_single", FakeAI(["Beck triad"], ["beck triad"], write))
    plain = client.post(f"/api/questions/{q_plain_id}/ai-answer").json()
    assert plain["figures"] == [], "A text-only question must have no figures"

    algo_ai = FakeAI(["Algorithm"], ["ventricular fibrillation"], write)
    monkeypatch.setattr(llm_ver, "_invoke_single", algo_ai)
    algo = client.post(f"/api/questions/{q_algo_id}/ai-answer").json()
    assert "foot ulcer" in algo_ai.prompts["select"][0].lower(), "The table beside it is only a candidate"
    assert [f["label"].upper() for f in algo["figures"]] == ["FIGURE 24-2"]

    crop_resp = client.get(algo["figures"][0]["image_url"])
    assert crop_resp.status_code == 200
    assert crop_resp.headers["content-type"] == "image/jpeg"
    img = Image.open(io.BytesIO(crop_resp.content))
    assert img.width > 50 and img.height > 30

    # Editing the text keeps the book figure; the page itself no longer sends separate visuals
    edited = client.patch(
        f"/api/questions/{q_algo_id}/ai-answer",
        json={"summary": "Mine", "sections": [{"heading": "Answer", "bullets": ["x"]}], "pearls": []},
    ).json()
    assert len(edited["figures"]) == 1
    assert "visuals" not in client.get(f"/api/questions/{q_algo_id}").json()


def test_book_table_is_cropped_to_its_own_panel(tmp_path: Path) -> None:
    """Two shaded tables side by side stay separate, and a sentence that mentions a figure is not a caption."""
    from app.brain.visuals import page_visual_candidates

    pdf_path = tmp_path / "panels.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=595, height=842)
    for x0, label, rows in ((45, "TABLE 17-13 Causes of Hypokalemia", ["Vomiting", "Diuretics", "Alkalosis"]),
                            (310, "TABLE 17-14 Causes of Hyperkalemia", ["Renal failure", "Crush injury", "Acidosis"])):
        shape = pg.new_shape()
        shape.draw_rect(pymupdf.Rect(x0, 100, x0 + 240, 260))
        shape.finish(color=None, fill=(0.9, 0.93, 0.97))
        shape.commit()
        pg.insert_text((x0 + 8, 118), label, fontsize=9.5)
        for i, row in enumerate(rows):
            pg.insert_text((x0 + 8, 150 + 26 * i), row, fontsize=9)
    pg.insert_textbox(pymupdf.Rect(45, 400, 285, 470), "Figure 7-3), which shows the waveform, is discussed in the text.", fontsize=9)
    doc.save(str(pdf_path))
    doc.close()

    db = Database(tmp_path / "panels.db")
    scan_book_pdf(pdf_path, db)
    found = page_visual_candidates(db, db.list_books()[0], 1)
    assert not [c for c in found if "7-3" in c["label"]]
    boxes = {c["label"].upper(): c["bbox"] for c in found}
    assert boxes["TABLE 17-13"][2] < 0.51 and boxes["TABLE 17-14"][0] > 0.49


def test_share_passcode_auth_roles_and_path_redaction(tmp_path: Path, monkeypatch) -> None:
    from app import main as main_mod
    from app.config import UserSettings

    pdf_path = tmp_path / "share_auth.pdf"
    _make_sample_book_pdf(pdf_path)
    test_db = Database(tmp_path / "auth.db")
    bid = scan_book_pdf(pdf_path, test_db, subject="Law")["book_id"]
    qid = test_db.insert_questions(
        None,
        [
            {
                "question_num": "1",
                "year": 2024,
                "exam_name": "Demo",
                "question_type": "subjective",
                "stem": "Explain Article 32 constitutional remedies.",
                "raw_text": "Explain Article 32 constitutional remedies.",
            }
        ],
    )[0]
    tracer_inst = SourceTracer(test_db)
    tracer_inst.trace_question(test_db.get_question(qid), save_to_db=True)
    mid = test_db.get_question_mappings(qid)[0]["id"]

    monkeypatch.setattr(main_mod, "db", test_db)
    monkeypatch.setattr(main_mod, "tracer", tracer_inst)
    monkeypatch.setattr(
        UserSettings,
        "load",
        classmethod(
            lambda cls: UserSettings(
                share_passcode="study2026",
                admin_secret="owner999",
                auth_cookie_secret="unit-test-hmac-secret",
            )
        ),
    )

    client = TestClient(main_mod.app)
    assert client.get("/").status_code == 200
    st0 = client.get("/api/auth/status").json()
    assert st0["auth_required"] is True and st0["unlocked"] is False and st0["role"] == "visitor"
    assert client.get("/api/questions").status_code == 401
    assert client.get("/api/stats").status_code == 401
    assert client.post("/api/auth/unlock", json={"passcode": "wrong"}).status_code == 401

    # Unlock with Shared Editor passcode
    r_ed = client.post("/api/auth/unlock", json={"passcode": "study2026"})
    assert r_ed.status_code == 200
    assert r_ed.json()["role"] == "editor"

    st_ed = client.get("/api/stats").json()
    assert "books_dir" not in st_ed["disk"] and "pyqs_dir" not in st_ed["disk"]

    # Editors CAN edit AI answers & textbook sources permanently
    assert (
        client.patch(
            f"/api/questions/{qid}/ai-answer",
            json={"summary": "Shared friend edit saved.", "sections": [{"heading": "Note", "bullets": ["Saved!"]}], "pearls": []},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/mappings/{mid}",
            json={"matched_quote": "Supreme Court has the power to issue writs", "explanation": "Peer-reviewed"},
        ).status_code
        == 200
    )

    # Editors CANNOT trigger destructive/admin/folder operations
    assert client.delete(f"/api/books/{bid}").status_code == 403
    assert client.post("/api/sync").status_code == 403
    assert client.post("/api/ai/batch-enhance", json={"mode": "uncertain"}).status_code == 403
    assert client.get("/api/sync/edits").status_code == 403

    # Admin unlock restores admin routes & disk path visibility
    r_adm = client.post("/api/auth/unlock", json={"passcode": "owner999"})
    assert r_adm.status_code == 200 and r_adm.json()["role"] == "admin"
    assert "books_dir" in client.get("/api/stats").json()["disk"]
    assert client.get("/api/sync/edits").status_code == 200


def test_live_revision_feed_two_way_cloud_sync_and_portable_paths(tmp_path: Path, monkeypatch) -> None:
    from app import main as main_mod
    from app.config import UserSettings, resolve_pdf_path

    # Verify cross-OS portable path resolution when stored file_path moved directories
    alt_books_dir = tmp_path / "cloud_books"
    alt_books_dir.mkdir()
    moved_pdf = alt_books_dir / "portable_book.pdf"
    _make_sample_book_pdf(moved_pdf)
    resolved = resolve_pdf_path("/Users/oldmac/Desktop/books_pdfs/portable_book.pdf", "portable_book.pdf", alt_books_dir)
    assert resolved == moved_pdf

    cloud_db = Database(tmp_path / "cloud.db")
    local_db = Database(tmp_path / "local.db")
    for target_db in (cloud_db, local_db):
        scan_book_pdf(moved_pdf, target_db, subject="Law")
        target_db.insert_questions(
            None,
            [
                {
                    "question_num": "1",
                    "year": 2024,
                    "exam_name": "Bar",
                    "question_type": "subjective",
                    "stem": "Explain Article 32 writs.",
                    "raw_text": "Explain Article 32 writs.",
                    "external_id": "q_art32_001",
                }
            ],
        )
        SourceTracer(target_db).trace_question(target_db.get_question(1), save_to_db=True)

    # Simulate remote friend editing AI answer + mapping on cloud_db
    monkeypatch.setattr(main_mod, "db", cloud_db)
    monkeypatch.setattr(
        UserSettings,
        "load",
        classmethod(lambda cls: UserSettings(share_passcode="study", admin_secret="adminsec", auth_cookie_secret="sec")),
    )
    client = TestClient(main_mod.app)
    client.post("/api/auth/unlock", json={"passcode": "study"})

    rev0 = client.get("/api/events/revision?since=0").json()["revision"]
    client.patch(
        "/api/questions/1/ai-answer",
        json={"summary": "Edited on phone over public link.", "sections": [{"heading": "Writs", "bullets": ["Habeas corpus"]}], "pearls": []},
    )
    mid = cloud_db.get_question_mappings(1)[0]["id"]
    client.patch(f"/api/mappings/{mid}", json={"explanation": "Friend fixed quote on mobile"})

    ev = client.get(f"/api/events/revision?since={rev0}").json()
    assert ev["revision"] > rev0
    assert 1 in ev["changed_question_ids"]

    # Export edits headlessly via X-Sync-Secret header and apply into local_db
    bundle_res = client.get("/api/sync/edits?since_revision=0", headers={"X-Sync-Secret": "adminsec"})
    assert bundle_res.status_code == 200
    bundle = bundle_res.json()
    applied = local_db.apply_edit_bundle(bundle)
    assert applied["ai_notes_applied"] == 1
    assert applied["mappings_applied"] == 1

    local_note = local_db.get_question_ai_note(1)
    assert local_note["summary"] == "Edited on phone over public link."
    assert local_note["is_edited"] is True
    local_map = local_db.get_question_mappings(1)[0]
    assert local_map["user_edited"] is True
    assert local_map["explanation"] == "Friend fixed quote on mobile"


def test_hf_cloud_backup_snapshot_restore(tmp_path: Path, monkeypatch) -> None:
    from app.storage.cloud_backup import push_hf_edits_snapshot, restore_hf_edits_snapshot

    src_pdf = tmp_path / "hf_book.pdf"
    _make_sample_book_pdf(src_pdf)

    db_a = Database(tmp_path / "space_a.db")
    db_b = Database(tmp_path / "space_rebuilt.db")
    for d in (db_a, db_b):
        scan_book_pdf(src_pdf, d, subject="Law")
        d.insert_questions(
            None,
            [
                {
                    "question_num": "1",
                    "year": 2024,
                    "exam_name": "Bar",
                    "question_type": "subjective",
                    "stem": "Explain Article 32 writs.",
                    "raw_text": "Explain Article 32 writs.",
                    "external_id": "q_hf_art32",
                }
            ],
        )
        SourceTracer(d).trace_question(d.get_question(1), save_to_db=True)

    # Simulate friend editing an answer + source on Space container A
    db_a.upsert_question_ai_note(
        1,
        {
            "summary": "Saved before HF container rebuild.",
            "sections": [{"heading": "Writs", "bullets": ["Mandamus", "Certiorari"]}],
            "pearls": ["Article 32 = heart and soul"],
            "is_edited": True,
        },
    )
    mid_a = db_a.get_question_mappings(1)[0]["id"]
    db_a.update_question_mapping(mid_a, {"explanation": "Verified by friend", "user_edited": 1, "verified_status": "confirmed"})

    snap_store = tmp_path / "remote_edits_snapshot.json.gz"
    old_store = tmp_path / "remote_edits_snapshot.json"
    saved_notes = lambda: json.loads(gzip.decompress(snap_store.read_bytes()))["ai_notes"]  # noqa: E731

    class FakeHfApi:
        def upload_file(self, path_or_fileobj: str, path_in_repo: str, repo_id: str, repo_type: str, **kwargs) -> None:
            assert repo_type == "dataset" and path_in_repo == "edits_snapshot.json.gz"
            snap_store.write_bytes(Path(path_or_fileobj).read_bytes())

        def hf_hub_download(self, repo_id: str, filename: str, repo_type: str, **kwargs) -> str:
            assert repo_type == "dataset"
            return str({"edits_snapshot.json": old_store, "edits_snapshot.json.gz": snap_store}[filename])

    monkeypatch.setenv("HF_DATASET_REPO", "user/pyq-source-tracer-store")
    monkeypatch.setenv("HF_TOKEN", "hf_fake_token")

    fake_hf = FakeHfApi()
    assert push_hf_edits_snapshot(db_a, api_client=fake_hf) is True
    assert snap_store.exists()

    # After simulated container wipe/rebuild on db_b, snapshot restores edits cleanly
    restored = restore_hf_edits_snapshot(db_b, api_client=fake_hf)
    assert restored["ai_notes_applied"] == 1
    assert restored["mappings_applied"] == 1
    assert db_b.get_question_ai_note(1)["summary"] == "Saved before HF container rebuild."
    assert db_b.get_question_mappings(1)[0]["user_edited"] is True
    assert db_b.get_question_mappings(1)[0]["explanation"] == "Verified by friend"

    # The live site and the Mac share the file: a save from a copy that lacks the friend's edit must not wipe it
    db_c = Database(tmp_path / "c.db")
    ids = db_c.insert_questions(None, [
        {"question_num": n, "stem": s, "raw_text": s, "external_id": e, "question_type": "subjective"}
        for n, s, e in (("8", "Explain Article 32 writs.", "q_hf_art32"), ("9", "Another question.", "q_other"))
    ])
    db_c.upsert_question_ai_note(ids[0], {"summary": "AI version", "sections": []})
    db_c.upsert_question_ai_note(ids[1], {"summary": "Written on the Mac", "sections": []})
    assert push_hf_edits_snapshot(db_c, api_client=fake_hf) is True
    saved = {n["q_stem"]: n["summary"] for n in saved_notes()}
    assert saved == {"Explain Article 32 writs.": "Saved before HF container rebuild.", "Another question.": "Written on the Mac"}
    assert db_c.get_question_ai_note(ids[0])["is_edited"] is True

    # Nor may a copy that does not even have the question
    db_d = Database(tmp_path / "d.db")
    assert push_hf_edits_snapshot(db_d, api_client=fake_hf) is True
    assert len(saved_notes()) == 2

    # Edits still in the file of the earlier version are brought along
    late = {"q_external_id": "q_late", "q_stem": "Only in the old file.", "summary": "Kept", "is_edited": True}
    old_store.write_text(json.dumps({"latest_revision": 1, "ai_notes": [late]}))
    assert push_hf_edits_snapshot(db_d, api_client=fake_hf) is True
    assert {n["q_stem"] for n in saved_notes()} == {"Explain Article 32 writs.", "Another question.", "Only in the old file."}

    # A backup that cannot be read is left alone
    before = snap_store.read_bytes()
    monkeypatch.setattr(fake_hf, "hf_hub_download", lambda **k: (_ for _ in ()).throw(OSError("offline")), raising=False)
    assert push_hf_edits_snapshot(db_c, api_client=fake_hf) is False
    assert snap_store.read_bytes() == before


def test_low_memory_cloud_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verifies LOW_MEMORY_MODE=true runs full tracing, lookup, similarity & edits with 0 ONNX RAM."""
    from app import config as cfg
    from app import main as main_mod
    from app.brain import embeddings as emb_mod

    monkeypatch.setenv("LOW_MEMORY_MODE", "true")
    monkeypatch.setattr(cfg, "LOW_MEMORY_MODE", True)
    monkeypatch.setattr(emb_mod, "LOW_MEMORY_MODE", True)
    emb_mod._HUB = None

    def fail_onnx(*args, **kwargs):
        raise AssertionError("ONNX model must never load in LOW_MEMORY_MODE")

    monkeypatch.setattr(emb_mod.ModelHub, "_get_embedder", fail_onnx)
    monkeypatch.setattr(emb_mod.ModelHub, "_get_reranker", fail_onnx)

    pdf_path = tmp_path / "low_mem.pdf"
    _make_sample_book_pdf(pdf_path)
    test_db = Database(tmp_path / "lowmem.db")
    scan_book_pdf(pdf_path, test_db, subject="Law")
    # Also ensure an existing question works with no embeddings
    test_db.insert_questions(
        None,
        [
            {
                "question_num": "1",
                "year": 2024,
                "exam_name": "Bar",
                "question_type": "subjective",
                "stem": "Discuss Article 32 constitutional remedies and writs.",
                "raw_text": "Discuss Article 32 constitutional remedies and writs.",
            }
        ],
    )

    monkeypatch.setattr(main_mod, "db", test_db)
    monkeypatch.setattr(main_mod, "tracer", SourceTracer(test_db))
    client = TestClient(main_mod.app)

    r_adhoc = client.post(
        "/api/trace/adhoc",
        json={"text": "Explain Article 32 constitutional remedies and writs.", "save_to_bank": True},
    )
    assert r_adhoc.status_code == 200
    data = r_adhoc.json()
    assert data["mappings"] and data["mappings"][0]["match_type"] != "not_found"
    assert data["mappings"][0]["highlight_boxes"]
    assert data["frequency"]["total_occurrences"] >= 2







