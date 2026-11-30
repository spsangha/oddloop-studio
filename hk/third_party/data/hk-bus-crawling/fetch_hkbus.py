#!/usr/bin/env python3
"""Fetch and cache dated snapshots of hk-bus-crawling routeFareList.min.json.

Do NOT commit the daily JSON into git; this helper caches dated snapshots
locally (default: ~/.cache/hk_unlocked/hkbus/routeFareList_YYYY-MM-DD.min.json).
"""
from __future__ import annotations
import argparse
import datetime
import json
import os
import urllib.request
from pathlib import Path

URL = "https://hkbus.github.io/hk-bus-crawling/routeFareList.min.json"
DEFAULT_CACHE_DIR = Path(
    os.environ.get("HKBUS_CACHE_DIR", Path.home() / ".cache" / "hk_unlocked" / "hkbus")
)


def snapshot_path(cache_dir: Path = DEFAULT_CACHE_DIR, date_str: str | None = None) -> Path:
    day = date_str or datetime.date.today().isoformat()
    return Path(cache_dir) / f"routeFareList_{day}.min.json"


def fetch_hkbus(
    cache_dir: Path = DEFAULT_CACHE_DIR,
    date_str: str | None = None,
    force: bool = False,
) -> Path:
    dest = snapshot_path(cache_dir, date_str)
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "hk-unlocked-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return dest


def load_hkbus(cache_dir: Path = DEFAULT_CACHE_DIR, date_str: str | None = None) -> dict:
    p = fetch_hkbus(cache_dir=cache_dir, date_str=date_str)
    return json.loads(p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fetch & cache hk-bus-crawling JSON snapshot.")
    ap.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    ap.add_argument("--date", default=None, help="Snapshot date YYYY-MM-DD (default: today)")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    out = fetch_hkbus(cache_dir=args.cache_dir, date_str=args.date, force=args.force)
    data = json.loads(out.read_text(encoding="utf-8"))
    print(
        f"Cached {out} ({out.stat().st_size:,} B) | "
        f"routes={len(data.get('routeList', {})):,} stops={len(data.get('stopList', {})):,}"
    )
