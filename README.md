# Golden Hour

Personal study intelligence tool that scans reference books/PDFs and Past Year Question (PYQ) papers, traces exactly where each question originated (book, chapter, printed page, and highlighted quote), and tracks **how many times a question or concept has appeared across years**.

## Folders

- `books_pdfs/` — Drop your textbooks, notes, and reference PDFs here (supports subfolders like `books_pdfs/Polity/laxmikanth.pdf`).
- `pyq_pdfs/` — Drop your past-year question paper PDFs here.
- `data/` — Local SQLite index (`tracer.db`), cached ONNX models, and cropped images.

## Run

```bash
./run.sh
```

Then open **http://127.0.0.1:8000** in your browser and click **↻ Sync Folders** (or drag-and-drop PDFs in the UI).

## Write all PYQ answers in one go

```bash
.venv/bin/python scripts/generate_answers.py
```

Start it and leave it. It writes every missing answer, waits by itself when the AI limit is reached, and continues where it stopped if you run it again. `--status` shows how many are left; `--extend` instead works on the answers already written: it adds the book tables and flowcharts and brings them to full length (5 marks = about two handwritten pages) without changing their text, and never touches ones you edited.

## Put new answers on the live site

```bash
.venv/bin/python scripts/build_cloud_snapshot.py --add-pages --upload
```

It adds the book pages the new pictures need and merges the answers with the edits made on the site. Then restart the service on Render, or push to `main`, so the site loads them.

## Key Capabilities

- **Hybrid Native + Scanned PDF Scanning**: Uses PyMuPDF for column-aware native extraction, tables, TOC/headings, printed page offset detection, and automatic OCR (Apple Vision on macOS or RapidOCR fallback) for scanned pages and embedded diagrams/charts.
- **Deep Attribution Brain**: Strips exam boilerplate, decomposes multi-statement MCQs, runs hybrid FTS5 BM25 + local `BAAI/bge-base-en-v1.5` semantic search with Reciprocal Rank Fusion, reranks with `Xenova/ms-marco-MiniLM-L-12-v2`, and aligns exact highlight bounding boxes onto the PDF page.
- **Repeat & Yield Intelligence**: Automatically detects how many times a question/concept has appeared across PYQs (`Asked N×`), ranks the most repeated concepts, and displays per-book / per-page PYQ heatmaps.
- **Viva**: ED algorithms and spoken answers for the viva question sheets, each fact with its Rosen or Tintinalli page (`docs/VIVA_GUIDE.md`).
- **Chapter Notes**: chapter-wise notes from Rosen, written in advance (`docs/SUMMARY_GUIDE.md`).
- **Quick Lookup**: switched off for now; set `LOOKUP_ON` in `frontend/app.js` to bring it back.
