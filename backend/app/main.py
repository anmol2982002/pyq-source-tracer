from __future__ import annotations

from collections import OrderedDict
import gzip
import hashlib
import hmac
import io
import json
import re
import shutil
import textwrap
import threading
import time
from pathlib import Path
from typing import Any, Optional

import pymupdf
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.brain.ai_tutor import generate_exam_answer, generate_topic_quiz, join_wrapped_lines
from app.brain.bbox_aligner import align_quote_to_page_words
from app.brain.frequency import compute_repeat_clusters, ensure_question_embeddings, find_similar_pyqs
from app.brain.llm_verifier import get_active_ai_summary, is_llm_configured
from app.brain.question_intel import classify_domains, enrich_question_intel
from app.brain.ssc_studio import (
    ensure_ssc_directory,
    generate_ssc_cgl_notes,
    resolve_ssc_book_path,
)
from app.brain.summaries import get_summary, list_summaries
from app.brain.tracer import SourceTracer
from app.brain.viva import get_viva, list_viva
from app.config import (
    BOOKS_DIR,
    CROPS_DIR,
    FRONTEND_DIR,
    LOW_MEMORY_MODE,
    PYQS_DIR,
    UserSettings,
    ensure_directories,
    resolve_book_path,
    resolve_pdf_path,
)
from app.ingestion.pdf_scanner import scan_book_pdf
from app.ingestion.pyq_scanner import (
    extract_text_from_question_image,
    parse_question_block,
    scan_pyq_pdf,
)
from app.storage.cloud_backup import (
    bootstrap_from_hf_dataset,
    ensure_book_pdf_from_hf,
    fetch_hf_byte_range,
    restore_hf_edits_snapshot,
    schedule_hf_edit_backup,
)
from app.storage.db import Database

ensure_directories()
bootstrap_from_hf_dataset()
db = Database()
restore_hf_edits_snapshot(db)
tracer = SourceTracer(db)


class JobTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.running: bool = False
        self.phase: str = "idle"
        self.message: str = "Ready"
        self.progress: int = 0
        self.total: int = 0
        self.last_error: str = ""
        self.updated_at: float = time.time()

    def start(self, phase: str, message: str, total: int = 0) -> bool:
        with self._lock:
            if self.running:
                return False
            self.running = True
            self.phase = phase
            self.message = message
            self.progress = 0
            self.total = total
            self.last_error = ""
            self.updated_at = time.time()
            return True

    def update(self, message: str, progress: Optional[int] = None, total: Optional[int] = None) -> None:
        with self._lock:
            self.message = message
            if progress is not None:
                self.progress = progress
            if total is not None:
                self.total = total
            self.updated_at = time.time()

    def finish(self, message: str = "Done", error: str = "") -> None:
        with self._lock:
            self.running = False
            self.phase = "error" if error else "idle"
            self.message = message
            self.last_error = error
            self.updated_at = time.time()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "running": self.running,
                "phase": self.phase,
                "message": self.message,
                "progress": self.progress,
                "total": self.total,
                "last_error": self.last_error,
                "updated_at": self.updated_at,
            }


jobs = JobTracker()

app = FastAPI(title="PYQ Source Tracer", version="1.0.0")


class SiteFiles(StaticFiles):
    """On the live site a browser keeps each file for good: its address changes whenever the file does (see index)."""

    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        resp = super().file_response(*args, **kwargs)
        scope = kwargs["scope"] if "scope" in kwargs else args[2]
        if LOW_MEMORY_MODE and b"v=" in scope.get("query_string", b""):
            resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return resp


if FRONTEND_DIR.exists():
    app.mount("/static", SiteFiles(directory=str(FRONTEND_DIR)), name="static")


# ---------------- Share Auth, Roles & GZip ----------------

SESSION_COOKIE_NAME = "pyq_session"
_SESSION_TTL_SECONDS = 30 * 24 * 3600
_PUBLIC_API_PATHS = {"/api/health", "/api/auth/status", "/api/auth/unlock", "/api/auth/logout"}


def _sign_session(role: str, expires_at: int, secret: str) -> str:
    payload = f"{role}|{expires_at}"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


def _verify_session(cookie_val: str, secret: str) -> Optional[str]:
    if not cookie_val or cookie_val.count("|") != 2:
        return None
    role, exp_str, sig = cookie_val.split("|", 2)
    if role not in {"editor", "admin"}:
        return None
    try:
        exp_ts = int(exp_str)
    except ValueError:
        return None
    if exp_ts < int(time.time()):
        return None
    expected = hmac.new(secret.encode("utf-8"), f"{role}|{exp_ts}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return role


def _is_direct_localhost(request: Request) -> bool:
    for hdr in ("x-forwarded-for", "cf-connecting-ip", "x-real-ip", "forwarded"):
        if request.headers.get(hdr):
            return False
    host = (request.client.host if request.client else "") or ""
    return host in {"127.0.0.1", "::1", "localhost"}


def _resolve_request_role(request: Request, settings: UserSettings) -> tuple[bool, str]:
    """Returns (auth_required, role) where role is 'admin' | 'editor' | 'visitor'."""
    passcode_configured = bool(settings.share_passcode or settings.admin_secret)
    if not passcode_configured:
        return False, "admin"

    sync_hdr = (request.headers.get("x-sync-secret") or "").strip()
    if sync_hdr:
        expected_sync = settings.admin_secret or settings.share_passcode
        if expected_sync and hmac.compare_digest(sync_hdr, expected_sync):
            return True, "admin"

    cookie_val = request.cookies.get(SESSION_COOKIE_NAME, "")
    cookie_role = _verify_session(cookie_val, settings.auth_cookie_secret)
    if cookie_role:
        return True, cookie_role

    if not settings.require_local_passcode and _is_direct_localhost(request):
        return True, "admin"

    return True, "visitor"


def _is_admin_only_route(method: str, path: str) -> bool:
    if path in {"/api/sync", "/api/books/upload", "/api/pyqs/upload", "/api/ai/batch-enhance", "/api/questions/trace-all"}:
        return True
    if path.startswith("/api/sync/edits"):
        return True
    if method == "DELETE" and (path.startswith("/api/books/") or path.startswith("/api/pyqs/")):
        return True
    if method == "PATCH" and path.startswith("/api/books/"):
        return True
    return False


def _is_ssc_studio_allowed(request: Request) -> bool:
    """True strictly for direct local owner sessions (disabled in cloud LOW_MEMORY_MODE & shared links)."""
    if LOW_MEMORY_MODE:
        return False
    if getattr(request.state, "role", "admin") != "admin":
        return False
    for hdr in ("x-forwarded-for", "cf-connecting-ip", "x-real-ip", "forwarded"):
        if request.headers.get(hdr):
            return False
    host = (request.client.host if request.client else "") or ""
    return host in {"127.0.0.1", "::1", "localhost", "testclient"}


@app.middleware("http")
async def access_control_middleware(request: Request, call_next):
    settings = UserSettings.load()
    auth_required, role = _resolve_request_role(request, settings)
    request.state.auth_required = auth_required
    request.state.role = role

    path = request.url.path
    if path.startswith("/api/") and path not in _PUBLIC_API_PATHS:
        if auth_required and role == "visitor":
            return JSONResponse({"detail": "Passcode required to access this workspace."}, status_code=401)
        if _is_admin_only_route(request.method, path) and role != "admin":
            return JSONResponse({"detail": "Admin permission required for library/sync operations."}, status_code=403)
        if path.startswith("/api/ssc") and not _is_ssc_studio_allowed(request):
            return JSONResponse({"detail": "SSC CGL Studio is available in local host mode only."}, status_code=403)

    return await call_next(request)


app.add_middleware(GZipMiddleware, minimum_size=500)


# ---------------- Schemas ----------------


class AuthUnlockRequest(BaseModel):
    passcode: str


class SyncEditsApplyRequest(BaseModel):
    ai_notes: list[dict[str, Any]] = []
    edited_mappings: list[dict[str, Any]] = []
    adhoc_questions: list[dict[str, Any]] = []
    latest_revision: int = 0


class BookPatchRequest(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    page_offset: Optional[int] = None


class TraceAdhocRequest(BaseModel):
    text: str
    book_ids: Optional[list[int]] = None
    save_to_bank: bool = False
    exam_name: str = ""
    year: Optional[int] = None


class TraceQuestionRequest(BaseModel):
    book_ids: Optional[list[int]] = None


class VerifyMappingRequest(BaseModel):
    status: str  # confirmed | rejected | unreviewed


class BatchAiRequest(BaseModel):
    mode: str = "uncertain"  # uncertain | answers
    max_confidence: float = 0.75
    limit: int = 40


class EditAiSectionPayload(BaseModel):
    heading: str
    bullets: list[str]
    citations: list[dict[str, Any]] = []


class EditAiAnswerRequest(BaseModel):
    summary: str = ""
    sections: list[EditAiSectionPayload] = []
    pearls: list[str] = []
    tables: Optional[list[dict[str, Any]]] = None
    flowchart_steps: Optional[list[dict[str, Any]]] = None


class TopicQuizGenerateRequest(BaseModel):
    count: int = 5
    difficulty: str = "mixed"
    refresh: bool = False


class TopicQuizAttemptRequest(BaseModel):
    score: int
    total: int
    pct: int
    answers: dict[str, int] = {}
    weak_areas: list[str] = []
    breakdown: dict[str, Any] = {}


class SscBookPatchRequest(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    page_offset: Optional[int] = None


class SscGenerateNotesRequest(BaseModel):
    ssc_book_id: int
    page_spec: str
    use_printed_pages: bool = False
    extra_focus: str = ""


class SscNotePatchRequest(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    exam_focus: Optional[str] = None
    summary: Optional[str] = None
    notes_sections: Optional[list[dict[str, Any]]] = None
    tables: Optional[list[dict[str, Any]]] = None
    memory_tricks: Optional[list[dict[str, Any]]] = None
    exam_traps: Optional[list[dict[str, Any]]] = None
    one_liners: Optional[list[str]] = None
    practice_mcqs: Optional[list[dict[str, Any]]] = None
    custom_notes: Optional[str] = None
    mastery: Optional[str] = None
    pinned: Optional[bool] = None


class SscFlashcardCreateRequest(BaseModel):
    front: str
    back: str
    hint: str = ""


class SscFlashcardPatchRequest(BaseModel):
    status: Optional[str] = None
    front: Optional[str] = None
    back: Optional[str] = None
    hint: Optional[str] = None


class EditMappingRequest(BaseModel):
    book_id: Optional[int] = None
    printed_page: Optional[str] = None
    pdf_page: Optional[int] = None
    matched_quote: Optional[str] = None
    explanation: Optional[str] = None


# ---------------- Background Runners ----------------


def _infer_subject_from_relpath(pdf_path: Path, base_dir: Path) -> str:
    try:
        rel = pdf_path.relative_to(base_dir)
        if len(rel.parts) >= 2:
            return rel.parts[0].replace("_", " ").replace("-", " ").strip()
    except Exception:
        pass
    return ""


def _run_full_sync_worker(auto_trace: bool = True, force_retrace: bool = False) -> None:
    try:
        book_pdfs = sorted(p for p in BOOKS_DIR.rglob("*.pdf") if not p.name.startswith("."))
        pyq_pdfs = sorted(p for p in PYQS_DIR.rglob("*.pdf") if not p.name.startswith("."))

        # Prune DB entries whose files were removed from disk (portable across OS moves)
        disk_book_paths = {str(p.resolve()) for p in book_pdfs}
        for existing_b in db.list_books():
            resolved_b = resolve_book_path(existing_b)
            if existing_b["file_path"] not in disk_book_paths and not (resolved_b.exists() and str(resolved_b.resolve()) in disk_book_paths):
                db.delete_book(int(existing_b["id"]))

        disk_pyq_paths = {str(p.resolve()) for p in pyq_pdfs}
        for existing_p in db.list_pyq_papers():
            resolved_p = resolve_pdf_path(str(existing_p.get("file_path") or ""), str(existing_p.get("filename") or ""), PYQS_DIR)
            if existing_p["file_path"] not in disk_pyq_paths and not (resolved_p.exists() and str(resolved_p.resolve()) in disk_pyq_paths):
                db.delete_pyq_paper(int(existing_p["id"]))

        total_files = len(book_pdfs) + len(pyq_pdfs)
        done = 0
        any_new_books = False

        for bp in book_pdfs:
            jobs.update(f"Scanning book: {bp.name}", progress=done, total=max(1, total_files))
            subj = _infer_subject_from_relpath(bp, BOOKS_DIR)
            res_b = scan_book_pdf(bp, db, subject=subj, progress_cb=lambda msg: jobs.update(msg))
            if res_b.get("status") == "ready":
                any_new_books = True
            tracer.invalidate_cache()
            done += 1

        for qp in pyq_pdfs:
            jobs.update(f"Parsing PYQs: {qp.name}", progress=done, total=max(1, total_files))
            subj = _infer_subject_from_relpath(qp, PYQS_DIR)
            scan_pyq_pdf(qp, db, subject=subj, progress_cb=lambda msg: jobs.update(msg))
            done += 1

        ensure_question_embeddings(db)

        if auto_trace and db.get_dashboard_stats()["books"] > 0:
            should_retrace_all = force_retrace or any_new_books
            status_filter = None if should_retrace_all else "untraced"
            edited_qids = db.get_user_edited_question_ids()
            questions = [
                q
                for q in db.list_questions(status_filter=status_filter, limit=5000)
                if int(q["id"]) not in edited_qids
            ]
            if questions:
                jobs.update(f"Tracing {len(questions)} questions against books...", progress=0, total=len(questions))
                for idx, q in enumerate(questions, start=1):
                    jobs.update(
                        f"Tracing Q{q.get('question_num') or q['id']} ({idx}/{len(questions)})",
                        progress=idx,
                        total=len(questions),
                    )
                    tracer.trace_question(q, save_to_db=True)

        jobs.finish("Sync & trace complete")
    except Exception as exc:
        jobs.finish(f"Sync failed: {exc}", error=str(exc))


def _run_trace_all_worker(only_untraced: bool = True, book_ids: Optional[list[int]] = None) -> None:
    try:
        edited_qids = db.get_user_edited_question_ids() if not only_untraced else set()
        questions = [
            q
            for q in db.list_questions(status_filter="untraced" if only_untraced else None, limit=3000)
            if int(q["id"]) not in edited_qids
        ]
        if not questions:
            jobs.finish("No questions to trace")
            return
        for idx, q in enumerate(questions, start=1):
            jobs.update(
                f"Tracing Q{q.get('question_num') or q['id']} ({idx}/{len(questions)})",
                progress=idx,
                total=len(questions),
            )
            tracer.trace_question(q, book_ids=book_ids, save_to_db=True)
        jobs.finish(f"Traced {len(questions)} questions")
    except Exception as exc:
        jobs.finish(f"Trace failed: {exc}", error=str(exc))


# ---------------- Endpoints ----------------


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_path = FRONTEND_DIR / "index.html"
    if not html_path.exists():
        return HTMLResponse("<h1>Frontend not found</h1>", status_code=404)

    def stamped(m: re.Match[str]) -> str:
        path = FRONTEND_DIR / m.group(1)
        return f"/static/{m.group(1)}?v={hashlib.sha256(path.read_bytes()).hexdigest()[:10]}" if path.is_file() else m.group(0)

    html = re.sub(r"/static/([\w.-]+)\?v=\w+", stamped, html_path.read_text(encoding="utf-8"))
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/api/health")
def health(request: Request) -> dict[str, Any]:
    role = getattr(request.state, "role", "admin")
    payload: dict[str, Any] = {"ok": True, "revision": db.get_revision_state()["revision"]}
    if role == "admin":
        payload["books_dir"] = str(BOOKS_DIR)
        payload["pyqs_dir"] = str(PYQS_DIR)
    return payload


@app.get("/api/auth/status")
def auth_status(request: Request) -> dict[str, Any]:
    settings = UserSettings.load()
    auth_required = getattr(request.state, "auth_required", False)
    role = getattr(request.state, "role", "admin")
    return {
        "auth_required": auth_required,
        "unlocked": role != "visitor",
        "role": role,
        "has_admin_login": bool(settings.admin_secret),
        "ssc_studio_enabled": _is_ssc_studio_allowed(request),
    }


@app.post("/api/auth/unlock")
def auth_unlock(req: AuthUnlockRequest, request: Request) -> JSONResponse:
    settings = UserSettings.load()
    code = req.passcode.strip()
    role: Optional[str] = None
    if settings.admin_secret and hmac.compare_digest(code, settings.admin_secret):
        role = "admin"
    elif settings.share_passcode and hmac.compare_digest(code, settings.share_passcode):
        role = "editor"
    elif not settings.share_passcode and not settings.admin_secret:
        role = "admin"

    if not role:
        raise HTTPException(status_code=401, detail="Incorrect passcode")

    exp_ts = int(time.time()) + _SESSION_TTL_SECONDS
    token = _sign_session(role, exp_ts, settings.auth_cookie_secret)
    resp = JSONResponse({"unlocked": True, "role": role})
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=is_https,
        max_age=_SESSION_TTL_SECONDS,
        path="/",
    )
    return resp


@app.post("/api/auth/logout")
def auth_logout() -> JSONResponse:
    resp = JSONResponse({"unlocked": False})
    resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return resp


@app.get("/api/stats")
def stats(request: Request) -> dict[str, Any]:
    role = getattr(request.state, "role", "admin")
    disk_books = len([p for p in BOOKS_DIR.rglob("*.pdf") if not p.name.startswith(".")])
    disk_pyqs = len([p for p in PYQS_DIR.rglob("*.pdf") if not p.name.startswith(".")])
    disk_info: dict[str, Any] = {
        "book_pdfs_on_disk": disk_books,
        "pyq_pdfs_on_disk": disk_pyqs,
    }
    if role == "admin":
        disk_info["books_dir"] = str(BOOKS_DIR)
        disk_info["pyqs_dir"] = str(PYQS_DIR)
    return {
        "counts": db.get_dashboard_stats(),
        "disk": disk_info,
        "job": jobs.snapshot(),
        "revision": db.get_revision_state()["revision"],
    }


@app.get("/api/events/revision")
def revision_events(since: int = Query(0, ge=0)) -> dict[str, Any]:
    return db.get_revision_state(since_revision=since)


@app.get("/api/sync/edits")
def export_edits_endpoint(since_revision: int = Query(0, ge=0)) -> dict[str, Any]:
    return db.export_edit_bundle(since_revision=since_revision)


@app.post("/api/sync/edits/apply")
def apply_edits_endpoint(req: SyncEditsApplyRequest) -> dict[str, Any]:
    res = db.apply_edit_bundle(req.model_dump())
    if any(res.values()):
        schedule_hf_edit_backup(db)
    return {"ok": True, **res, "revision": db.get_revision_state()["revision"]}


@app.get("/api/jobs/status")
def job_status() -> dict[str, Any]:
    return jobs.snapshot()


@app.post("/api/sync")
def sync_folders(auto_trace: bool = True, force_retrace: bool = False) -> dict[str, Any]:
    if not jobs.start("sync", "Starting folder scan..."):
        raise HTTPException(status_code=409, detail="Another scan/trace job is already running")
    t = threading.Thread(target=_run_full_sync_worker, args=(auto_trace, force_retrace), daemon=True)
    t.start()
    return {"started": True}


# ---------------- Books ----------------


@app.get("/api/books")
def list_books() -> list[dict[str, Any]]:
    return db.list_books()


@app.post("/api/books/upload")
async def upload_book(
    file: UploadFile = File(...),
    subject: str = Form(""),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    safe_name = Path(file.filename).name
    target = BOOKS_DIR / safe_name
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    if jobs.start("sync", f"Scanning {safe_name}..."):
        def _worker():
            try:
                scan_book_pdf(target, db, subject=subject, progress_cb=lambda m: jobs.update(m))
                tracer.invalidate_cache()
                jobs.finish(f"Indexed {safe_name}")
            except Exception as exc:
                jobs.finish(f"Error indexing {safe_name}: {exc}", error=str(exc))

        threading.Thread(target=_worker, daemon=True).start()
        return {"uploaded": True, "filename": safe_name, "background": True}
    return {"uploaded": True, "filename": safe_name, "background": False, "note": "Saved to books_pdfs/. Click Sync when current job finishes."}


@app.patch("/api/books/{book_id}")
def patch_book(book_id: int, req: BookPatchRequest) -> dict[str, Any]:
    updated = db.update_book_metadata(book_id, title=req.title, subject=req.subject, page_offset=req.page_offset)
    if not updated:
        raise HTTPException(status_code=404, detail="Book not found")
    return updated


@app.delete("/api/books/{book_id}")
def delete_book(book_id: int, delete_file: bool = False) -> dict[str, Any]:
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    db.delete_book(book_id)
    tracer.invalidate_cache()
    if delete_file:
        p = resolve_book_path(book)
        if p.exists():
            p.unlink()
    return {"deleted": True}


_DOC_LOCK = threading.Lock()
_OPEN_DOCS: dict[int, tuple[str, pymupdf.Document]] = {}
_PAGE_IMG_CACHE: OrderedDict[tuple[int, int, int], tuple[str, bytes]] = OrderedDict()
_REMOTE_PACK_CACHE: OrderedDict[tuple[int, int], tuple[str, bytes]] = OrderedDict()
_PAGE_CROP_CACHE: OrderedDict[tuple[int, int, int, int, int, int, int], bytes] = OrderedDict()
_MAX_CACHED_PAGE_IMAGES = 32 if LOW_MEMORY_MODE else 64
_MAX_CACHED_REMOTE_PACKS = 28 if LOW_MEMORY_MODE else 48
_MAX_CACHED_CROP_IMAGES = 48 if LOW_MEMORY_MODE else 128


def _get_open_doc_locked(book: dict[str, Any]) -> pymupdf.Document:
    """Returns a cached PyMuPDF Document handle; caller must hold `_DOC_LOCK`."""
    book_id = int(book["id"])
    resolved_p = resolve_book_path(book)
    if not resolved_p.exists() and not LOW_MEMORY_MODE:
        ensure_book_pdf_from_hf(book)
        resolved_p = resolve_book_path(book)
    file_path = str(resolved_p)
    cached = _OPEN_DOCS.get(book_id)
    if cached is None or cached[0] != file_path:
        if cached is not None:
            try:
                cached[1].close()
            except Exception:
                pass
        if not resolved_p.exists():
            raise HTTPException(status_code=404, detail="PDF file missing on disk")
        _OPEN_DOCS[book_id] = (file_path, pymupdf.open(file_path))
    return _OPEN_DOCS[book_id][1]


def _get_remote_page_image(book_id: int, pdf_page: int) -> Optional[tuple[str, bytes]]:
    """Loads a pre-rendered page slice from HF Dataset via HTTP Range (bounded in RAM)."""
    key = (book_id, pdf_page)
    with _DOC_LOCK:
        cached = _REMOTE_PACK_CACHE.get(key)
        if cached is not None:
            _REMOTE_PACK_CACHE.move_to_end(key)
            return cached

    entry = db.get_page_image_entry(book_id, pdf_page)
    if not entry:
        return None
    raw = fetch_hf_byte_range(
        str(entry["pack_path"]),
        int(entry["offset"]),
        int(entry["length"]),
    )
    if not raw:
        return None

    mime_type = str(entry.get("mime_type") or "image/webp")
    pair = (mime_type, raw)
    with _DOC_LOCK:
        _REMOTE_PACK_CACHE[key] = pair
        while len(_REMOTE_PACK_CACHE) > _MAX_CACHED_REMOTE_PACKS:
            _REMOTE_PACK_CACHE.popitem(last=False)
    return pair


def _load_pil_font(size: int = 15):
    from PIL import ImageFont

    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _render_text_preview_jpeg(book: dict[str, Any], pdf_page: int) -> bytes:
    """Synthesizes a crisp lightweight textbook reader JPEG when full PDF/page pack is unavailable."""
    from PIL import Image, ImageDraw

    book_id = int(book["id"])
    total_pages = int(book.get("total_pages") or 0)
    if pdf_page < 1 or (total_pages > 0 and pdf_page > total_pages):
        raise HTTPException(status_code=404, detail="Page out of range")

    title = str(book.get("title") or "Textbook")
    offset = int(book.get("page_offset") or 0)
    pr_page = pdf_page + offset if pdf_page + offset > 0 else pdf_page
    raw_txt = db.get_page_text_fallback(book_id, pdf_page).strip()

    img = Image.new("RGB", (820, 1080), (252, 250, 245))
    draw = ImageDraw.Draw(img)
    f_head = _load_pil_font(17)
    f_sub = _load_pil_font(13)
    f_body = _load_pil_font(14)

    draw.rectangle([0, 0, 820, 74], fill=(241, 238, 230))
    draw.line([(0, 74), (820, 74)], fill=(214, 210, 200), width=1)
    draw.text((28, 16), f"{title[:68]}", fill=(24, 34, 48), font=f_head)
    draw.text(
        (28, 44),
        f"Book p. {pr_page} (PDF p. {pdf_page})  •  Cloud Indexed Text View",
        fill=(92, 104, 118),
        font=f_sub,
    )

    y = 96
    if not raw_txt:
        raw_txt = (
            "Full textbook page image pack is not uploaded yet for this page.\n\n"
            "All matched quotes, explanations, tables, and AI Exam Tutor answers remain fully available on the left."
        )
    for para in raw_txt.splitlines():
        para_clean = " ".join(para.split())
        if not para_clean:
            y += 10
            continue
        for line in textwrap.wrap(para_clean, width=82):
            if y > 1030:
                draw.text((28, 1040), "… (continued on next page)", fill=(120, 128, 138), font=f_sub)
                break
            draw.text((28, y), line, fill=(32, 40, 50), font=f_body)
            y += 20
        if y > 1030:
            break

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=84)
    return buf.getvalue()


def _render_book_page_media(book: dict[str, Any], pdf_page: int, dpi: int = 165) -> tuple[str, bytes]:
    book_id = int(book["id"])
    dpi = max(96, min(260, dpi))
    cache_key = (book_id, pdf_page, dpi)

    with _DOC_LOCK:
        if cache_key in _PAGE_IMG_CACHE:
            _PAGE_IMG_CACHE.move_to_end(cache_key)
            return _PAGE_IMG_CACHE[cache_key]

    resolved_p = resolve_book_path(book)
    if resolved_p.exists():
        with _DOC_LOCK:
            doc = _get_open_doc_locked(book)
            if pdf_page < 1 or pdf_page > len(doc):
                raise HTTPException(status_code=404, detail="Page out of range")
            pix = doc[pdf_page - 1].get_pixmap(dpi=dpi, alpha=False)
            media = ("image/jpeg", pix.tobytes("jpeg", jpg_quality=88))
            _PAGE_IMG_CACHE[cache_key] = media
            if len(_PAGE_IMG_CACHE) > _MAX_CACHED_PAGE_IMAGES:
                _PAGE_IMG_CACHE.popitem(last=False)
            return media

    remote = _get_remote_page_image(book_id, pdf_page)
    if remote is not None:
        return remote

    if not LOW_MEMORY_MODE and ensure_book_pdf_from_hf(book):
        with _DOC_LOCK:
            doc = _get_open_doc_locked(book)
            if pdf_page < 1 or pdf_page > len(doc):
                raise HTTPException(status_code=404, detail="Page out of range")
            pix = doc[pdf_page - 1].get_pixmap(dpi=dpi, alpha=False)
            media = ("image/jpeg", pix.tobytes("jpeg", jpg_quality=88))
            _PAGE_IMG_CACHE[cache_key] = media
            if len(_PAGE_IMG_CACHE) > _MAX_CACHED_PAGE_IMAGES:
                _PAGE_IMG_CACHE.popitem(last=False)
            return media

    return ("image/jpeg", _render_text_preview_jpeg(book, pdf_page))


def _render_book_page_crop_jpeg(
    book: dict[str, Any],
    pdf_page: int,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    dpi: int = 185,
) -> bytes:
    book_id = int(book["id"])
    dpi = max(96, min(280, dpi))
    cx0, cy0 = max(0.0, min(1.0, x0)), max(0.0, min(1.0, y0))
    cx1, cy1 = max(0.0, min(1.0, x1)), max(0.0, min(1.0, y1))
    if cx1 - cx0 < 0.01 or cy1 - cy0 < 0.01:
        raise HTTPException(status_code=400, detail="Invalid crop rectangle")

    cache_key = (book_id, pdf_page, dpi, round(cx0 * 1000), round(cy0 * 1000), round(cx1 * 1000), round(cy1 * 1000))
    with _DOC_LOCK:
        if cache_key in _PAGE_CROP_CACHE:
            _PAGE_CROP_CACHE.move_to_end(cache_key)
            return _PAGE_CROP_CACHE[cache_key]

    resolved_p = resolve_book_path(book)
    if resolved_p.exists() or (not LOW_MEMORY_MODE and ensure_book_pdf_from_hf(book)):
        with _DOC_LOCK:
            doc = _get_open_doc_locked(book)
            if pdf_page < 1 or pdf_page > len(doc):
                raise HTTPException(status_code=404, detail="Page out of range")
            page = doc[pdf_page - 1]
            rect = page.rect
            clip = pymupdf.Rect(
                cx0 * rect.width,
                cy0 * rect.height,
                cx1 * rect.width,
                cy1 * rect.height,
            )
            pix = page.get_pixmap(dpi=dpi, clip=clip, alpha=False)
            img_bytes = pix.tobytes("jpeg", jpg_quality=90)
            _PAGE_CROP_CACHE[cache_key] = img_bytes
            if len(_PAGE_CROP_CACHE) > _MAX_CACHED_CROP_IMAGES:
                _PAGE_CROP_CACHE.popitem(last=False)
            return img_bytes

    remote = _get_remote_page_image(book_id, pdf_page)
    if remote is not None:
        from PIL import Image

        _, raw_bytes = remote
        with Image.open(io.BytesIO(raw_bytes)) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            left = max(0, int(cx0 * w))
            top = max(0, int(cy0 * h))
            right = min(w, max(left + 4, int(cx1 * w)))
            bottom = min(h, max(top + 4, int(cy1 * h)))
            cropped = rgb.crop((left, top, right, bottom))
            buf = io.BytesIO()
            cropped.save(buf, format="JPEG", quality=88)
            img_bytes = buf.getvalue()
        with _DOC_LOCK:
            _PAGE_CROP_CACHE[cache_key] = img_bytes
            if len(_PAGE_CROP_CACHE) > _MAX_CACHED_CROP_IMAGES:
                _PAGE_CROP_CACHE.popitem(last=False)
        return img_bytes

    # Fallback placeholder if visual crop pack isn't uploaded yet
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (520, 140), (244, 241, 234))
    dr = ImageDraw.Draw(im)
    f = _load_pil_font(14)
    dr.text((22, 44), f"Visual crop (Book p. {pdf_page}) awaits page-pack upload.", fill=(68, 78, 90), font=f)
    dr.text((22, 72), "Structured table data & citations remain accessible.", fill=(110, 120, 130), font=f)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=82)
    return buf.getvalue()


@app.get("/api/books/{book_id}/pdf")
def serve_book_pdf(book_id: int) -> FileResponse:
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    p = resolve_book_path(book)
    if not p.exists() and not LOW_MEMORY_MODE:
        ensure_book_pdf_from_hf(book)
        p = resolve_book_path(book)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Raw PDF file unavailable in low-memory cloud mode")
    return FileResponse(path=str(p), media_type="application/pdf", filename=book["filename"])


@app.get("/api/books/{book_id}/page/{pdf_page}/render")
def render_book_page(book_id: int, pdf_page: int, dpi: int = Query(165, ge=96, le=260)) -> Response:
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    media_type, img_bytes = _render_book_page_media(book, pdf_page, dpi=dpi)
    return Response(
        content=img_bytes,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )


@app.get("/api/books/{book_id}/page/{pdf_page}/crop")
def render_book_page_crop(
    book_id: int,
    pdf_page: int,
    x0: float = Query(..., ge=0.0, le=1.0),
    y0: float = Query(..., ge=0.0, le=1.0),
    x1: float = Query(..., ge=0.0, le=1.0),
    y1: float = Query(..., ge=0.0, le=1.0),
    dpi: int = Query(185, ge=96, le=280),
) -> Response:
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    img_bytes = _render_book_page_crop_jpeg(book, pdf_page, x0, y0, x1, y1, dpi=dpi)
    return Response(
        content=img_bytes,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )


@app.get("/api/summaries")
def chapter_summaries() -> list[dict[str, Any]]:
    return list_summaries()


def _readable_book_id(name: str) -> Optional[int]:
    """Page references open the book only where its PDF is on this computer."""
    book = next((b for b in db.list_books() if name in str(b.get("title", "")).lower()), None)
    return book["id"] if book and resolve_book_path(book).exists() else None


@app.get("/api/summaries/{chapter_id}")
def chapter_summary(chapter_id: str) -> dict[str, Any]:
    found = get_summary(chapter_id)
    if not found:
        raise HTTPException(status_code=404, detail="The notes for this chapter are not written yet")
    return {**found, "book_id": _readable_book_id("rosen")}


@app.get("/api/viva")
def viva_topics() -> list[dict[str, Any]]:
    return list_viva()


@app.get("/api/viva/{topic_id}")
def viva_topic(topic_id: str) -> dict[str, Any]:
    found = get_viva(topic_id)
    if not found:
        raise HTTPException(status_code=404, detail="This viva topic was not found")
    return {**found, "books": {"R": _readable_book_id("rosen"), "T": _readable_book_id("tintinalli")}}


@app.get("/api/books/{book_id}/heatmap")
def book_heatmap(book_id: int) -> dict[str, Any]:
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"book": book, **db.get_book_heatmap(book_id)}


@app.get("/api/books/{book_id}/page/{pdf_page}")
def book_page_detail(book_id: int, pdf_page: int) -> dict[str, Any]:
    page = db.get_page(book_id, pdf_page)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    mapped = db.get_page_mapped_questions(book_id, pdf_page)
    summary = db.get_page_pyq_summary(book_id, pdf_page)
    return {
        "pdf_page": page["pdf_page"],
        "printed_page": page["printed_page"],
        "is_ocr": bool(page["is_ocr"]),
        "raw_text": page["raw_text"],
        "pyq_summary": summary,
        "mapped_questions": mapped,
    }


# ---------------- PYQs & Questions ----------------


@app.get("/api/pyqs")
def list_pyq_papers() -> list[dict[str, Any]]:
    return db.list_pyq_papers()


@app.post("/api/pyqs/upload")
async def upload_pyq_pdf(
    file: UploadFile = File(...),
    subject: str = Form(""),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    safe_name = Path(file.filename).name
    target = PYQS_DIR / safe_name
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    if jobs.start("sync", f"Parsing PYQs from {safe_name}..."):
        def _worker():
            try:
                res = scan_pyq_pdf(target, db, subject=subject, progress_cb=lambda m: jobs.update(m))
                if db.get_dashboard_stats()["books"] > 0:
                    qs = db.list_questions(paper_id=res.get("paper_id"), status_filter="untraced", limit=1000)
                    for idx, q in enumerate(qs, start=1):
                        jobs.update(f"Tracing Q{q.get('question_num') or q['id']} ({idx}/{len(qs)})", progress=idx, total=len(qs))
                        tracer.trace_question(q, save_to_db=True)
                jobs.finish(f"Parsed & traced {safe_name}")
            except Exception as exc:
                jobs.finish(f"Error parsing {safe_name}: {exc}", error=str(exc))

        threading.Thread(target=_worker, daemon=True).start()
        return {"uploaded": True, "filename": safe_name, "background": True}
    return {"uploaded": True, "filename": safe_name, "background": False}


@app.delete("/api/pyqs/{paper_id}")
def delete_pyq_paper(paper_id: int, delete_file: bool = False) -> dict[str, Any]:
    papers = [p for p in db.list_pyq_papers() if p["id"] == paper_id]
    if not papers:
        raise HTTPException(status_code=404, detail="PYQ paper not found")
    db.delete_pyq_paper(paper_id)
    if delete_file:
        p = resolve_pdf_path(str(papers[0].get("file_path") or ""), str(papers[0].get("filename") or ""), PYQS_DIR)
        if p.exists():
            p.unlink()
    return {"deleted": True}


def _hydrate_question_response(
    q: dict[str, Any],
    mappings: list[dict[str, Any]],
    exclude_qid: Optional[int] = None,
) -> dict[str, Any]:
    for m in mappings:
        if m.get("book_id") and m.get("pdf_page"):
            m["page_pyq_summary"] = db.get_page_pyq_summary(int(m["book_id"]), int(m["pdf_page"]))
    similar = find_similar_pyqs(q, db, exclude_question_id=exclude_qid)
    intel = enrich_question_intel(q, mappings)
    ai_note = db.get_question_ai_note(exclude_qid) if exclude_qid else None
    quiz = db.get_question_quiz(exclude_qid) if exclude_qid else None
    return {
        "question": q,
        "mappings": mappings,
        "frequency": similar,
        "intel": intel,
        "ai_note": ai_note,
        "quiz": quiz,
        "ai_configured": is_llm_configured(UserSettings.load()),
    }


def _with_repeats_and_domains(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rep_map = compute_repeat_clusters(db)["repeat_counts"] if items else {}
    for item in items:
        item["repeat_count"] = rep_map.get(int(item["id"]), 1)
        item["domains"] = classify_domains(str(item.get("raw_text") or item.get("stem") or ""))
    return items


_FULL_LIST_LIMIT = 5000
_FULL_LIST_LOCK = threading.Lock()
_FULL_LIST: dict[str, Any] = {"stamp": None, "raw": b"", "gz": b"", "etag": ""}


def _full_question_list() -> dict[str, Any]:
    """
    The whole question bank as the page loads it. Comparing every question with every other is slow on the small
    live server, so the finished reply is kept and only made again after something in the database has changed.
    """
    with _FULL_LIST_LOCK:
        ensure_question_embeddings(db)  # this saves to the database, so it has to come before the stamp
        stamp = (db, db.change_stamp())
        if _FULL_LIST["stamp"] != stamp:
            items = _with_repeats_and_domains(db.list_questions(limit=_FULL_LIST_LIMIT))
            raw = json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            _FULL_LIST.update(
                stamp=stamp, raw=raw, gz=gzip.compress(raw, 6), etag=f'"{hashlib.sha256(raw).hexdigest()[:24]}"'
            )
        return dict(_FULL_LIST)


def _full_question_list_response(request: Request) -> Response:
    kept = _full_question_list()
    headers = {"ETag": kept["etag"], "Cache-Control": "private, no-cache", "Vary": "Accept-Encoding"}
    if kept["etag"] in request.headers.get("if-none-match", ""):
        return Response(status_code=304, headers=headers)
    if "gzip" in request.headers.get("accept-encoding", ""):
        return Response(kept["gz"], media_type="application/json", headers={**headers, "Content-Encoding": "gzip"})
    return Response(kept["raw"], media_type="application/json", headers=headers)


if LOW_MEMORY_MODE:  # ready before the first visitor asks
    _full_question_list()


@app.get("/api/questions", response_model=None)
def list_questions(
    request: Request,
    paper_id: Optional[int] = None,
    paper_name: Optional[str] = None,
    domain: Optional[str] = None,
    status: Optional[str] = Query(None, description="matched|unmatched|untraced"),
    repeated_only: bool = False,
    uncertain_only: bool = False,
    sort_by: str = Query("paper_order", description="paper_order|most_repeated|highest_marks"),
    search: Optional[str] = None,
    limit: int = _FULL_LIST_LIMIT,
) -> Response | list[dict[str, Any]]:
    filtered = paper_id is not None or paper_name or domain or status or repeated_only or uncertain_only or search
    if not filtered and sort_by == "paper_order" and limit == _FULL_LIST_LIMIT:
        return _full_question_list_response(request)
    items = db.list_questions(paper_id=paper_id, status_filter=status, search=search, limit=limit)
    if paper_name:
        items = [x for x in items if (x.get("paper_name") or "").lower() == paper_name.lower()]
    items = _with_repeats_and_domains(items)
    if domain:
        items = [x for x in items if domain in x["domains"]]
    if repeated_only:
        items = [x for x in items if x["repeat_count"] >= 2]
    if uncertain_only:
        items = [
            x
            for x in items
            if (x.get("top_confidence") or 0) < 0.75
            or x.get("top_match_type") in {"paraphrased", "conceptual", "not_found"}
        ]
    if sort_by == "most_repeated":
        items.sort(key=lambda x: (x["repeat_count"], x.get("marks") or 0), reverse=True)
    elif sort_by == "highest_marks":
        items.sort(key=lambda x: (x.get("marks") or 0, x["repeat_count"]), reverse=True)
    return items


@app.get("/api/questions/{question_id}")
def get_question_detail(question_id: int) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    mappings = db.get_question_mappings(question_id)
    return _hydrate_question_response(q, mappings, exclude_qid=question_id)


@app.post("/api/questions/{question_id}/trace")
def trace_single_question(question_id: int, req: Optional[TraceQuestionRequest] = None) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    book_ids = req.book_ids if req else None
    tracer.trace_question(q, book_ids=book_ids, save_to_db=True)
    mappings = db.get_question_mappings(question_id)
    return _hydrate_question_response(q, mappings, exclude_qid=question_id)


@app.post("/api/questions/{question_id}/ai-deep-trace")
def ai_deep_trace_question(question_id: int) -> dict[str, Any]:
    settings = UserSettings.load()
    if not is_llm_configured(settings):
        raise HTTPException(status_code=400, detail="Backend AI keys are not configured in .env.")
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    tracer.trace_question(q, save_to_db=True, force_ai=True)
    mappings = db.get_question_mappings(question_id)
    return _hydrate_question_response(q, mappings, exclude_qid=question_id)


@app.post("/api/questions/{question_id}/ai-answer")
def generate_question_ai_answer(question_id: int, refresh: bool = False) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    if not refresh:
        existing = db.get_question_ai_note(question_id)
        if existing:
            return existing
    settings = UserSettings.load()
    mappings = db.get_question_mappings(question_id)
    before = db.get_question_ai_note(question_id) or {}
    try:
        res = generate_exam_answer(q, mappings, db, settings, tracer=tracer)
        if before.get("is_edited"):  # rewritten on purpose, so syncing must not bring the edit back
            res = db.upsert_question_ai_note(question_id, {**res, "replaced_edit_at": before.get("updated_at") or ""})
        schedule_hf_edit_backup(db)
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI generation failed: {exc}")


@app.patch("/api/questions/{question_id}/ai-answer")
def edit_question_ai_answer(question_id: int, req: EditAiAnswerRequest) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    existing = db.get_question_ai_note(question_id) or {}
    fallback_cites = existing.get("citations") or []
    cleaned_sections: list[dict[str, Any]] = []
    for idx, sec in enumerate(req.sections):
        bullets = join_wrapped_lines(sec.bullets)
        if not bullets and not sec.heading.strip():
            continue
        sec_cites = sec.citations
        if not sec_cites and idx < len(existing.get("sections") or []):
            sec_cites = (existing["sections"][idx] or {}).get("citations") or []
        cleaned_sections.append(
            {
                "heading": sec.heading.strip() or f"Section {idx + 1}",
                "bullets": bullets,
                "citations": sec_cites,
            }
        )

    payload = {
        "summary": req.summary.strip(),
        "sections": cleaned_sections,
        "pearls": [str(p).strip() for p in req.pearls if str(p).strip()],
        "citations": fallback_cites,
        "tables": req.tables if req.tables is not None else (existing.get("tables") or []),
        "flowchart_steps": (
            req.flowchart_steps
            if req.flowchart_steps is not None
            else (existing.get("flowchart_steps") or [])
        ),
        "extras": existing.get("extras") or {},
        "is_edited": True,
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "provider": existing.get("provider") or "Manual Edit",
        "model": existing.get("model") or "User Curated",
    }
    res = db.upsert_question_ai_note(question_id, payload)
    schedule_hf_edit_backup(db)
    return res


@app.get("/api/questions/{question_id}/quiz")
def get_question_quiz_endpoint(question_id: int) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    quiz = db.get_question_quiz(question_id)
    return quiz or {"question_id": question_id, "questions": [], "last_attempt": {}}


@app.post("/api/questions/{question_id}/quiz")
def generate_question_quiz_endpoint(question_id: int, req: TopicQuizGenerateRequest) -> dict[str, Any]:
    q = db.get_question(question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    if not req.refresh:
        existing = db.get_question_quiz(question_id)
        if existing and existing.get("questions"):
            return existing
    settings = UserSettings.load()
    mappings = db.get_question_mappings(question_id)
    ai_note = db.get_question_ai_note(question_id)
    try:
        return generate_topic_quiz(
            q,
            mappings,
            db,
            settings,
            ai_note=ai_note,
            count=req.count,
            difficulty=req.difficulty,
            tracer=tracer,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Quiz generation failed: {exc}")


@app.post("/api/questions/{question_id}/quiz/attempt")
def save_question_quiz_attempt(question_id: int, req: TopicQuizAttemptRequest) -> dict[str, Any]:
    updated = db.save_quiz_attempt(question_id, req.model_dump())
    if not updated:
        raise HTTPException(status_code=404, detail="Quiz not found for this question")
    return updated


@app.post("/api/ai/batch-enhance")
def batch_ai_enhance(req: BatchAiRequest) -> dict[str, Any]:
    settings = UserSettings.load()
    if not is_llm_configured(settings):
        raise HTTPException(status_code=400, detail="Backend AI keys are not configured in .env.")
    if db.get_dashboard_stats()["books"] == 0:
        raise HTTPException(status_code=400, detail="Scan at least one book PDF first.")

    if req.mode == "answers":
        targets = [q for q in db.list_questions(limit=req.limit) if not q.get("has_ai_note")][: req.limit]
    else:
        targets = db.list_uncertain_questions(max_confidence=req.max_confidence)[: req.limit]

    if not targets:
        return {"started": False, "message": "All uncertain matches are already AI-enhanced!"}

    if not jobs.start("ai", f"AI-enhancing {len(targets)} questions...", total=len(targets)):
        raise HTTPException(status_code=409, detail="Another background job is already running")

    def _worker() -> None:
        ok_cnt = 0
        try:
            for idx, q in enumerate(targets, start=1):
                jobs.update(
                    f"AI {req.mode}: Q{q.get('question_num') or q['id']} ({idx}/{len(targets)})",
                    progress=idx,
                    total=len(targets),
                )
                try:
                    if req.mode == "answers":
                        maps = db.get_question_mappings(int(q["id"]))
                        generate_exam_answer(q, maps, db, settings, tracer=tracer)
                    else:
                        tracer.trace_question(q, save_to_db=True, force_ai=True)
                    ok_cnt += 1
                except Exception:
                    pass
                # Gentle pacing for free-tier rate limits
                time.sleep(0.45)
            jobs.finish(f"AI enhancement complete ({ok_cnt}/{len(targets)})")
        except Exception as exc:
            jobs.finish(f"AI batch error: {exc}", error=str(exc))

    threading.Thread(target=_worker, daemon=True).start()
    return {"started": True, "count": len(targets)}


@app.post("/api/questions/trace-all")
def trace_all_questions(only_untraced: bool = True) -> dict[str, Any]:
    if db.get_dashboard_stats()["books"] == 0:
        raise HTTPException(status_code=400, detail="Scan at least one book PDF first")
    if not jobs.start("trace", "Tracing questions..."):
        raise HTTPException(status_code=409, detail="Another job is already running")
    threading.Thread(target=_run_trace_all_worker, args=(only_untraced,), daemon=True).start()
    return {"started": True}


@app.post("/api/trace/adhoc")
def trace_adhoc_question(req: TraceAdhocRequest) -> dict[str, Any]:
    raw = req.text.strip()
    if len(raw) < 5:
        raise HTTPException(status_code=400, detail="Please enter a question to trace")
    parsed = parse_question_block(raw, exam_name=req.exam_name, year=req.year)
    qid: Optional[int] = None
    if req.save_to_bank:
        qid = db.insert_questions(None, [parsed])[0]
        ensure_question_embeddings(db)
        parsed["id"] = qid
    mappings = tracer.trace_question(parsed, book_ids=req.book_ids, save_to_db=bool(qid))
    if qid:
        mappings = db.get_question_mappings(qid)
        schedule_hf_edit_backup(db)
    return _hydrate_question_response(parsed, mappings, exclude_qid=qid)


@app.post("/api/trace/image")
async def trace_question_image(
    file: UploadFile = File(...),
    save_to_bank: bool = Form(False),
) -> dict[str, Any]:
    ext = Path(file.filename or "crop.png").suffix or ".png"
    target = CROPS_DIR / f"adhoc_{int(time.time() * 1000)}{ext}"
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    extracted_text = extract_text_from_question_image(target)
    if not extracted_text.strip():
        raise HTTPException(status_code=422, detail="Could not read text from that image")
    parsed = parse_question_block(extracted_text, image_path=str(target))
    qid: Optional[int] = None
    if save_to_bank:
        qid = db.insert_questions(None, [parsed])[0]
        ensure_question_embeddings(db)
        parsed["id"] = qid
    mappings = tracer.trace_question(parsed, save_to_db=bool(qid))
    if qid:
        mappings = db.get_question_mappings(qid)
        schedule_hf_edit_backup(db)
    res = _hydrate_question_response(parsed, mappings, exclude_qid=qid)
    res["extracted_text"] = extracted_text
    return res


def _resolve_edited_page(book: dict[str, Any], req_pdf_page: Optional[int], req_printed_page: Optional[str], fallback_pdf: int, fallback_printed: str) -> tuple[int, str]:
    """Resolves target (pdf_page, printed_page) when a user edits a textbook source page."""
    book_id = int(book["id"])
    max_pages = max(1, int(book.get("total_pages") or book.get("page_count") or 1))
    offset = int(book.get("page_offset") or 0)

    if req_pdf_page is not None:
        pdf_p = max(1, min(max_pages, int(req_pdf_page)))
        pg = db.get_page(book_id, pdf_p)
        pr_p = (req_printed_page or "").strip() or (str(pg.get("printed_page") or "") if pg else "") or str(max(1, pdf_p + offset))
        return pdf_p, pr_p

    if req_printed_page is not None and req_printed_page.strip():
        pr_clean = req_printed_page.strip()
        row = db.get_page_by_printed(book_id, pr_clean)
        if row:
            return int(row["pdf_page"]), str(row["printed_page"] or pr_clean)
        try:
            guessed_pdf = int(pr_clean) - offset
            return max(1, min(max_pages, guessed_pdf)), pr_clean
        except ValueError:
            return fallback_pdf, pr_clean

    return fallback_pdf, fallback_printed


@app.patch("/api/mappings/{mapping_id}")
def edit_mapping(mapping_id: int, req: EditMappingRequest) -> dict[str, Any]:
    existing = db.get_mapping_by_id(mapping_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Mapping not found")

    target_book_id = int(req.book_id) if req.book_id is not None else int(existing.get("book_id") or 0)
    book = db.get_book(target_book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Selected book not found")

    target_pdf_page, target_printed = _resolve_edited_page(
        book,
        req.pdf_page,
        req.printed_page,
        int(existing.get("pdf_page") or 1),
        str(existing.get("printed_page") or "1"),
    )
    target_quote = (req.matched_quote if req.matched_quote is not None else str(existing.get("matched_quote") or "")).strip()
    target_expl = (req.explanation if req.explanation is not None else str(existing.get("explanation") or "")).strip()

    updates: dict[str, Any] = {
        "book_id": target_book_id,
        "pdf_page": target_pdf_page,
        "printed_page": target_printed,
        "matched_quote": target_quote,
        "explanation": target_expl,
        "verified_status": "confirmed",
        "user_edited": 1,
    }

    quote_or_page_changed = (
        target_book_id != int(existing.get("book_id") or 0)
        or target_pdf_page != int(existing.get("pdf_page") or 0)
        or target_quote != str(existing.get("matched_quote") or "")
    )
    if quote_or_page_changed:
        pg = db.get_page(target_book_id, target_pdf_page)
        page_words = (pg.get("words") or []) if pg else []
        boxes = align_quote_to_page_words(target_quote, page_words, []) if target_quote else []
        updates["highlight_boxes_json"] = boxes

    db.update_question_mapping(mapping_id, updates)
    schedule_hf_edit_backup(db)
    qid = int(existing["question_id"])
    q = db.get_question(qid)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    mappings = db.get_question_mappings(qid)
    return _hydrate_question_response(q, mappings, exclude_qid=qid)


@app.patch("/api/mappings/{mapping_id}/verify")
def verify_mapping(mapping_id: int, req: VerifyMappingRequest) -> dict[str, Any]:
    if req.status not in {"confirmed", "rejected", "unreviewed"}:
        raise HTTPException(status_code=400, detail="Invalid status")
    db.set_mapping_verification(mapping_id, req.status)
    schedule_hf_edit_backup(db)
    return {"ok": True, "status": req.status}


@app.get("/api/analytics")
def get_analytics() -> dict[str, Any]:
    summary = db.get_analytics_summary()
    clusters = compute_repeat_clusters(db)
    all_qs = db.list_questions(limit=2500)
    domain_stats: dict[str, dict[str, Any]] = {}
    for q in all_qs:
        doms = classify_domains(str(q.get("raw_text") or q.get("stem") or ""))
        primary = doms[0] if doms else "General / Core"
        entry = domain_stats.setdefault(primary, {"domain": primary, "question_count": 0, "total_marks": 0.0, "matched_count": 0})
        entry["question_count"] += 1
        entry["total_marks"] += float(q.get("marks") or 0)
        if q.get("top_match_type") and q["top_match_type"] != "not_found":
            entry["matched_count"] += 1
    domain_breakdown = sorted(domain_stats.values(), key=lambda x: (x["total_marks"], x["question_count"]), reverse=True)
    return {
        **summary,
        "counts": db.get_dashboard_stats(),
        "repeat_clusters": clusters["clusters"],
        "domain_breakdown": domain_breakdown,
    }


@app.get("/api/ai/status")
def ai_status() -> dict[str, Any]:
    return get_active_ai_summary(UserSettings.load())


# ---------------- Local-Only SSC CGL Study Studio Routes ----------------


def _sync_ssc_folder_books() -> None:
    ssc_dir = ensure_ssc_directory()
    existing_paths = {str(Path(b["file_path"]).resolve()): b for b in db.list_ssc_books() if b.get("file_path")}
    for pdf in sorted(ssc_dir.glob("*.pdf")):
        if pdf.name.startswith("."):
            continue
        res_p = str(pdf.resolve())
        if res_p in existing_paths:
            continue
        try:
            doc = pymupdf.open(res_p)
            total = len(doc)
            doc.close()
        except Exception:
            total = 0
        title = pdf.stem.replace("_", " ").replace("-", " ").strip()
        db.upsert_ssc_book(
            filename=pdf.name,
            file_path=res_p,
            title=title or pdf.stem,
            subject="General Studies",
            total_pages=total,
            page_offset=0,
        )


@app.get("/api/ssc/books")
def list_ssc_books() -> dict[str, Any]:
    _sync_ssc_folder_books()
    return {
        "books": db.list_ssc_books(),
        "ssc_books_dir": str(ensure_ssc_directory()),
    }


@app.post("/api/ssc/books/upload")
async def upload_ssc_book(
    file: UploadFile = File(...),
    title: str = Form(""),
    subject: str = Form("General Studies"),
    page_offset: int = Form(0),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    ssc_dir = ensure_ssc_directory()
    safe_name = Path(file.filename).name
    dest = ssc_dir / safe_name
    with open(dest, "wb") as out_f:
        shutil.copyfileobj(file.file, out_f)
    try:
        doc = pymupdf.open(str(dest))
        total_pages = len(doc)
        doc.close()
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not read PDF: {exc}")

    clean_title = (title or "").strip() or dest.stem.replace("_", " ").replace("-", " ").strip()
    book = db.upsert_ssc_book(
        filename=safe_name,
        file_path=str(dest.resolve()),
        title=clean_title or dest.stem,
        subject=(subject or "General Studies").strip(),
        total_pages=total_pages,
        page_offset=int(page_offset),
    )
    return book


@app.patch("/api/ssc/books/{book_id}")
def patch_ssc_book(book_id: int, req: SscBookPatchRequest) -> dict[str, Any]:
    updated = db.update_ssc_book(book_id, req.model_dump())
    if not updated:
        raise HTTPException(status_code=404, detail="SSC book not found")
    return updated


@app.delete("/api/ssc/books/{book_id}")
def delete_ssc_book(book_id: int, delete_file: bool = False) -> dict[str, Any]:
    b = db.get_ssc_book(book_id)
    if not b:
        raise HTTPException(status_code=404, detail="SSC book not found")
    db.delete_ssc_book(book_id)
    if delete_file:
        p = resolve_ssc_book_path(b)
        if p.exists():
            p.unlink(missing_ok=True)
    return {"deleted": True}


@app.get("/api/ssc/books/{book_id}/page/{pdf_page}/render")
def render_ssc_book_page(book_id: int, pdf_page: int, dpi: int = Query(155, ge=96, le=240)) -> Response:
    b = db.get_ssc_book(book_id)
    if not b:
        raise HTTPException(status_code=404, detail="SSC book not found")
    pdf_path = resolve_ssc_book_path(b)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="SSC book PDF missing on disk")
    doc = pymupdf.open(str(pdf_path))
    try:
        if pdf_page < 1 or pdf_page > len(doc):
            raise HTTPException(status_code=404, detail="Page out of range")
        pix = doc[pdf_page - 1].get_pixmap(dpi=dpi, alpha=False)
        img_bytes = pix.tobytes("jpeg", jpg_quality=88)
    finally:
        doc.close()
    return Response(content=img_bytes, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.get("/api/ssc/notes")
def list_ssc_notes(
    book_id: Optional[int] = None,
    subject: Optional[str] = None,
    mastery: Optional[str] = None,
    search: Optional[str] = None,
) -> list[dict[str, Any]]:
    return db.list_ssc_notes(book_id=book_id, subject=subject, mastery=mastery, search=search)


@app.get("/api/ssc/notes/{note_id}")
def get_ssc_note_detail(note_id: int) -> dict[str, Any]:
    note = db.get_ssc_note(note_id)
    if not note:
        raise HTTPException(status_code=404, detail="SSC study note not found")
    return note


@app.post("/api/ssc/notes/generate")
def generate_ssc_note(req: SscGenerateNotesRequest) -> dict[str, Any]:
    book = db.get_ssc_book(req.ssc_book_id)
    if not book:
        raise HTTPException(status_code=404, detail="SSC book not found")
    settings = UserSettings.load()
    try:
        payload = generate_ssc_cgl_notes(
            book=book,
            page_spec=req.page_spec,
            use_printed_pages=req.use_printed_pages,
            extra_focus=req.extra_focus,
            settings=settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Note generation failed: {exc}")

    return db.create_ssc_note(payload)


@app.patch("/api/ssc/notes/{note_id}")
def patch_ssc_note(note_id: int, req: SscNotePatchRequest) -> dict[str, Any]:
    existing = db.get_ssc_note(note_id)
    if not existing:
        raise HTTPException(status_code=404, detail="SSC study note not found")
    if req.mastery is not None and req.mastery not in {"learning", "revising", "mastered"}:
        raise HTTPException(status_code=400, detail="Invalid mastery status")
    updated = db.update_ssc_note(note_id, req.model_dump(exclude_none=True))
    assert updated is not None
    return updated


@app.delete("/api/ssc/notes/{note_id}")
def delete_ssc_note(note_id: int) -> dict[str, Any]:
    existing = db.get_ssc_note(note_id)
    if not existing:
        raise HTTPException(status_code=404, detail="SSC study note not found")
    db.delete_ssc_note(note_id)
    return {"deleted": True}


@app.post("/api/ssc/notes/{note_id}/flashcards")
def add_ssc_flashcard(note_id: int, req: SscFlashcardCreateRequest) -> dict[str, Any]:
    if not db.get_ssc_note(note_id):
        raise HTTPException(status_code=404, detail="SSC study note not found")
    if not req.front.strip() or not req.back.strip():
        raise HTTPException(status_code=400, detail="Both front and back are required.")
    return db.add_ssc_flashcard(note_id, req.front, req.back, req.hint)


@app.patch("/api/ssc/flashcards/{card_id}")
def patch_ssc_flashcard(card_id: int, req: SscFlashcardPatchRequest) -> dict[str, Any]:
    updated = db.update_ssc_flashcard(
        card_id,
        status=req.status,
        front=req.front,
        back=req.back,
        hint=req.hint,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Flashcard not found")
    return updated


@app.delete("/api/ssc/flashcards/{card_id}")
def delete_ssc_flashcard(card_id: int) -> dict[str, Any]:
    db.delete_ssc_flashcard(card_id)
    return {"deleted": True}
