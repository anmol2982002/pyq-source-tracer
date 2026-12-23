from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.brain.learn import (  # noqa: E402
    LEARN_CONTENT_DIR,
    book_slug,
    get_learn_topic,
    list_book_chapters,
    list_learn_units,
    topic_tree,
)
from app.storage.db import Database  # noqa: E402


@pytest.fixture(autouse=True)
def _no_passcode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's `.env` passcode out of the tests."""
    from app import config as cfg

    monkeypatch.setattr(cfg, "ENV_PATH", tmp_path / ".nonexistent.env")
    for var in ("SHARE_PASSCODE", "ADMIN_SECRET", "REQUIRE_LOCAL_PASSCODE"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture()
def db(tmp_path: Path) -> Database:
    database = Database(tmp_path / "learn.db")
    book_id = database.create_or_reset_book(
        filename="t.pdf",
        file_path=str(tmp_path / "t.pdf"),
        file_hash="learn1",
        title="Tintinalli's Emergency Medicine",
        page_offset=-10,
        total_pages=60,
    )
    database.insert_sections(
        book_id,
        [
            {"title": "Section 3: Resuscitation", "level": 1, "start_pdf_page": 11, "end_pdf_page": 40},
            {"title": "11 Sudden Cardiac Death", "level": 2, "parent_temp_idx": 0, "start_pdf_page": 11, "end_pdf_page": 20},
            {"title": "12 Approach to Nontraumatic Shock", "level": 2, "parent_temp_idx": 0, "start_pdf_page": 21, "end_pdf_page": 40},
        ],
    )
    return database


def _write_notes(content_dir: Path, key: str) -> dict:
    notes = {"summary": "Shock early.", "sections": [{"heading": "Management", "bullets": ["CPR"]}]}
    content_dir.mkdir(parents=True, exist_ok=True)
    (content_dir / f"{key}.json").write_text(json.dumps(notes), encoding="utf-8")
    return notes


def _topics(units: list[dict]) -> dict[str, dict]:
    return {t["key"]: t for u in units for g in u["groups"] for t in g["topics"]}


def test_book_slug_is_short_and_url_safe() -> None:
    assert book_slug("Rosen's Emergency Medicine: Concepts") == "rosen"
    assert book_slug("Tintinalli’s Emergency Medicine") == "tintinalli"
    assert book_slug("") == "book"


def test_book_chapters_are_read_from_the_index(db: Database) -> None:
    [book] = list_book_chapters(db)
    [group] = book["groups"]
    assert group["title"] == "Resuscitation"
    assert [(c["key"], c["title"], c["start_page"]) for c in group["chapters"]] == [
        ("11", "Sudden Cardiac Death", 1),
        ("12", "Approach to Nontraumatic Shock", 11),
    ]


def test_topic_list_has_no_duplicates_and_every_topic_has_a_source() -> None:
    topics = [t for u in topic_tree() for g in u["groups"] for t in g["topics"]]
    keys = [t["key"] for t in topics]
    assert len(keys) == len(set(keys))
    refs = [(b, c) for t in topics for b in ("rosen", "tintinalli") for c in t.get(b, [])]
    assert len(refs) == len(set(refs))
    assert all(t.get("rosen") or t.get("tintinalli") for t in topics)


def test_topics_link_to_chapters_and_flag_notes(db: Database, tmp_path: Path) -> None:
    _write_notes(tmp_path / "notes", "shock")
    topics = _topics(list_learn_units(db, tmp_path / "notes"))
    ids = {c["key"]: c["id"] for b in list_book_chapters(db) for g in b["groups"] for c in g["chapters"]}
    assert topics["shock"]["chapter_ids"] == [ids["12"]]
    assert topics["adult-resuscitation-and-acls"]["chapter_ids"] == [ids["11"]]
    assert topics["shock"]["has_notes"] and not topics["asthma"]["has_notes"]


def test_topic_returns_notes_only_when_written(db: Database, tmp_path: Path) -> None:
    notes = _write_notes(tmp_path / "notes", "shock")
    shock = get_learn_topic(db, "shock", tmp_path / "notes")
    assert shock["notes"] == notes
    assert shock["unit"] == "resuscitation"
    assert [c["num"] for c in shock["chapters"]] == ["12"]
    assert get_learn_topic(db, "asthma", tmp_path / "notes")["notes"] is None
    assert get_learn_topic(db, "../secrets", tmp_path / "notes") is None


def test_learn_api(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    from app import main as main_mod

    monkeypatch.setattr(main_mod, "db", db)
    client = TestClient(main_mod.app)
    units = client.get("/api/learn")
    assert units.status_code == 200
    assert units.json()[0]["key"] == "resuscitation"
    assert client.get("/api/learn/shock").json()["title"] == "Shock"
    assert client.get("/api/learn/not-a-topic").status_code == 404


def test_shipped_notes_are_valid() -> None:
    """Every notes file in the repo parses and has the one required key."""
    for path in LEARN_CONTENT_DIR.glob("*.json"):
        notes = json.loads(path.read_text(encoding="utf-8"))
        assert path.stem in _topics([{"groups": u["groups"]} for u in topic_tree()]), path
        assert notes.get("sections"), path
        assert all(s.get("heading") for s in notes["sections"]), path
