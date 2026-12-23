# Golden Hour

An Emergency Medicine learning guide for MD/DNB students: topic notes, past-year questions, exam answers and quizzes built on Rosen's and Tintinalli's.

It scans reference books/PDFs and Past Year Question (PYQ) papers, traces exactly where each question originated (book, chapter, printed page, and highlighted quote), and tracks **how many times a question or concept has appeared across years**.

## Folders

- `books_pdfs/` — Drop your textbooks, notes, and reference PDFs here (supports subfolders like `books_pdfs/Polity/laxmikanth.pdf`).
- `pyq_pdfs/` — Drop your past-year question paper PDFs here.
- `backend/app/learn_content/<topic>.json` — Topic notes shown in the Learn section (format documented in `backend/app/brain/learn.py`).
- `CLAUDE.md` — Start here to write answers and notes with Claude Code: open this folder and say "do the next batch".
- `data/` — Local SQLite index (`tracer.db`), cached ONNX models, and cropped images.

## Run

```bash
./run.sh
```

Then open **http://127.0.0.1:8000** in your browser and click **↻ Sync Folders** (or drag-and-drop PDFs in the UI).

## Key Capabilities

- **Hybrid Native + Scanned PDF Scanning**: Uses PyMuPDF for column-aware native extraction, tables, TOC/headings, printed page offset detection, and automatic OCR (Apple Vision on macOS or RapidOCR fallback) for scanned pages and embedded diagrams/charts.
- **Deep Attribution Brain**: Strips exam boilerplate, decomposes multi-statement MCQs, runs hybrid FTS5 BM25 + local `BAAI/bge-base-en-v1.5` semantic search with Reciprocal Rank Fusion, reranks with `Xenova/ms-marco-MiniLM-L-12-v2`, and aligns exact highlight bounding boxes onto the PDF page.
- **Repeat & Yield Intelligence**: Automatically detects how many times a question/concept has appeared across PYQs (`Asked N×`), ranks the most repeated concepts, and displays per-book / per-page PYQ heatmaps.
- **Quick Lookup (Text or Screenshot)**: Paste question text or press `Cmd+V` with a question screenshot to trace its book source and repeat history immediately.
