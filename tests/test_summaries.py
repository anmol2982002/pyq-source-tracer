"""Every stored chapter summary must be complete enough for the page to draw it."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.brain import summaries  # noqa: E402

BLOCKS = {"key", "alert", "tip", "update", "check", "mnemonic", "timeline", "numbers", "proc", "recall", "flow"}
KINDS = {"start", "ask", "do", "danger", "ok", "note"}
CHAPTERS = {c["id"]: c for c in summaries.list_summaries()}
READY = [i for i, c in CHAPTERS.items() if c["ready"]]

NODE = re.compile(r"^(\w+)\s+@(\d+),(\d+)(?:-(\d+))?\s+(\w+)\s*\|\s*(.+)$")
EDGE = re.compile(r"^(\w+)\s*(?:->|~>)\s*(\w+)\s*(?:\{([^}]*)\})?\s*(?::\s*(.*))?$")


def _blocks(body: str) -> list[tuple[str, str, list[str]]]:
    """(name, title, lines) of each block; also checks that blocks open and close in pairs."""
    out, stack = [], []
    for n, line in enumerate(body.split("\n"), 1):
        m = re.match(r"^:::(\w+)\s*(.*)$", line)
        if m:
            stack.append((m[1], m[2], []))
        elif re.match(r"^:::\s*$", line):
            assert stack, f"line {n}: ':::' closes nothing"
            out.append(stack.pop())
        elif stack:
            stack[-1][2].append(line)
    assert not stack, f"block not closed: {stack[-1][0]} {stack[-1][1]}"
    return out


def _pages(ref: str) -> list[int]:
    return [int(p) for p in re.findall(r"\d+", ref)]


def test_index_lists_the_whole_book_once():
    assert len(CHAPTERS) == 208
    assert [str(i) for i in range(1, 193)] == [i for i in CHAPTERS if not i.startswith("e")]


def test_every_file_belongs_to_a_chapter():
    ids = {p.stem.removeprefix("ch-") for p in summaries.SUMMARIES_DIR.glob("ch-*.md")}
    assert ids == set(READY)


@pytest.mark.parametrize("cid", READY)
def test_header_and_page_references(cid):
    ch = summaries.get_summary(cid)
    for key in ("authors", "pages", "blurb", "keywords"):
        assert ch[key], f"header is missing {key}"
    first, last = _pages(ch["pages"])
    for ref in re.findall(r"^##+ .*\{p ([^}]+)\}\s*$", ch["body"], re.M):
        assert all(first <= p <= last for p in _pages(ref)), f"page {ref} is outside the chapter"
    for other in re.findall(r"\[\[(e?\d+)\]\]", ch["body"]):
        assert other in CHAPTERS, f"link to unknown chapter {other}"


@pytest.mark.parametrize("cid", READY)
def test_blocks_and_tables(cid):
    body = summaries.get_summary(cid)["body"]
    blocks = _blocks(body)
    assert body.startswith(":::key"), "start with the one-minute box"
    assert {b[0] for b in blocks} <= BLOCKS
    assert {"numbers", "recall"} <= {b[0] for b in blocks}
    for name, _, lines in blocks:
        rows = [r for r in lines if r.strip()]
        assert rows, f"{name} block is empty"
        if name in {"numbers", "recall"}:
            assert all(len(r.split("|")) == 2 for r in rows), f"{name}: each row needs two parts"
    for table in re.findall(r"(?:^\|.*\n?)+", body, re.M):
        widths = {len(r.strip().strip("|").split("|")) if not r.rstrip().endswith("| |") else None
                  for r in table.strip().split("\n")} - {None}
        assert len(widths) == 1, f"uneven table: {table[:80]}"


@pytest.mark.parametrize("cid", READY)
def test_flowcharts(cid):
    for name, title, lines in _blocks(summaries.get_summary(cid)["body"]):
        if name != "flow":
            continue
        nodes, edges, taken = {}, [], set()
        for line in filter(None, (ln.strip() for ln in lines)):
            if line.startswith(">"):
                continue
            if m := NODE.match(line):
                assert m[1] not in nodes, f"{title}: box {m[1]} appears twice"
                assert m[5] in KINDS, f"{title}: unknown kind {m[5]}"
                nodes[m[1]] = m[6].split("|")[0].strip()
                cells = {(int(m[2]), c) for c in range(int(m[3]), int(m[4] or m[3]) + 1)}
                assert not cells & taken, f"{title}: box {m[1]} covers another box"
                taken |= cells
            else:
                m = EDGE.match(line)
                assert m, f"{title}: line not understood: {line}"
                edges.append((m[1], m[2]))
        assert max(c for _, c in taken) <= 5, f"{title}: too many columns"
        used = {n for e in edges for n in e}
        assert used == set(nodes), f"{title}: boxes and arrows do not match: {used ^ set(nodes)}"
        assert not {"yes", "no"} & {t.lower() for t in nodes.values()}, f"{title}: name the box, not just Yes or No"


def test_unknown_chapter_is_not_served():
    assert summaries.get_summary("999") is None
    assert summaries.get_summary("../secret") is None
