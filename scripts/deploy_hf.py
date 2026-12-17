#!/usr/bin/env python3
"""
Zero-Card 1-Command Hugging Face Spaces Deployer for PYQ Source Tracer
=======================================================================
1. Creates a PRIVATE Hugging Face Dataset for your books, DB, models, and live edit backups.
2. Creates a Docker Hugging Face Space (16 GB RAM, $0/month, Mac can be completely off).
3. Sets all passcodes & API keys safely in Space Secrets.
4. Uploads code + data and prints your shareable HTTPS link.

Usage:
  .venv/bin/python scripts/deploy_hf.py
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path

# Must be set BEFORE importing huggingface_hub (constants read env vars at import time)
if "--use-xet" not in sys.argv:
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "0")

from huggingface_hub import HfApi

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.config import DB_PATH, ENV_PATH, _load_dotenv_file
from app.storage.db import Database


def _upsert_env_vars(updates: dict[str, str]) -> None:
    lines: list[str] = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    out_lines: list[str] = []
    handled: set[str] = set()
    for ln in lines:
        stripped = ln.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in updates:
                out_lines.append(f"{k}={updates[k]}")
                handled.add(k)
                continue
        out_lines.append(ln)
    for k, v in updates.items():
        if k not in handled:
            out_lines.append(f"{k}={v}")
    ENV_PATH.write_text("\n".join(out_lines).rstrip() + "\n", encoding="utf-8")


def _get_remote_file_sizes(api: HfApi, repo_id: str, repo_type: str) -> dict[str, int]:
    try:
        info = api.repo_info(repo_id=repo_id, repo_type=repo_type, files_metadata=True)
        out: dict[str, int] = {}
        for sib in getattr(info, "siblings", None) or []:
            path = getattr(sib, "rfilename", None) or getattr(sib, "path", None)
            size = getattr(sib, "size", None)
            if path and size is not None:
                out[str(path)] = int(size)
        return out
    except Exception:
        return {}


def _install_resilient_s3_part_uploader() -> None:
    """Retries S3 400 RequestTimeout and transient socket drops per 16MB part instead of restarting from 0%."""
    import time
    from huggingface_hub import lfs
    from huggingface_hub.utils import hf_raise_for_status, http_backoff

    def _resilient_upload_parts(operation, sorted_parts_urls: list[str], chunk_size: int) -> list[dict]:
        headers = []
        with operation.as_file(with_tqdm=True) as fileobj:
            for part_idx, part_upload_url in enumerate(sorted_parts_urls):
                last_exc: Exception | None = None
                for attempt in range(1, 7):
                    with lfs.SliceFileObj(
                        fileobj,
                        seek_from=chunk_size * part_idx,
                        read_limit=chunk_size,
                    ) as fileobj_slice:
                        try:
                            res = http_backoff(
                                "PUT",
                                part_upload_url,
                                data=fileobj_slice,
                                retry_on_status_codes=(400, 408, 429, 500, 502, 503, 504),
                                max_retries=4,
                            )
                            hf_raise_for_status(res)
                            headers.append(res.headers)
                            last_exc = None
                            break
                        except Exception as exc:
                            last_exc = exc
                            wait_s = min(20, 2 * attempt)
                            print(f"\n  [Part {part_idx + 1}/{len(sorted_parts_urls)} S3 hiccup — retrying in {wait_s}s ({attempt}/6)]")
                            time.sleep(wait_s)
                if last_exc is not None:
                    raise last_exc
        return headers

    lfs._upload_parts_iteratively = _resilient_upload_parts


def _upload_file_if_changed(
    api: HfApi,
    local_path: Path,
    path_in_repo: str,
    repo_id: str,
    remote_sizes: dict[str, int],
) -> None:
    import time

    local_size = local_path.stat().st_size
    if remote_sizes.get(path_in_repo) == local_size:
        print(f"  Already uploaded (skipping): {path_in_repo} ({local_size // (1024 * 1024)} MB)")
        return
    mb = max(1, local_size // (1024 * 1024))
    print(f"  Uploading {path_in_repo} ({mb} MB)...")
    for attempt in range(1, 4):
        try:
            api.upload_file(path_or_fileobj=str(local_path), path_in_repo=path_in_repo, repo_id=repo_id, repo_type="dataset")
            return
        except Exception as exc:
            if attempt >= 3:
                raise
            print(f"\n  Retrying whole-file commit for {path_in_repo} (attempt {attempt + 1}/3): {exc}")
            time.sleep(5)


def _hf_subdomain(owner: str, space_name: str) -> str:
    raw = f"{owner}-{space_name}".lower()
    return re.sub(r"[^a-z0-9-]+", "-", raw).strip("-")


def main() -> None:
    if "--use-xet" not in sys.argv:
        _install_resilient_s3_part_uploader()
    _load_dotenv_file()
    parser = argparse.ArgumentParser(description="Deploy PYQ Source Tracer to Hugging Face Spaces ($0/mo, no credit card)")
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN", ""), help="Hugging Face Write token (hf_...)")
    parser.add_argument("--space", default="pyq-source-tracer", help="Space name (default: pyq-source-tracer)")
    parser.add_argument("--use-xet", action="store_true", help="Use experimental Xet uploader instead of standard S3 LFS")
    parser.add_argument("--skip-pdfs", action="store_true", help="Launch Space now with indexed DB only (upload large PDFs later)")
    args = parser.parse_args()

    print("\n=== PYQ Source Tracer -> Free Cloud Deploy (No Credit Card) ===\n")

    token = args.token.strip()
    if not token:
        print("1) Create a free Write token at: https://huggingface.co/settings/tokens")
        print("   (Click '+ Create new token' -> Token type: 'Write' -> Create token -> Copy)\n")
        token = getpass.getpass("Paste your Hugging Face Write token (hidden): ").strip()
    if not token:
        print("Aborted: Hugging Face token is required.", file=sys.stderr)
        sys.exit(1)

    api = HfApi(token=token)
    who = api.whoami()
    username = str(who.get("name") or "").strip()
    if not username:
        print("Could not verify Hugging Face username from token.", file=sys.stderr)
        sys.exit(1)
    print(f"\nSigned in to Hugging Face as: {username}")

    default_space = re.sub(r"[^a-zA-Z0-9-]+", "-", args.space).strip("-") or "pyq-source-tracer"
    chosen = input(f"Website Space name [{default_space}]: ").strip()
    space_name = re.sub(r"[^a-zA-Z0-9-]+", "-", chosen or default_space).strip("-")

    share_pass = os.environ.get("SHARE_PASSCODE", "").strip()
    if not share_pass:
        share_pass = input("Choose a SHARE PASSCODE to give your friends (e.g. study2026): ").strip()
        if not share_pass:
            print("Aborted: SHARE_PASSCODE cannot be empty.", file=sys.stderr)
            sys.exit(1)

    admin_sec = os.environ.get("ADMIN_SECRET", "").strip()
    if not admin_sec:
        admin_sec = input("Choose a private ADMIN PASSWORD for yourself (used by cloud_sync): ").strip() or secrets.token_urlsafe(12)

    cookie_sec = os.environ.get("AUTH_COOKIE_SECRET", "").strip() or secrets.token_hex(24)
    dataset_repo = f"{username}/{space_name}-store"
    space_repo = f"{username}/{space_name}"
    live_url = f"https://{_hf_subdomain(username, space_name)}.hf.space"

    _upsert_env_vars(
        {
            "SHARE_PASSCODE": share_pass,
            "ADMIN_SECRET": admin_sec,
            "AUTH_COOKIE_SECRET": cookie_sec,
            "HF_TOKEN": token,
            "HF_DATASET_REPO": dataset_repo,
            "CLOUD_SYNC_URL": live_url,
        }
    )

    print(f"\n[1/4] Creating private cloud storage: {dataset_repo} ...")
    api.create_repo(repo_id=dataset_repo, repo_type="dataset", private=True, exist_ok=True)
    remote_sizes = _get_remote_file_sizes(api, dataset_repo, "dataset")

    print("[2/4] Syncing indexed DB & textbooks (standard S3 LFS, smallest files first)...")
    if DB_PATH.exists():
        _upload_file_if_changed(api, DB_PATH, "data/index/tracer.db", dataset_repo, remote_sizes)

    if not args.skip_pdfs:
        candidate_files: list[Path] = []
        for folder in ("pyq_pdfs", "books_pdfs"):
            p = ROOT_DIR / folder
            if not p.exists():
                continue
            candidate_files.extend(
                f for f in p.rglob("*")
                if f.is_file() and not f.name.startswith(".") and "__pycache__" not in f.parts
            )
        candidate_files.sort(key=lambda f: f.stat().st_size)
        for f in candidate_files:
            rel_path = f.relative_to(ROOT_DIR).as_posix()
            _upload_file_if_changed(api, f, rel_path, dataset_repo, remote_sizes)
    else:
        print("  Skipping books_pdfs/ (--skip-pdfs): Space launches now; re-run without --skip-pdfs later to add PDF viewer pages.")

    if DB_PATH.exists():
        bundle = Database(DB_PATH).export_edit_bundle(since_revision=0)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(bundle, tf, ensure_ascii=False)
            tmp_snap = Path(tf.name)
        try:
            api.upload_file(
                path_or_fileobj=str(tmp_snap),
                path_in_repo="edits_snapshot.json",
                repo_id=dataset_repo,
                repo_type="dataset",
                commit_message="Initial curated edits snapshot",
            )
        finally:
            tmp_snap.unlink(missing_ok=True)

    print(f"\n[3/4] Creating public passcode-protected app Space: {space_repo} ...")
    try:
        api.create_repo(repo_id=space_repo, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
    except Exception as exc:
        if "402" in str(exc) or "Payment Required" in str(exc):
            print("\n------------------------------------------------------------")
            print("NOTE: Your Private Dataset upload IS 100% COMPLETE on Hugging Face:")
            print(f"  https://huggingface.co/datasets/{dataset_repo}")
            print("\nHugging Face now requires a paid PRO plan ($9/mo) to create Docker Spaces.")
            print("To host the website FREE with NO credit card, deploy this code on Render Free:")
            print("  1) Push this folder to GitHub (data/ and PDFs are gitignored — only ~300 KB code pushes)")
            print("  2) On render.com -> New -> Blueprint -> connect your repo (uses render.yaml)")
            print(f"  3) Set HF_DATASET_REPO={dataset_repo} and your tokens in Render Env Vars!")
            print("------------------------------------------------------------\n")
            return
        raise

    secrets_map = {
        "SHARE_PASSCODE": share_pass,
        "ADMIN_SECRET": admin_sec,
        "AUTH_COOKIE_SECRET": cookie_sec,
        "HF_TOKEN": token,
        "HF_DATASET_REPO": dataset_repo,
        "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", "").strip(),
        "GROQ_API_KEY": os.environ.get("GROQ_API_KEY", "").strip(),
    }
    for k, v in secrets_map.items():
        if v:
            api.add_space_secret(repo_id=space_repo, key=k, value=v)

    print("[4/4] Pushing app code to Hugging Face Space ...")
    space_readme = (
        "---\n"
        "title: PYQ Source Tracer\n"
        "emoji: 📚\n"
        "colorFrom: teal\n"
        "colorTo: green\n"
        "sdk: docker\n"
        "app_port: 8000\n"
        "pinned: false\n"
        "---\n\n"
        "# PYQ Source Tracer\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as rf:
        rf.write(space_readme)
        readme_tmp = Path(rf.name)
    try:
        api.upload_file(path_or_fileobj=str(readme_tmp), path_in_repo="README.md", repo_id=space_repo, repo_type="space")
    finally:
        readme_tmp.unlink(missing_ok=True)

    for fname in ("Dockerfile", "requirements.txt", ".dockerignore"):
        api.upload_file(path_or_fileobj=str(ROOT_DIR / fname), path_in_repo=fname, repo_id=space_repo, repo_type="space")
    for code_dir in ("backend", "frontend"):
        api.upload_folder(
            folder_path=str(ROOT_DIR / code_dir),
            path_in_repo=code_dir,
            repo_id=space_repo,
            repo_type="space",
            ignore_patterns=["__pycache__", "__pycache__/*", "*.pyc", "*.pyo", ".DS_Store"],
        )

    print("\n============================================================")
    print("DEPLOYED SUCCESSFULLY!")
    print(f"Share this link with friends: {live_url}")
    print(f"Passcode to unlock (Editor):  {share_pass}")
    print(f"Build status & logs page:     https://huggingface.co/spaces/{space_repo}")
    print("\nWait ~3-5 minutes for the Docker build on Hugging Face to finish (first time only).")
    print("To keep your Mac's local DB auto-updated with friend edits:")
    print("  .venv/bin/python scripts/cloud_sync.py --watch 20")
    print("============================================================\n")


if __name__ == "__main__":
    main()
