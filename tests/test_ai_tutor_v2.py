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

from app.brain.tracer import SourceTracer  # noqa: E402
from app.config import UserSettings  # noqa: E402
from app.ingestion.pdf_scanner import scan_book_pdf  # noqa: E402
from app.storage.db import Database  # noqa: E402


def _make_pdf(path: Path, pages: list[str]) -> Path:
    doc = pymupdf.open()
    for text in pages:
        pg = doc.new_page(width=595, height=842)
        pg.insert_textbox(pymupdf.Rect(50, 80, 545, 760), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path


def test_v2_dual_book_answer_verification_and_topic_quiz(tmp_path: Path, monkeypatch) -> None:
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

    calls: list[str] = []

    def fake_invoke(provider: str, model: str, prompt: str, settings, max_tokens: int = 1800, json_mode: bool = False):
        calls.append(prompt)
        if "Audit the draft answer" in prompt:
            assert json_mode is True
            return json.dumps(
                {
                    "coverage_pct": 96,
                    "checks_passed": ["All directives covered", "Drug doses verified"],
                    "guideline_notes": ["AHA recommends early epi in non-shockable and after 2nd shock in shockable rhythms."],
                    "missing_section": None,
                    "bonus_pearl": "Minimize peri-shock pauses to < 10 seconds [Guideline].",
                }
            )
        if "board-exam MCQ writer" in prompt:
            assert json_mode is True
            return json.dumps(
                {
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
            )
        # Main v2 adaptive exam answer
        assert json_mode is True
        assert "Tintinalli" in prompt
        assert "Comprehensive Long-Essay Script" in prompt
        return json.dumps(
            {
                "answer_style": "Resuscitation Algorithm",
                "summary": "Immediate **high-quality CPR** and **early defibrillation** drive survival [Rosen p. 1].",
                "quick_revision": ["Shock **200 J** biphasic immediately", "**Epi 1 mg IV** q3–5min", "**Amiodarone 300 mg IV**"],
                "sections": [
                    {
                        "heading": "Immediate Stabilization",
                        "bullets": ["Defibrillate at **200 J biphasic** [Rosen p. 1]."],
                        "citations": [{"book": "Rosen", "page": "1"}],
                    }
                ],
                "decision_tree": {
                    "title": "VF Arrest Pathway",
                    "nodes": [
                        {
                            "id": "n1",
                            "label": "Shockable rhythm?",
                            "detail": "Check pulse & rhythm",
                            "kind": "decision",
                            "branches": [
                                {"cond": "Yes (VF/pVT)", "to": "n2"},
                                {"cond": "No", "to": "n3"},
                            ],
                        },
                        {"id": "n2", "label": "Shock 200 J", "detail": "Resume CPR 2 min", "kind": "action", "branches": []},
                        {"id": "n3", "label": "CPR + Epi 1 mg", "detail": "Non-shockable lane", "kind": "endpoint", "branches": []},
                    ],
                },
                "timeline": {
                    "title": "First 10 Minutes",
                    "phases": [
                        {"time": "0–2 min", "title": "CPR & Shock", "actions": ["Start compressions", "Shock VF"]},
                        {"time": "2–6 min", "title": "Meds", "actions": ["Epi 1 mg IV", "Amiodarone 300 mg IV"]},
                    ],
                },
                "drug_cards": [
                    {
                        "drug": "Amiodarone",
                        "dose": "300 mg IV bolus",
                        "route": "IV",
                        "role": "Refractory VF",
                        "caution": "Hypotension/QT prolongation",
                        "source_tag": "Rosen p. 2",
                    }
                ],
                "scoring_criteria": None,
                "mnemonics": [{"title": "Reversible Causes", "hook": "5H & 5T", "breakdown": "Hypoxia, Hypovolemia…"}],
                "traps": [{"trap": "Giving atropine routinely", "truth": "Removed from cardiac arrest algorithm"}],
                "pearls": ["Check EtCO2 for ROSC."],
                "citations": [{"book": "Rosen", "page": "1"}],
            }
        )

    monkeypatch.setattr(llm_ver, "_invoke_single", fake_invoke)
    client = TestClient(app_main.app)

    traced = client.post(f"/api/questions/{qid}/trace")
    assert traced.status_code == 200

    # 1. Generate v2 adaptive answer with Pass 2 verification
    ans = client.post(f"/api/questions/{qid}/ai-answer?refresh=true")
    assert ans.status_code == 200
    data = ans.json()
    assert data["schema_version"] == 2
    assert data["answer_style"] == "Resuscitation Algorithm"
    assert len(data["books_used"]) == 2
    assert data["decision_tree"]["nodes"][0]["kind"] == "decision"
    assert data["timeline"]["phases"][0]["time"] == "0–2 min"
    assert data["drug_cards"][0]["drug"] == "Amiodarone"
    assert data["verification"]["status"] == "verified"
    assert data["verification"]["coverage_pct"] == 96
    assert any("peri-shock" in p for p in data["pearls"])

    # 2. Manual edit preserves v2 extras cleanly
    edited = client.patch(
        f"/api/questions/{qid}/ai-answer",
        json={"summary": "Edited summary", "sections": [{"heading": "Core", "bullets": ["Keep CPR running."]}], "pearls": ["Edited pearl"]},
    )
    assert edited.status_code == 200
    ed = edited.json()
    assert ed["is_edited"] is True
    assert ed["decision_tree"]["title"] == "VF Arrest Pathway"
    assert ed["drug_cards"][0]["drug"] == "Amiodarone"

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
    assert det.json()["ai_note"]["answer_style"] == "Resuscitation Algorithm"
