from __future__ import annotations

import json
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.config import VISION_OCR_BIN


@dataclass
class OcrWord:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class OcrLine:
    text: str
    confidence: float
    x0: float
    y0: float
    x1: float
    y1: float
    words: list[OcrWord]


class OcrEngine:
    """Hybrid macOS Vision OCR (when running unsandboxed) with RapidOCR fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rapid_ocr = None
        self._vision_available: Optional[bool] = None

    def _get_rapid_ocr(self):
        with self._lock:
            if self._rapid_ocr is None:
                from rapidocr_onnxruntime import RapidOCR

                self._rapid_ocr = RapidOCR()
            return self._rapid_ocr

    def _try_vision_ocr(self, image_path: Path) -> Optional[list[OcrLine]]:
        if self._vision_available is False:
            return None
        if not VISION_OCR_BIN.exists():
            self._vision_available = False
            return None
        try:
            proc = subprocess.run(
                [str(VISION_OCR_BIN), str(image_path)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0:
                return None
            payload = json.loads(proc.stdout.strip() or "[]")
            if not payload or not payload[0].get("ok"):
                # Typical sandbox error (-6662 CVPixelBuffer): disable Vision for this process
                err = (payload[0].get("error") if payload else "") or ""
                if "-6662" in err or "CVPixelBuffer" in err:
                    self._vision_available = False
                return None
            self._vision_available = True
            lines: list[OcrLine] = []
            for item in payload[0].get("lines", []):
                words = [
                    OcrWord(
                        text=w["text"],
                        x0=float(w["x0"]),
                        y0=float(w["y0"]),
                        x1=float(w["x1"]),
                        y1=float(w["y1"]),
                    )
                    for w in item.get("words", [])
                ]
                lines.append(
                    OcrLine(
                        text=item["text"],
                        confidence=float(item.get("confidence", 0.9)),
                        x0=float(item["x0"]),
                        y0=float(item["y0"]),
                        x1=float(item["x1"]),
                        y1=float(item["y1"]),
                        words=words,
                    )
                )
            return lines
        except Exception:
            return None

    def _run_rapid_ocr(self, image_path: Path, img_w: int, img_h: int) -> list[OcrLine]:
        ocr = self._get_rapid_ocr()
        result, _ = ocr(str(image_path))
        if not result:
            return []
        lines: list[OcrLine] = []
        w_denom = max(1, img_w)
        h_denom = max(1, img_h)

        for entry in result:
            box, text, conf = entry[0], str(entry[1]).strip(), float(entry[2])
            if not text:
                continue
            xs = [float(p[0]) for p in box]
            ys = [float(p[1]) for p in box]
            x0 = max(0.0, min(1.0, min(xs) / w_denom))
            x1 = max(0.0, min(1.0, max(xs) / w_denom))
            y0 = max(0.0, min(1.0, min(ys) / h_denom))
            y1 = max(0.0, min(1.0, max(ys) / h_denom))

            # Synthesize proportional per-word bounding boxes across the line span
            words: list[OcrWord] = []
            total_chars = max(1, len(text))
            line_w = max(1e-4, x1 - x0)
            cursor = 0
            for token in text.split():
                idx = text.find(token, cursor)
                if idx < 0:
                    idx = cursor
                wx0 = x0 + (idx / total_chars) * line_w
                wx1 = x0 + ((idx + len(token)) / total_chars) * line_w
                words.append(OcrWord(text=token, x0=wx0, y0=y0, x1=wx1, y1=y1))
                cursor = idx + len(token)

            lines.append(OcrLine(text=text, confidence=conf, x0=x0, y0=y0, x1=x1, y1=y1, words=words))
        return lines

    def recognize_image(self, image_path: Path, img_w: int, img_h: int) -> tuple[list[OcrLine], str]:
        vision_lines = self._try_vision_ocr(image_path)
        if vision_lines is not None:
            return vision_lines, "apple_vision"
        return self._run_rapid_ocr(image_path, img_w, img_h), "rapidocr"


_ENGINE: Optional[OcrEngine] = None


def get_ocr_engine() -> OcrEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = OcrEngine()
    return _ENGINE
