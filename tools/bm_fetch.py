"""Fetch camp, art and event data from the Burning Man Public API.

Cache-first and offline-by-default: the game never calls this at runtime. Run it
when you want fresh data, work from the files the rest of the time.

    export BMORG_API_KEY=...          # or put it in keys.env
    python3 tools/bm_fetch.py --year 2026

Raw responses land in `data/raw/<year>/` complete and unmodified — that is the
archive of record and it is gitignored. Field selection happens at export, not
here, so nothing is lost at ingest.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.burningman.org/api"
RESOURCES = ("camp", "art", "event")


def load_key() -> str:
    key = os.environ.get("BMORG_API_KEY", "").strip()
    if key:
        return key
    env = ROOT / "keys.env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            name, _, value = line.partition("=")
            if name.strip() == "BMORG_API_KEY":
                return value.strip().strip('"').strip("'")
    sys.exit(
        "No API key. Put BMORG_API_KEY=<key> in keys.env (gitignored) or export it.\n"
        "Request one at https://api.burningman.org/"
    )


def fetch(resource: str, year: int, key: str, retries: int = 3) -> list[dict]:
    url = f"{BASE}/{resource}?year={year}"
    req = urllib.request.Request(
        url,
        headers={
            "X-API-Key": key,
            "Accept": "application/json",
            "User-Agent": "playa-worldgen/1.0",
        },
    )
    last: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            # 4xx will not fix itself; 5xx might.
            if e.code < 500:
                sys.exit(f"{resource}: HTTP {e.code} — {e.read().decode()[:300]}")
            last = e
        except Exception as e:  # noqa: BLE001 - network, retry and report
            last = e
        time.sleep(2 * (attempt + 1))
    raise SystemExit(f"{resource}: failed after {retries} attempts — {last}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument(
        "--only",
        choices=RESOURCES,
        action="append",
        help="fetch a single resource; repeatable",
    )
    args = ap.parse_args()

    out = args.out or ROOT / "data" / "raw" / str(args.year)
    out.mkdir(parents=True, exist_ok=True)
    key = load_key()

    manifest: dict[str, dict] = {}
    for resource in args.only or RESOURCES:
        records = fetch(resource, args.year, key)
        path = out / f"{resource}.json"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(records, indent=2))
        tmp.replace(path)
        manifest[resource] = {
            "count": len(records),
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        print(f"{resource:6} {len(records):6,} records -> {path.relative_to(ROOT)}")

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
