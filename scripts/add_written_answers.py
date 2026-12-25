"""Turns the written answers in scripts/answers/*.md into stored PYQ answers.

  python scripts/add_written_answers.py            check only: pages, numbers, figures, length
  python scripts/add_written_answers.py --save     also store them; a question that already has an answer is left alone
  python scripts/add_written_answers.py --replace  also refresh answers this script stored earlier (never hand-edited ones)
  python scripts/add_written_answers.py --replace-ai  as --replace, and also take the place of answers other AI models wrote
                                                      (never hand-edited ones)
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.brain import evidence, visuals  # noqa: E402
from app.storage.db import Database  # noqa: E402

PROVIDER = "claude-written"
MODEL = "claude-opus-5-6"
CHIP = re.compile(r"\[(Rosen|Tintinalli) p\. (\d+)(?:-(\d+))?\]")
# Rosen's printed number trails the PDF page by a different amount in each stretch of the book
ROSEN_OFFSETS = [(1, 23, 18), (24, 33, 20), (34, 41, 22), (45, 50, 23), (51, 60, 25), (62, 76, 27), (78, 95, 29), (103, 103, 33), (287, 291, 69), (296, 301, 71),
                 (800, 820, 134), (855, 863, 143), (887, 887, 143), (890, 917, 146), (928, 928, 148), (1029, 1029, 170), (1417, 1421, 238), (1456, 1458, 243), (1504, 1504, 251), (1518, 1524, 255),
                 (1528, 1537, 259), (1553, 1553, 261), (1736, 1737, 281), (1803, 1803, 291), (1840, 1840, 301), (1895, 1896, 315), (2080, 2100, 359), (2317, 2317, 386), (2328, 2328, 389)]
# Drawings the detector cuts short, or whose caption it does not see: (label, title, box on the page)
CUSTOM = {
    ("T", 166, "FIGURE 18-28"): ("FIGURE 18-28", "Brugada ECG pattern", [0.5294, 0.798, 0.96, 0.955]),
    ("T", 109, "FIGURE 13-3"): ("FIGURE 13-3", "Oxygen delivery and consumption", [0.4852, 0.058, 0.9141, 0.3926]),
    ("T", 148, "FIGURE 18-2"): ("FIGURE 18-2", "Treatment of narrow-complex tachycardia", [0.0882, 0.0555, 0.9533, 0.4072]),
    ("T", 190, "FIGURE 22-1"): ("FIGURE 22-1", "Hand and rescuer position for chest compression", [0.0884, 0.0522, 0.93, 0.4857]),
    ("T", 247, "FIGURE 31-3"): ("FIGURE 31-3", "Vascular anatomy of the neck", [0.492, 0.695, 0.9, 0.95]),
    ("T", 251, "FIGURE 31-10"): ("FIGURE 31-10", "Anatomy of the subclavian vein", [0.0492, 0.5842, 0.845, 0.9349]),
    ("T", 252, "FIGURE 31-12"): ("FIGURE 31-12", "Infraclavicular approach to the subclavian vein", [0.0884, 0.735, 0.4976, 0.9352]),
    ("T", 259, "FIGURE 32-4"): ("FIGURE 32-4", "Central venous pressure waveform", [0.4902, 0.056, 0.9141, 0.3059]),
    ("T", 263, "FIGURE 33-1"): ("FIGURE 33-1", "Placement of transcutaneous pacing electrodes", [0.049, 0.0565, 0.9141, 0.4494]),
    ("T", 126, "CAPNOGRAMS"): ("FIGURE 16-2", "Capnogram tracings", [0.0882, 0.045, 0.9533, 0.612]),
    ("T", 223, "FIGURE 28-5"): ("FIGURE 28-5", "Supraglottic airway devices", [0.049, 0.045, 0.914, 0.668]),
    ("T", 296, "FIGURE 37-1"): ("FIGURE 37-1", "Normal capnogram", [0.0882, 0.043, 0.5122, 0.3483]),
    ("T", 128, "FIGURE 17-1"): ("FIGURE 17-1", "Distribution of body water when water or salt is added", [0.086, 0.046, 0.957, 0.418]),
    ("T", 201, "FIGURE 24-5"): ("FIGURE 24-5", "Ventricular fibrillation", [0.486, 0.595, 0.915, 0.677]),
    ("T", 201, "FIGURE 24-8"): ("FIGURE 24-8", "Pulseless electrical activity", [0.486, 0.865, 0.915, 0.95]),
    ("T", 220, "FIGURE 28-3"): ("FIGURE 28-3", "Bag-valve mask", [0.527, 0.047, 0.953, 0.25]),
    ("T", 236, "FIGURE 29B-3"): ("FIGURE 29B-3", "Pressure waveform with low lung compliance", [0.085, 0.8, 0.514, 0.95]),
    ("T", 250, "FIGURE 31-7"): ("FIGURE 31-7", "Central approach to the internal jugular vein", [0.525, 0.05, 0.945, 0.34]),
    ("T", 254, "FIGURE 31-17"): ("FIGURE 31-17", "Intraosseous needle position in the proximal tibia", [0.085, 0.735, 0.513, 0.94]),
    ("T", 254, "FIGURE 31-18"): ("FIGURE 31-18", "Technique for intraosseous placement", [0.525, 0.338, 0.955, 0.787]),
    ("T", 256, "FIGURE 31-22"): ("FIGURE 31-22", "Integral-guidewire technique for arterial cannulation", [0.525, 0.046, 0.956, 0.626]),
    ("R", 39, "Fig. 1.16"): ("Fig. 1.16", "Disposable flexible video bronchoscope", [0.075, 0.272, 0.497, 0.66]),
    ("R", 94, "Fig. 6.4"): ("Fig. 6.4", "Pain scales", [0.14, 0.068, 0.87, 0.402]),
    ("T", 228, "FIGURE 29A-9"): ("FIGURE 29A-9", "Gum elastic bougie", [0.52, 0.045, 0.955, 0.45]),
    ("T", 131, "FIGURE 17-2"): ("FIGURE 17-2", "Adaptation of brain volume to hyponatraemia", [0.045, 0.56, 0.468, 0.94]),
    ("T", 1729, "FIGURE 257-1"): ("FIGURE 257-1", "Cerebral autoregulation in brain injury", [0.045, 0.047, 0.92, 0.328]),
    ("R", 110, "Fig. 7.1"): ("Fig. 7.1", "The sedation continuum", [0.17, 0.737, 0.84, 0.96]),
    ("R", 1037, "Fig. 65.1"): ("Fig. 65.1", "Flow of ions across the myocardial cell membrane", [0.07, 0.076, 0.497, 0.475]),
    ("R", 1040, "Fig. 65.6"): ("Fig. 65.6", "Mechanism of re-entry", [0.07, 0.314, 0.49, 0.497]),
    ("R", 1054, "BOX 65.11"): ("BOX 65.11", "HAS-BLED score", [0.5, 0.387, 0.93, 0.702]),
    ("R", 112, "BOX 7.2"): ("BOX 7.2", "Equipment for procedural sedation and analgesia", [0.07, 0.07, 0.497, 0.4]),
    ("R", 1659, "TABLE 106.1"): ("TABLE 106.1", "Mediators in anaphylaxis", [0.07, 0.07, 0.94, 0.308]),
    ("R", 1773, "Fig. 113.1"): ("Fig. 113.1", "Four major categories of acid-base disorder", [0.06, 0.073, 0.49, 0.343]),
    ("R", 23, "MALLAMPATI"): ("Fig. 1.3", "The Mallampati scale", [0.07, 0.465, 0.492, 0.825]),
}


def pdf_page(book: str, printed: int) -> int:
    if book == "Tintinalli":
        return printed + 45
    for lo, hi, off in ROSEN_OFFSETS:
        if lo <= printed <= hi:
            return printed + off
    raise ValueError(f"No page offset known for Rosen p. {printed}")


def printed_page(code: str, pdf: int) -> int:
    if code == "T":
        return pdf - 45
    for lo, hi, off in ROSEN_OFFSETS:
        if lo <= pdf - off <= hi:
            return pdf - off
    raise ValueError(f"No page offset known for Rosen PDF page {pdf}")


def parse(path: Path) -> list[dict]:
    out: list[dict] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        if line.startswith("@@"):
            ids, marks = line[2:].split("|")
            out.append({"ids": [int(i) for i in ids.split(",")], "marks": int(marks), "summary": "", "quick": [],
                        "sections": [], "figs": [], "none": "", "file": path.name})
            continue
        a = out[-1]
        if line.startswith("S:"):
            a["summary"] = line[2:].strip()
        elif line.startswith("Q:"):
            a["quick"].append(line[2:].strip())
        elif line.startswith("N:"):
            a["none"] = line[2:].strip()
        elif line.startswith("F:"):
            code, title = [p.strip() for p in line[2:].split("|")]
            a["figs"].append((code[0], int(code[1:]), title, max(0, len(a["sections"]) - 1)))
        elif line.startswith("# "):
            a["sections"].append({"heading": line[2:].strip(), "bullets": []})
        elif line.startswith("- "):
            a["sections"][-1]["bullets"].append(line[2:].strip())
        else:
            raise ValueError(f"{path.name}: cannot read line: {line}")
    return out


def cites(text: str) -> list[tuple[str, int]]:
    return [(b, p) for b, a, z in CHIP.findall(text) for p in range(int(a), int(z or a) + 1)]


def words(a: dict) -> int:
    body = " ".join([a["summary"], *[s["heading"] + " " + " ".join(s["bullets"]) for s in a["sections"]]])
    return len(CHIP.sub("", body).replace("[Guideline]", "").replace("*", "").split())


class Builder:
    def __init__(self) -> None:
        self.db = Database()
        self.books = {"T": dict(self.db.get_book(1)), "R": dict(self.db.get_book(2))}
        self.text: dict[tuple[str, int], str] = {}

    def page(self, book: str, printed: int) -> str:
        key = (book, printed)
        if key not in self.text:
            with sqlite3.connect(f"file:{ROOT}/data/index/tracer.db?mode=ro", uri=True) as c:
                r = c.execute("select raw_text from pages where book_id=? and pdf_page=?",
                              (1 if book == "Tintinalli" else 2, pdf_page(book, printed))).fetchone()
            self.text[key] = re.sub(r"\s+", " ", re.sub("\u00ad ?\\s?", "", r[0])) if r and r[0] else ""
        return self.text[key]

    def figure(self, code: str, pdf: int, title: str) -> dict | None:
        book = self.books[code]
        if (code, pdf, title) in CUSTOM:
            label, name, box = CUSTOM[(code, pdf, title)]
            c = {"pdf_page": pdf, "kind": "figure", "label": label, "title": f"{label} {name}", "bbox": box,
                 "image_url": visuals._build_crop_url(int(book["id"]), pdf, box)}
        else:
            want = re.compile(re.escape(title) + r"(?![\d-])", re.I)
            c = next((dict(x) for x in visuals.page_visual_candidates(self.db, book, pdf) if want.search(str(x["title"]))), None)
            if not c:
                return None
            c["label"] = title
        fig = evidence._to_figure(c, book)
        fig.pop("text", None)
        fig["printed_page"] = str(printed_page(code, pdf))
        return fig

    def cite(self, book: str, printed: int) -> dict:
        b = self.books[book[0]]
        return {"book_id": int(b["id"]), "book_title": b["title"], "book": book,
                "pdf_page": pdf_page(book, printed), "printed_page": str(printed)}

    def note(self, a: dict) -> dict:
        sections, seen = [], {}
        for s in a["sections"]:
            cs = {k: self.cite(*k) for k in cites(" ".join(s["bullets"]))}
            seen.update(cs)
            sections.append({**s, "citations": list(cs.values())})
        for k in cites(a["summary"]):
            seen.setdefault(k, self.cite(*k))
        figs = []
        for i, (code, pdf, title, sec) in enumerate(a["figs"], 1):
            f = self.figure(code, pdf, title)
            if f:
                figs.append({**f, "id": f"F{i}", "section": sec, "heading": a["sections"][sec]["heading"]})
        return {"summary": a["summary"], "sections": sections, "pearls": [], "citations": list(seen.values()),
                "tables": [], "flowchart_steps": [], "provider": PROVIDER, "model": MODEL, "is_edited": False,
                "schema_version": 4, "quick_revision": a["quick"], "figures": figs,
                "not_in_books": [],  # N: lines stay in the source file; the owner does not want them shown
                "books_used": sorted({b for b, _ in seen}),
                "verification": {"relevance_checked": True, "points_removed": 0}}

    def check(self, a: dict) -> list[str]:
        out = []
        # 2 handwritten pages for 5 marks: about 70 written words a mark, book tables and figures not counted
        n, want = words(a), max(120, a["marks"] * 70)
        if not 0.93 * want <= n <= 1.5 * want and a["marks"] > 1:
            out.append(f"length {n} for a target of {want}")
        for code, pdf, title, _ in a["figs"]:
            if not self.figure(code, pdf, title):
                out.append(f"figure not found: {code}{pdf} {title}")
        body = " ".join([a["summary"], *[b for s in a["sections"] for b in s["bullets"]]]).replace(",", "")
        for q in a["quick"]:
            extra = [x for x in re.findall(r"\d+(?:\.\d+)?", q.replace(",", "")) if not re.search(rf"(?<![\d.]){re.escape(x)}(?!\d|\.\d)", body)]
            if extra:
                out.append(f"quick line has {','.join(extra)}, not in the answer: {q}")
        for b in [a["summary"], *[b for s in a["sections"] for b in s["bullets"]]]:
            src = cites(b)
            if not src:
                continue
            pages = ""
            for k in src:
                try:
                    t = self.page(*k)
                except ValueError as e:
                    out.append(str(e))
                    continue
                pages += " " + t
            plain = CHIP.sub("", b)
            flat = pages.replace(",", "")
            miss = [x for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"\*\*\d+\. ", "**", plain).replace(",", ""))
                    if not re.search(rf"(?<![\d.]){re.escape(x)}(?![\d]|\.\d)", flat)]
            if miss:
                out.append(f"{','.join(miss)} not on {src}: {plain}")
        return out


def main() -> None:
    build = Builder()
    answers = [a for p in sorted((ROOT / "scripts" / "answers").glob("*.md")) for a in parse(p)]
    ids = [i for a in answers for i in a["ids"]]
    print(f"{len(answers)} answers for {len(ids)} questions" + (" — DUPLICATE IDS" if len(ids) != len(set(ids)) else ""))
    for a in answers:
        problems = build.check(a)
        print(f"{a['ids']} [{a['marks']}] {words(a)} words, {len(a['figs'])} figures" + "".join(f"\n    - {p}" for p in problems))
    if not {"--save", "--replace", "--replace-ai"} & set(sys.argv):
        return
    saved = kept = 0
    for a in answers:
        note = build.note(a)
        for qid in a["ids"]:
            old = build.db.get_question_ai_note(qid)
            ours = old and old.get("provider") == PROVIDER
            may = "--replace-ai" in sys.argv or ("--replace" in sys.argv and ours)
            if old and (old.get("is_edited") or not may):
                kept += 1
                print(f"left alone: {qid}" + (" (hand-edited)" if old.get("is_edited") else ""))
                continue
            build.db.upsert_question_ai_note(qid, note)
            saved += 1
    print(f"saved {saved}, left alone {kept}")


if __name__ == "__main__":
    main()
