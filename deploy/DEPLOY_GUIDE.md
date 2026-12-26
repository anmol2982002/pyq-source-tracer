# Free Cloud Deployment Guide (No Credit Card Required)

Your indexed database (`tracer.db`) and full textbook PDFs (`books_pdfs/`) are stored in your **Private Hugging Face Dataset** (`Anmolgggggg/pyq-source-tracer-store`) for **$0/month**.

Because Hugging Face now requires a PRO subscription (`$9/mo`) to run Docker Spaces, you can run the web app itself **100% FREE with NO credit card** on **Render.com** while keeping all PDFs & edit backups on your Hugging Face Dataset (`~105 MB RAM` using `LOW_MEMORY_MODE=true`).

---

## Step 0 — Build & Upload Ultra-Light Cloud Package (< 512 MB Render Safe)
Never upload the 667 MB local DB or 500+ MB raw PDFs directly onto Render Free's 512 MB container.
Run once whenever your textbooks/PYQs change:
```bash
cd /Users/anmol/Desktop/tempppp
.venv/bin/python scripts/build_cloud_snapshot.py --upload
```
This builds `data/index/cloud_tracer.db.gz` (~38 MB) plus compact WebP page packs (`packs/pages_*.pack`, ~28 MB each) in `Anmolgggggg/pyq-source-tracer-store`, so Render starts cleanly under ~180 MB total memory.

---

## Step 1 — Push Code Only (~300 KB) to GitHub
*(All `data/`, `books_pdfs/`, `pyq_pdfs/`, and `.env` are excluded via `.gitignore` so nothing private or large goes to GitHub.)*

Create a new repository on **github.com** (private or public), then in Terminal:
```bash
cd /Users/anmol/Desktop/tempppp
git init
git add -A
git commit -m "Initial PYQ Source Tracer cloud build"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/pyq-source-tracer.git
git push -u origin main
```

---

## Step 2 — Launch Free Web App on Render (No Credit Card)
1. Sign up free at **https://render.com** using your GitHub account (no card needed).
2. Click **New + → Blueprint** (or **Web Service**) and select your `pyq-source-tracer` GitHub repository.
3. Render reads [render.yaml](file:///Users/anmol/Desktop/tempppp/render.yaml) automatically (`Free` tier, `requirements-render.txt`, `LOW_MEMORY_MODE=true`).
4. Paste these Environment Variables when prompted:
   - `HF_DATASET_REPO`: `Anmolgggggg/pyq-source-tracer-store`
   - `HF_TOKEN`: your Hugging Face Write token (`hf_...`)
   - `SHARE_PASSCODE`: passcode for friends (e.g. `study2026`)
   - `ADMIN_SECRET`: your private admin/sync password
   - `GEMINI_API_KEY` & `GROQ_API_KEY`: from your local `.env`
5. Click **Apply** and wait ~2 minutes. Render gives you a permanent link like:
   **`https://pyq-source-tracer.onrender.com`**

---

## Step 3 — Sync Edits Back to Your Mac Anytime
Every friend edit online backs up to your Hugging Face Dataset automatically (`edits_snapshot.json.gz`), so even if Render restarts on idle, zero edits are lost.

To pull friend edits straight into your Mac's local `tracer.db`, set `CLOUD_SYNC_URL=https://pyq-source-tracer.onrender.com` in `.env` and run:
```bash
cd /Users/anmol/Desktop/tempppp
.venv/bin/python scripts/cloud_sync.py --once
```

> **Note about Render Free sleep:** Render Free services pause after 15 minutes of zero visitors (the next visitor waits ~45–60s to wake). If you study daily, you can add a free HTTP ping every 10 minutes on **cron-job.org** to `/api/health` (no card needed) so the website stays warm and instant!
