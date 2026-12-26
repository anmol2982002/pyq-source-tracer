from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.brain.tracer import SourceTracer  # noqa: E402
from app.storage.cloud_backup import apply_added_pages  # noqa: E402
from app.storage.db import Database  # noqa: E402
from scripts.build_cloud_snapshot import add_missing_figure_pages, build_cloud_snapshot  # noqa: E402


def _seed_sample_db(db_path: Path) -> Database:
    db = Database(db_path)
    book_id = db.create_or_reset_book(
        filename="SampleEM.pdf",
        file_path=str(db_path.parent / "missing_SampleEM.pdf"),
        file_hash="abc123",
        title="Sample Emergency Medicine",
        page_offset=-10,
        total_pages=20,
    )
    sec_map = db.insert_sections(
        book_id,
        [{"title": "Ch 1 Hypoglycemia & Endocrine", "level": 1, "start_pdf_page": 11, "end_pdf_page": 20}],
    )
    sec_id = sec_map[0]
    db.insert_pages(
        book_id,
        [
            {
                "pdf_page": 12,
                "printed_page": "2",
                "width": 600.0,
                "height": 800.0,
                "raw_text": "Hypoglycemia treatment requires IV dextrose D50 or D10 infusion and glucagon when IV access fails.",
                "words": [],
            },
            {
                "pdf_page": 15,
                "printed_page": "5",
                "width": 600.0,
                "height": 800.0,
                "raw_text": "Cyanide toxicity inhibits cytochrome oxidase causing severe lactic acidosis. Administer hydroxocobalamin immediately.",
                "words": [],
            },
        ],
    )
    db.insert_parent_and_child_chunks(
        book_id,
        parents=[
            {
                "section_id": sec_id,
                "pdf_page": 12,
                "end_pdf_page": 12,
                "printed_page": "2",
                "chunk_type": "text",
                "breadcrumb": "Sample EM > Ch 1 Hypoglycemia",
                "content": "Hypoglycemia management protocol includes IV dextrose and serial glucose checks.",
                "normalized_content": "hypoglycemia management protocol",
                "bbox": [0.1, 0.1, 0.9, 0.5],
            }
        ],
        children=[
            {
                "section_id": sec_id,
                "parent_temp_idx": 0,
                "pdf_page": 12,
                "end_pdf_page": 12,
                "printed_page": "2",
                "chunk_type": "text",
                "breadcrumb": "Sample EM > Ch 1 Hypoglycemia",
                "content": "Hypoglycemia treatment requires IV dextrose D50 infusion.",
                "normalized_content": "hypoglycemia treatment requires iv dextrose d50 infusion",
                "bbox": [0.1, 0.2, 0.8, 0.35],
            },
            {
                "section_id": sec_id,
                "parent_temp_idx": None,
                "pdf_page": 15,
                "end_pdf_page": 15,
                "printed_page": "5",
                "chunk_type": "text",
                "breadcrumb": "Sample EM > Ch 1 Toxicology",
                "content": "Cyanide toxicity causes severe lactic acidosis treated with hydroxocobalamin.",
                "normalized_content": "cyanide toxicity hydroxocobalamin",
                "bbox": [0.1, 0.2, 0.8, 0.35],
            },
        ],
        embeddings=None,
    )
    # Also simulate a pre-cited question with mapping + edited AI note
    paper_id = db.upsert_pyq_paper("paper1.pdf", str(db_path.parent / "paper1.pdf"), "p1hash", paper_name="Paper 1")
    qids = db.insert_questions(
        paper_id,
        [
            {
                "question_num": "Q1",
                "year": 2024,
                "exam_name": "DNB EM",
                "raw_text": "Describe emergency treatment of hypoglycemia.",
                "stem": "Describe emergency treatment of hypoglycemia.",
                "marks": 5.0,
                "marks_label": "5M",
            }
        ],
    )
    chunks = db.get_chunks_in_page_range(book_id, 12, 12)
    child_chunk = [c for c in chunks if c["is_parent"] == 0][0]
    db.replace_question_mappings(
        qids[0],
        [
            {
                "rank": 1,
                "book_id": book_id,
                "section_id": sec_id,
                "chunk_id": child_chunk["id"],
                "pdf_page": 12,
                "printed_page": "2",
                "match_type": "direct_verbatim",
                "confidence": 0.92,
                "matched_quote": "Hypoglycemia treatment requires IV dextrose D50 infusion.",
                "highlight_boxes": [[0.1, 0.2, 0.8, 0.35]],
                "explanation": "Matched cleanly",
            }
        ],
    )
    db.upsert_question_ai_note(
        qids[0],
        {
            "summary": "Custom edited exam summary",
            "sections": [{"heading": "Treatment", "bullets": ["Give IV dextrose promptly."]}],
            "pearls": ["Check capillary glucose first."],
            "is_edited": True,
        },
    )
    return db


def test_build_cloud_snapshot_preserves_data_and_quick_lookup(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HF_DATASET_REPO", "")
    src_db_path = tmp_path / "tracer.db"
    _seed_sample_db(src_db_path)

    out_db_path = tmp_path / "cloud_tracer.db"
    info = build_cloud_snapshot(
        src_db_path=src_db_path,
        out_db_path=out_db_path,
        packs_dir=tmp_path / "packs",
        include_packs=False,
        precompute_visuals=True,
    )
    assert out_db_path.exists()
    assert Path(info["gz_path"]).exists()

    cloud_db = Database(out_db_path)
    # 1. Cited question, mapping & edited AI note preserved verbatim
    qs = cloud_db.list_questions()
    assert len(qs) == 1
    maps = cloud_db.get_question_mappings(qs[0]["id"])
    assert len(maps) == 1
    assert "IV dextrose D50" in maps[0]["chunk_content"]
    assert "management protocol" in maps[0]["parent_content"]
    note = cloud_db.get_question_ai_note(qs[0]["id"])
    assert note is not None and note["is_edited"] is True and "Custom edited" in note["summary"]

    # 2. Compressed page_text_z fallback works cleanly
    txt15 = cloud_db.get_page_text_fallback(maps[0]["book_id"], 15)
    assert "hydroxocobalamin" in txt15.lower()
    pg15 = cloud_db.get_page(maps[0]["book_id"], 15)
    assert pg15 is not None and "hydroxocobalamin" in pg15["raw_text"].lower()

    # 3. Quick Lookup via contentless pages_fts finds uncited page 15 & saves cleanly without FK error
    tracer = SourceTracer(cloud_db)
    adhoc_qid = cloud_db.insert_questions(
        None,
        [
            {
                "question_num": "Adhoc",
                "year": 2026,
                "exam_name": "Quick Lookup",
                "raw_text": "treatment of cyanide toxicity with hydroxocobalamin",
                "stem": "treatment of cyanide toxicity with hydroxocobalamin",
            }
        ],
    )[0]
    mappings = tracer.trace_question(cloud_db.get_question(adhoc_qid), save_to_db=True)
    assert mappings
    top = mappings[0]
    assert top["match_type"] != "not_found"
    assert top["pdf_page"] == 15
    assert "cyanide" in top["matched_quote"].lower()
    assert "hydroxocobalamin" in top["chunk_content"].lower()


def test_low_memory_page_preview_and_visuals_without_pdfs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HF_DATASET_REPO", "")
    src_db_path = tmp_path / "tracer.db"
    db = _seed_sample_db(src_db_path)
    # Force LOW_MEMORY_MODE rendering preview path cleanly
    monkeypatch.setenv("LOW_MEMORY_MODE", "true")

    out_db_path = tmp_path / "cloud_tracer.db"
    build_cloud_snapshot(
        src_db_path=src_db_path,
        out_db_path=out_db_path,
        packs_dir=tmp_path / "packs",
        include_packs=False,
        precompute_visuals=True,
    )
    cloud_db = Database(out_db_path)
    cands = cloud_db.get_precomputed_page_visuals(1, 12)
    assert cands is not None and isinstance(cands, list)

    # Ensure _render_text_preview_jpeg and crop placeholder work cleanly with missing PDF
    from app import main as app_main

    monkeypatch.setattr(app_main, "db", cloud_db)
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", True)
    book = cloud_db.get_book(1)
    assert book is not None
    media_type, jpeg_bytes = app_main._render_book_page_media(book, 15, dpi=140)
    assert media_type == "image/jpeg"
    assert jpeg_bytes.startswith(b"\xff\xd8")

    crop_bytes = app_main._render_book_page_crop_jpeg(book, 15, 0.1, 0.1, 0.5, 0.4)
    assert crop_bytes.startswith(b"\xff\xd8")


def test_pack_slice_fetch_crop_and_question_detail_low_mem(tmp_path: Path, monkeypatch) -> None:
    import io
    from fastapi.testclient import TestClient
    from PIL import Image

    monkeypatch.setenv("HF_DATASET_REPO", "")
    src_db_path = tmp_path / "tracer.db"
    _seed_sample_db(src_db_path)
    out_db_path = tmp_path / "cloud_tracer.db"
    build_cloud_snapshot(
        src_db_path=src_db_path,
        out_db_path=out_db_path,
        packs_dir=tmp_path / "packs",
        include_packs=False,
        precompute_visuals=True,
    )
    cloud_db = Database(out_db_path)

    # Create a real synthetic WebP image slice and register in page_image_index
    sample_img = Image.new("RGB", (600, 800), (240, 245, 250))
    wbuf = io.BytesIO()
    sample_img.save(wbuf, format="WEBP", quality=75)
    webp_bytes = wbuf.getvalue()

    with cloud_db.session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO page_image_index VALUES (1, 12, 'packs/pages_00.pack', 128, ?, 'image/webp')",
            (len(webp_bytes),),
        )

    from app import main as app_main
    from app.config import UserSettings
    from app.storage import cloud_backup

    monkeypatch.setattr(app_main, "db", cloud_db)
    monkeypatch.setattr(app_main, "tracer", SourceTracer(cloud_db))
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", True)
    monkeypatch.setattr(cloud_backup, "LOW_MEMORY_MODE", True)
    monkeypatch.setattr(
        UserSettings,
        "load",
        classmethod(lambda cls: UserSettings(share_passcode="", admin_secret="", require_local_passcode=False)),
    )
    app_main._REMOTE_PACK_CACHE.clear()
    app_main._PAGE_CROP_CACHE.clear()

    def _fake_range(pack_path: str, offset: int, length: int):
        assert pack_path == "packs/pages_00.pack"
        assert offset == 128 and length == len(webp_bytes)
        return webp_bytes

    monkeypatch.setattr(app_main, "fetch_hf_byte_range", _fake_range)
    assert cloud_backup.ensure_book_pdf_from_hf({"filename": "SampleEM.pdf"}) is False

    client = TestClient(app_main.app)
    resp = client.get("/api/questions/1")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["mappings"][0]["pdf_page"] == 12

    r_page = client.get("/api/books/1/page/12/render")
    assert r_page.status_code == 200
    assert r_page.headers["content-type"].startswith("image/webp")
    assert r_page.content == webp_bytes

    r_crop = client.get("/api/books/1/page/12/crop?x0=0.1&y0=0.1&x1=0.6&y1=0.5")
    assert r_crop.status_code == 200
    assert r_crop.headers["content-type"].startswith("image/jpeg")
    assert r_crop.content.startswith(b"\xff\xd8")

    # Verify get_adjacent_pages_context decompresses compressed page_text_z for AI answer generation
    adj = cloud_db.get_adjacent_pages_context(1, 15, radius=0)
    assert len(adj) == 1
    assert "hydroxocobalamin" in adj[0]["raw_text"].lower()


def test_llm_rest_gemini_and_groq_without_sdks(monkeypatch) -> None:
    from app.brain import llm_verifier
    from app.config import UserSettings

    calls: list[str] = []

    class FakeResp:
        def __init__(self, status_code: int, body: dict):
            self.status_code = status_code
            self._body = body
            self.text = str(body)

        def json(self):
            return self._body

    class FakeClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, params=None, headers=None, json=None):
            calls.append(url)
            if "generativelanguage.googleapis.com" in url:
                return FakeResp(503, {"error": "busy"})
            return FakeResp(200, {"choices": [{"message": {"content": "{\"summary\": \"ok\"}"}}]})

    monkeypatch.setattr(llm_verifier.httpx, "Client", FakeClient)
    settings = UserSettings(gemini_api_key="g_key", groq_api_key="groq_key")
    txt, provider, model = llm_verifier.call_llm_with_meta("Explain MTP", settings)
    assert provider == "groq"
    assert model == "openai/gpt-oss-120b"
    assert "summary" in (txt or "")
    assert any("generativelanguage.googleapis.com" in c for c in calls)
    assert any("api.groq.com" in c for c in calls)


def test_only_the_pages_new_answers_need_are_added(tmp_path: Path) -> None:
    import pymupdf

    pdf = pymupdf.open()
    for n in range(1, 21):
        pdf.new_page().insert_text((72, 72), f"Page {n}")
    db = _seed_sample_db(tmp_path / "src.db")
    pdf.save(str(tmp_path / "missing_SampleEM.pdf"))
    out, packs = tmp_path / "cloud.db", tmp_path / "packs"
    build_cloud_snapshot(src_db_path=db.db_path, out_db_path=out, packs_dir=packs)
    first = (packs / "pages_00.pack").read_bytes()
    cloud = Database(out)
    assert cloud.get_page_image_entry(1, 12) and not cloud.get_page_image_entry(1, 15)

    qid = db.list_questions()[0]["id"]
    db.upsert_question_ai_note(qid, {"summary": "New", "sections": [], "figures": [{"book_id": 1, "pdf_page": 15}]})
    info = add_missing_figure_pages(db.db_path, out, packs, dpi=104, quality=54)
    assert [p.name for p in info["pack_files"]] == ["pages_00.pack", "pages_01.pack", "added_pages.json"]
    assert (packs / "pages_00.pack").read_bytes() == first
    assert add_missing_figure_pages(db.db_path, out, packs, dpi=104, quality=54) == info, "a second run adds nothing"

    # What the live site does with that list when it starts
    assert apply_added_pages(out, json.loads((packs / "added_pages.json").read_text())) == 1
    entry = Database(out).get_page_image_entry(1, 15)
    assert entry["pack_path"] == "packs/pages_01.pack" and entry["length"] == (packs / "pages_01.pack").stat().st_size
    assert cloud.get_page_image_entry(1, 12)["pack_path"] == "packs/pages_00.pack"

    build_cloud_snapshot(src_db_path=db.db_path, out_db_path=out, packs_dir=packs)
    assert json.loads((packs / "added_pages.json").read_text()) == [], "a full build holds every page itself"
