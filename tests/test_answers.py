from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.brain import doubt_chat  # noqa: E402
from app.brain.answers import ANSWER_DIR, find_answer, has_answer, question_key, student_view  # noqa: E402
from app.config import UserSettings  # noqa: E402
from app.storage.db import Database  # noqa: E402

STEM = "Discuss the role of high-sensitivity troponin in chest pain evaluation. [5]"


@pytest.fixture(autouse=True)
def _clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app import config as cfg

    monkeypatch.setattr(cfg, "ENV_PATH", tmp_path / ".nonexistent.env")
    for var in ("SHARE_PASSCODE", "ADMIN_SECRET", "REQUIRE_LOCAL_PASSCODE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(doubt_chat, "_used", {})


def test_questions_match_by_text_whatever_the_marks_or_spacing() -> None:
    assert question_key(STEM) == question_key("discuss the role of High-sensitivity  troponin in chest pain evaluation")
    assert find_answer({"stem": STEM})["id"] == "hs-troponin"
    assert not has_answer({"stem": "A question nobody has answered. [5]"})


def test_every_indexed_answer_exists_and_students_see_no_citations() -> None:
    index = json.loads((ANSWER_DIR / "index.json").read_text())
    assert index
    for name, aid in {tuple(v) for v in index.values()}:
        answers = json.loads((ANSWER_DIR / f"{name}.json").read_text())["answers"]
        answer = next(a for a in answers if a["id"] == aid)
        seen = json.dumps(student_view(answer), ensure_ascii=False)
        assert "to_check" not in seen and "source_pages" not in seen
        for tag in ("[Rosen", "[Tintinalli", "[Std]", "[ACC", "[AHA", "[ESC"):
            assert tag not in seen, f"{aid} shows {tag}"


def test_chat_is_grounded_and_refuses_without_notes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db = Database(tmp_path / "a.db")
    sent: list[str] = []

    def fake(prompt: str, settings: UserSettings, max_tokens: int):
        sent.append(prompt)
        return "**Repeat it** at 1-2 hours [Rosen p. 206]", "test", "test"

    monkeypatch.setattr(doubt_chat, "call_llm_with_meta", fake)
    ask = [{"role": "user", "text": "When do I repeat it?"}]
    assert doubt_chat.reply(db, UserSettings(), {"id": 1, "stem": STEM}, "", ask) == "**Repeat it** at 1-2 hours"
    assert "### STORED ANSWER" in sent[0] and "STUDENT: When do I repeat it?" in sent[0]
    assert "no notes" in doubt_chat.reply(db, UserSettings(), {"id": 2, "stem": "Unanswered"}, "", ask)
    assert len(sent) == 1, "the model must not be called without checked text"


def test_doubt_endpoint_limits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app import main

    monkeypatch.setattr(main, "db", Database(tmp_path / "b.db"))
    client = TestClient(main.app)
    body = {"topic": "chest-pain", "messages": [{"role": "user", "text": "Why aspirin?"}]}
    monkeypatch.setattr(main, "is_llm_configured", lambda s: False)
    assert client.post("/api/doubt", json=body).status_code == 503
    monkeypatch.setattr(main, "is_llm_configured", lambda s: True)
    monkeypatch.setattr(main, "doubt_reply", lambda *a: "ok")
    monkeypatch.setattr(doubt_chat, "DAILY_LIMIT", 2)
    assert [client.post("/api/doubt", json=body).status_code for _ in range(3)] == [200, 200, 429]
    long = {"topic": "chest-pain", "messages": [{"role": "user", "text": "x" * 700}]}
    assert client.post("/api/doubt", json=long).status_code == 400


def test_answers_fit_their_marks_and_answer_only_what_was_asked() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import content

    for name, data in content.answer_files().items():
        for a in data["answers"]:
            if a["kind"] == "written":
                assert content.check_exam_form(a)[0] == [], f"{name}: {a['id']}"
    good = {
        "marks": 2, "opening": "One line.", "asks": [{"part": "Causes", "under": ["Causes"]}],
        "sections": [{"heading": "Causes", "bullets": ["A cause [Rosen p. 1]"]}],
    }
    assert content.check_exam_form(good)[0] == []
    assert content.words_of(good) == 5, "citations are not written by the student"
    for bad in (
        {"asks": []},
        {"marks": None},
        {"traps": [{"trap": "x", "truth": "y"}]},
        {"opening": "word " * 101},
        {"sections": good["sections"] + [{"heading": "Extra", "bullets": ["Not asked"]}]},
    ):
        assert content.check_exam_form({**good, **bad})[0], bad
