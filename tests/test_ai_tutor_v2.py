from __future__ import annotations

import sys
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.brain.tracer import SourceTracer  # noqa: E402
from app.config import UserSettings  # noqa: E402
from app.ingestion.pdf_scanner import scan_book_pdf  # noqa: E402
from app.storage.db import Database  # noqa: E402
from fake_ai import FakeAI, find  # noqa: E402


def _make_pdf(path: Path, pages: list[str]) -> Path:
    doc = pymupdf.open()
    for text in pages:
        pg = doc.new_page(width=595, height=842)
        pg.insert_textbox(pymupdf.Rect(50, 80, 545, 760), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path


def test_grounded_answer_edit_and_topic_quiz(tmp_path: Path, monkeypatch) -> None:
    import app.brain.llm_verifier as llm_ver
    import app.main as app_main

    rosen = _make_pdf(
        tmp_path / "Rosens_EM.pdf",
        [
            "Ventricular fibrillation cardiac arrest requires immediate CPR and defibrillation at 200 J biphasic.",
            "Give epinephrine 1 mg IV every 3 to 5 minutes and consider amiodarone 300 mg IV for refractory VF.",
        ],
    )
    tint = _make_pdf(
        tmp_path / "Tintinallis_EM.pdf",
        [
            "For refractory ventricular fibrillation cardiac arrest, double sequential external defibrillation may be considered.",
        ],
    )

    test_db = Database(tmp_path / "v2_tutor.db")
    scan_book_pdf(rosen, test_db, subject="Emergency Medicine")
    scan_book_pdf(tint, test_db, subject="Emergency Medicine")

    qid = test_db.insert_questions(
        None,
        [
            {
                "question_num": "1",
                "year": 2025,
                "exam_name": "DNB",
                "question_type": "subjective",
                "stem": "Discuss management of refractory ventricular fibrillation cardiac arrest.",
                "raw_text": "Discuss management of refractory ventricular fibrillation cardiac arrest.",
                "marks": 10.0,
                "marks_label": "10",
            }
        ],
    )[0]

    test_tracer = SourceTracer(test_db)
    monkeypatch.setattr(app_main, "db", test_db)
    monkeypatch.setattr(app_main, "tracer", test_tracer)
    monkeypatch.setattr(
        UserSettings,
        "load",
        classmethod(lambda cls: UserSettings(gemini_api_key="test-key", groq_api_key="")),
    )

    quiz = {
        "topic": "Refractory VF Arrest",
        "questions": [
            {
                "concept_tag": "Drug Dosing",
                "difficulty": "core",
                "question": "First IV dose of amiodarone in refractory VF?",
                "options": ["150 mg", "300 mg", "500 mg", "1 mg"],
                "correct_index": 1,
                "explanation": "Amiodarone 300 mg IV bolus is standard for shock-refractory VF.",
                "study_tip": "First dose 300 mg, second dose 150 mg.",
                "source_tag": "Rosen p. 2",
            },
            {
                "concept_tag": "Defibrillation",
                "difficulty": "tricky",
                "question": "Next strategy when standard shocks fail in VF?",
                "options": ["Stop CPR", "Double sequential defibrillation", "Atropine 1 mg", "Adenosine 6 mg"],
                "correct_index": 1,
                "explanation": "Vector change or DSED may terminate refractory VF.",
                "study_tip": "Ensure pad placement changes vector cleanly.",
                "source_tag": "Tintinalli p. 1",
            },
        ],
    }

    def write(blocks: dict[str, str]) -> dict:
        shock, drugs = find(blocks, "200 J biphasic"), find(blocks, "amiodarone 300")
        return {
            "opening": f"Immediate **high-quality CPR** and early defibrillation drive survival [{shock}].",
            "sections": [
                {
                    "heading": "immediate management",
                    "points": [
                        f"**Defibrillate** at **200 J** biphasic [{shock}]",
                        f"**Epinephrine** **1 mg** IV every 3 to 5 minutes [{drugs}]",
                        f"**Amiodarone** **450 mg** IV [{drugs}]",
                        "**Atropine** has no role",
                        f"**History** of the drug amiodarone [{drugs}]",
                    ],
                    "figures": [],
                }
            ],
            # Anything the AI draws up itself must never reach the student
            "tables": [{"title": "AI table", "headers": ["A"], "rows": [["B"]]}],
            "recall": ["Shock 200 J", "Give 999 mg"],
            "not_in_books": ["Vector change"],
        }

    fake = FakeAI(["Management of refractory VF"], ["fibrillation", "amiodarone"], write, remove=["1.3"], quiz=quiz)
    monkeypatch.setattr(llm_ver, "_invoke_single", fake)
    client = TestClient(app_main.app)

    traced = client.post(f"/api/questions/{qid}/trace")
    assert traced.status_code == 200

    # 1. The answer holds only points tied to the books
    ans = client.post(f"/api/questions/{qid}/ai-answer?refresh=true")
    assert ans.status_code == 200
    data = ans.json()
    assert data["schema_version"] == 3
    assert data["summary"].endswith("[Rosen p. 1]")
    assert [sec["heading"] for sec in data["sections"]] == ["Immediate management"]
    points = " ".join(data["sections"][0]["bullets"])
    assert "200 J" in points and "[Rosen p. 2]" in points
    assert "450" not in points, "A dose that is not in the books must be removed"
    assert "Atropine" not in points, "A point without a source must be removed"
    assert "History" not in points, "A point the second reader marks as not asked must be removed"
    assert data["verification"] == {"relevance_checked": True, "points_removed": 3}
    assert data["quick_revision"] == ["Shock 200 J"]
    assert data["not_in_books"] == ["Vector change"]
    assert data["tables"] == [] and data["figures"] == []

    # 2. An edit keeps the rest of the note
    edited = client.patch(
        f"/api/questions/{qid}/ai-answer",
        json={"summary": "Edited summary", "sections": [{"heading": "Core", "bullets": ["Keep CPR running."]}], "pearls": ["Edited pearl"]},
    )
    assert edited.status_code == 200
    ed = edited.json()
    assert ed["is_edited"] is True
    assert ed["schema_version"] == 3
    assert ed["quick_revision"] == ["Shock 200 J"]

    # 3. Topic Quiz generate + persist + save attempt
    qz = client.post(f"/api/questions/{qid}/quiz", json={"count": 5, "difficulty": "mixed", "refresh": True})
    assert qz.status_code == 200
    qdata = qz.json()
    assert qdata["topic"] == "Refractory VF Arrest"
    assert len(qdata["questions"]) == 2

    saved = client.post(
        f"/api/questions/{qid}/quiz/attempt",
        json={
            "score": 1,
            "total": 2,
            "pct": 50,
            "answers": {"q1": 1, "q2": 0},
            "weak_areas": ["Defibrillation"],
            "breakdown": {"Drug Dosing": {"right": 1, "total": 1}, "Defibrillation": {"right": 0, "total": 1}},
        },
    )
    assert saved.status_code == 200
    assert saved.json()["last_attempt"]["pct"] == 50
    assert saved.json()["last_attempt"]["weak_areas"] == ["Defibrillation"]

    # 4. Question detail includes quiz summary & v2 ai_note
    det = client.get(f"/api/questions/{qid}")
    assert det.status_code == 200
    assert det.json()["quiz"]["last_attempt"]["pct"] == 50
    assert det.json()["ai_note"]["summary"] == "Edited summary"
    assert "visuals" not in det.json()


def test_only_the_passages_that_answer_the_question_reach_the_writer(tmp_path: Path, monkeypatch) -> None:
    """The class III page shares every word with a class IV question; it must not get into the answer."""
    import app.brain.llm_verifier as llm_ver
    from app.brain.ai_tutor import generate_exam_answer

    db = Database(tmp_path / "rel.db")
    for name, text in (
        ("Tintinallis_EM.pdf", "Class III anti-arrhythmics such as amiodarone block potassium channels and prolong repolarization."),
        ("Rosens_EM.pdf", "Class IV anti-arrhythmics are the calcium channel blockers diltiazem and verapamil. They slow the AV node."),
    ):
        scan_book_pdf(_make_pdf(tmp_path / name, [text]), db, subject="Emergency Medicine")
    question = {"stem": "Class IV anti-arrhythmics", "marks": 2.0, "options": {}}
    settings = UserSettings(gemini_api_key="test-key", groq_api_key="")

    def write(blocks: dict[str, str]) -> dict:
        sid = find(blocks, "diltiazem")
        return {"opening": "", "sections": [{"heading": "Drugs", "points": [f"**Diltiazem** and verapamil [{sid}]"]}]}

    fake = FakeAI(["Class IV drugs"], ["diltiazem"], write)
    monkeypatch.setattr(llm_ver, "_invoke_single", fake)
    note = generate_exam_answer(question, [], db, settings)
    assert "amiodarone" in fake.prompts["select"][0].lower(), "The word search does find the class III page"
    assert "amiodarone" not in fake.prompts["write"][0].lower()
    assert note["sections"][0]["bullets"] == ["**Diltiazem** and verapamil [Rosen p. 1]"]

    # Far too long to write in the time: another model is asked, and the shortest draft is used if all overrun
    lengths = iter([300, 200, 250])

    def ramble(blocks: dict[str, str]) -> dict:
        n = next(lengths, 400)
        return {"sections": [{"heading": "Drugs", "points": [f"Diltiazem{' slows' * n} [{find(blocks, 'diltiazem')}]"]}]}

    fake = FakeAI(["Class IV drugs"], ["diltiazem"], ramble)
    monkeypatch.setattr(llm_ver, "_invoke_single", fake)
    note = generate_exam_answer(question, [], db, settings)
    assert len(fake.prompts["write"]) == 3
    assert note["sections"][0]["bullets"][0].count("slows") == 200

    # Nothing relevant in the books: say so instead of writing from memory
    monkeypatch.setattr(llm_ver, "_invoke_single", FakeAI(["Class IV drugs"], ["nothing matches this"], write))
    try:
        generate_exam_answer(question, [], db, settings)
        raise AssertionError("expected an error")
    except ValueError as exc:
        assert "do not cover" in str(exc)


def test_sync_puts_answers_on_the_right_question(tmp_path: Path) -> None:
    """Questions of one paper share an external_id, so synced answers must be matched by wording."""
    def make(name: str, stems: list[str]) -> Database:
        db = Database(tmp_path / name)
        db.insert_questions(None, [
            {"question_num": str(i), "stem": s, "raw_text": s, "external_id": "DNB Dec 2016 P-I", "question_type": "subjective"}
            for i, s in enumerate(stems, 1)
        ])
        return db

    src = make("src.db", ["CPR changes in 2015", "Targeted temperature management"])
    dst = make("dst.db", ["LEMON airway assessment", "Targeted temperature management", "CPR changes in 2015"])
    by_stem = {q["stem"]: q["id"] for q in src.list_questions()}
    src.upsert_question_ai_note(by_stem["Targeted temperature management"], {
        "schema_version": 3, "summary": "TTM answer", "sections": [{"heading": "A", "bullets": ["b"]}],
        "figures": [{"title": "TABLE 26-3", "section": 0}], "is_edited": True,
    })
    dst.apply_edit_bundle(src.export_edit_bundle())
    notes = {q["stem"]: dst.get_question_ai_note(q["id"]) for q in dst.list_questions()}
    assert notes["Targeted temperature management"]["summary"] == "TTM answer"
    assert notes["Targeted temperature management"]["figures"][0]["title"] == "TABLE 26-3"
    assert not notes["CPR changes in 2015"] and not notes["LEMON airway assessment"]
