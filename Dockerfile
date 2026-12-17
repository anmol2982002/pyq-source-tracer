FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    HF_HOME=/app/data/hf_cache \
    PORT=8000

WORKDIR /app

# Minimal OS libs required by Pillow, ONNX Runtime, and PyMuPDF
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend

RUN mkdir -p /app/data/index /app/data/models /app/data/crops /app/data/hf_cache /app/books_pdfs /app/pyq_pdfs \
    && chmod -R a+rwx /app/data /app/books_pdfs /app/pyq_pdfs

EXPOSE 8000

# Single worker (--workers 1) is intentional: SQLite WAL + in-memory page/PDF/visual LRU caches
# and background JobTracker state stay consistent inside one async/threadpool process.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
