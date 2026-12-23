"""Phones show the same flowcharts as computers, folded to fit. No box may be lost or covered."""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "backend/app/viva").glob("*.md")) + sorted((ROOT / "backend/app/summaries").glob("*.md"))
FLOW = re.compile(r"^:::flow (.+?)\n(.*?)^:::\s*$", re.M | re.S)


def _charts():
    return [{"title": f"{p.stem}: {m[1]}", "lines": m[2].split("\n")}
            for p in FILES for m in FLOW.finditer(p.read_text())]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_phone_layout_keeps_every_box():
    charts = _charts()
    assert len(charts) >= 41
    run = subprocess.run(["node", str(ROOT / "tests/phone_plans.js")], input=json.dumps(charts),
                         capture_output=True, text=True, check=True)
    for chart in json.loads(run.stdout):
        assert chart["plans"], f"{chart['title']}: no phone layout"
        for plan in chart["plans"]:
            assert plan["cols"] <= 3, f"{chart['title']}: too wide for a phone"
            assert set(plan["at"]) == set(chart["boxes"]), f"{chart['title']}: a box is missing on phones"
            taken = {}
            for box, at in plan["at"].items():
                for col in range(at["c1"], at["c2"] + 1):
                    assert 1 <= col <= plan["cols"], f"{chart['title']}: {box} is off the screen"
                    other = taken.setdefault((at["row"], col), box)
                    assert other == box, f"{chart['title']}: {box} covers {other}"


def test_nothing_is_written_only_for_phones():
    for path in FILES:
        assert not re.search(r"^phone:", path.read_text(), re.M), f"{path.name}: phones use the same chart"
