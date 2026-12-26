from __future__ import annotations

import gzip
import io
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
import zlib
from collections import OrderedDict
from contextlib import closing
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote, urlparse

import httpx

from app.config import (
    BOOKS_DIR,
    DB_PATH,
    LOW_MEMORY_MODE,
    _load_dotenv_file,
    resolve_book_path,
)

EDITS_SNAPSHOT_PATH = "edits_snapshot.json.gz"
OLD_EDITS_SNAPSHOT_PATH = "edits_snapshot.json"  # as saved until 26 Dec 2026, seven times larger; still read, never written
ADDED_PAGES_NAME = "added_pages.json"  # book pages packed after the last full build, kept beside the packs

_BACKUP_LOCK = threading.Lock()
_PUSH_LOCK = threading.Lock()
_RETRY_SECONDS = 60.0
_BACKUP_TIMER: Optional[threading.Timer] = None
_LAST_PUSHED_REV = -1

_RANGE_URL_LOCK = threading.Lock()
_RANGE_URL_CACHE: OrderedDict[str, tuple[str, float]] = OrderedDict()
_RANGE_URL_TTL_SECONDS = 180.0
_HTTP_CLIENT: Optional[httpx.Client] = None


def _get_http_client() -> httpx.Client:
    global _HTTP_CLIENT
    if _HTTP_CLIENT is None or _HTTP_CLIENT.is_closed:
        _HTTP_CLIENT = httpx.Client(
            follow_redirects=False,
            timeout=httpx.Timeout(connect=12.0, read=180.0, write=30.0, pool=10.0),
        )
    return _HTTP_CLIENT


def _hf_config() -> tuple[str, str]:
    _load_dotenv_file()
    repo = os.getenv("HF_DATASET_REPO", "").strip()
    token = os.getenv("HF_TOKEN", "").strip()
    return repo, token


def _resolve_hf_download_url(
    client: httpx.Client,
    repo_id: str,
    token: str,
    path_in_repo: str,
) -> tuple[str, dict[str, str]]:
    """Resolves HF Dataset LFS/file redirects cleanly without leaking auth headers to S3."""
    encoded_path = quote(path_in_repo.lstrip("/"), safe="/")
    url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/{encoded_path}"
    headers: dict[str, str] = {"Authorization": f"Bearer {token}"} if token else {}

    for _ in range(6):
        resp = client.head(url, headers=headers)
        if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
            next_url = str(resp.headers["location"])
            if next_url.startswith("/"):
                next_url = f"https://huggingface.co{next_url}"
            host = (urlparse(next_url).hostname or "").lower()
            if not host.endswith("huggingface.co") and not host.endswith("hf.co"):
                headers = {}
            url = next_url
            continue
        break
    return url, headers


def _stream_download_hf(
    repo_id: str,
    token: str,
    path_in_repo: str,
    dest_path: Path,
    gunzip: bool = False,
) -> bool:
    """Streams an HF Dataset file directly to dest_path (zero ~/.cache duplication)."""
    client = _get_http_client()
    tmp_path = dest_path.with_name(f".{dest_path.name}.part")
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        encoded_path = quote(path_in_repo.lstrip("/"), safe="/")
        url = f"https://huggingface.co/datasets/{repo_id}/resolve/main/{encoded_path}"
        headers: dict[str, str] = {"Authorization": f"Bearer {token}"} if token else {}

        for _ in range(6):
            with client.stream("GET", url, headers=headers) as resp:
                if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                    next_url = str(resp.headers["location"])
                    if next_url.startswith("/"):
                        next_url = f"https://huggingface.co{next_url}"
                    host = (urlparse(next_url).hostname or "").lower()
                    if not host.endswith("huggingface.co") and not host.endswith("hf.co"):
                        headers = {}
                    url = next_url
                    continue
                if resp.status_code != 200:
                    return False

                decomp = zlib.decompressobj(16 + zlib.MAX_WBITS) if gunzip else None
                with open(tmp_path, "wb") as out_f:
                    for chunk in resp.iter_bytes(chunk_size=65536):
                        if not chunk:
                            continue
                        data = decomp.decompress(chunk) if decomp is not None else chunk
                        if data:
                            out_f.write(data)
                    if decomp is not None:
                        tail = decomp.flush()
                        if tail:
                            out_f.write(tail)
                os.replace(tmp_path, dest_path)
                return dest_path.exists() and dest_path.stat().st_size > 0
        return False
    except Exception as exc:
        print(f"[hf_backup] Stream download failed for {path_in_repo}: {exc}")
        return False
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def fetch_hf_byte_range(pack_path: str, offset: int, length: int) -> Optional[bytes]:
    """Fetches a single page slice from a packed HF Dataset binary using HTTP Range."""
    repo_id, token = _hf_config()
    if not repo_id or not token or length <= 0:
        return None

    client = _get_http_client()
    range_header = f"bytes={offset}-{offset + length - 1}"
    now = time.monotonic()

    for attempt in range(2):
        cached_url: Optional[str] = None
        if attempt == 0:
            with _RANGE_URL_LOCK:
                entry = _RANGE_URL_CACHE.get(pack_path)
                if entry and (now - entry[1]) < _RANGE_URL_TTL_SECONDS:
                    cached_url = entry[0]
                    _RANGE_URL_CACHE.move_to_end(pack_path)

        try:
            if cached_url:
                headers = {"Range": range_header}
                target_url = cached_url
            else:
                target_url, base_headers = _resolve_hf_download_url(client, repo_id, token, pack_path)
                headers = {**base_headers, "Range": range_header}
                with _RANGE_URL_LOCK:
                    _RANGE_URL_CACHE[pack_path] = (target_url, time.monotonic())
                    while len(_RANGE_URL_CACHE) > 24:
                        _RANGE_URL_CACHE.popitem(last=False)

            resp = client.get(target_url, headers=headers)
            if resp.status_code == 206:
                data = resp.content
                return data[:length] if len(data) >= length else data
            if resp.status_code == 200:
                return resp.content[offset : offset + length]
            if resp.status_code in (401, 403, 410):
                with _RANGE_URL_LOCK:
                    _RANGE_URL_CACHE.pop(pack_path, None)
                continue
            return None
        except Exception as exc:
            with _RANGE_URL_LOCK:
                _RANGE_URL_CACHE.pop(pack_path, None)
            if attempt == 1:
                print(f"[hf_backup] Range fetch failed for {pack_path}@{offset}+{length}: {exc}")
    return None


def ensure_book_pdf_from_hf(book: dict[str, Any]) -> bool:
    """Downloads missing textbook PDF lazily from HF Dataset ONLY when not in LOW_MEMORY_MODE."""
    if LOW_MEMORY_MODE:
        return False

    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False

    resolved = resolve_book_path(book)
    if resolved.exists() and resolved.stat().st_size > 50_000:
        return True

    filename = str(book.get("filename") or "").strip()
    if not filename:
        return False

    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    target_path = BOOKS_DIR / filename
    return _stream_download_hf(repo_id, token, f"books_pdfs/{filename}", target_path, gunzip=False)


def bootstrap_from_hf_dataset() -> bool:
    """
    On cloud startup with empty ephemeral storage, restores compact SQLite DB from HF Dataset.
    In LOW_MEMORY_MODE, downloads streamed cloud_tracer.db.gz and skips 500MB+ raw PDFs.
    """
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False

    has_db = DB_PATH.exists() and DB_PATH.stat().st_size >= 100_000
    if has_db:
        return False

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    ok = False
    if LOW_MEMORY_MODE:
        print("[hf_backup] Low-memory cloud boot: streaming compact cloud_tracer.db.gz ...")
        ok = _stream_download_hf(repo_id, token, "data/index/cloud_tracer.db.gz", DB_PATH, gunzip=True)
        if not ok:
            ok = _stream_download_hf(repo_id, token, "data/index/cloud_tracer.db", DB_PATH, gunzip=False)
        if not ok:
            ok = _stream_download_hf(repo_id, token, "data/index/tracer.db", DB_PATH, gunzip=False)
        if ok:
            _restore_added_pages(repo_id, token)
    else:
        ok = _stream_download_hf(repo_id, token, "data/index/tracer.db", DB_PATH, gunzip=False)

    # Purge any leftover HF cache directory to protect tight cloud cgroup limits
    hf_cache = Path.home() / ".cache" / "huggingface"
    if LOW_MEMORY_MODE and hf_cache.exists():
        shutil.rmtree(hf_cache, ignore_errors=True)
    return ok


def apply_added_pages(db_path: Path, pages: list[dict[str, Any]]) -> int:
    with closing(sqlite3.connect(str(db_path))) as conn, conn:
        conn.executemany(
            "INSERT OR REPLACE INTO page_image_index (book_id, pdf_page, pack_path, offset, length, mime_type) VALUES (?, ?, ?, ?, ?, ?)",
            [(p["book_id"], p["pdf_page"], p["pack_path"], p["offset"], p["length"], p["mime_type"]) for p in pages],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO page_visuals (book_id, pdf_page, candidates_json) VALUES (?, ?, ?)",
            [(p["book_id"], p["pdf_page"], json.dumps(p["candidates"], ensure_ascii=False)) for p in pages],
        )
    return len(pages)


def _restore_added_pages(repo_id: str, token: str) -> None:
    """The site still works without these pages, so a failure here must not stop it from starting."""
    try:
        client = _get_http_client()
        url, headers = _resolve_hf_download_url(client, repo_id, token, f"packs/{ADDED_PAGES_NAME}")
        resp = client.get(url, headers=headers)
        if resp.status_code != 404:
            resp.raise_for_status()
            print(f"[hf_backup] Added book pages: {apply_added_pages(DB_PATH, json.loads(resp.text))}")
    except Exception as exc:
        print(f"[hf_backup] Could not read the added book pages: {exc}")


def _read_hf_file(repo_id: str, token: str, path_in_repo: str, api_client: Optional[Any]) -> Optional[bytes]:
    """None if the file is not there. Raises if it exists but cannot be read."""
    if api_client is not None and hasattr(api_client, "hf_hub_download"):
        found = Path(api_client.hf_hub_download(repo_id=repo_id, filename=path_in_repo, repo_type="dataset"))
        return found.read_bytes() if found.exists() else None
    client = _get_http_client()
    url, headers = _resolve_hf_download_url(client, repo_id, token, path_in_repo)
    resp = client.get(url, headers=headers)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.content


def _read_hf_snapshots(repo_id: str, token: str, api_client: Optional[Any] = None) -> list[dict[str, Any]]:
    """The shared backup, old file first. Applying both is safe: the newest answer and hand edits win whatever the order."""
    bundles = []
    for path in (OLD_EDITS_SNAPSHOT_PATH, EDITS_SNAPSHOT_PATH):
        data = _read_hf_file(repo_id, token, path, api_client)
        if data is not None:  # told apart by the first bytes, as a download may already have been unpacked on the way
            bundles.append(json.loads(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data))
    return bundles


def restore_hf_edits_snapshot(db: Any, api_client: Optional[Any] = None) -> dict[str, int]:
    """Brings answers and edits saved anywhere (live site or this Mac) into this copy. Edits made by hand win."""
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return {}

    try:
        res: dict[str, int] = {}
        global _LAST_PUSHED_REV
        for bundle in _read_hf_snapshots(repo_id, token, api_client):
            for part, count in db.apply_edit_bundle(bundle).items():
                res[part] = res.get(part, 0) + count
            _LAST_PUSHED_REV = max(_LAST_PUSHED_REV, int(bundle.get("latest_revision") or 0))
        _LAST_PUSHED_REV = max(_LAST_PUSHED_REV, int(db.get_revision_state().get("revision") or 0))
        return res
    except Exception as exc:
        print(f"[hf_backup] Could not read the saved edits: {exc}")
        return {}


def push_hf_edits_snapshot(db: Any, api_client: Optional[Any] = None) -> bool:
    """
    Uploads current AI notes, mapping edits, verifications, and ad-hoc questions to HF Dataset.
    The live site and the local app share this one file, so what the other has saved is merged in first; without
    that merge, whoever saved last would wipe the other's edits. If it cannot be read, nothing is overwritten.
    """
    with _PUSH_LOCK:
        return _merge_and_push(db, api_client)


def _merge_and_push(db: Any, api_client: Optional[Any]) -> bool:
    global _LAST_PUSHED_REV
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return False

    tmp_path: Optional[Path] = None
    try:
        shared = _read_hf_snapshots(repo_id, token, api_client)
        for saved in shared:
            db.apply_edit_bundle(saved)
    except Exception as exc:
        print(f"[hf_backup] Backup not readable, will try again: {exc}")
        if api_client is None:
            schedule_hf_edit_backup(db, delay_seconds=_RETRY_SECONDS)
        return False
    try:
        state = db.get_revision_state()
        rev = int(state.get("revision") or 0)
        bundle = db.export_edit_bundle(since_revision=0)
        for part in ("ai_notes", "edited_mappings"):  # kept even if this copy does not have the question
            for saved in reversed(shared):
                here = {(m.get("q_external_id"), m.get("q_stem")) for m in bundle[part]}
                bundle[part] += [m for m in saved.get(part) or [] if (m.get("q_external_id"), m.get("q_stem")) not in here]
        payload = gzip.compress(json.dumps(bundle, ensure_ascii=False).encode("utf-8"))

        with tempfile.NamedTemporaryFile("wb", suffix=".json.gz", delete=False) as tf:
            tf.write(payload)
            tmp_path = Path(tf.name)

        if api_client is not None:
            api = api_client
        else:
            from huggingface_hub import HfApi

            api = HfApi(token=token)

        api.upload_file(
            path_or_fileobj=str(tmp_path),
            path_in_repo=EDITS_SNAPSHOT_PATH,
            repo_id=repo_id,
            repo_type="dataset",
            commit_message=f"Sync edits snapshot (rev {rev})",
        )
        _LAST_PUSHED_REV = rev
        return True
    except Exception as exc:
        print(f"[hf_backup] Snapshot upload warning: {exc}")
        return False
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def schedule_hf_edit_backup(db: Any, delay_seconds: float = 3.0) -> None:
    """Debounced background push so rapid edits coalesce into a single HF commit."""
    repo_id, token = _hf_config()
    if not repo_id or not token:
        return

    with _BACKUP_LOCK:
        global _BACKUP_TIMER
        if _BACKUP_TIMER is not None:
            _BACKUP_TIMER.cancel()
        _BACKUP_TIMER = threading.Timer(delay_seconds, push_hf_edits_snapshot, args=(db,))
        _BACKUP_TIMER.daemon = True
        _BACKUP_TIMER.start()
