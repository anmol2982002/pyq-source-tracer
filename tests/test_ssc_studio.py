from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.brain.ssc_studio import parse_page_spec  # noqa: E402
from app.config import UserSettings  # noqa: E402
from app.storage.db import Database  # noqa: E402
from scripts.build_cloud_snapshot import build_cloud_snapshot  # noqa: E402


def _make_ssc_pdf(path: Path) -> None:
    doc = pymupdf.open()
    pages_txt = [
        "INDEX & PREFACE\nSSC CGL General Knowledge Handbook.",
        "FUNDAMENTAL RIGHTS (Articles 12 to 35)\nArticle 17 abolishes Untouchability.\nArticle 32: Constitutional Remedies (Heart and Soul per Dr. Ambedkar).",
        "FIVE YEAR PLANS & AMENDMENTS\n42nd Amendment (1976): Added Socialist, Secular, Integrity to Preamble via Swaran Singh Committee.\n44th Amendment (1978): Right to Property moved to Article 300A.",
    ]
    for txt in pages_txt:
        pg = doc.new_page()
        pg.insert_text((50, 72), txt, fontsize=11)
    doc.save(str(path))
    doc.close()


def test_parse_page_spec_printed_and_pdf() -> None:
    pages, lbl = parse_page_spec("2-3", total_pages=10, page_offset=-1, use_printed_pages=True)
    assert pages == [3, 4]
    assert "2" in lbl and "3" in lbl

    pages2, lbl2 = parse_page_spec("1, 3-4", total_pages=10, page_offset=0, use_printed_pages=False)
    assert pages2 == [1, 3, 4]
    assert "pp." in lbl2


def test_ssc_studio_end_to_end_persistence_and_local_only_guards(tmp_path: Path, monkeypatch) -> None:
    from app import main as app_main
    from app.brain import ssc_studio

    db_path = tmp_path / "local_ssc.db"
    test_db = Database(db_path)
    ssc_dir = tmp_path / "ssc_books"
    ssc_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = ssc_dir / "Lucent_Polity.pdf"
    _make_ssc_pdf(pdf_path)

    monkeypatch.setattr(app_main, "db", test_db)
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", False)
    monkeypatch.setattr(ssc_studio, "SSC_BOOKS_DIR", ssc_dir)
    monkeypatch.setattr(
        UserSettings,
        "load",
        classmethod(
            lambda cls: UserSettings(
                share_passcode="friend123",
                admin_secret="owner999",
                gemini_api_key="fake_key",
                require_local_passcode=False,
            )
        ),
    )

    fake_ai = {
        "title": "Fundamental Rights & 42nd/44th Amendments",
        "subject": "Polity",
        "exam_focus": "Tier 1 + Tier 2 High Yield",
        "summary": "Covers Articles 17, 32 and Mini-Constitution 42nd vs 44th Amendments.",
        "notes_sections": [
            {
                "heading": "Fundamental Rights Highlights",
                "key_points": [
                    "**Article 17** abolishes untouchability completely.",
                    "**Article 32** grants Constitutional Remedies via 5 writs.",
                ],
                "highlighted_terms": ["Article 17", "Article 32"],
            }
        ],
        "tables": [
            {
                "title": "42nd vs 44th Amendment",
                "headers": ["Amendment", "Year", "Key Change"],
                "rows": [["42nd", "1976", "Socialist, Secular, Integrity"], ["44th", "1978", "Right to Property -> 300A"]],
            }
        ],
        "memory_tricks": [
            {
                "target": "42nd Amendment 3 Preamble words",
                "trick_type": "Acronym",
                "mnemonic": "SSI = Socialist, Secular, Integrity (4+2 = 6 -> 1976)",
                "explanation": "4+2=6 reminds you of 1976; SSI = the 3 words added.",
            }
        ],
        "exam_traps": [
            {
                "trap_title": "42nd vs 44th Property Right",
                "lookalike_a": "42nd Amendment (1976): Added Fundamental Duties (Part IVA)",
                "lookalike_b": "44th Amendment (1978): Removed Right to Property to 300A",
                "clarity_rule": "4+4=8 (1978) removed property right; 4+2=6 (1976) added words & duties.",
            }
        ],
        "one_liners": ["**Article 17** = Abolition of Untouchability."],
        "practice_mcqs": [
            {
                "tier": "Tier 2",
                "question": "Which amendment moved Right to Property to Article 300A?",
                "options": ["42nd", "44th", "73rd", "86th"],
                "correct_index": 1,
                "explanation": "44th Amendment Act 1978 shifted Right to Property.",
            }
        ],
        "flashcards": [
            {"front": "Which Article abolishes Untouchability?", "back": "Article 17", "hint": "Sath-rah = Khatam"}
        ],
    }

    monkeypatch.setattr(
        ssc_studio,
        "call_llm_with_meta",
        lambda prompt, settings, max_tokens=4096: (json.dumps(fake_ai), "gemini", "gemini-2.5-flash"),
    )

    client = TestClient(app_main.app)

    # 1. Authenticate as local Admin owner
    unlock = client.post("/api/auth/unlock", json={"passcode": "owner999"})
    assert unlock.status_code == 200 and unlock.json()["role"] == "admin"
    st = client.get("/api/auth/status").json()
    assert st["ssc_studio_enabled"] is True

    # 2. List/auto-discover book & set printed offset (-1 -> PDF p2 is printed p1)
    books_res = client.get("/api/ssc/books").json()
    assert len(books_res["books"]) == 1
    bid = books_res["books"][0]["id"]
    client.patch(f"/api/ssc/books/{bid}", json={"page_offset": -1})

    # 3. Generate full SSC notes for printed pages 1-2 (PDF 2-3)
    gen = client.post(
        "/api/ssc/notes/generate",
        json={"ssc_book_id": bid, "page_spec": "1-2", "use_printed_pages": True},
    )
    assert gen.status_code == 200
    note = gen.json()
    nid = note["id"]
    assert note["pdf_pages"] == [2, 3]
    assert note["memory_tricks"][0]["mnemonic"].startswith("SSI")

    # 4. Customize notes & flashcard rating -> verify saved across brand new Database reload!
    client.patch(f"/api/ssc/notes/{nid}", json={"custom_notes": "My own trick", "mastery": "mastered", "pinned": True})
    card_id = note["flashcards"][0]["id"]
    client.patch(f"/api/ssc/flashcards/{card_id}", json={"status": "mastered"})

    reloaded_db = Database(db_path)
    persisted = reloaded_db.get_ssc_note(nid)
    assert persisted is not None
    assert persisted["custom_notes"] == "My own trick"
    assert persisted["mastery"] == "mastered"
    assert persisted["pinned"] is True
    assert persisted["flashcards"][0]["status"] == "mastered"

    # 5. Render page JPEG cleanly
    r_pg = client.get(f"/api/ssc/books/{bid}/page/2/render")
    assert r_pg.status_code == 200 and r_pg.content.startswith(b"\xff\xd8")

    # 6. Strict local-only isolation: forwarded proxy OR LOW_MEMORY_MODE OR shared Editor gets 403!
    assert client.get("/api/ssc/notes", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 403
    assert client.get("/api/auth/status", headers={"x-forwarded-for": "1.2.3.4"}).json()["ssc_studio_enabled"] is False

    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", True)
    assert client.get("/api/ssc/notes").status_code == 403
    monkeypatch.setattr(app_main, "LOW_MEMORY_MODE", False)

    # Shared Editor passcode CANNOT see or touch SSC Studio even locally
    ed_client = TestClient(app_main.app)
    ed_unlock = ed_client.post("/api/auth/unlock", json={"passcode": "friend123"})
    assert ed_unlock.status_code == 200 and ed_unlock.json()["role"] == "editor"
    assert ed_client.get("/api/auth/status").json()["ssc_studio_enabled"] is False
    assert ed_client.get("/api/ssc/notes").status_code == 403

    # 7. Cloud snapshot builder NEVER exports ssc_books or ssc_notes
    cloud_out = tmp_path / "cloud_tracer.db"
    build_cloud_snapshot(src_db_path=db_path, out_db_path=cloud_out, include_packs=False, precompute_visuals=False)
    cloud_db = Database(cloud_out)
    assert cloud_db.list_ssc_books() == []
    assert cloud_db.list_ssc_notes() == []
