#!/usr/bin/env python3
"""
Builds an ultra-compact cloud deployment package (`cloud_tracer.db.gz` + optional
WebP textbook page packs) from the local full `tracer.db` without ever modifying
the local database or downloading large PDFs on Render Free (512 MB cgroup).

Usage:
  .venv/bin/python scripts/build_cloud_snapshot.py --upload
  .venv/bin/python scripts/build_cloud_snapshot.py --db-only --upload
  .venv/bin/python scripts/build_cloud_snapshot.py --add-pages --upload   (after new answers: only the book pages
                                                                           their pictures need, in about a minute)
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Optional

import pymupdf
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.brain.visuals import _extract_page_candidates  # noqa: E402
from app.config import DB_PATH, _load_dotenv_file  # noqa: E402
from app.storage.cloud_backup import push_hf_edits_snapshot  # noqa: E402
from app.storage.db import SCHEMA_SQL, Database  # noqa: E402


ALGORITHM_RE = re.compile(r"algorithm|flow\s?chart|flow diagram|guideline|protocol|pathway|approach to|management of", re.IGNORECASE)


def _collect_target_pages(src_conn: sqlite3.Connection, src_db_path: Path) -> list[tuple[int, int, int]]:
    """
    Returns cited textbook pages (book_id, pdf_page, hit_count) ordered by
    highest PYQ frequency first, followed by next-page visual continuations.
    """
    rows = src_conn.execute(
        """
        SELECT qm.book_id, qm.pdf_page, COUNT(DISTINCT qm.question_id) AS hits,
               MIN(qm.rank) AS best_rank
        FROM question_mappings qm
        WHERE qm.book_id IS NOT NULL AND qm.pdf_page IS NOT NULL AND qm.match_type != 'not_found'
        GROUP BY qm.book_id, qm.pdf_page
        ORDER BY hits DESC, best_rank ASC, qm.book_id ASC, qm.pdf_page ASC
        """
    ).fetchall()

    seen: set[tuple[int, int]] = set()
    ordered: list[tuple[int, int, int]] = []
    for r in rows:
        key = (int(r[0]), int(r[1]))
        if key not in seen:
            seen.add(key)
            ordered.append((key[0], key[1], int(r[2])))

    # Also include Rank-1 next page (p+1) where continuation tables/diagrams commonly land
    next_rows = src_conn.execute(
        """
        SELECT DISTINCT qm.book_id, qm.pdf_page + 1
        FROM question_mappings qm
        JOIN books b ON b.id = qm.book_id
        WHERE qm.book_id IS NOT NULL AND qm.pdf_page IS NOT NULL
          AND qm.rank = 1 AND qm.match_type != 'not_found'
          AND (qm.pdf_page + 1) <= COALESCE(NULLIF(b.total_pages, 0), qm.pdf_page + 1)
        ORDER BY qm.book_id ASC, qm.pdf_page ASC
        """
    ).fetchall()
    for r in next_rows:
        key = (int(r[0]), int(r[1]))
        if key not in seen:
            seen.add(key)
            ordered.append((key[0], key[1], 0))

    # Pages of the book tables and figures placed in stored answers, wherever they were found
    for (extras,) in src_conn.execute("SELECT extras_json FROM question_ai_notes WHERE extras_json LIKE '%figures%'"):
        try:
            figures = (json.loads(extras) or {}).get("figures") or []
        except (TypeError, ValueError):
            continue
        for f in figures:
            key = (int(f.get("book_id") or 0), int(f.get("pdf_page") or 0))
            if all(key) and key not in seen:
                seen.add(key)
                ordered.append((key[0], key[1], 0))

    # Pages with a printed algorithm or guideline chart, so answers written on the live site can show it too
    for book_id, pdf_page, caption in Database(db_path=src_db_path).list_captions():
        key = (book_id, pdf_page)
        if key not in seen and not caption.lower().startswith("table") and ALGORITHM_RE.search(caption):
            seen.add(key)
            ordered.append((book_id, pdf_page, 0))

    return ordered


def _render_webp_page(doc: pymupdf.Document, pdf_page: int, dpi: int, quality: int) -> bytes:
    pix = doc[pdf_page - 1].get_pixmap(dpi=dpi, alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=quality, method=4)
    return buf.getvalue()


def _build_visuals_and_packs(
    src_db_path: Path,
    target_pages: list[tuple[int, int, int]],
    packs_dir: Optional[Path],
    dpi: int,
    quality: int,
    pack_mb: int,
) -> tuple[dict[tuple[int, int], list[dict[str, Any]]], list[tuple[int, int, str, int, int, str]], list[Path]]:
    """
    Precomputes `page_visuals` JSON for all target pages and optionally writes
    sharded `.pack` WebP bundles (~28 MB each) for HTTP Range streaming.
    """
    src_db = Database(src_db_path)
    books = {int(b["id"]): b for b in src_db.list_books()}
    open_docs: dict[int, pymupdf.Document] = {}

    for bid, b in books.items():
        fp = Path(str(b.get("file_path") or ""))
        if not fp.exists():
            alt = ROOT_DIR / "books_pdfs" / str(b.get("filename") or "")
            if alt.exists():
                fp = alt
        if fp.exists():
            open_docs[bid] = pymupdf.open(str(fp))

    visuals_map: dict[tuple[int, int], list[dict[str, Any]]] = {}
    pack_index: list[tuple[int, int, str, int, int, str]] = []
    pack_files: list[Path] = []

    max_pack_bytes = max(5, pack_mb) * 1024 * 1024
    pack_idx = 0
    cur_pack_f = None
    cur_pack_rel = ""
    cur_offset = 0

    if packs_dir is not None:
        packs_dir.mkdir(parents=True, exist_ok=True)
        for old in packs_dir.glob("pages_*.pack"):
            old.unlink()

    def _ensure_pack_open() -> None:
        nonlocal pack_idx, cur_pack_f, cur_pack_rel, cur_offset
        if packs_dir is None:
            return
        if cur_pack_f is not None and cur_offset < max_pack_bytes:
            return
        if cur_pack_f is not None:
            cur_pack_f.close()
        fname = f"pages_{pack_idx:02d}.pack"
        fpath = packs_dir / fname
        pack_files.append(fpath)
        cur_pack_f = open(fpath, "wb")
        cur_pack_rel = f"packs/{fname}"
        cur_offset = 0
        pack_idx += 1

    total = len(target_pages)
    t_start = time.time()
    try:
        for i, (bid, pdf_p, hits) in enumerate(target_pages, start=1):
            book = books.get(bid)
            if not book:
                continue
            pr_p = str(int(pdf_p) + int(book.get("page_offset") or 0))
            if pr_p.isdigit() and int(pr_p) <= 0:
                pr_p = str(pdf_p)

            chunks = src_db.get_chunks_in_page_range(bid, pdf_p, pdf_p)
            cands = _extract_page_candidates(book, pdf_p, pr_p, chunks)
            # Only store continuation p+1 pages in packs if they actually had hits OR visuals!
            if hits == 0 and not cands:
                continue
            visuals_map[(bid, pdf_p)] = cands

            if packs_dir is not None and bid in open_docs:
                doc = open_docs[bid]
                if 1 <= pdf_p <= len(doc):
                    webp_bytes = _render_webp_page(doc, pdf_p, dpi=dpi, quality=quality)
                    _ensure_pack_open()
                    assert cur_pack_f is not None
                    cur_pack_f.write(webp_bytes)
                    pack_index.append((bid, pdf_p, cur_pack_rel, cur_offset, len(webp_bytes), "image/webp"))
                    cur_offset += len(webp_bytes)

            if i % 250 == 0 or i == total:
                elapsed = time.time() - t_start
                print(f"  Processed {i}/{total} pages ({len(pack_index)} packed images) in {elapsed:.1f}s...")
    finally:
        if cur_pack_f is not None:
            cur_pack_f.close()
        for doc in open_docs.values():
            try:
                doc.close()
            except Exception:
                pass

    return visuals_map, pack_index, pack_files


def build_cloud_snapshot(
    src_db_path: Path = DB_PATH,
    out_db_path: Path = ROOT_DIR / "data" / "index" / "cloud_tracer.db",
    packs_dir: Optional[Path] = ROOT_DIR / "data" / "cloud_packs",
    dpi: int = 104,
    quality: int = 54,
    pack_mb: int = 28,
    include_packs: bool = True,
    precompute_visuals: bool = True,
) -> dict[str, Any]:
    """
    Creates compact `cloud_tracer.db`, `cloud_tracer.db.gz`, and sharded WebP `.pack` files.
    Never modifies `src_db_path`.
    """
    if not src_db_path.exists():
        raise FileNotFoundError(f"Source database not found: {src_db_path}")

    t0 = time.time()
    src = sqlite3.connect(f"file:{src_db_path}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row

    target_pages = _collect_target_pages(src, src_db_path) if (precompute_visuals or include_packs) else []
    visuals_map: dict[tuple[int, int], list[dict[str, Any]]] = {}
    pack_index: list[tuple[int, int, str, int, int, str]] = []
    pack_files: list[Path] = []

    if target_pages:
        print(f"[1/3] Precomputing visuals & packing {len(target_pages)} cited pages...")
        visuals_map, pack_index, pack_files = _build_visuals_and_packs(
            src_db_path=src_db_path,
            target_pages=target_pages,
            packs_dir=(packs_dir if include_packs else None),
            dpi=dpi,
            quality=quality,
            pack_mb=pack_mb,
        )

    print(f"[2/3] Writing compact cloud SQLite DB -> {out_db_path.name} ...")
    out_db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = out_db_path.with_name(f".{out_db_path.name}.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    dst = sqlite3.connect(str(tmp_db))
    # Create exact non-FTS schema cleanly from SCHEMA_SQL without chunks_fts overhead
    for stmt in SCHEMA_SQL.split(";"):
        s = stmt.strip()
        if not s or "chunks_fts" in s.lower() or s.upper().startswith("PRAGMA"):
            continue
        dst.execute(s)
    dst.execute("PRAGMA foreign_keys=OFF;")

    for tbl in [
        "books",
        "pyq_papers",
        "sections",
        "questions",
        "question_mappings",
        "question_ai_notes",
        "edit_events",
    ]:
        # Only copy if table exists in source
        has_tbl = src.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
        ).fetchone()
        if not has_tbl:
            continue
        src_cols = [r[1] for r in src.execute(f"PRAGMA table_info({tbl})").fetchall()]
        dst_cols = [r[1] for r in dst.execute(f"PRAGMA table_info({tbl})").fetchall()]
        common = [c for c in src_cols if c in dst_cols]
        if not common:
            continue
        rows = src.execute(f"SELECT {','.join(common)} FROM {tbl}").fetchall()
        if rows:
            ph = ",".join("?" for _ in common)
            dst.executemany(
                f"INSERT INTO {tbl} ({','.join(common)}) VALUES ({ph})",
                [tuple(r[c] for c in common) for r in rows],
            )

    # Copy pages metadata only (clear heavy raw_text & words_json; store compressed raw_text in page_text_z)
    p_cols = [r[1] for r in dst.execute("PRAGMA table_info(pages)").fetchall()]
    p_src_cols = [r[1] for r in src.execute("PRAGMA table_info(pages)").fetchall()]
    p_common = [c for c in p_src_cols if c in p_cols]
    p_sel = ["''" if c == "raw_text" else ("'[]'" if c == "words_json" else c) for c in p_common]
    p_meta_rows = src.execute(f"SELECT {','.join(p_sel)} FROM pages").fetchall()
    if p_meta_rows:
        dst.executemany(
            f"INSERT INTO pages ({','.join(p_common)}) VALUES ({','.join('?' for _ in p_common)})",
            [tuple(r) for r in p_meta_rows],
        )

    # Build zlib page_text_z + full-book contentless pages_fts for Quick Lookup
    import zlib

    sections_by_book: dict[int, list[tuple[int, int, str]]] = {}
    for srow in src.execute("SELECT book_id, start_pdf_page, end_pdf_page, title FROM sections ORDER BY (end_pdf_page - start_pdf_page) ASC"):
        sections_by_book.setdefault(int(srow["book_id"]), []).append(
            (int(srow["start_pdf_page"]), int(srow["end_pdf_page"]), str(srow["title"] or ""))
        )
    book_titles = {int(r["id"]): str(r["title"] or "") for r in src.execute("SELECT id, title FROM books")}

    dst.execute(
        "CREATE VIRTUAL TABLE pages_fts USING fts5(content='', breadcrumb, raw_text, book_id UNINDEXED, pdf_page UNINDEXED, tokenize='porter unicode61')"
    )
    z_rows = []
    fts_rows = []
    for prow in src.execute("SELECT id, book_id, pdf_page, printed_page, raw_text FROM pages"):
        pid = int(prow["id"])
        bid = int(prow["book_id"])
        pdf_p = int(prow["pdf_page"])
        txt = str(prow["raw_text"] or "")
        z_rows.append((pid, bid, pdf_p, str(prow["printed_page"] or ""), zlib.compress(txt.encode("utf-8"), 6)))
        bc = book_titles.get(bid, "")
        for st, en, stitle in sections_by_book.get(bid, ()):
            if st <= pdf_p <= en and stitle:
                bc = f"{bc} > {stitle}" if bc else stitle
                break
        fts_rows.append((pid, bc, txt, bid, pdf_p))
    if z_rows:
        dst.executemany("INSERT INTO page_text_z VALUES (?, ?, ?, ?, ?)", z_rows)
        dst.executemany(
            "INSERT INTO pages_fts (rowid, breadcrumb, raw_text, book_id, pdf_page) VALUES (?, ?, ?, ?, ?)",
            fts_rows,
        )

    # Copy ONLY cited child chunks + their parent chunks (no 181MB embeddings, no redundant normalized_content)
    c_dst_cols = [r[1] for r in dst.execute("PRAGMA table_info(chunks)").fetchall()]
    c_src_cols = [r[1] for r in src.execute("PRAGMA table_info(chunks)").fetchall()]
    c_common = [c for c in c_src_cols if c in c_dst_cols]
    c_sel = [
        "NULL" if c == "embedding" else ("''" if c == "normalized_content" else c)
        for c in c_common
    ]
    cited_chunk_rows = src.execute(
        f"""
        SELECT {','.join(c_sel)} FROM chunks
        WHERE id IN (
            SELECT DISTINCT chunk_id FROM question_mappings WHERE chunk_id IS NOT NULL
            UNION
            SELECT DISTINCT parent_chunk_id FROM chunks
            WHERE id IN (SELECT DISTINCT chunk_id FROM question_mappings WHERE chunk_id IS NOT NULL)
              AND parent_chunk_id IS NOT NULL
        )
        """
    ).fetchall()
    if cited_chunk_rows:
        dst.executemany(
            f"INSERT INTO chunks ({','.join(c_common)}) VALUES ({','.join('?' for _ in c_common)})",
            [tuple(r) for r in cited_chunk_rows],
        )

    if visuals_map:
        dst.executemany(
            "INSERT OR REPLACE INTO page_visuals (book_id, pdf_page, candidates_json) VALUES (?, ?, ?)",
            [(bid, pdf_p, json.dumps(cands, ensure_ascii=False)) for (bid, pdf_p), cands in visuals_map.items()],
        )

    if pack_index:
        dst.executemany(
            "INSERT OR REPLACE INTO page_image_index (book_id, pdf_page, pack_path, offset, length, mime_type) VALUES (?, ?, ?, ?, ?, ?)",
            pack_index,
        )

    dst.commit()
    dst.execute("PRAGMA journal_mode=DELETE;")
    dst.execute("VACUUM;")
    dst.close()
    src.close()

    os.replace(tmp_db, out_db_path)

    gz_path = Path(f"{out_db_path}.gz")
    tmp_gz = gz_path.with_name(f".{gz_path.name}.tmp")
    with open(out_db_path, "rb") as f_in, gzip.open(tmp_gz, "wb", compresslevel=6) as f_out:
        shutil.copyfileobj(f_in, f_out, length=1024 * 1024)
    os.replace(tmp_gz, gz_path)

    db_mb = out_db_path.stat().st_size / (1024 * 1024)
    gz_mb = gz_path.stat().st_size / (1024 * 1024)
    packs_mb = sum(p.stat().st_size for p in pack_files) / (1024 * 1024)
    print(
        f"Snapshot built in {time.time() - t0:.1f}s -> "
        f"{out_db_path.name}={db_mb:.1f} MB ({gz_mb:.1f} MB .gz), "
        f"{len(visuals_map)} visual pages cached, {len(pack_files)} image packs ({packs_mb:.1f} MB)"
    )
    return {
        "db_path": out_db_path,
        "gz_path": gz_path,
        "pack_files": pack_files,
        "db_mb": db_mb,
        "gz_mb": gz_mb,
        "packs_mb": packs_mb,
        "packed_pages": len(pack_index),
        "visual_pages": len(visuals_map),
    }


def add_missing_figure_pages(src_db_path: Path, out_db_path: Path, packs_dir: Path, dpi: int, quality: int) -> dict[str, Any]:
    """
    Adds the book pages that stored answers take pictures from but the last build does not hold, as one more pack.
    Starts from the last built .gz, which is what the live site runs on. The packs already built are not touched.
    All packs are returned, so an upload that broke off is finished next time; those already online are skipped.
    """
    gz_path = Path(f"{out_db_path}.gz")
    work = out_db_path.with_name(f".{out_db_path.name}.adding")
    with gzip.open(gz_path, "rb") as f_in, open(work, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out, length=1024 * 1024)
    dst = sqlite3.connect(str(work))
    src = sqlite3.connect(f"file:{src_db_path}?mode=ro", uri=True)
    tmp_packs = packs_dir / ".adding"
    try:
        have = {(int(b), int(p)) for b, p in dst.execute("SELECT book_id, pdf_page FROM page_image_index")}
        need: set[tuple[int, int]] = set()
        for (extras,) in src.execute("SELECT extras_json FROM question_ai_notes WHERE extras_json LIKE '%figures%'"):
            for f in (json.loads(extras) or {}).get("figures") or []:
                need.add((int(f.get("book_id") or 0), int(f.get("pdf_page") or 0)))
        missing = sorted(k for k in need - have if all(k))
        if not missing:
            print("The last build already has every page the answers need.")
            return {"db_path": out_db_path, "gz_path": gz_path, "pack_files": sorted(packs_dir.glob("pages_*.pack"))}

        visuals, index, files = _build_visuals_and_packs(
            src_db_path, [(b, p, 1) for b, p in missing], tmp_packs, dpi, quality, pack_mb=1024
        )
        if len(index) != len(missing):
            raise RuntimeError(f"Only {len(index)} of {len(missing)} pages could be drawn. Are the book PDFs in books_pdfs?")
        number = 1 + max((int(re.sub(r"\D", "", p.stem)) for p in packs_dir.glob("pages_*.pack")), default=-1)
        pack = packs_dir / f"pages_{number:02d}.pack"
        os.replace(files[0], pack)
        dst.executemany(
            "INSERT OR REPLACE INTO page_visuals (book_id, pdf_page, candidates_json) VALUES (?, ?, ?)",
            [(b, p, json.dumps(cands, ensure_ascii=False)) for (b, p), cands in visuals.items()],
        )
        dst.executemany(
            "INSERT OR REPLACE INTO page_image_index (book_id, pdf_page, pack_path, offset, length, mime_type) VALUES (?, ?, ?, ?, ?, ?)",
            [(b, p, f"packs/{pack.name}", off, size, mime) for b, p, _, off, size, mime in index],
        )
        dst.commit()
        dst.close()
        tmp_gz = gz_path.with_name(f".{gz_path.name}.tmp")
        with open(work, "rb") as f_in, gzip.open(tmp_gz, "wb", compresslevel=6) as f_out:
            shutil.copyfileobj(f_in, f_out, length=1024 * 1024)
        os.replace(work, out_db_path)
        os.replace(tmp_gz, gz_path)
        print(f"Added {len(index)} book pages as {pack.name} ({pack.stat().st_size / 1e6:.1f} MB)")
        return {"db_path": out_db_path, "gz_path": gz_path, "pack_files": sorted(packs_dir.glob("pages_*.pack"))}
    finally:
        dst.close()
        src.close()
        work.unlink(missing_ok=True)
        if tmp_packs.exists():
            shutil.rmtree(tmp_packs)


def _hf_remote_sizes(api: Any, repo_id: str) -> dict[str, int]:
    remote: dict[str, int] = {}
    try:
        for item in api.list_repo_tree(repo_id=repo_id, repo_type="dataset", recursive=True):
            if getattr(item, "size", None) is not None:
                remote[item.path] = int(item.size)
    except Exception:
        pass
    return remote


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _load_upload_receipts(meta_dir: Path) -> dict[str, str]:
    p = meta_dir / ".upload_receipts.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_upload_receipts(meta_dir: Path, receipts: dict[str, str]) -> None:
    meta_dir.mkdir(parents=True, exist_ok=True)
    p = meta_dir / ".upload_receipts.json"
    p.write_text(json.dumps(receipts, indent=2), encoding="utf-8")


def _upload_one(
    local_path: Path,
    path_in_repo: str,
    repo_id: str,
    token: str,
    remote_sizes: dict[str, int],
    receipts: dict[str, str],
) -> None:
    from huggingface_hub import HfApi

    digest = _sha256_file(local_path)
    sz = local_path.stat().st_size
    if receipts.get(path_in_repo) == digest and remote_sizes.get(path_in_repo) == sz:
        print(f"  Already uploaded (skipping): {path_in_repo} ({sz / 1024 / 1024:.1f} MB)")
        return

    api = HfApi(token=token)
    print(f"  Uploading {path_in_repo} ({sz / 1024 / 1024:.1f} MB)...")
    try:
        api.upload_file(
            path_or_fileobj=str(local_path),
            path_in_repo=path_in_repo,
            repo_id=repo_id,
            repo_type="dataset",
        )
    except Exception as exc:
        print(f"  Standard Xet upload paused ({exc}); retrying via HTTPS S3...")
        os.environ["HF_HUB_DISABLE_XET"] = "1"
        HfApi(token=token).upload_file(
            path_or_fileobj=str(local_path),
            path_in_repo=path_in_repo,
            repo_id=repo_id,
            repo_type="dataset",
        )
    receipts[path_in_repo] = digest


def upload_cloud_snapshot(build_info: dict[str, Any]) -> None:
    _load_dotenv_file()
    repo_id = os.getenv("HF_DATASET_REPO", "").strip()
    token = os.getenv("HF_TOKEN", "").strip()
    if not repo_id or not token:
        raise RuntimeError("HF_DATASET_REPO and HF_TOKEN must be set in .env before uploading.")

    from huggingface_hub import HfApi

    api = HfApi(token=token)
    remote = _hf_remote_sizes(api, repo_id)
    meta_dir = Path(build_info["gz_path"]).parent
    receipts = _load_upload_receipts(meta_dir)

    # Page packs first: the database says where in them each page is
    print(f"\n[3/3] Uploading compact cloud package to Hugging Face Dataset: {repo_id}")
    for pf in build_info["pack_files"]:
        rel = f"packs/{pf.name}"
        _upload_one(pf, rel, repo_id, token, remote, receipts)
        _save_upload_receipts(meta_dir, receipts)
    _upload_one(build_info["gz_path"], "data/index/cloud_tracer.db.gz", repo_id, token, remote, receipts)
    _save_upload_receipts(meta_dir, receipts)

    # Answers and edits: merged with what the live site has saved, never written over it
    if not push_hf_edits_snapshot(Database(DB_PATH)):
        raise RuntimeError("The answers were not uploaded. Run the same command again.")
    print("\n=== Cloud Snapshot Uploaded! Next: redeploy/restart Render service once. ===")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build & upload lightweight Render-safe cloud snapshot")
    parser.add_argument("--src", type=Path, default=DB_PATH)
    parser.add_argument("--out-db", type=Path, default=ROOT_DIR / "data" / "index" / "cloud_tracer.db")
    parser.add_argument("--packs-dir", type=Path, default=ROOT_DIR / "data" / "cloud_packs")
    parser.add_argument("--dpi", type=int, default=104)
    parser.add_argument("--quality", type=int, default=54)
    parser.add_argument("--pack-mb", type=int, default=28)
    parser.add_argument("--db-only", action="store_true", help="Build cloud_tracer.db.gz without WebP page packs")
    parser.add_argument("--add-pages", action="store_true", help="Only add book pages that newer answers need")
    parser.add_argument("--rebuild", action="store_true", help="Force fresh snapshot build instead of reusing cached build")
    parser.add_argument("--upload", action="store_true", help="Upload built artifacts to HF_DATASET_REPO")
    args = parser.parse_args()

    if args.add_pages:
        info = add_missing_figure_pages(args.src, args.out_db, args.packs_dir, args.dpi, args.quality)
        if args.upload:
            upload_cloud_snapshot(info)
        return

    meta_file = args.out_db.parent / ".snapshot_meta.json"
    gz_path = Path(f"{args.out_db}.gz")
    sig = {
        "src_mtime": args.src.stat().st_mtime if args.src.exists() else 0,
        "dpi": args.dpi,
        "quality": args.quality,
        "pack_mb": args.pack_mb,
        "include_packs": not args.db_only,
    }
    can_reuse = False
    if not args.rebuild and meta_file.exists() and gz_path.exists():
        try:
            old_sig = json.loads(meta_file.read_text(encoding="utf-8"))
            if old_sig == sig:
                packs = sorted(args.packs_dir.glob("pages_*.pack")) if (not args.db_only and args.packs_dir.exists()) else []
                if args.db_only or packs:
                    can_reuse = True
                    print(f"Reusing up-to-date cloud snapshot ({gz_path.name}, {len(packs)} packs). Pass --rebuild to regenerate.")
                    info = {
                        "db_path": args.out_db,
                        "gz_path": gz_path,
                        "pack_files": packs,
                    }
        except Exception:
            can_reuse = False

    if not can_reuse:
        info = build_cloud_snapshot(
            src_db_path=args.src,
            out_db_path=args.out_db,
            packs_dir=args.packs_dir,
            dpi=args.dpi,
            quality=args.quality,
            pack_mb=args.pack_mb,
            include_packs=not args.db_only,
            precompute_visuals=True,
        )
        meta_file.write_text(json.dumps(sig, indent=2), encoding="utf-8")

    if args.upload:
        upload_cloud_snapshot(info)


if __name__ == "__main__":
    main()
