"""Stored viva answers: every question on the sheets is answered, and the page can draw it all."""
from __future__ import annotations

import re

import pytest

from test_summaries import BLOCKS, EDGE, KINDS, NODE, _blocks

from app.brain import viva

TOPICS = {t["id"]: viva.get_viva(t["id"]) for t in viva.list_viva()}
IDS = list(TOPICS)
# Questions on each handwritten or typed sheet, as counted when the answers were written.
SHEET_LINES = {
    "acute-mi": 25, "pulmonary-embolism": 10, "copd": 17, "pneumonia": 16, "sepsis": 17, "stroke": 15,
    "cns-infection": 16, "dka": 12, "hepatic-encephalopathy": 19, "paediatrics": 4,
}
ROSEN_LAST, TINTINALLI_LAST = 2526, 2050


def _parts(topic) -> list[dict]:
    return [*topic["sections"], *topic["questions"]]


def _text(topic) -> str:
    return "\n".join(p["body"] for p in _parts(topic))


def test_chest_pain_algorithm_comes_first():
    assert IDS[0] == "chest-pain"
    assert TOPICS["chest-pain"]["sections"] and not TOPICS["chest-pain"]["questions"]


def test_every_sheet_line_has_an_answer():
    found = {t["id"]: sum(len(q["sheet"]) for q in t["questions"]) for t in TOPICS.values() if t["questions"]}
    assert found == SHEET_LINES


@pytest.mark.parametrize("tid", IDS)
def test_topic_is_complete(tid):
    t = TOPICS[tid]
    assert all(t[k] for k in ("title", "icon", "blurb", "keywords"))
    assert ":::flow" in "".join(s["body"] for s in t["sections"]), "the topic needs an ED algorithm"
    for q in t["questions"]:
        assert q["sheet"], f"{q['q']}: which line of the sheet is this?"
        assert q["say"], f"{q['q']}: no spoken answer"
        assert q["group"], f"{q['q']}: no group"
        assert len(q["body"].split()) > 40, f"{q['q']}: too thin"
        assert re.search(r"\{[RT] |\[Std\]|\[U: ", q["body"]), f"{q['q']}: no source"


@pytest.mark.parametrize("tid", IDS)
def test_citations_can_be_read(tid):
    text = _text(TOPICS[tid])
    for ref in re.findall(r"\{([^}\n]*)\}", text):
        if re.match(r"(out|in|lane)=", ref):
            continue
        assert re.fullmatch(r"[RT] \d+(-\d+)?(, \d+(-\d+)?)*(; [RT] \d+(-\d+)?(, \d+(-\d+)?)*)*", ref), ref
        book = ""
        for b, first, last in re.findall(r"(?:([RT]) )?(\d+)(?:-(\d+))?", ref):
            book = b or book
            assert 1 <= int(first) <= int(last or first) <= (ROSEN_LAST if book == "R" else TINTINALLI_LAST), ref
            if book == "R":
                assert any(c["first"] <= int(first) <= c["last"] for c in TOPICS[tid]["rosen"]), f"{ref}: in no chapter"


@pytest.mark.parametrize("tid", IDS)
def test_blocks_and_tables(tid):
    for part in _parts(TOPICS[tid]):
        name = part.get("q") or part["title"]
        blocks = _blocks(part["body"])
        assert {b[0] for b in blocks} <= BLOCKS, name
        assert all(any(r.strip() for r in b[2]) for b in blocks), f"{name}: empty block"
        for kind, _, lines in blocks:
            if kind == "numbers":
                assert all(len(r.split("|")) == 2 for r in lines if r.strip()), name
        for table in re.findall(r"(?:^\|.*\n?)+", part["body"], re.M):
            rows = table.strip().split("\n")
            assert re.fullmatch(r"\|( ?:?-+:? ?\|)+", rows[1]), f"{name}: {rows[0]}"
            assert len({r.count("|") for r in rows}) == 1, f"{name}: uneven table {rows[0]}"


@pytest.mark.parametrize("tid", IDS)
def test_flowcharts(tid):
    for kind, title, lines in _blocks(_text(TOPICS[tid])):
        if kind != "flow":
            continue
        nodes, edges, taken = {}, [], set()
        for line in (ln.strip() for ln in lines if ln.strip() and not ln.startswith(">")):
            if m := NODE.match(line):
                assert m[1] not in nodes and m[5] in KINDS, f"{title}: {line}"
                nodes[m[1]] = m[6].split("|")[0].strip()
                cells = {(int(m[2]), c) for c in range(int(m[3]), int(m[4] or m[3]) + 1)}
                assert not cells & taken, f"{title}: box {m[1]} covers another box"
                taken |= cells
            else:
                m = EDGE.match(line)
                assert m and "{" not in (m[4] or ""), f"{title}: line not understood: {line}"
                edges.append((m[1], m[2]))
        assert max(c for _, c in taken) <= 5, title
        used = {n for e in edges for n in e}
        assert used == set(nodes), f"{title}: boxes and arrows do not match: {used ^ set(nodes)}"
        assert not {"yes", "no"} & {t.lower() for t in nodes.values()}, f"{title}: name the box, not just Yes or No"


def test_unknown_topic_is_not_served():
    assert viva.get_viva("nope") is None
    assert viva.get_viva("../main") is None
