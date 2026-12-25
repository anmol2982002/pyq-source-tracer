#!/usr/bin/env python3
"""
Two-way Local DB <-> Cloud Server Edit Auto-Sync
================================================
Synchronizes edited AI answers, curated textbook sources, mapped confirmations,
and Quick-Lookup saved questions between this Mac's local `data/index/tracer.db`
and your 24/7 cloud server automatically.

Usage:
  python scripts/cloud_sync.py --once
  python scripts/cloud_sync.py --pull-only      (only bring the live site's edits here)
  python scripts/cloud_sync.py --watch 20
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.config import DB_PATH, INDEX_DIR, _load_dotenv_file
from app.storage.db import Database

STATE_FILE = INDEX_DIR / ".cloud_sync_state.json"


def _load_sync_state() -> dict[str, int]:
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            return {
                "cloud_rev": int(data.get("cloud_rev", 0)),
                "local_rev": int(data.get("local_rev", 0)),
            }
        except Exception:
            pass
    return {"cloud_rev": 0, "local_rev": 0}


def _save_sync_state(state: dict[str, int]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def sync_once(db: Database, cloud_url: str, sync_secret: str, push_all: bool = False, pull_only: bool = False) -> bool:
    state = _load_sync_state()
    headers = {"X-Sync-Secret": sync_secret} if sync_secret else {}
    base = cloud_url.rstrip("/")
    changed = False

    with httpx.Client(timeout=90.0, headers=headers) as client:
        # Capture pending local edits BEFORE applying incoming cloud edits to avoid echo loops
        since_local = 0 if push_all else state["local_rev"]
        local_bundle = db.export_edit_bundle(since_revision=since_local)

        # 1. Pull remote visitor/editor changes into local tracer.db
        # Always everything: the hosted server starts counting revisions afresh each time it restarts
        r_pull = client.get(f"{base}/api/sync/edits", params={"since_revision": 0})
        r_pull.raise_for_status()
        bundle = r_pull.json()
        applied = db.apply_edit_bundle(bundle)
        new_cloud_rev = int(bundle.get("latest_revision") or state["cloud_rev"])

        if any(applied.values()):
            changed = True
            print(
                f"[Pull from Cloud rev {new_cloud_rev}] "
                f"AI notes: {applied['ai_notes_applied']}, "
                f"Sources: {applied['mappings_applied']}, "
                f"Questions added: {applied['questions_added']}"
            )
        state["cloud_rev"] = new_cloud_rev

        # 2. Push pending local edits up to Cloud
        has_local_changes = bool(
            local_bundle.get("ai_notes")
            or local_bundle.get("edited_mappings")
            or local_bundle.get("adhoc_questions")
        )
        if has_local_changes and not pull_only:
            r_push = client.post(f"{base}/api/sync/edits/apply", json=local_bundle)
            r_push.raise_for_status()
            push_res = r_push.json()
            if any(push_res.get(k, 0) for k in ("ai_notes_applied", "mappings_applied", "questions_added")):
                changed = True
                print(
                    f"[Push to Cloud] "
                    f"AI notes: {push_res.get('ai_notes_applied', 0)}, "
                    f"Sources: {push_res.get('mappings_applied', 0)}, "
                    f"Questions added: {push_res.get('questions_added', 0)}"
                )
            if "revision" in push_res:
                state["cloud_rev"] = max(state["cloud_rev"], int(push_res["revision"]))
        if not pull_only:
            state["local_rev"] = db.get_revision_state()["revision"]

    _save_sync_state(state)
    return changed


def main() -> None:
    _load_dotenv_file()
    parser = argparse.ArgumentParser(description="Sync edits between local tracer.db and hosted server")
    parser.add_argument("--url", default=os.environ.get("CLOUD_SYNC_URL", ""), help="Public URL of hosted app (or set CLOUD_SYNC_URL in .env)")
    parser.add_argument("--secret", default=os.environ.get("ADMIN_SECRET", "") or os.environ.get("SHARE_PASSCODE", ""), help="ADMIN_SECRET / SHARE_PASSCODE")
    parser.add_argument("--watch", type=int, default=0, help="Poll interval in seconds (0 runs once)")
    parser.add_argument("--once", action="store_true", help="Run once (the default)")
    parser.add_argument("--pull-only", action="store_true", help="Bring the live site's edits here, send nothing")
    parser.add_argument("--push-all", action="store_true", help="Full reconciliation from revision 0")
    args = parser.parse_args()

    if not args.url:
        print("Error: Provide --url https://your-site... or set CLOUD_SYNC_URL in .env", file=sys.stderr)
        sys.exit(1)

    db = Database(DB_PATH)
    if args.watch <= 0:
        sync_once(db, args.url, args.secret, push_all=args.push_all, pull_only=args.pull_only)
        return

    print(f"Watching two-way edits with {args.url} every {args.watch}s (Ctrl+C to stop)...")
    first = args.push_all
    while True:
        try:
            sync_once(db, args.url, args.secret, push_all=first, pull_only=args.pull_only)
            first = False
        except Exception as exc:
            print(f"[Sync warning] {exc}", file=sys.stderr)
        time.sleep(max(5, args.watch))


if __name__ == "__main__":
    main()
