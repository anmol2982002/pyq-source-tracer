from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Any, Optional

from app.config import BOOKS_DIR, DB_PATH, ROOT_DIR, _load_dotenv_file, resolve_book_path
from app.storage.db import Database

EDITS_SNAPSHOT_FILENAME = "edits_snapshot.json"

_BACKUP_LOCK = threading.Lock()
_BACKUP_TIMER: Optional[threading.Timer] = None
_PDF_DL_LOCK = threading.Lock()


def _hf_config() -> tuple[str, str]:
    _load_dotenv_file()
    repo_id = os.environ.get("HF_DATASET_REPO", "").strip()
    token = os.environ.get("HF_TOKEN", "").strip()
    return repo_id, token


def _cleanup_hf_cache() -> None:
    cache_dir = ROOT_DIR / ".cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)


def _download_hf_file(repo_id: str, token: str, filename: str) -> Path:
    from huggingface_hub import hf_hub_download

    out = Path(
        hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            repo_type="dataset",
            token=token,
            local_dir=str(ROOT_DIR),
        )
    )
    _cleanup_hf_cache()
    return out


def ensure_book_pdf_from_hf(book: dict[str, Any]) -> bool:
    """Downloads a single textbook PDF on demand from private HF Dataset if not yet on disk."""
    p = resolve_book_path(book)
    if p.exists():
        return True
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False
    fname = str(book.get("filename") or p.name or "").strip()
    if not fname:
        return False
    with _PDF_DL_LOCK:
        if resolve_book_path(book).exists():
            return True
        try:
            BOOKS_DIR.mkdir(parents=True, exist_ok=True)
            _download_hf_file(repo_id, token, f"books_pdfs/{fname}")
            return resolve_book_path(book).exists()
        except Exception as exc:
            print(f"[hf_backup] On-demand PDF fetch warning ({fname}): {exc}")
            return False


def _download_all_books_background(repo_id: str, token: str) -> None:
    try:
        from huggingface_hub import HfApi

        api = HfApi(token=token)
        files = api.list_repo_files(repo_id=repo_id, repo_type="dataset")
        for f in files:
            if f.startswith("books_pdfs/") and f.lower().endswith(".pdf"):
                target = ROOT_DIR / f
                if not target.exists():
                    with _PDF_DL_LOCK:
                        if not target.exists():
                            _download_hf_file(repo_id, token, f)
    except Exception as exc:
        print(f"[hf_backup] Background PDF restore warning: {exc}")


def bootstrap_from_hf_dataset() -> bool:
    """
    On a fresh ephemeral cloud container (e.g. Render Free), restores `tracer.db` immediately
    so the app boots in seconds, then streams textbook PDFs in background / on demand.
    """
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False

    has_db = DB_PATH.exists() and DB_PATH.stat().st_size >= 100_000
    try:
        if not has_db:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _download_hf_file(repo_id, token, "data/index/tracer.db")

        # Background download textbooks if missing on disk
        if not any(BOOKS_DIR.glob("*.pdf")):
            t = threading.Thread(
                target=_download_all_books_background,
                args=(repo_id, token),
                daemon=True,
            )
            t.start()
        return not has_db
    except Exception as exc:
        print(f"[hf_backup] Bootstrap warning (continuing with local files): {exc}")
        return False


def restore_hf_edits_snapshot(db: Database, api_client: Any = None) -> dict[str, int]:
    """Pulls `edits_snapshot.json` from HF Dataset and merges newer user edits cleanly."""
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return {"ai_notes_applied": 0, "mappings_applied": 0, "questions_added": 0}

    try:
        if api_client is not None and hasattr(api_client, "hf_hub_download"):
            snap_path = api_client.hf_hub_download(
                repo_id=repo_id,
                filename=EDITS_SNAPSHOT_FILENAME,
                repo_type="dataset",
                token=token,
            )
        else:
            from huggingface_hub import hf_hub_download

            snap_path = hf_hub_download(
                repo_id=repo_id,
                filename=EDITS_SNAPSHOT_FILENAME,
                repo_type="dataset",
                token=token,
                force_download=True,
            )
        bundle = json.loads(Path(snap_path).read_text(encoding="utf-8"))
        return db.apply_edit_bundle(bundle)
    except Exception as exc:
        print(f"[hf_backup] No prior edits snapshot restored ({exc})")
        return {"ai_notes_applied": 0, "mappings_applied": 0, "questions_added": 0}


def push_hf_edits_snapshot(db: Database, api_client: Any = None) -> bool:
    """Exports all user edits + AI notes and uploads `edits_snapshot.json` to HF Dataset."""
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False

    try:
        bundle = db.export_edit_bundle(since_revision=0)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
            json.dump(bundle, tmp, ensure_ascii=False)
            tmp_path = Path(tmp.name)

        try:
            client = api_client
            if client is None:
                from huggingface_hub import HfApi

                client = HfApi(token=token)
            client.upload_file(
                path_or_fileobj=str(tmp_path),
                path_in_repo=EDITS_SNAPSHOT_FILENAME,
                repo_id=repo_id,
                repo_type="dataset",
                commit_message=f"Sync curated edits (rev {bundle.get('latest_revision', 0)})",
            )
        finally:
            tmp_path.unlink(missing_ok=True)
        return True
    except Exception as exc:
        print(f"[hf_backup] Snapshot upload warning: {exc}")
        return False


def schedule_hf_edit_backup(db: Database, delay_seconds: float = 4.0) -> None:
    """Debounces background snapshot uploads whenever a user saves an edit online."""
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return

    global _BACKUP_TIMER
    with _BACKUP_LOCK:
        if _BACKUP_TIMER is not None:
            _BACKUP_TIMER.cancel()
        _BACKUP_TIMER = threading.Timer(delay_seconds, push_hf_edits_snapshot, args=(db,))
        _BACKUP_TIMER.daemon = True
        _BACKUP_TIMER.start()
