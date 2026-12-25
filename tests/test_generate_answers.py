"""The bulk script: fills only what is missing, shares repeats, keeps edits, survives AI limits."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
for p in (ROOT_DIR / "backend", ROOT_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import generate_answers as script  # noqa: E402
from app.config import UserSettings  # noqa: E402
from app.storage.db import Database  # noqa: E402


def _note(summary: str, checked: bool = True, **extra) -> dict:
    return {"schema_version": 4, "summary": summary, "sections": [{"heading": "A", "bullets": ["b"]}],
            "figures": [{"title": "TABLE 1", "section": 0}], "verification": {"relevance_checked": checked}, "model": "m",
            "times_extended": 2, **extra}


@pytest.fixture
def bank(tmp_path: Path, monkeypatch):
    db = Database(tmp_path / "bank.db")
    stems = [("Management of dog bite. [5]", 5), ("Management of dog bite [5]", 5), ("Management of dog bite", 10),
             ("Edited by hand", 5), ("Older answer", 5), ("Not in books", 5)]
    ids = db.insert_questions(None, [
        {"question_num": str(i), "stem": s, "raw_text": s, "marks": m, "question_type": "subjective"} for i, (s, m) in enumerate(stems, 1)
    ])
    db.upsert_question_ai_note(ids[3], _note("mine", is_edited=True, schema_version=2))
    db.upsert_question_ai_note(ids[4], _note("old", schema_version=2))
    monkeypatch.setattr(script, "DB_PATH", tmp_path / "bank.db")
    monkeypatch.setattr(script, "LOG_PATH", tmp_path / "log.txt")
    monkeypatch.setattr(script, "restore_hf_edits_snapshot", lambda db: {})
    monkeypatch.setattr(script, "RETRY_WAITS", (0, 0))
    monkeypatch.setattr(script.Runner.__init__, "__defaults__", ((0, 0),))
    monkeypatch.setattr(script.subprocess, "Popen", lambda *a, **k: None)
    monkeypatch.setattr(UserSettings, "load", classmethod(lambda cls: UserSettings(gemini_api_key="k", groq_api_key="g")))
    return db, ids


def test_fills_missing_answers_and_leaves_the_rest(bank, monkeypatch) -> None:
    db, ids = bank
    calls: list[int] = []

    def fake(q, mappings, database, settings, tracer=None):
        assert settings.strong_models_only
        calls.append(q["id"])
        if q["stem"] == "Not in books":
            raise ValueError("Rosen and Tintinalli do not cover this question")
        # The first try has no relevance check, so it must be written again
        return database.upsert_question_ai_note(q["id"], _note(f"answer {q['id']}", checked=calls.count(q["id"]) > 1))

    monkeypatch.setattr(script, "generate_exam_answer", fake)
    assert script.main([]) == 0
    summary = [db.get_question_ai_note(i)["summary"] if db.get_question_ai_note(i) else None for i in ids]
    assert summary == [f"answer {ids[0]}", f"answer {ids[0]}", f"answer {ids[2]}", "mine", "old", None]
    assert db.get_question_ai_note(ids[1])["figures"][0]["title"] == "TABLE 1"
    assert ids[1] not in calls, "The same question with the same marks is copied, not written again"
    assert "do not cover" in script.LOG_PATH.read_text()

    # A second run has nothing to do except the question the books lack; --extend adds to the short one only
    calls.clear()
    script.main([])
    assert calls == [ids[5]]
    calls.clear()
    monkeypatch.setattr(script, "extend_exam_answer", lambda q, maps, note, database, settings, tracer=None: (
        calls.append(q["id"]), database.upsert_question_ai_note(q["id"], _note(note["summary"] + " and more")))[1])
    script.main(["--extend"])
    assert calls == [ids[4]] and db.get_question_ai_note(ids[4])["summary"] == "old and more"
    assert db.get_question_ai_note(ids[3])["summary"] == "mine"


def test_waits_out_a_minute_limit_with_the_same_model(monkeypatch) -> None:
    import app.brain.llm_verifier as llm

    naps: list[float] = []
    tried: list[str] = []

    def limited(provider, model, prompt, settings, max_tokens=0, json_mode=False):
        tried.append(model)
        if len(tried) == 1:
            raise RuntimeError("Gemini HTTP 429: limit: 15, requests per minute. Please retry in 14.3s.")
        return '{"ok": true}'

    monkeypatch.setattr(llm, "_invoke_single", limited)
    monkeypatch.setattr(llm.time, "sleep", naps.append)
    llm.call_llm_json("x", UserSettings(gemini_api_key="k", strong_models_only=True), light=True)
    assert tried[0] == tried[1] and naps == [15.3]
    # A daily limit is not worth waiting for, and the button in the app never makes the reader wait
    assert llm._minute_limit_wait("HTTP 429: requests per day. Please retry in 14.3s.") is None
    tried.clear(), naps.clear()
    llm.call_llm_json("x", UserSettings(gemini_api_key="k"), light=True)
    assert tried[0] != tried[1] and not naps


def test_left_alone_it_waits_out_the_daily_limit_and_finishes(bank, monkeypatch, capsys) -> None:
    db, ids = bank
    calls: list[int] = []
    monkeypatch.setattr(script, "HOLD_DAY_LIMIT", 0.01)
    monkeypatch.setattr(script, "HOLD_OTHER", 0.01)

    def flaky(q, mappings, database, settings, tracer=None):
        calls.append(q["id"])
        if len(calls) <= 12:
            raise RuntimeError("Gemini HTTP 429: quota exceeded, requests per day")
        if q["id"] == ids[2] and calls.count(ids[2]) < 6:
            raise RuntimeError("The AI reply could not be matched to the books. Please try again.")
        return database.upsert_question_ai_note(q["id"], _note("written"))

    monkeypatch.setattr(script, "generate_exam_answer", flaky)
    assert script.main([]) == 0
    assert all(db.get_question_ai_note(i) for i in ids)
    assert "Waiting, next try" in capsys.readouterr().out


def test_one_bad_question_does_not_hold_up_the_run(bank, monkeypatch) -> None:
    db, ids = bank
    monkeypatch.setattr(script, "HOLD_OTHER", 0.01)

    def fake(q, mappings, database, settings, tracer=None):
        if q["id"] == ids[2]:
            raise RuntimeError("unusable reply")
        return database.upsert_question_ai_note(q["id"], _note("written"))

    monkeypatch.setattr(script, "generate_exam_answer", fake)
    assert script.main([]) == 0
    assert not db.get_question_ai_note(ids[2]) and db.get_question_ai_note(ids[5])


def test_a_refused_key_stops_at_once(bank, monkeypatch, capsys) -> None:
    def refuse(*a, **k):
        raise RuntimeError("Gemini HTTP 400: API key not valid. Please pass a valid API key.")

    monkeypatch.setattr(script, "generate_exam_answer", refuse)
    assert script.main([]) == 1
    assert "key in .env was refused" in capsys.readouterr().out
