#!/usr/bin/env python3
"""Reliable PLE dev-set downloader bypassing huggingface_hub xet-read-token 401 quirk."""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
from huggingface_hub import HfApi

REPO = "google/physical-engineerings-last-exam"
REV = "9ca4de831267dd81750f958c6c6c58df6407104b"
DEST = Path(f"/home/dell/.cache/plebench/tasks/{REV}")
TOKEN_FILE = Path("/mnt/sda1/kilian/backups/thoth-competitions/.hf_token")


def _load_token() -> str:
    return (
        os.environ.get("HF_TOKEN", "").strip()
        or (TOKEN_FILE.read_text(encoding="utf-8").strip() if TOKEN_FILE.exists() else "")
    )


def _download_one(rel_path: str, token: str) -> str:
    out_path = DEST / rel_path
    if out_path.exists() and out_path.stat().st_size > 0:
        return f"cached {rel_path}"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/{rel_path}"
    with httpx.Client(follow_redirects=False, timeout=120.0) as client:
        r = client.get(url, headers={"Authorization": f"Bearer {token}"})
        if r.status_code in (301, 302, 307, 308):
            loc = r.headers["location"]
            if loc.startswith("/"):
                loc = "https://huggingface.co" + loc
            r2 = client.get(loc, follow_redirects=True)
            r2.raise_for_status()
            out_path.write_bytes(r2.content)
        else:
            r.raise_for_status()
            out_path.write_bytes(r.content)
    return f"ok {rel_path} ({out_path.stat().st_size}B)"


def main() -> None:
    token = _load_token()
    if not token:
        raise SystemExit("HF token missing")
    task_ids = [t.strip() for t in (sys.argv[1:] or ["data-hall-mep-routing"]) if t.strip()]
    api = HfApi(token=token)
    files: list[str] = []
    for tid in task_ids:
        prefix = f"tasks/{tid}"
        for item in api.list_repo_tree(
            REPO, path_in_repo=prefix, revision=REV, repo_type="dataset", recursive=True
        ):
            if getattr(item, "type", None) == "file" or hasattr(item, "size"):
                if getattr(item, "rfilename", None) or getattr(item, "path", None):
                    p = getattr(item, "path", None) or getattr(item, "rfilename", "")
                    if p and not p.endswith("/"):
                        files.append(p)
    files = sorted(set(files))
    print(f"Fetching {len(files)} files for {task_ids} into {DEST} ...")
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(_download_one, f, token) for f in files]
        done = 0
        for fut in as_completed(futs):
            fut.result()
            done += 1
    print(f"Downloaded {done}/{len(files)} files cleanly.")


if __name__ == "__main__":
    main()
