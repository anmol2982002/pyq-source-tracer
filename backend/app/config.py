from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BOOKS_DIR = ROOT_DIR / "books_pdfs"
PYQS_DIR = ROOT_DIR / "pyq_pdfs"
DATA_DIR = ROOT_DIR / "data"
INDEX_DIR = DATA_DIR / "index"
MODELS_DIR = DATA_DIR / "models"
CROPS_DIR = DATA_DIR / "crops"
DB_PATH = INDEX_DIR / "tracer.db"
ENV_PATH = ROOT_DIR / ".env"
FRONTEND_DIR = ROOT_DIR / "frontend"
VISION_OCR_BIN = ROOT_DIR / "backend" / "bin" / "vision_ocr"

EMBED_MODEL_NAME = os.environ.get("PYQ_EMBED_MODEL", "BAAI/bge-base-en-v1.5")
RERANK_MODEL_NAME = os.environ.get("PYQ_RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-12-v2")
LOW_MEMORY_MODE = os.environ.get("LOW_MEMORY_MODE", "false").lower() in {"1", "true", "yes"}

# Scanning thresholds
MIN_NATIVE_CHARS_PER_PAGE = 45
MIN_IMAGE_AREA_RATIO_FOR_FIGURE_OCR = 0.14
OCR_RENDER_DPI = 200

# Chunking parameters
CHILD_TARGET_WORDS = 90
CHILD_MAX_WORDS = 135
PARENT_TARGET_WORDS = 360

# Retrieval & attribution calibration
RRF_K = 60
LEXICAL_TOP_K = 40
DENSE_TOP_K = 40
RERANK_CANDIDATES = 20
MAX_SOURCES_PER_QUESTION = 4
WEAK_MATCH_THRESHOLD = 0.28


def _load_dotenv_file(path: Path | None = None) -> None:
    target = path or ENV_PATH
    if not target.exists():
        return
    try:
        for raw_line in target.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            key = k.strip()
            val = v.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception:
        pass


_load_dotenv_file()


@dataclass
class UserSettings:
    gemini_api_key: str = ""
    groq_api_key: str = ""
    primary_model: str = "gemini-2.5-flash"
    strong_models_only: bool = False  # bulk runs wait for quota instead of falling back to weaker writers
    enable_llm_verifier: bool = False
    enable_figure_ocr: bool = True
    share_passcode: str = ""
    admin_secret: str = ""
    auth_cookie_secret: str = ""
    require_local_passcode: bool = False

    @classmethod
    def load(cls) -> "UserSettings":
        _load_dotenv_file()
        share_pc = os.environ.get("SHARE_PASSCODE", "").strip()
        admin_sec = os.environ.get("ADMIN_SECRET", "").strip()
        cookie_sec = os.environ.get("AUTH_COOKIE_SECRET", "").strip()
        if not cookie_sec:
            cookie_sec = f"pyq-tracer::{admin_sec}::{share_pc}::{DB_PATH}"
        return cls(
            gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
            groq_api_key=os.environ.get("GROQ_API_KEY", "").strip(),
            primary_model=os.environ.get("PYQ_PRIMARY_AI_MODEL", "gemini-2.5-flash").strip(),
            enable_llm_verifier=os.environ.get("PYQ_ENABLE_AUTO_VERIFIER", "false").lower() == "true",
            enable_figure_ocr=os.environ.get("PYQ_ENABLE_FIGURE_OCR", "true").lower() != "false",
            share_passcode=share_pc,
            admin_secret=admin_sec,
            auth_cookie_secret=cookie_sec,
            require_local_passcode=os.environ.get("REQUIRE_LOCAL_PASSCODE", "false").lower() == "true",
        )


def ensure_directories() -> None:
    for d in (BOOKS_DIR, PYQS_DIR, DATA_DIR, INDEX_DIR, MODELS_DIR, CROPS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def resolve_pdf_path(raw_path: str, filename: str, base_dir: Path) -> Path:
    """Resolves a stored PDF path across OS/container moves by falling back to `base_dir`."""
    p = Path(raw_path) if raw_path else Path()
    if raw_path and p.exists():
        return p
    name = filename or (p.name if raw_path else "")
    if name:
        direct = base_dir / name
        if direct.exists():
            return direct
        for cand in base_dir.rglob(name):
            if cand.is_file():
                return cand
    return p


def resolve_book_path(book: dict[str, Any]) -> Path:
    return resolve_pdf_path(str(book.get("file_path") or ""), str(book.get("filename") or ""), BOOKS_DIR)
