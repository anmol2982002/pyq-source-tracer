#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

export PYTHONPATH="$(pwd)/backend"
echo "Starting PYQ Source Tracer at http://127.0.0.1:8000"
echo "Drop books into: $(pwd)/books_pdfs"
echo "Drop PYQs into:  $(pwd)/pyq_pdfs"
exec "$(pwd)/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000
