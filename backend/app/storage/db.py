from __future__ import annotations

import json
import re
import sqlite3
import threading
import zlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

import numpy as np

from app.config import DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    file_hash TEXT NOT NULL,
    title TEXT NOT NULL,
    author TEXT DEFAULT '',
    subject TEXT DEFAULT '',
    total_pages INTEGER NOT NULL DEFAULT 0,
    page_offset INTEGER NOT NULL DEFAULT 0,
    ocr_pages_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',
    error_msg TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES sections(id) ON DELETE CASCADE,
    level INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    start_pdf_page INTEGER NOT NULL,
    end_pdf_page INTEGER NOT NULL,
    ordinal INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_sections_book ON sections(book_id, start_pdf_page);

CREATE TABLE IF NOT EXISTS pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    pdf_page INTEGER NOT NULL,
    printed_page TEXT DEFAULT '',
    width REAL NOT NULL DEFAULT 0,
    height REAL NOT NULL DEFAULT 0,
    is_ocr INTEGER NOT NULL DEFAULT 0,
    raw_text TEXT NOT NULL DEFAULT '',
    words_json TEXT NOT NULL DEFAULT '[]',
    UNIQUE(book_id, pdf_page)
);

CREATE INDEX IF NOT EXISTS idx_pages_book_page ON pages(book_id, pdf_page);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    section_id INTEGER REFERENCES sections(id) ON DELETE SET NULL,
    parent_chunk_id INTEGER REFERENCES chunks(id) ON DELETE CASCADE,
    is_parent INTEGER NOT NULL DEFAULT 0,
    pdf_page INTEGER NOT NULL,
    end_pdf_page INTEGER NOT NULL,
    printed_page TEXT DEFAULT '',
    chunk_type TEXT NOT NULL DEFAULT 'text',
    breadcrumb TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL,
    normalized_content TEXT NOT NULL DEFAULT '',
    bbox_json TEXT NOT NULL DEFAULT '[0,0,1,1]',
    embedding BLOB
);

CREATE INDEX IF NOT EXISTS idx_chunks_book ON chunks(book_id, is_parent, pdf_page);
CREATE INDEX IF NOT EXISTS idx_chunks_parent ON chunks(parent_chunk_id);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    chunk_id UNINDEXED,
    book_id UNINDEXED,
    breadcrumb,
    content,
    tokenize='porter unicode61'
);

CREATE TABLE IF NOT EXISTS pyq_papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    file_hash TEXT NOT NULL,
    exam_name TEXT DEFAULT '',
    year INTEGER,
    paper_name TEXT DEFAULT '',
    total_questions INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'ready',
    error_msg TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER REFERENCES pyq_papers(id) ON DELETE CASCADE,
    question_num TEXT DEFAULT '',
    year INTEGER,
    exam_name TEXT DEFAULT '',
    subject TEXT DEFAULT '',
    question_type TEXT NOT NULL DEFAULT 'mcq',
    raw_text TEXT NOT NULL,
    stem TEXT NOT NULL,
    statements_json TEXT NOT NULL DEFAULT '[]',
    options_json TEXT NOT NULL DEFAULT '{}',
    correct_answer TEXT DEFAULT '',
    marks REAL,
    marks_label TEXT DEFAULT '',
    external_id TEXT DEFAULT '',
    image_path TEXT DEFAULT '',
    embedding BLOB,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_questions_paper ON questions(paper_id);

CREATE TABLE IF NOT EXISTS question_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    rank INTEGER NOT NULL DEFAULT 1,
    target_part TEXT NOT NULL DEFAULT 'overall',
    book_id INTEGER REFERENCES books(id) ON DELETE CASCADE,
    section_id INTEGER REFERENCES sections(id) ON DELETE SET NULL,
    chunk_id INTEGER REFERENCES chunks(id) ON DELETE CASCADE,
    pdf_page INTEGER NOT NULL DEFAULT 1,
    printed_page TEXT DEFAULT '',
    match_type TEXT NOT NULL DEFAULT 'conceptual',
    confidence REAL NOT NULL DEFAULT 0.0,
    score_breakdown_json TEXT NOT NULL DEFAULT '{}',
    matched_quote TEXT NOT NULL DEFAULT '',
    highlight_boxes_json TEXT NOT NULL DEFAULT '[]',
    explanation TEXT NOT NULL DEFAULT '',
    part_breakdown_json TEXT NOT NULL DEFAULT '[]',
    verified_status TEXT NOT NULL DEFAULT 'unreviewed',
    ai_enhanced INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_ai_notes (
    question_id INTEGER PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
    summary TEXT NOT NULL DEFAULT '',
    sections_json TEXT NOT NULL DEFAULT '[]',
    pearls_json TEXT NOT NULL DEFAULT '[]',
    citations_json TEXT NOT NULL DEFAULT '[]',
    tables_json TEXT NOT NULL DEFAULT '[]',
    flowchart_json TEXT NOT NULL DEFAULT '[]',
    extras_json TEXT NOT NULL DEFAULT '{}',
    provider TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    is_edited INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_quizzes (
    question_id INTEGER PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
    topic TEXT NOT NULL DEFAULT '',
    difficulty TEXT NOT NULL DEFAULT 'mixed',
    questions_json TEXT NOT NULL DEFAULT '[]',
    last_attempt_json TEXT NOT NULL DEFAULT '{}',
    provider TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edit_events (
    revision INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL DEFAULT 0,
    question_id INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS page_visuals (
    book_id INTEGER NOT NULL,
    pdf_page INTEGER NOT NULL,
    candidates_json TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY (book_id, pdf_page)
);

CREATE TABLE IF NOT EXISTS page_text_z (
    page_id INTEGER PRIMARY KEY,
    book_id INTEGER NOT NULL,
    pdf_page INTEGER NOT NULL,
    printed_page TEXT DEFAULT '',
    ztext BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS page_image_index (
    book_id INTEGER NOT NULL,
    pdf_page INTEGER NOT NULL,
    pack_path TEXT NOT NULL,
    offset INTEGER NOT NULL,
    length INTEGER NOT NULL,
    mime_type TEXT NOT NULL DEFAULT 'image/webp',
    PRIMARY KEY (book_id, pdf_page)
);

CREATE INDEX IF NOT EXISTS idx_mappings_question ON question_mappings(question_id, rank);
CREATE INDEX IF NOT EXISTS idx_mappings_book_page ON question_mappings(book_id, pdf_page);
CREATE INDEX IF NOT EXISTS idx_edit_events_qid ON edit_events(question_id);
CREATE INDEX IF NOT EXISTS idx_questions_stem ON questions(stem);

-- Local-only SSC CGL Study Studio tables (never synced to public cloud snapshots)
CREATE TABLE IF NOT EXISTS ssc_books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    subject TEXT DEFAULT '',
    total_pages INTEGER DEFAULT 0,
    page_offset INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ssc_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ssc_book_id INTEGER NOT NULL REFERENCES ssc_books(id) ON DELETE CASCADE,
    page_spec TEXT NOT NULL,
    pdf_pages_json TEXT NOT NULL DEFAULT '[]',
    printed_pages_label TEXT DEFAULT '',
    title TEXT NOT NULL,
    subject TEXT DEFAULT '',
    exam_focus TEXT DEFAULT 'Tier 1 + Tier 2',
    summary TEXT DEFAULT '',
    source_excerpt TEXT DEFAULT '',
    notes_sections_json TEXT NOT NULL DEFAULT '[]',
    tables_json TEXT NOT NULL DEFAULT '[]',
    memory_tricks_json TEXT NOT NULL DEFAULT '[]',
    exam_traps_json TEXT NOT NULL DEFAULT '[]',
    one_liners_json TEXT NOT NULL DEFAULT '[]',
    practice_mcqs_json TEXT NOT NULL DEFAULT '[]',
    custom_notes TEXT DEFAULT '',
    mastery TEXT NOT NULL DEFAULT 'learning',
    pinned INTEGER NOT NULL DEFAULT 0,
    provider TEXT DEFAULT '',
    model TEXT DEFAULT '',
    updated_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ssc_flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id INTEGER NOT NULL REFERENCES ssc_notes(id) ON DELETE CASCADE,
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    hint TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new',
    reps INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ssc_notes_book ON ssc_notes(ssc_book_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_ssc_cards_note ON ssc_flashcards(note_id);
"""


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._watch_conn: Optional[sqlite3.Connection] = None
        self.init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self._connect()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def change_stamp(self) -> int:
        """A number that differs whenever anything in the database was saved since the last call, by any program."""
        with self._lock:
            if self._watch_conn is None:  # SQLite only reports changes made through other connections, so keep one aside
                self._watch_conn = self._connect()
            return int(self._watch_conn.execute("PRAGMA data_version").fetchone()[0])

    def init_schema(self) -> None:
        with self.session() as conn:
            conn.executescript(SCHEMA_SQL)
            # Safe additive migration for existing DBs
            q_cols = {r["name"] for r in conn.execute("PRAGMA table_info(questions)").fetchall()}
            if "embedding" not in q_cols:
                conn.execute("ALTER TABLE questions ADD COLUMN embedding BLOB")
            if "marks" not in q_cols:
                conn.execute("ALTER TABLE questions ADD COLUMN marks REAL")
            if "marks_label" not in q_cols:
                conn.execute("ALTER TABLE questions ADD COLUMN marks_label TEXT DEFAULT ''")
            if "external_id" not in q_cols:
                conn.execute("ALTER TABLE questions ADD COLUMN external_id TEXT DEFAULT ''")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_questions_external ON questions(external_id)")
            m_cols = {r["name"] for r in conn.execute("PRAGMA table_info(question_mappings)").fetchall()}
            if "ai_enhanced" not in m_cols:
                conn.execute("ALTER TABLE question_mappings ADD COLUMN ai_enhanced INTEGER NOT NULL DEFAULT 0")
            if "user_edited" not in m_cols:
                conn.execute("ALTER TABLE question_mappings ADD COLUMN user_edited INTEGER NOT NULL DEFAULT 0")
            if "updated_at" not in m_cols:
                conn.execute("ALTER TABLE question_mappings ADD COLUMN updated_at TEXT DEFAULT ''")
            ai_cols = {r["name"] for r in conn.execute("PRAGMA table_info(question_ai_notes)").fetchall()}
            if "tables_json" not in ai_cols:
                conn.execute("ALTER TABLE question_ai_notes ADD COLUMN tables_json TEXT NOT NULL DEFAULT '[]'")
            if "flowchart_json" not in ai_cols:
                conn.execute("ALTER TABLE question_ai_notes ADD COLUMN flowchart_json TEXT NOT NULL DEFAULT '[]'")
            if "extras_json" not in ai_cols:
                conn.execute("ALTER TABLE question_ai_notes ADD COLUMN extras_json TEXT NOT NULL DEFAULT '{}'")
            if "is_edited" not in ai_cols:
                conn.execute("ALTER TABLE question_ai_notes ADD COLUMN is_edited INTEGER NOT NULL DEFAULT 0")
            if "updated_at" not in ai_cols:
                conn.execute("ALTER TABLE question_ai_notes ADD COLUMN updated_at TEXT DEFAULT ''")

    # ---------------- Books ----------------

    def get_book(self, book_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            return dict(row) if row else None

    def get_book_by_path(self, file_path: str) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM books WHERE file_path = ?", (file_path,)).fetchone()
            return dict(row) if row else None

    def list_books(self) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT b.*,
                    (SELECT COUNT(DISTINCT qm.question_id)
                     FROM question_mappings qm
                     WHERE qm.book_id = b.id AND qm.rank = 1 AND qm.match_type != 'not_found') AS pyq_hits
                FROM books b
                ORDER BY b.title COLLATE NOCASE ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def create_or_reset_book(
        self,
        filename: str,
        file_path: str,
        file_hash: str,
        title: str,
        author: str = "",
        subject: str = "",
        total_pages: int = 0,
        page_offset: int = 0,
    ) -> int:
        now = utc_now()
        with self.session() as conn:
            existing = conn.execute("SELECT id FROM books WHERE file_path = ?", (file_path,)).fetchone()
            if existing:
                book_id = int(existing["id"])
                # Clear dependent FTS rows first before deleting chunks
                conn.execute("DELETE FROM chunks_fts WHERE book_id = ?", (book_id,))
                conn.execute("DELETE FROM sections WHERE book_id = ?", (book_id,))
                conn.execute("DELETE FROM pages WHERE book_id = ?", (book_id,))
                conn.execute("DELETE FROM chunks WHERE book_id = ?", (book_id,))
                conn.execute(
                    """
                    UPDATE books
                    SET filename = ?, file_hash = ?, title = ?, author = ?, subject = ?,
                        total_pages = ?, page_offset = ?, ocr_pages_count = 0, chunk_count = 0,
                        status = 'indexing', error_msg = '', updated_at = ?
                    WHERE id = ?
                    """,
                    (filename, file_hash, title, author, subject, total_pages, page_offset, now, book_id),
                )
                return book_id
            cur = conn.execute(
                """
                INSERT INTO books (
                    filename, file_path, file_hash, title, author, subject,
                    total_pages, page_offset, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'indexing', ?, ?)
                """,
                (filename, file_path, file_hash, title, author, subject, total_pages, page_offset, now, now),
            )
            return int(cur.lastrowid)

    def finalize_book(
        self,
        book_id: int,
        status: str,
        total_pages: int = 0,
        page_offset: int = 0,
        ocr_pages_count: int = 0,
        chunk_count: int = 0,
        error_msg: str = "",
    ) -> None:
        with self.session() as conn:
            conn.execute(
                """
                UPDATE books
                SET status = ?, total_pages = ?, page_offset = ?, ocr_pages_count = ?,
                    chunk_count = ?, error_msg = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, total_pages, page_offset, ocr_pages_count, chunk_count, error_msg, utc_now(), book_id),
            )

    def update_book_metadata(
        self,
        book_id: int,
        title: Optional[str] = None,
        subject: Optional[str] = None,
        page_offset: Optional[int] = None,
    ) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
            if not row:
                return None
            new_title = title if title is not None else row["title"]
            new_subject = subject if subject is not None else row["subject"]
            new_offset = page_offset if page_offset is not None else row["page_offset"]
            conn.execute(
                "UPDATE books SET title = ?, subject = ?, page_offset = ?, updated_at = ? WHERE id = ?",
                (new_title, new_subject, new_offset, utc_now(), book_id),
            )
            if page_offset is not None and page_offset != row["page_offset"]:
                pages = conn.execute("SELECT id, pdf_page FROM pages WHERE book_id = ?", (book_id,)).fetchall()
                for p in pages:
                    printed = max(1, int(p["pdf_page"]) + new_offset)
                    conn.execute("UPDATE pages SET printed_page = ? WHERE id = ?", (str(printed), p["id"]))
                chunks = conn.execute("SELECT id, pdf_page FROM chunks WHERE book_id = ?", (book_id,)).fetchall()
                for c in chunks:
                    printed = max(1, int(c["pdf_page"]) + new_offset)
                    conn.execute("UPDATE chunks SET printed_page = ? WHERE id = ?", (str(printed), c["id"]))
            return self.get_book(book_id)

    def delete_book(self, book_id: int) -> None:
        with self.session() as conn:
            conn.execute("DELETE FROM chunks_fts WHERE book_id = ?", (book_id,))
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    # ---------------- Sections, Pages & Chunks ----------------

    def insert_sections(self, book_id: int, sections_data: list[dict[str, Any]]) -> dict[int, int]:
        """Inserts sections in order, mapping temporary index -> DB section ID."""
        temp_to_db: dict[int, int] = {}
        with self.session() as conn:
            for idx, sec in enumerate(sections_data):
                parent_temp = sec.get("parent_temp_idx")
                parent_db = temp_to_db.get(parent_temp) if parent_temp is not None else None
                cur = conn.execute(
                    """
                    INSERT INTO sections (book_id, parent_id, level, title, start_pdf_page, end_pdf_page, ordinal)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        book_id,
                        parent_db,
                        sec["level"],
                        sec["title"],
                        sec["start_pdf_page"],
                        sec["end_pdf_page"],
                        idx,
                    ),
                )
                temp_to_db[idx] = int(cur.lastrowid)
        return temp_to_db

    def insert_pages(self, book_id: int, pages_data: list[dict[str, Any]]) -> None:
        with self.session() as conn:
            conn.executemany(
                """
                INSERT INTO pages (book_id, pdf_page, printed_page, width, height, is_ocr, raw_text, words_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        book_id,
                        p["pdf_page"],
                        str(p.get("printed_page", "")),
                        p["width"],
                        p["height"],
                        1 if p.get("is_ocr") else 0,
                        p["raw_text"],
                        json.dumps(p.get("words", [])),
                    )
                    for p in pages_data
                ],
            )

    def get_page(self, book_id: int, pdf_page: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute(
                "SELECT * FROM pages WHERE book_id = ? AND pdf_page = ?",
                (book_id, pdf_page),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["words"] = json.loads(d.pop("words_json") or "[]")
            if not d.get("raw_text"):
                zrow = conn.execute(
                    "SELECT ztext FROM page_text_z WHERE book_id = ? AND pdf_page = ? LIMIT 1",
                    (book_id, pdf_page),
                ).fetchone()
                if zrow and zrow["ztext"]:
                    try:
                        d["raw_text"] = zlib.decompress(zrow["ztext"]).decode("utf-8", errors="replace")
                    except Exception:
                        pass
            return d

    def get_page_text_fallback(self, book_id: int, pdf_page: int) -> str:
        """Returns page text from pages.raw_text or compressed page_text_z."""
        with self.session() as conn:
            row = conn.execute(
                "SELECT raw_text FROM pages WHERE book_id = ? AND pdf_page = ? LIMIT 1",
                (book_id, pdf_page),
            ).fetchone()
            if row and row["raw_text"]:
                return str(row["raw_text"])
            zrow = conn.execute(
                "SELECT ztext FROM page_text_z WHERE book_id = ? AND pdf_page = ? LIMIT 1",
                (book_id, pdf_page),
            ).fetchone()
            if zrow and zrow["ztext"]:
                try:
                    return zlib.decompress(zrow["ztext"]).decode("utf-8", errors="replace")
                except Exception:
                    return ""
            return ""

    def get_precomputed_page_visuals(self, book_id: int, pdf_page: int) -> Optional[list[dict[str, Any]]]:
        """Returns precomputed visual candidates list if cached in page_visuals, else None."""
        with self.session() as conn:
            row = conn.execute(
                "SELECT candidates_json FROM page_visuals WHERE book_id = ? AND pdf_page = ? LIMIT 1",
                (book_id, pdf_page),
            ).fetchone()
            if not row:
                return None
            try:
                data = json.loads(row["candidates_json"] or "[]")
                return data if isinstance(data, list) else None
            except Exception:
                return None

    def list_captions(self) -> list[tuple[int, int, str]]:
        """(book_id, pdf_page, caption) of every numbered table, box and figure printed in the books."""
        cap = re.compile(r"(?:^|\n)\s*((?:Fig(?:ure|\.)?|Table|Box)\s+\d+[.\-]\d+[^\n]{4,160})", re.IGNORECASE)
        out: list[tuple[int, int, str]] = []
        with self.session() as conn:
            for r in conn.execute("SELECT book_id, pdf_page, candidates_json FROM page_visuals"):
                for c in json.loads(r["candidates_json"] or "[]"):
                    out.append((int(r["book_id"]), int(r["pdf_page"]), str(c.get("title") or "")))
            if not out:  # the full local copy detects visuals on demand, so read the captions from the text
                for r in conn.execute("SELECT book_id, pdf_page, raw_text FROM pages"):
                    for m in cap.finditer(r["raw_text"] or ""):
                        out.append((int(r["book_id"]), int(r["pdf_page"]), m.group(1).strip()))
        return out

    def get_page_image_entry(self, book_id: int, pdf_page: int) -> Optional[dict[str, Any]]:
        """Returns HF pack slice location for a pre-rendered page image if available."""
        with self.session() as conn:
            row = conn.execute(
                "SELECT pack_path, offset, length, mime_type FROM page_image_index WHERE book_id = ? AND pdf_page = ? LIMIT 1",
                (book_id, pdf_page),
            ).fetchone()
            return dict(row) if row else None

    def insert_parent_and_child_chunks(
        self,
        book_id: int,
        parents: list[dict[str, Any]],
        children: list[dict[str, Any]],
        embeddings: Optional[np.ndarray],
    ) -> int:
        parent_temp_to_db: dict[int, int] = {}
        with self.session() as conn:
            for idx, p in enumerate(parents):
                cur = conn.execute(
                    """
                    INSERT INTO chunks (
                        book_id, section_id, parent_chunk_id, is_parent, pdf_page, end_pdf_page,
                        printed_page, chunk_type, breadcrumb, content, normalized_content, bbox_json, embedding
                    ) VALUES (?, ?, NULL, 1, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        book_id,
                        p.get("section_id"),
                        p["pdf_page"],
                        p["end_pdf_page"],
                        str(p.get("printed_page", "")),
                        p.get("chunk_type", "text"),
                        p.get("breadcrumb", ""),
                        p["content"],
                        p.get("normalized_content", ""),
                        json.dumps(p.get("bbox", [0, 0, 1, 1])),
                    ),
                )
                parent_temp_to_db[idx] = int(cur.lastrowid)

            fts_rows: list[tuple[int, int, str, str]] = []
            for idx, c in enumerate(children):
                p_db_id = parent_temp_to_db.get(c["parent_temp_idx"]) if c.get("parent_temp_idx") is not None else None
                emb_blob = None
                if embeddings is not None and idx < len(embeddings):
                    emb_blob = np.asarray(embeddings[idx], dtype=np.float32).tobytes()
                cur = conn.execute(
                    """
                    INSERT INTO chunks (
                        book_id, section_id, parent_chunk_id, is_parent, pdf_page, end_pdf_page,
                        printed_page, chunk_type, breadcrumb, content, normalized_content, bbox_json, embedding
                    ) VALUES (?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        book_id,
                        c.get("section_id"),
                        p_db_id,
                        c["pdf_page"],
                        c["end_pdf_page"],
                        str(c.get("printed_page", "")),
                        c.get("chunk_type", "text"),
                        c.get("breadcrumb", ""),
                        c["content"],
                        c.get("normalized_content", ""),
                        json.dumps(c.get("bbox", [0, 0, 1, 1])),
                        emb_blob,
                    ),
                )
                child_id = int(cur.lastrowid)
                fts_rows.append((child_id, book_id, c.get("breadcrumb", ""), c["content"]))

            conn.executemany(
                "INSERT INTO chunks_fts (chunk_id, book_id, breadcrumb, content) VALUES (?, ?, ?, ?)",
                fts_rows,
            )
            return len(children)

    def search_fts(
        self,
        fts_query: str,
        book_ids: Optional[list[int]] = None,
        limit: int = 40,
    ) -> list[tuple[int, float]]:
        if not fts_query.strip():
            return []
        with self.session() as conn:
            has_chunks_fts = bool(
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='chunks_fts'"
                ).fetchone()
            )
            if has_chunks_fts:
                try:
                    if book_ids:
                        placeholders = ",".join("?" for _ in book_ids)
                        sql = f"""
                            SELECT chunk_id, bm25(chunks_fts, 1.5, 1.0) AS rank_score
                            FROM chunks_fts
                            WHERE chunks_fts MATCH ? AND book_id IN ({placeholders})
                            ORDER BY rank_score ASC
                            LIMIT ?
                        """
                        rows = conn.execute(sql, (fts_query, *book_ids, limit)).fetchall()
                    else:
                        sql = """
                            SELECT chunk_id, bm25(chunks_fts, 1.5, 1.0) AS rank_score
                            FROM chunks_fts
                            WHERE chunks_fts MATCH ?
                            ORDER BY rank_score ASC
                            LIMIT ?
                        """
                        rows = conn.execute(sql, (fts_query, limit)).fetchall()
                    if rows:
                        return [(int(r["chunk_id"]), float(-r["rank_score"])) for r in rows]
                except sqlite3.OperationalError:
                    pass

            # Cloud-lite fallback: full-book contentless pages_fts (returns negative page_id)
            has_pages_fts = bool(
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pages_fts'"
                ).fetchone()
            )
            if has_pages_fts:
                try:
                    if book_ids:
                        placeholders = ",".join("?" for _ in book_ids)
                        sql = f"""
                            SELECT rowid AS pid, bm25(pages_fts) AS rank_score
                            FROM pages_fts
                            WHERE pages_fts MATCH ? AND book_id IN ({placeholders})
                            ORDER BY rank_score ASC
                            LIMIT ?
                        """
                        rows = conn.execute(sql, (fts_query, *book_ids, limit)).fetchall()
                    else:
                        sql = """
                            SELECT rowid AS pid, bm25(pages_fts) AS rank_score
                            FROM pages_fts
                            WHERE pages_fts MATCH ?
                            ORDER BY rank_score ASC
                            LIMIT ?
                        """
                        rows = conn.execute(sql, (fts_query, limit)).fetchall()
                    return [(-int(r["pid"]), float(-r["rank_score"])) for r in rows]
                except sqlite3.OperationalError:
                    return []
            return []

    def load_retrieval_vectors(self, book_ids: Optional[list[int]] = None) -> tuple[list[int], Optional[np.ndarray]]:
        with self.session() as conn:
            if book_ids:
                placeholders = ",".join("?" for _ in book_ids)
                rows = conn.execute(
                    f"SELECT id, embedding FROM chunks WHERE is_parent = 0 AND embedding IS NOT NULL AND book_id IN ({placeholders})",
                    (*book_ids,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, embedding FROM chunks WHERE is_parent = 0 AND embedding IS NOT NULL"
                ).fetchall()
            if not rows:
                return [], None
            ids = [int(r["id"]) for r in rows]
            vecs = [np.frombuffer(r["embedding"], dtype=np.float32) for r in rows]
            mat = np.vstack(vecs)
            return ids, mat

    def get_chunks_by_ids(self, chunk_ids: list[int]) -> dict[int, dict[str, Any]]:
        if not chunk_ids:
            return {}
        pos_ids = [int(cid) for cid in chunk_ids if int(cid) > 0]
        neg_ids = [-int(cid) for cid in chunk_ids if int(cid) < 0]
        out: dict[int, dict[str, Any]] = {}
        with self.session() as conn:
            if pos_ids:
                placeholders = ",".join("?" for _ in pos_ids)
                rows = conn.execute(
                    f"""
                    SELECT c.*, b.title AS book_title, b.subject AS book_subject, b.page_offset AS book_page_offset,
                           s.title AS section_title
                    FROM chunks c
                    JOIN books b ON b.id = c.book_id
                    LEFT JOIN sections s ON s.id = c.section_id
                    WHERE c.id IN ({placeholders})
                    """,
                    (*pos_ids,),
                ).fetchall()
                for r in rows:
                    d = dict(r)
                    d.pop("embedding", None)
                    d["bbox"] = json.loads(d.pop("bbox_json") or "[0,0,1,1]")
                    out[int(d["id"])] = d

            if neg_ids:
                placeholders = ",".join("?" for _ in neg_ids)
                zrows = conn.execute(
                    f"""
                    SELECT p.page_id, p.book_id, p.pdf_page, p.printed_page, p.ztext,
                           b.title AS book_title, b.subject AS book_subject, b.page_offset AS book_page_offset
                    FROM page_text_z p
                    JOIN books b ON b.id = p.book_id
                    WHERE p.page_id IN ({placeholders})
                    """,
                    (*neg_ids,),
                ).fetchall()
                for r in zrows:
                    pid = int(r["page_id"])
                    bid = int(r["book_id"])
                    pdf_p = int(r["pdf_page"])
                    sec = conn.execute(
                        """
                        SELECT id, title FROM sections
                        WHERE book_id = ? AND ? BETWEEN start_pdf_page AND end_pdf_page
                        ORDER BY (end_pdf_page - start_pdf_page) ASC
                        LIMIT 1
                        """,
                        (bid, pdf_p),
                    ).fetchone()
                    sec_title = str(sec["title"]) if sec else ""
                    sec_id = int(sec["id"]) if sec else None
                    try:
                        txt = zlib.decompress(r["ztext"]).decode("utf-8", errors="replace")
                    except Exception:
                        txt = ""
                    bc = f"{r['book_title']} > {sec_title}" if sec_title else str(r["book_title"])
                    cid = -pid
                    out[cid] = {
                        "id": cid,
                        "book_id": bid,
                        "section_id": sec_id,
                        "parent_chunk_id": None,
                        "is_parent": 0,
                        "pdf_page": pdf_p,
                        "end_pdf_page": pdf_p,
                        "printed_page": r["printed_page"] or "",
                        "chunk_type": "text",
                        "breadcrumb": bc,
                        "content": txt,
                        "normalized_content": "",
                        "bbox": [0.06, 0.08, 0.94, 0.88],
                        "book_title": r["book_title"],
                        "book_subject": r["book_subject"],
                        "book_page_offset": r["book_page_offset"],
                        "section_title": sec_title,
                    }
            return out

    def get_book_sections(self, book_id: int) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT s.*,
                    (SELECT COUNT(DISTINCT qm.question_id)
                     FROM question_mappings qm
                     WHERE qm.book_id = s.book_id
                       AND qm.pdf_page BETWEEN s.start_pdf_page AND s.end_pdf_page
                       AND qm.rank = 1 AND qm.match_type != 'not_found') AS pyq_hits
                FROM sections s
                WHERE s.book_id = ?
                ORDER BY s.ordinal ASC
                """,
                (book_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_book_heatmap(self, book_id: int) -> dict[str, Any]:
        with self.session() as conn:
            page_rows = conn.execute(
                """
                SELECT qm.pdf_page, qm.printed_page, COUNT(DISTINCT qm.question_id) AS hit_count,
                       GROUP_CONCAT(DISTINCT q.id) AS question_ids
                FROM question_mappings qm
                JOIN questions q ON q.id = qm.question_id
                WHERE qm.book_id = ? AND qm.match_type != 'not_found' AND qm.rank <= 2
                GROUP BY qm.pdf_page
                ORDER BY qm.pdf_page ASC
                """,
                (book_id,),
            ).fetchall()
            return {
                "sections": self.get_book_sections(book_id),
                "pages": [
                    {
                        "pdf_page": int(r["pdf_page"]),
                        "printed_page": r["printed_page"],
                        "hit_count": int(r["hit_count"]),
                        "question_ids": [int(x) for x in (r["question_ids"] or "").split(",") if x],
                    }
                    for r in page_rows
                ],
            }

    def get_page_mapped_questions(self, book_id: int, pdf_page: int) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT q.id AS question_id, q.question_num, q.year, q.exam_name, q.stem, q.options_json,
                       q.correct_answer, qm.id AS mapping_id, qm.rank, qm.match_type, qm.confidence,
                       qm.matched_quote, qm.highlight_boxes_json, qm.explanation
                FROM question_mappings qm
                JOIN questions q ON q.id = qm.question_id
                WHERE qm.book_id = ? AND qm.pdf_page = ? AND qm.match_type != 'not_found'
                ORDER BY qm.confidence DESC
                """,
                (book_id, pdf_page),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["options"] = json.loads(d.pop("options_json") or "{}")
                d["highlight_boxes"] = json.loads(d.pop("highlight_boxes_json") or "[]")
                out.append(d)
            return out

    # ---------------- PYQs & Questions ----------------

    def upsert_pyq_paper(
        self,
        filename: str,
        file_path: str,
        file_hash: str,
        exam_name: str = "",
        year: Optional[int] = None,
        paper_name: str = "",
    ) -> int:
        now = utc_now()
        with self.session() as conn:
            existing = conn.execute("SELECT id FROM pyq_papers WHERE file_path = ?", (file_path,)).fetchone()
            if existing:
                pid = int(existing["id"])
                conn.execute("DELETE FROM questions WHERE paper_id = ?", (pid,))
                conn.execute(
                    """
                    UPDATE pyq_papers
                    SET filename = ?, file_hash = ?, exam_name = ?, year = ?, paper_name = ?,
                        total_questions = 0, status = 'ready', error_msg = ''
                    WHERE id = ?
                    """,
                    (filename, file_hash, exam_name, year, paper_name, pid),
                )
                return pid
            cur = conn.execute(
                """
                INSERT INTO pyq_papers (filename, file_path, file_hash, exam_name, year, paper_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (filename, file_path, file_hash, exam_name, year, paper_name, now),
            )
            return int(cur.lastrowid)

    def get_pyq_paper_by_path(self, file_path: str) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM pyq_papers WHERE file_path = ?", (file_path,)).fetchone()
            return dict(row) if row else None

    def get_pyq_paper_by_hash(self, file_hash: str) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM pyq_papers WHERE file_hash = ?", (file_hash,)).fetchone()
            return dict(row) if row else None

    def get_book_by_hash(self, file_hash: str) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM books WHERE file_hash = ? AND status = 'ready'", (file_hash,)).fetchone()
            return dict(row) if row else None

    def list_pyq_papers(self) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT p.*,
                    (SELECT COUNT(*) FROM questions q WHERE q.paper_id = p.id) AS question_count,
                    (SELECT COUNT(DISTINCT qm.question_id)
                     FROM question_mappings qm
                     JOIN questions q ON q.id = qm.question_id
                     WHERE q.paper_id = p.id AND qm.rank = 1 AND qm.match_type != 'not_found') AS matched_count
                FROM pyq_papers p
                ORDER BY p.year DESC, p.filename ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_pyq_paper(self, paper_id: int) -> None:
        with self.session() as conn:
            conn.execute("DELETE FROM pyq_papers WHERE id = ?", (paper_id,))

    def insert_questions(self, paper_id: Optional[int], questions_data: list[dict[str, Any]]) -> list[int]:
        now = utc_now()
        ids: list[int] = []
        with self.session() as conn:
            for q in questions_data:
                cur = conn.execute(
                    """
                    INSERT INTO questions (
                        paper_id, question_num, year, exam_name, subject, question_type,
                        raw_text, stem, statements_json, options_json, correct_answer,
                        marks, marks_label, external_id, image_path, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        paper_id,
                        str(q.get("question_num", "")),
                        q.get("year"),
                        q.get("exam_name", ""),
                        q.get("subject", ""),
                        q.get("question_type", "mcq"),
                        q["raw_text"],
                        q["stem"],
                        json.dumps(q.get("statements", [])),
                        json.dumps(q.get("options", {})),
                        q.get("correct_answer", ""),
                        q.get("marks"),
                        q.get("marks_label", ""),
                        q.get("external_id", ""),
                        q.get("image_path", ""),
                        now,
                    ),
                )
                ids.append(int(cur.lastrowid))
            if paper_id is not None:
                conn.execute(
                    "UPDATE pyq_papers SET total_questions = ? WHERE id = ?",
                    (len(questions_data), paper_id),
                )
            else:
                for qid in ids:
                    self._record_edit_event(conn, "question", qid, qid, now)
        return ids

    def get_question(self, question_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT q.*, p.filename AS paper_filename, p.paper_name AS paper_name
                FROM questions q
                LEFT JOIN pyq_papers p ON p.id = q.paper_id
                WHERE q.id = ?
                """,
                (question_id,),
            ).fetchone()
            if not row:
                return None
            return self._hydrate_question(dict(row))

    def get_sibling_parts(self, question: dict[str, Any]) -> list[str]:
        """Earlier lettered parts of the same exam question (4a before 4b), which 4b may refer to as "it"."""
        m = re.match(r"^\s*(\d+)\s*([b-z])\s*$", str(question.get("question_num") or ""), re.IGNORECASE)
        if not m or not question.get("paper_id") or not question.get("id"):
            return []
        with self.session() as conn:
            rows = conn.execute(
                "SELECT question_num, stem FROM questions WHERE paper_id = ? AND id < ? AND id >= ? ORDER BY id",
                (int(question["paper_id"]), int(question["id"]), int(question["id"]) - 5),
            ).fetchall()
        return [
            str(r["stem"])
            for r in rows
            if re.match(rf"^\s*{m.group(1)}\s*[a-z]\s*$", str(r["question_num"] or ""), re.IGNORECASE)
        ]

    def list_questions(
        self,
        paper_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 300,
    ) -> list[dict[str, Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if paper_id is not None:
            clauses.append("q.paper_id = ?")
            params.append(paper_id)
        if search:
            clauses.append("(q.raw_text LIKE ? OR q.exam_name LIKE ? OR q.question_num LIKE ?)")
            like = f"%{search}%"
            params.extend([like, like, like])

        sql = f"""
            SELECT q.*, p.filename AS paper_filename, p.paper_name AS paper_name,
                   top_m.book_id AS top_book_id,
                   b.title AS top_book_title,
                   top_m.section_id AS top_section_id,
                   top_m.pdf_page AS top_pdf_page,
                   top_m.printed_page AS top_printed_page,
                   top_m.match_type AS top_match_type,
                   top_m.confidence AS top_confidence,
                   top_m.verified_status AS top_verified_status,
                   top_m.ai_enhanced AS top_ai_enhanced,
                   CASE WHEN ain.question_id IS NOT NULL THEN 1 ELSE 0 END AS has_ai_note
            FROM questions q
            LEFT JOIN pyq_papers p ON p.id = q.paper_id
            LEFT JOIN question_mappings top_m ON top_m.question_id = q.id AND top_m.rank = 1
            LEFT JOIN books b ON b.id = top_m.book_id
            LEFT JOIN question_ai_notes ain ON ain.question_id = q.id
            WHERE {' AND '.join(clauses)}
            ORDER BY q.paper_id DESC NULLS FIRST, q.id ASC
            LIMIT ?
        """
        params.append(limit)
        with self.session() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            items = [self._hydrate_question(dict(r)) for r in rows]
            if status_filter == "matched":
                items = [x for x in items if x.get("top_match_type") and x["top_match_type"] != "not_found"]
            elif status_filter == "unmatched":
                items = [x for x in items if not x.get("top_match_type") or x["top_match_type"] == "not_found"]
            elif status_filter == "untraced":
                items = [x for x in items if not x.get("top_match_type")]
            self._attach_chapter_metadata(conn, items)
            return items

    def _attach_chapter_metadata(self, conn: sqlite3.Connection, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        needed_sids = {
            int(x["top_section_id"])
            for x in items
            if x.get("top_section_id") and x.get("top_match_type") != "not_found"
        }
        if not needed_sids:
            for x in items:
                x["section_id"] = None
                x["section_title"] = ""
                x["chapter_id"] = None
                x["chapter_title"] = ""
                x["part_title"] = ""
                x["chapter_ordinal"] = 999999
            return

        sec_rows = conn.execute(
            "SELECT id, book_id, parent_id, level, title, ordinal FROM sections"
        ).fetchall()
        secs: dict[int, dict[str, Any]] = {int(r["id"]): dict(r) for r in sec_rows}
        resolved_cache: dict[int, tuple[Optional[int], str, Optional[int], str, str, int]] = {}

        def _resolve(sid: int) -> tuple[Optional[int], str, Optional[int], str, str, int]:
            if sid in resolved_cache:
                return resolved_cache[sid]
            chain: list[dict[str, Any]] = []
            cur_id: Optional[int] = sid
            seen: set[int] = set()
            while cur_id is not None and cur_id in secs and cur_id not in seen:
                seen.add(cur_id)
                node = secs[cur_id]
                chain.append(node)
                pid = node.get("parent_id")
                cur_id = int(pid) if pid is not None else None
            if not chain:
                out = (None, "", None, "", "", 999999)
                resolved_cache[sid] = out
                return out
            chain.reverse()
            l1_title = str(chain[0].get("title") or "").strip()
            # Books organized as Part -> Section -> Chapter (e.g., Rosen's)
            if re.match(r"^part\b", l1_title, re.I) and len(chain) >= 2:
                sec = chain[1]
                chap = chain[2] if len(chain) >= 3 else sec
                out = (
                    int(sec["id"]),
                    str(sec.get("title") or "").strip(),
                    int(chap["id"]),
                    str(chap.get("title") or "").strip(),
                    l1_title,
                    int(chap.get("ordinal") if chap.get("ordinal") is not None else 999999),
                )
            elif l1_title.lower().startswith("e section") and len(chain) >= 2:
                sec = chain[0]
                chap = chain[1]
                out = (
                    int(sec["id"]),
                    "e-Chapters & Special Topics",
                    int(chap["id"]),
                    str(chap.get("title") or "").strip(),
                    l1_title,
                    int(chap.get("ordinal") if chap.get("ordinal") is not None else 999999),
                )
            else:
                # Standard Section -> Chapter hierarchy (e.g., Tintinalli's)
                sec = chain[0]
                chap = chain[1] if len(chain) >= 2 else sec
                out = (
                    int(sec["id"]),
                    str(sec.get("title") or "").strip(),
                    int(chap["id"]),
                    str(chap.get("title") or "").strip(),
                    "",
                    int(chap.get("ordinal") if chap.get("ordinal") is not None else 999999),
                )
            resolved_cache[sid] = out
            return out

        for x in items:
            raw_sid = x.get("top_section_id")
            if raw_sid and x.get("top_match_type") != "not_found":
                sec_id, sec_title, chap_id, chap_title, part_title, chap_ord = _resolve(int(raw_sid))
                x["section_id"] = sec_id
                x["section_title"] = sec_title
                x["chapter_id"] = chap_id
                x["chapter_title"] = chap_title
                x["part_title"] = part_title
                x["chapter_ordinal"] = chap_ord
            else:
                x["section_id"] = None
                x["section_title"] = ""
                x["chapter_id"] = None
                x["chapter_title"] = ""
                x["part_title"] = ""
                x["chapter_ordinal"] = 999999

    def _hydrate_question(self, d: dict[str, Any]) -> dict[str, Any]:
        d.pop("embedding", None)
        d["statements"] = json.loads(d.pop("statements_json", "[]") or "[]")
        d["options"] = json.loads(d.pop("options_json", "{}") or "{}")
        return d

    def get_unembedded_questions(self) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                "SELECT id, raw_text, stem, statements_json, options_json, correct_answer FROM questions WHERE embedding IS NULL"
            ).fetchall()
            return [self._hydrate_question(dict(r)) for r in rows]

    def update_question_embeddings(self, id_to_vec: dict[int, np.ndarray]) -> None:
        if not id_to_vec:
            return
        with self.session() as conn:
            conn.executemany(
                "UPDATE questions SET embedding = ? WHERE id = ?",
                [(np.asarray(vec, dtype=np.float32).tobytes(), qid) for qid, vec in id_to_vec.items()],
            )

    def load_question_vectors(self) -> tuple[list[int], Optional[np.ndarray]]:
        with self.session() as conn:
            rows = conn.execute(
                "SELECT id, embedding FROM questions WHERE embedding IS NOT NULL ORDER BY id ASC"
            ).fetchall()
            if not rows:
                return [], None
            ids = [int(r["id"]) for r in rows]
            mat = np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
            return ids, mat

    def get_questions_by_ids(self, question_ids: list[int]) -> dict[int, dict[str, Any]]:
        if not question_ids:
            return {}
        placeholders = ",".join("?" for _ in question_ids)
        with self.session() as conn:
            rows = conn.execute(
                f"""
                SELECT q.*, p.filename AS paper_filename, p.paper_name AS paper_name
                FROM questions q
                LEFT JOIN pyq_papers p ON p.id = q.paper_id
                WHERE q.id IN ({placeholders})
                """,
                (*question_ids,),
            ).fetchall()
            return {int(r["id"]): self._hydrate_question(dict(r)) for r in rows}

    def get_page_pyq_summary(self, book_id: int, pdf_page: int) -> dict[str, Any]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT q.id, q.year, q.exam_name, q.question_num
                FROM question_mappings qm
                JOIN questions q ON q.id = qm.question_id
                WHERE qm.book_id = ? AND qm.pdf_page = ? AND qm.match_type != 'not_found'
                ORDER BY q.year DESC, q.id ASC
                """,
                (book_id, pdf_page),
            ).fetchall()
            items = [dict(r) for r in rows]
            return {
                "count": len(items),
                "years": sorted({int(x["year"]) for x in items if x.get("year")}, reverse=True),
                "questions": items,
            }

    def get_analytics_summary(self) -> dict[str, Any]:
        with self.session() as conn:
            book_yield = conn.execute(
                """
                SELECT b.id, b.title, b.total_pages, b.ocr_pages_count,
                       COUNT(DISTINCT CASE WHEN qm.rank = 1 AND qm.match_type != 'not_found' THEN qm.question_id END) AS primary_hits,
                       COUNT(DISTINCT CASE WHEN qm.match_type != 'not_found' THEN qm.question_id END) AS total_hits,
                       COUNT(DISTINCT CASE WHEN qm.match_type != 'not_found' THEN qm.pdf_page END) AS unique_pages_hit,
                       COALESCE(SUM(CASE WHEN qm.rank = 1 AND qm.match_type != 'not_found' THEN COALESCE(q.marks, 0) ELSE 0 END), 0) AS marks_yield
                FROM books b
                LEFT JOIN question_mappings qm ON qm.book_id = b.id
                LEFT JOIN questions q ON q.id = qm.question_id
                WHERE b.status = 'ready'
                GROUP BY b.id
                ORDER BY primary_hits DESC, marks_yield DESC, total_hits DESC
                """
            ).fetchall()

            top_chapters = conn.execute(
                """
                SELECT s.id AS section_id, s.book_id, b.title AS book_title, s.title AS section_title,
                       s.start_pdf_page, s.end_pdf_page,
                       COUNT(DISTINCT qm.question_id) AS hit_count,
                       COALESCE(SUM(COALESCE(q.marks, 0)), 0) AS marks_yield
                FROM sections s
                JOIN books b ON b.id = s.book_id
                JOIN question_mappings qm ON qm.book_id = s.book_id
                  AND qm.pdf_page BETWEEN s.start_pdf_page AND s.end_pdf_page
                  AND qm.rank = 1 AND qm.match_type != 'not_found'
                JOIN questions q ON q.id = qm.question_id
                GROUP BY s.id
                HAVING hit_count > 0
                ORDER BY hit_count DESC, marks_yield DESC, (s.end_pdf_page - s.start_pdf_page) ASC
                LIMIT 15
                """
            ).fetchall()

            paper_breakdown = conn.execute(
                """
                SELECT COALESCE(NULLIF(p.paper_name, ''), 'Other') AS paper_label,
                       COUNT(DISTINCT p.id) AS paper_files,
                       COUNT(q.id) AS question_count,
                       COALESCE(SUM(COALESCE(q.marks, 0)), 0) AS total_marks
                FROM pyq_papers p
                LEFT JOIN questions q ON q.paper_id = p.id
                GROUP BY paper_label
                ORDER BY paper_label ASC
                """
            ).fetchall()

            match_types = conn.execute(
                """
                SELECT match_type, COUNT(*) AS cnt
                FROM question_mappings
                WHERE rank = 1
                GROUP BY match_type
                """
            ).fetchall()

            yearly_books = conn.execute(
                """
                SELECT q.year, b.title AS book_title, COUNT(DISTINCT q.id) AS cnt
                FROM question_mappings qm
                JOIN questions q ON q.id = qm.question_id
                JOIN books b ON b.id = qm.book_id
                WHERE qm.rank = 1 AND qm.match_type != 'not_found' AND q.year IS NOT NULL
                GROUP BY q.year, b.id
                ORDER BY q.year ASC, cnt DESC
                """
            ).fetchall()

            return {
                "book_yield": [dict(r) for r in book_yield],
                "top_chapters": [dict(r) for r in top_chapters],
                "paper_breakdown": [dict(r) for r in paper_breakdown],
                "match_types": [dict(r) for r in match_types],
                "yearly_books": [dict(r) for r in yearly_books],
            }

    def replace_question_mappings(self, question_id: int, mappings: list[dict[str, Any]]) -> None:
        now = utc_now()
        with self.session() as conn:
            conn.execute("DELETE FROM question_mappings WHERE question_id = ?", (question_id,))
            conn.executemany(
                """
                INSERT INTO question_mappings (
                    question_id, rank, target_part, book_id, section_id, chunk_id,
                    pdf_page, printed_page, match_type, confidence, score_breakdown_json,
                    matched_quote, highlight_boxes_json, explanation, part_breakdown_json,
                    verified_status, ai_enhanced, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unreviewed', ?, ?)
                """,
                [
                    (
                        question_id,
                        m["rank"],
                        m.get("target_part", "overall"),
                        m.get("book_id"),
                        m.get("section_id"),
                        (
                            None
                            if (m.get("chunk_id") is not None and int(m["chunk_id"]) <= 0)
                            else m.get("chunk_id")
                        ),
                        m.get("pdf_page", 1),
                        str(m.get("printed_page", "")),
                        m["match_type"],
                        float(m["confidence"]),
                        json.dumps(m.get("score_breakdown", {})),
                        m.get("matched_quote", ""),
                        json.dumps(m.get("highlight_boxes", [])),
                        m.get("explanation", ""),
                        json.dumps(m.get("part_breakdown", [])),
                        1 if m.get("ai_enhanced") else 0,
                        now,
                    )
                    for m in mappings
                ],
            )
            self._record_edit_event(conn, "trace", question_id, question_id, now)

    @staticmethod
    def _hydrate_mapping(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["score_breakdown"] = json.loads(d.pop("score_breakdown_json") or "{}")
        d["highlight_boxes"] = json.loads(d.pop("highlight_boxes_json") or "[]")
        d["part_breakdown"] = json.loads(d.pop("part_breakdown_json") or "[]")
        d["ai_enhanced"] = bool(d.get("ai_enhanced"))
        d["user_edited"] = bool(d.get("user_edited"))
        return d

    def get_question_mappings(self, question_id: int) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT qm.*, b.title AS book_title, b.filename AS book_filename,
                       s.title AS section_title, c.breadcrumb AS chunk_breadcrumb,
                       c.content AS chunk_content, pc.content AS parent_content
                FROM question_mappings qm
                LEFT JOIN books b ON b.id = qm.book_id
                LEFT JOIN sections s ON s.id = qm.section_id
                LEFT JOIN chunks c ON c.id = qm.chunk_id
                LEFT JOIN chunks pc ON pc.id = c.parent_chunk_id
                WHERE qm.question_id = ?
                ORDER BY qm.rank ASC
                """,
                (question_id,),
            ).fetchall()
            return [self._hydrate_mapping(r) for r in rows]

    def set_mapping_verification(self, mapping_id: int, status: str) -> None:
        now = utc_now()
        with self.session() as conn:
            row = conn.execute("SELECT question_id FROM question_mappings WHERE id = ?", (mapping_id,)).fetchone()
            conn.execute(
                "UPDATE question_mappings SET verified_status = ?, updated_at = ? WHERE id = ?",
                (status, now, mapping_id),
            )
            if row:
                self._record_edit_event(conn, "verification", mapping_id, int(row["question_id"]), now)

    def get_mapping_by_id(self, mapping_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT qm.*, b.title AS book_title, b.filename AS book_filename, b.page_offset AS book_page_offset,
                       s.title AS section_title, c.breadcrumb AS chunk_breadcrumb,
                       c.content AS chunk_content, pc.content AS parent_content
                FROM question_mappings qm
                LEFT JOIN books b ON b.id = qm.book_id
                LEFT JOIN sections s ON s.id = qm.section_id
                LEFT JOIN chunks c ON c.id = qm.chunk_id
                LEFT JOIN chunks pc ON pc.id = c.parent_chunk_id
                WHERE qm.id = ?
                """,
                (mapping_id,),
            ).fetchone()
            return self._hydrate_mapping(row) if row else None

    def update_question_mapping(self, mapping_id: int, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Permanently updates a source mapping with user edits and marks it user-confirmed."""
        allowed_cols = {
            "book_id", "pdf_page", "printed_page", "matched_quote",
            "explanation", "highlight_boxes_json", "verified_status", "user_edited",
        }
        sets: list[str] = []
        vals: list[Any] = []
        for k, v in updates.items():
            if k in allowed_cols:
                if k == "highlight_boxes_json" and not isinstance(v, str):
                    v = json.dumps(v)
                sets.append(f"{k} = ?")
                vals.append(v)
        if not sets:
            return self.get_mapping_by_id(mapping_id)
        now = utc_now()
        sets.append("updated_at = ?")
        vals.append(now)
        vals.append(mapping_id)
        with self.session() as conn:
            row = conn.execute("SELECT question_id FROM question_mappings WHERE id = ?", (mapping_id,)).fetchone()
            conn.execute(f"UPDATE question_mappings SET {', '.join(sets)} WHERE id = ?", tuple(vals))
            if row:
                self._record_edit_event(conn, "mapping", mapping_id, int(row["question_id"]), now)
        return self.get_mapping_by_id(mapping_id)

    def get_user_edited_question_ids(self) -> set[int]:
        with self.session() as conn:
            rows = conn.execute(
                "SELECT DISTINCT question_id FROM question_mappings WHERE user_edited = 1"
            ).fetchall()
            return {int(r["question_id"]) for r in rows}

    def get_adjacent_pages_context(self, book_id: int, pdf_page: int, radius: int = 1) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT p.pdf_page, p.printed_page, p.raw_text, z.ztext, b.title AS book_title
                FROM pages p
                JOIN books b ON b.id = p.book_id
                LEFT JOIN page_text_z z ON z.page_id = p.id
                WHERE p.book_id = ? AND p.pdf_page BETWEEN ? AND ?
                ORDER BY p.pdf_page ASC
                """,
                (book_id, max(1, pdf_page - radius), pdf_page + radius),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                zblob = d.pop("ztext", None)
                if not d.get("raw_text") and zblob:
                    try:
                        d["raw_text"] = zlib.decompress(zblob).decode("utf-8", errors="replace")
                    except Exception:
                        d["raw_text"] = ""
                out.append(d)
            return out

    def get_chunks_in_page_range(
        self,
        book_id: int,
        start_pdf_page: int,
        end_pdf_page: int,
    ) -> list[dict[str, Any]]:
        """Loads all retrieval child chunks across a local page window without embeddings."""
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.book_id, c.section_id, c.parent_chunk_id, c.is_parent,
                       c.pdf_page, c.end_pdf_page, c.printed_page, c.chunk_type,
                       c.breadcrumb, c.content, c.normalized_content, c.bbox_json,
                       b.title AS book_title, b.subject AS book_subject, b.page_offset AS book_page_offset,
                       s.title AS section_title, pc.content AS parent_content
                FROM chunks c
                JOIN books b ON b.id = c.book_id
                LEFT JOIN sections s ON s.id = c.section_id
                LEFT JOIN chunks pc ON pc.id = c.parent_chunk_id
                WHERE c.book_id = ?
                  AND c.is_parent = 0
                  AND c.pdf_page BETWEEN ? AND ?
                ORDER BY c.pdf_page ASC, c.id ASC
                """,
                (book_id, max(1, start_pdf_page), max(1, end_pdf_page)),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["bbox"] = json.loads(d.pop("bbox_json") or "[0,0,1,1]")
                out.append(d)
            return out

    def get_question_ai_note(self, question_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM question_ai_notes WHERE question_id = ?", (question_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["sections"] = json.loads(d.pop("sections_json") or "[]")
            d["pearls"] = json.loads(d.pop("pearls_json") or "[]")
            d["citations"] = json.loads(d.pop("citations_json") or "[]")
            d["tables"] = json.loads(d.pop("tables_json", "[]") or "[]")
            d["flowchart_steps"] = json.loads(d.pop("flowchart_json", "[]") or "[]")
            extras = json.loads(d.pop("extras_json", "{}") or "{}")
            if isinstance(extras, dict):
                d["extras"] = extras
                for k, v in extras.items():
                    if k not in d:
                        d[k] = v
            else:
                d["extras"] = {}
            d["is_edited"] = bool(d.get("is_edited", 0))
            return d

    def upsert_question_ai_note(self, question_id: int, note: dict[str, Any]) -> dict[str, Any]:
        now = utc_now()
        reserved = {
            "question_id", "summary", "sections", "pearls", "citations",
            "tables", "flowchart_steps", "provider", "model", "is_edited",
            "updated_at", "created_at", "extras",
        }
        extras: dict[str, Any] = {}
        if isinstance(note.get("extras"), dict):
            extras.update(note["extras"])
        for k, v in note.items():
            if k not in reserved:
                extras[k] = v
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO question_ai_notes (
                    question_id, summary, sections_json, pearls_json, citations_json,
                    tables_json, flowchart_json, extras_json, provider, model, is_edited, updated_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(question_id) DO UPDATE SET
                    summary = excluded.summary,
                    sections_json = excluded.sections_json,
                    pearls_json = excluded.pearls_json,
                    citations_json = excluded.citations_json,
                    tables_json = excluded.tables_json,
                    flowchart_json = excluded.flowchart_json,
                    extras_json = excluded.extras_json,
                    provider = excluded.provider,
                    model = excluded.model,
                    is_edited = excluded.is_edited,
                    updated_at = excluded.updated_at,
                    created_at = CASE WHEN question_ai_notes.created_at = '' THEN excluded.created_at ELSE question_ai_notes.created_at END
                """,
                (
                    question_id,
                    note.get("summary", ""),
                    json.dumps(note.get("sections", [])),
                    json.dumps(note.get("pearls", [])),
                    json.dumps(note.get("citations", [])),
                    json.dumps(note.get("tables", [])),
                    json.dumps(note.get("flowchart_steps", [])),
                    json.dumps(extras),
                    note.get("provider", ""),
                    note.get("model", ""),
                    1 if note.get("is_edited") else 0,
                    now,  # also for AI answers: syncing keeps the newer of two versions
                    now,
                ),
            )
            self._record_edit_event(conn, "ai_note", question_id, question_id, now)
        return self.get_question_ai_note(question_id) or {}

    # ---------------- Topic Quizzes ----------------

    def get_question_quiz(self, question_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute("SELECT * FROM question_quizzes WHERE question_id = ?", (question_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["questions"] = json.loads(d.pop("questions_json") or "[]")
            d["last_attempt"] = json.loads(d.pop("last_attempt_json") or "{}")
            return d

    def upsert_question_quiz(self, question_id: int, quiz: dict[str, Any]) -> dict[str, Any]:
        now = utc_now()
        with self.session() as conn:
            conn.execute(
                """
                INSERT INTO question_quizzes (
                    question_id, topic, difficulty, questions_json, last_attempt_json, provider, model, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(question_id) DO UPDATE SET
                    topic = excluded.topic,
                    difficulty = excluded.difficulty,
                    questions_json = excluded.questions_json,
                    last_attempt_json = excluded.last_attempt_json,
                    provider = excluded.provider,
                    model = excluded.model,
                    updated_at = excluded.updated_at
                """,
                (
                    question_id,
                    str(quiz.get("topic") or ""),
                    str(quiz.get("difficulty") or "mixed"),
                    json.dumps(quiz.get("questions") or []),
                    json.dumps(quiz.get("last_attempt") or {}),
                    str(quiz.get("provider") or ""),
                    str(quiz.get("model") or ""),
                    now,
                ),
            )
        return self.get_question_quiz(question_id) or {}

    def save_quiz_attempt(self, question_id: int, attempt: dict[str, Any]) -> Optional[dict[str, Any]]:
        now = utc_now()
        attempt_payload = {**attempt, "completed_at": now}
        with self.session() as conn:
            cur = conn.execute(
                "UPDATE question_quizzes SET last_attempt_json = ?, updated_at = ? WHERE question_id = ?",
                (json.dumps(attempt_payload), now, question_id),
            )
            if cur.rowcount == 0:
                return None
        return self.get_question_quiz(question_id)

    @staticmethod
    def _record_edit_event(
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: int,
        question_id: int,
        now: Optional[str] = None,
    ) -> None:
        conn.execute(
            "INSERT INTO edit_events (entity_type, entity_id, question_id, created_at) VALUES (?, ?, ?, ?)",
            (entity_type, int(entity_id), int(question_id), now or utc_now()),
        )

    def get_revision_state(self, since_revision: int = 0) -> dict[str, Any]:
        with self.session() as conn:
            max_row = conn.execute("SELECT COALESCE(MAX(revision), 0) AS rev FROM edit_events").fetchone()
            max_rev = int(max_row["rev"]) if max_row else 0
            changed_qids: list[int] = []
            if since_revision >= 0 and max_rev > since_revision:
                rows = conn.execute(
                    "SELECT DISTINCT question_id FROM edit_events WHERE revision > ? AND question_id > 0",
                    (since_revision,),
                ).fetchall()
                changed_qids = [int(r["question_id"]) for r in rows]
            return {"revision": max_rev, "changed_question_ids": changed_qids}

    def export_edit_bundle(self, since_revision: int = 0) -> dict[str, Any]:
        with self.session() as conn:
            max_row = conn.execute("SELECT COALESCE(MAX(revision), 0) AS rev FROM edit_events").fetchone()
            max_rev = int(max_row["rev"]) if max_row else 0
            changed_qids: Optional[set[int]] = None
            if since_revision > 0:
                rows = conn.execute(
                    "SELECT DISTINCT question_id FROM edit_events WHERE revision > ? AND question_id > 0",
                    (since_revision,),
                ).fetchall()
                changed_qids = {int(r["question_id"]) for r in rows}

            def _qid_clause(col: str = "q.id") -> tuple[str, tuple[Any, ...]]:
                if changed_qids is None:
                    return "", ()
                if not changed_qids:
                    return " AND 1=0", ()
                ph = ",".join("?" for _ in changed_qids)
                return f" AND {col} IN ({ph})", tuple(sorted(changed_qids))

            c_sql, c_params = _qid_clause("n.question_id")
            note_rows = conn.execute(
                f"""
                SELECT n.*, q.external_id AS q_external_id, q.stem AS q_stem, q.question_num AS q_num
                FROM question_ai_notes n
                JOIN questions q ON q.id = n.question_id
                WHERE 1=1 {c_sql}
                """,
                c_params,
            ).fetchall()
            ai_notes: list[dict[str, Any]] = []
            for r in note_rows:
                d = dict(r)
                d["sections"] = json.loads(d.pop("sections_json") or "[]")
                d["pearls"] = json.loads(d.pop("pearls_json") or "[]")
                d["citations"] = json.loads(d.pop("citations_json") or "[]")
                d["tables"] = json.loads(d.pop("tables_json", "[]") or "[]")
                d["flowchart_steps"] = json.loads(d.pop("flowchart_json", "[]") or "[]")
                d["extras"] = json.loads(d.pop("extras_json", "{}") or "{}")
                d["is_edited"] = bool(d.get("is_edited", 0))
                ai_notes.append(d)

            m_sql, m_params = _qid_clause("qm.question_id")
            map_rows = conn.execute(
                f"""
                SELECT qm.*, b.filename AS book_filename, q.external_id AS q_external_id, q.stem AS q_stem
                FROM question_mappings qm
                JOIN questions q ON q.id = qm.question_id
                LEFT JOIN books b ON b.id = qm.book_id
                WHERE (qm.user_edited = 1 OR qm.verified_status != 'unreviewed') {m_sql}
                """,
                m_params,
            ).fetchall()
            edited_mappings: list[dict[str, Any]] = []
            for r in map_rows:
                d = dict(r)
                d["highlight_boxes"] = json.loads(d.pop("highlight_boxes_json") or "[]")
                d["user_edited"] = bool(d.get("user_edited"))
                edited_mappings.append(d)

            q_sql, q_params = _qid_clause("id")
            adhoc_rows = conn.execute(
                f"SELECT * FROM questions WHERE paper_id IS NULL {q_sql}",
                q_params,
            ).fetchall()
            adhoc_questions = [self._hydrate_question(dict(r)) for r in adhoc_rows]

            return {
                "latest_revision": max_rev,
                "ai_notes": ai_notes,
                "edited_mappings": edited_mappings,
                "adhoc_questions": adhoc_questions,
            }

    def apply_edit_bundle(self, bundle: dict[str, Any]) -> dict[str, int]:
        now = utc_now()
        notes_applied = 0
        mappings_applied = 0
        questions_added = 0

        with self.session() as conn:
            def _find_qid(ext_id: str, stem: str, raw_qid: Optional[int]) -> Optional[int]:
                """
                external_id is often only the paper's label ("DNB Dec 2016 P-I"), shared by many questions,
                so it identifies a question alone only when it is unique. The wording decides otherwise.
                """
                if stem:
                    rows = conn.execute(
                        "SELECT id, external_id FROM questions WHERE stem = ? ORDER BY id", (stem,)
                    ).fetchall()
                    same_ext = [int(r["id"]) for r in rows if str(r["external_id"] or "") == ext_id]
                    ids = same_ext or [int(r["id"]) for r in rows]
                    if ids:
                        return int(raw_qid) if raw_qid and int(raw_qid) in ids else ids[0]
                if ext_id:
                    rows = conn.execute(
                        "SELECT id FROM questions WHERE external_id = ? LIMIT 2", (ext_id,)
                    ).fetchall()
                    if len(rows) == 1:
                        return int(rows[0]["id"])
                if raw_qid and not stem and not ext_id:
                    row = conn.execute("SELECT id FROM questions WHERE id = ? LIMIT 1", (int(raw_qid),)).fetchone()
                    if row:
                        return int(row["id"])
                return None

            def _find_book_id(filename: str, fallback_id: Optional[int]) -> Optional[int]:
                if filename:
                    row = conn.execute("SELECT id FROM books WHERE filename = ? LIMIT 1", (filename,)).fetchone()
                    if row:
                        return int(row["id"])
                return int(fallback_id) if fallback_id else None

            for aq in bundle.get("adhoc_questions") or []:
                ext_id = str(aq.get("external_id") or "")
                stem = str(aq.get("stem") or "")
                if _find_qid(ext_id, stem, None) is not None:
                    continue
                cur = conn.execute(
                    """
                    INSERT INTO questions (
                        paper_id, question_num, year, exam_name, subject, question_type,
                        raw_text, stem, statements_json, options_json, correct_answer,
                        marks, marks_label, external_id, image_path, created_at
                    ) VALUES (NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(aq.get("question_num") or ""),
                        aq.get("year"),
                        str(aq.get("exam_name") or ""),
                        str(aq.get("subject") or ""),
                        str(aq.get("question_type") or "subjective"),
                        str(aq.get("raw_text") or stem),
                        stem,
                        json.dumps(aq.get("statements") or []),
                        json.dumps(aq.get("options") or {}),
                        str(aq.get("correct_answer") or ""),
                        aq.get("marks"),
                        str(aq.get("marks_label") or ""),
                        ext_id,
                        str(aq.get("image_path") or ""),
                        str(aq.get("created_at") or now),
                    ),
                )
                new_qid = int(cur.lastrowid)
                self._record_edit_event(conn, "question", new_qid, new_qid, now)
                questions_added += 1

            for note in bundle.get("ai_notes") or []:
                target_qid = _find_qid(
                    str(note.get("q_external_id") or ""),
                    str(note.get("q_stem") or ""),
                    note.get("question_id"),
                )
                if not target_qid:
                    continue
                existing = conn.execute(
                    "SELECT is_edited, updated_at, created_at, extras_json FROM question_ai_notes WHERE question_id = ?",
                    (target_qid,),
                ).fetchone()
                inc_edited = 1 if note.get("is_edited") else 0
                inc_ts = str(note.get("updated_at") or note.get("created_at") or now)
                if existing:
                    ex_edited = int(existing["is_edited"] or 0)
                    ex_ts = str(existing["updated_at"] or existing["created_at"] or "")
                    # A hand edit wins over an AI answer, unless someone later chose to rewrite that very edit
                    ex_dropped = str((json.loads(existing["extras_json"] or "{}") or {}).get("replaced_edit_at") or "")
                    inc_dropped = str((note.get("extras") or {}).get("replaced_edit_at") or "")
                    if ex_edited > inc_edited and inc_dropped < ex_ts:
                        continue
                    if inc_edited > ex_edited and ex_dropped >= inc_ts:
                        continue
                    if ex_edited == inc_edited and ex_ts >= inc_ts:
                        continue
                conn.execute(
                    """
                    INSERT INTO question_ai_notes (
                        question_id, summary, sections_json, pearls_json, citations_json,
                        tables_json, flowchart_json, extras_json, provider, model, is_edited, updated_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(question_id) DO UPDATE SET
                        summary = excluded.summary,
                        sections_json = excluded.sections_json,
                        pearls_json = excluded.pearls_json,
                        citations_json = excluded.citations_json,
                        tables_json = excluded.tables_json,
                        flowchart_json = excluded.flowchart_json,
                        extras_json = excluded.extras_json,
                        provider = excluded.provider,
                        model = excluded.model,
                        is_edited = excluded.is_edited,
                        updated_at = excluded.updated_at
                    """,
                    (
                        target_qid,
                        str(note.get("summary") or ""),
                        json.dumps(note.get("sections") or []),
                        json.dumps(note.get("pearls") or []),
                        json.dumps(note.get("citations") or []),
                        json.dumps(note.get("tables") or []),
                        json.dumps(note.get("flowchart_steps") or []),
                        json.dumps(note.get("extras") or json.loads(note.get("extras_json") or "{}")),
                        str(note.get("provider") or ""),
                        str(note.get("model") or ""),
                        inc_edited,
                        inc_ts,
                        str(note.get("created_at") or now),
                    ),
                )
                self._record_edit_event(conn, "ai_note", target_qid, target_qid, now)
                notes_applied += 1

            for mp in bundle.get("edited_mappings") or []:
                target_qid = _find_qid(
                    str(mp.get("q_external_id") or ""),
                    str(mp.get("q_stem") or ""),
                    mp.get("question_id"),
                )
                if not target_qid:
                    continue
                target_bid = _find_book_id(str(mp.get("book_filename") or ""), mp.get("book_id"))
                rank = int(mp.get("rank") or 1)
                ex_map = conn.execute(
                    "SELECT id, user_edited, updated_at, created_at FROM question_mappings WHERE question_id = ? AND rank = ? LIMIT 1",
                    (target_qid, rank),
                ).fetchone()
                inc_edited = 1 if mp.get("user_edited") else 0
                inc_ts = str(mp.get("updated_at") or mp.get("created_at") or now)
                if ex_map:
                    ex_edited = int(ex_map["user_edited"] or 0)
                    ex_ts = str(ex_map["updated_at"] or ex_map["created_at"] or "")
                    if ex_edited > inc_edited:
                        continue
                    if ex_edited == inc_edited and ex_ts >= inc_ts:
                        continue
                    conn.execute(
                        """
                        UPDATE question_mappings
                        SET book_id = COALESCE(?, book_id),
                            pdf_page = ?,
                            printed_page = ?,
                            matched_quote = ?,
                            highlight_boxes_json = ?,
                            explanation = ?,
                            verified_status = ?,
                            user_edited = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            target_bid,
                            int(mp.get("pdf_page") or 1),
                            str(mp.get("printed_page") or ""),
                            str(mp.get("matched_quote") or ""),
                            json.dumps(mp.get("highlight_boxes") or []),
                            str(mp.get("explanation") or ""),
                            str(mp.get("verified_status") or "confirmed"),
                            inc_edited,
                            inc_ts,
                            int(ex_map["id"]),
                        ),
                    )
                    self._record_edit_event(conn, "mapping", int(ex_map["id"]), target_qid, now)
                    mappings_applied += 1

        return {
            "ai_notes_applied": notes_applied,
            "mappings_applied": mappings_applied,
            "questions_added": questions_added,
        }

    def get_page_by_printed(self, book_id: int, printed_page: str) -> Optional[dict[str, Any]]:
        pr_clean = (printed_page or "").strip()
        if not pr_clean:
            return None
        with self.session() as conn:
            row = conn.execute(
                "SELECT pdf_page, printed_page FROM pages WHERE book_id = ? AND LOWER(TRIM(printed_page)) = LOWER(TRIM(?)) LIMIT 1",
                (book_id, pr_clean),
            ).fetchone()
            return dict(row) if row else None

    def list_uncertain_questions(self, max_confidence: float = 0.75) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT q.*, p.filename AS paper_filename, p.paper_name AS paper_name
                FROM questions q
                LEFT JOIN pyq_papers p ON p.id = q.paper_id
                LEFT JOIN question_mappings qm ON qm.question_id = q.id AND qm.rank = 1
                WHERE qm.id IS NULL
                   OR (qm.ai_enhanced = 0 AND (qm.confidence < ? OR qm.match_type IN ('paraphrased', 'conceptual', 'not_found')))
                ORDER BY COALESCE(qm.confidence, 0) ASC, q.id ASC
                """,
                (max_confidence,),
            ).fetchall()
            return [self._hydrate_question(dict(r)) for r in rows]

    def get_dashboard_stats(self) -> dict[str, Any]:
        with self.session() as conn:
            books = conn.execute("SELECT COUNT(*) FROM books WHERE status = 'ready'").fetchone()[0]
            pages = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
            ocr_pages = conn.execute("SELECT COUNT(*) FROM pages WHERE is_ocr = 1").fetchone()[0]
            chunks = conn.execute("SELECT COUNT(*) FROM chunks WHERE is_parent = 0").fetchone()[0]
            questions = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            matched = conn.execute(
                "SELECT COUNT(DISTINCT question_id) FROM question_mappings WHERE rank = 1 AND match_type != 'not_found'"
            ).fetchone()[0]
            unmatched = conn.execute(
                "SELECT COUNT(DISTINCT question_id) FROM question_mappings WHERE rank = 1 AND match_type = 'not_found'"
            ).fetchone()[0]
            return {
                "books": int(books),
                "pages": int(pages),
                "ocr_pages": int(ocr_pages),
                "chunks": int(chunks),
                "questions": int(questions),
                "matched": int(matched),
                "unmatched": int(unmatched),
                "untraced": max(0, int(questions) - int(matched) - int(unmatched)),
            }

    # ---------------- Local-Only SSC CGL Study Studio ----------------

    def upsert_ssc_book(
        self,
        filename: str,
        file_path: str,
        title: str,
        subject: str = "",
        total_pages: int = 0,
        page_offset: int = 0,
    ) -> dict[str, Any]:
        now = utc_now()
        with self.session() as conn:
            existing = conn.execute(
                "SELECT * FROM ssc_books WHERE file_path = ?", (file_path,)
            ).fetchone()
            if existing:
                bid = int(existing["id"])
                conn.execute(
                    """
                    UPDATE ssc_books
                    SET filename = ?, title = COALESCE(NULLIF(?, ''), title),
                        subject = COALESCE(NULLIF(?, ''), subject),
                        total_pages = CASE WHEN ? > 0 THEN ? ELSE total_pages END
                    WHERE id = ?
                    """,
                    (filename, title, subject, total_pages, total_pages, bid),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO ssc_books (filename, file_path, title, subject, total_pages, page_offset, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (filename, file_path, title, subject, total_pages, page_offset, now),
                )
                bid = int(cur.lastrowid)
        return self.get_ssc_book(bid)  # type: ignore[return-value]

    def list_ssc_books(self) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                SELECT b.*,
                       (SELECT COUNT(*) FROM ssc_notes n WHERE n.ssc_book_id = b.id) AS notes_count
                FROM ssc_books b
                ORDER BY b.title COLLATE NOCASE ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_ssc_book(self, book_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT b.*,
                       (SELECT COUNT(*) FROM ssc_notes n WHERE n.ssc_book_id = b.id) AS notes_count
                FROM ssc_books b WHERE b.id = ?
                """,
                (book_id,),
            ).fetchone()
            return dict(row) if row else None

    def update_ssc_book(self, book_id: int, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        allowed = {"title", "subject", "page_offset"}
        clean = {k: v for k, v in updates.items() if k in allowed and v is not None}
        if clean:
            sets = ", ".join(f"{k} = ?" for k in clean)
            with self.session() as conn:
                conn.execute(f"UPDATE ssc_books SET {sets} WHERE id = ?", (*clean.values(), book_id))
        return self.get_ssc_book(book_id)

    def delete_ssc_book(self, book_id: int) -> None:
        with self.session() as conn:
            conn.execute("DELETE FROM ssc_books WHERE id = ?", (book_id,))

    @staticmethod
    def _hydrate_ssc_note(row: sqlite3.Row | dict[str, Any], include_flashcards: bool = False) -> dict[str, Any]:
        d = dict(row)
        d["pdf_pages"] = json.loads(d.pop("pdf_pages_json", "[]") or "[]")
        d["notes_sections"] = json.loads(d.pop("notes_sections_json", "[]") or "[]")
        d["tables"] = json.loads(d.pop("tables_json", "[]") or "[]")
        d["memory_tricks"] = json.loads(d.pop("memory_tricks_json", "[]") or "[]")
        d["exam_traps"] = json.loads(d.pop("exam_traps_json", "[]") or "[]")
        d["one_liners"] = json.loads(d.pop("one_liners_json", "[]") or "[]")
        d["practice_mcqs"] = json.loads(d.pop("practice_mcqs_json", "[]") or "[]")
        d["pinned"] = bool(d.get("pinned", 0))
        if not include_flashcards:
            d.setdefault("flashcards", [])
        return d

    def create_ssc_note(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now()
        with self.session() as conn:
            cur = conn.execute(
                """
                INSERT INTO ssc_notes (
                    ssc_book_id, page_spec, pdf_pages_json, printed_pages_label, title, subject,
                    exam_focus, summary, source_excerpt, notes_sections_json, tables_json,
                    memory_tricks_json, exam_traps_json, one_liners_json, practice_mcqs_json,
                    custom_notes, mastery, pinned, provider, model, updated_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(data["ssc_book_id"]),
                    str(data.get("page_spec") or ""),
                    json.dumps(data.get("pdf_pages") or []),
                    str(data.get("printed_pages_label") or ""),
                    str(data.get("title") or "Untitled Study Note"),
                    str(data.get("subject") or ""),
                    str(data.get("exam_focus") or "Tier 1 + Tier 2"),
                    str(data.get("summary") or ""),
                    str(data.get("source_excerpt") or ""),
                    json.dumps(data.get("notes_sections") or []),
                    json.dumps(data.get("tables") or []),
                    json.dumps(data.get("memory_tricks") or []),
                    json.dumps(data.get("exam_traps") or []),
                    json.dumps(data.get("one_liners") or []),
                    json.dumps(data.get("practice_mcqs") or []),
                    str(data.get("custom_notes") or ""),
                    str(data.get("mastery") or "learning"),
                    1 if data.get("pinned") else 0,
                    str(data.get("provider") or ""),
                    str(data.get("model") or ""),
                    now,
                    now,
                ),
            )
            nid = int(cur.lastrowid)
        cards = data.get("flashcards") or []
        if cards:
            self.replace_ssc_flashcards(nid, cards)
        return self.get_ssc_note(nid)  # type: ignore[return-value]

    def list_ssc_notes(
        self,
        book_id: Optional[int] = None,
        subject: Optional[str] = None,
        mastery: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        clauses = ["1=1"]
        params: list[Any] = []
        if book_id is not None:
            clauses.append("n.ssc_book_id = ?")
            params.append(book_id)
        if subject:
            clauses.append("LOWER(n.subject) = LOWER(?)")
            params.append(subject)
        if mastery:
            clauses.append("n.mastery = ?")
            params.append(mastery)
        if search:
            like = f"%{search.strip()}%"
            clauses.append(
                "(n.title LIKE ? OR n.summary LIKE ? OR n.page_spec LIKE ? OR n.notes_sections_json LIKE ? OR n.memory_tricks_json LIKE ? OR n.custom_notes LIKE ?)"
            )
            params.extend([like] * 6)

        with self.session() as conn:
            rows = conn.execute(
                f"""
                SELECT n.id, n.ssc_book_id, n.page_spec, n.pdf_pages_json, n.printed_pages_label,
                       n.title, n.subject, n.exam_focus, n.summary, n.mastery, n.pinned,
                       n.provider, n.model, n.updated_at, n.created_at,
                       b.title AS book_title, b.page_offset AS book_page_offset,
                       (SELECT COUNT(*) FROM ssc_flashcards c WHERE c.note_id = n.id) AS card_count,
                       (SELECT COUNT(*) FROM ssc_flashcards c WHERE c.note_id = n.id AND c.status = 'mastered') AS mastered_cards
                FROM ssc_notes n
                JOIN ssc_books b ON b.id = n.ssc_book_id
                WHERE {' AND '.join(clauses)}
                ORDER BY n.pinned DESC, n.updated_at DESC, n.id DESC
                """,
                tuple(params),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["pdf_pages"] = json.loads(d.pop("pdf_pages_json", "[]") or "[]")
                d["pinned"] = bool(d.get("pinned", 0))
                out.append(d)
            return out

    def get_ssc_note(self, note_id: int) -> Optional[dict[str, Any]]:
        with self.session() as conn:
            row = conn.execute(
                """
                SELECT n.*, b.title AS book_title, b.filename AS book_filename,
                       b.total_pages AS book_total_pages, b.page_offset AS book_page_offset
                FROM ssc_notes n
                JOIN ssc_books b ON b.id = n.ssc_book_id
                WHERE n.id = ?
                """,
                (note_id,),
            ).fetchone()
            if not row:
                return None
            note = self._hydrate_ssc_note(row)
            crows = conn.execute(
                "SELECT * FROM ssc_flashcards WHERE note_id = ? ORDER BY id ASC",
                (note_id,),
            ).fetchall()
            note["flashcards"] = [dict(cr) for cr in crows]
            return note

    def update_ssc_note(self, note_id: int, updates: dict[str, Any]) -> Optional[dict[str, Any]]:
        now = utc_now()
        col_map = {
            "title": ("title", lambda v: str(v)),
            "subject": ("subject", lambda v: str(v)),
            "exam_focus": ("exam_focus", lambda v: str(v)),
            "summary": ("summary", lambda v: str(v)),
            "notes_sections": ("notes_sections_json", lambda v: json.dumps(v or [])),
            "tables": ("tables_json", lambda v: json.dumps(v or [])),
            "memory_tricks": ("memory_tricks_json", lambda v: json.dumps(v or [])),
            "exam_traps": ("exam_traps_json", lambda v: json.dumps(v or [])),
            "one_liners": ("one_liners_json", lambda v: json.dumps(v or [])),
            "practice_mcqs": ("practice_mcqs_json", lambda v: json.dumps(v or [])),
            "custom_notes": ("custom_notes", lambda v: str(v)),
            "mastery": ("mastery", lambda v: str(v)),
            "pinned": ("pinned", lambda v: 1 if v else 0),
        }
        sql_parts = ["updated_at = ?"]
        params: list[Any] = [now]
        for key, (col, conv) in col_map.items():
            if key in updates and updates[key] is not None:
                sql_parts.append(f"{col} = ?")
                params.append(conv(updates[key]))
        params.append(note_id)
        with self.session() as conn:
            conn.execute(f"UPDATE ssc_notes SET {', '.join(sql_parts)} WHERE id = ?", tuple(params))
        return self.get_ssc_note(note_id)

    def delete_ssc_note(self, note_id: int) -> None:
        with self.session() as conn:
            conn.execute("DELETE FROM ssc_notes WHERE id = ?", (note_id,))

    def replace_ssc_flashcards(self, note_id: int, cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
        now = utc_now()
        with self.session() as conn:
            conn.execute("DELETE FROM ssc_flashcards WHERE note_id = ?", (note_id,))
            for c in cards:
                front = str(c.get("front") or "").strip()
                back = str(c.get("back") or "").strip()
                if not front or not back:
                    continue
                conn.execute(
                    """
                    INSERT INTO ssc_flashcards (note_id, front, back, hint, status, reps, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        note_id,
                        front,
                        back,
                        str(c.get("hint") or "").strip(),
                        str(c.get("status") or "new"),
                        int(c.get("reps") or 0),
                        now,
                    ),
                )
            rows = conn.execute(
                "SELECT * FROM ssc_flashcards WHERE note_id = ? ORDER BY id ASC", (note_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    def add_ssc_flashcard(self, note_id: int, front: str, back: str, hint: str = "") -> dict[str, Any]:
        now = utc_now()
        with self.session() as conn:
            cur = conn.execute(
                """
                INSERT INTO ssc_flashcards (note_id, front, back, hint, status, reps, updated_at)
                VALUES (?, ?, ?, ?, 'new', 0, ?)
                """,
                (note_id, front.strip(), back.strip(), hint.strip(), now),
            )
            row = conn.execute("SELECT * FROM ssc_flashcards WHERE id = ?", (int(cur.lastrowid),)).fetchone()
            return dict(row)

    def update_ssc_flashcard(
        self,
        card_id: int,
        status: Optional[str] = None,
        front: Optional[str] = None,
        back: Optional[str] = None,
        hint: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        now = utc_now()
        parts = ["updated_at = ?"]
        params: list[Any] = [now]
        if status is not None and status in {"new", "hard", "mastered"}:
            parts.append("status = ?")
            params.append(status)
            parts.append("reps = reps + 1")
        if front is not None:
            parts.append("front = ?")
            params.append(front.strip())
        if back is not None:
            parts.append("back = ?")
            params.append(back.strip())
        if hint is not None:
            parts.append("hint = ?")
            params.append(hint.strip())
        params.append(card_id)
        with self.session() as conn:
            conn.execute(f"UPDATE ssc_flashcards SET {', '.join(parts)} WHERE id = ?", tuple(params))
            row = conn.execute("SELECT * FROM ssc_flashcards WHERE id = ?", (card_id,)).fetchone()
            return dict(row) if row else None

    def delete_ssc_flashcard(self, card_id: int) -> None:
        with self.session() as conn:
            conn.execute("DELETE FROM ssc_flashcards WHERE id = ?", (card_id,))
