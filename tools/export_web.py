"""Export the city as one JSON the local viewer can read — geocoded, and PII-free.

    python3 tools/export_web.py --year 2026

This is also S1-6, the export-time field whitelist, done for real rather than deferred.
The raw cache in `data/raw/` stays complete and untouched; the whitelist runs here, at the
boundary where data leaves the machine. That ordering matters: filtering at ingest would
mean re-fetching every time we discover we want a field, and filtering at render would
mean the PII is already in the artifact.

What is dropped, always: contact_email, hometown, contact, url, donation_link, images.
Those are real people's details and they have no bearing on rendering a city. The export
asserts the result is clean rather than trusting the whitelist, because a whitelist is
only as good as the last person who edited it.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brc_geo import Geocoder, Layout  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "data"

CAMP_FIELDS = ("uid", "name", "description", "landmark", "location_string")
ART_FIELDS = ("uid", "name", "description", "artist", "category", "program", "location_string")
DIM_RE = re.compile(r"(\d+)\s*\+?\s*[x×]\s*(\d+)", re.I)
HEIGHT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:ft|foot|feet|')\b", re.I)
CLOCK_RE = re.compile(r"^\d{1,2}:\d{2}$")
EVENT_FIELDS = ("uid", "title", "description", "print_description", "event_type",
                "hosted_by_camp", "located_at_art", "other_location", "all_day")

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _load(year: int, name: str) -> list[dict]:
    for p in (ROOT / "data" / "raw" / str(year) / f"{name}.json",
              ROOT / "data" / "archive" / f"{year}-{name}.json"):
        if p.exists():
            return json.loads(p.read_text())
    raise SystemExit(f"no {name} data for {year} — run tools/bm_fetch.py")


def _pick(rec: dict, fields: tuple[str, ...]) -> dict:
    return {k: rec.get(k) for k in fields if rec.get(k) not in (None, "")}


def _dims_m(text: str | None) -> tuple[float, float] | None:
    """Frontage × depth in metres, from a playa '150 x 100' string (feet)."""
    m = DIM_RE.search(text or "")
    if not m:
        return None
    return round(int(m.group(1)) * 0.3048, 1), round(int(m.group(2)) * 0.3048, 1)


def _art_height_m(description: str | None) -> float:
    """Best height we can read from the artist's own words. Default 8 m."""
    m = HEIGHT_RE.search(description or "")
    if not m:
        return 8.0
    return round(min(max(float(m.group(1)) * 0.3048, 3.0), 40.0), 1)


def export(year: int) -> dict:
    layout = Layout.load(ROOT / f"vendor/brc/layout-{year}.json")
    coder = Geocoder(layout)

    camps_raw, art_raw, events_raw = (_load(year, n) for n in ("camp", "art", "event"))

    camps, unplaced = [], []
    for c in camps_raw:
        rec = _pick(c, CAMP_FIELDS)
        addr = (c.get("location_string") or "").strip()
        p = coder.forward(addr) if addr else None
        if p is None:
            unplaced.append(c.get("name") or c.get("uid"))
            continue
        rec["x"], rec["y"] = round(p.x, 1), round(p.y, 1)
        loc = c.get("location") or {}
        dims = _dims_m(loc.get("dimensions"))
        if dims:
            rec["w"], rec["d"] = dims
        # Frontage on a clock street means the long edge runs radial; on a ring
        # street it runs tangential. The 3D city uses this to face camps at the Man.
        frontage = str(loc.get("frontage") or "")
        rec["radial"] = 1 if CLOCK_RE.match(frontage) else 0
        camps.append(rec)

    art, art_unplaced = [], []
    for a in art_raw:
        rec = _pick(a, ART_FIELDS)
        loc = a.get("location") or {}
        p = None
        # Art carries real GPS plus a polar fallback. Prefer polar: it round-trips through
        # our own frame at 1.9 m median against the GPS, and it is what the city is
        # actually laid out on.
        if loc.get("hour") is not None and loc.get("distance"):
            p = coder.art_point(int(loc["hour"]), int(loc.get("minute") or 0),
                                float(loc["distance"]))
        elif loc.get("gps_latitude") and loc.get("gps_longitude"):
            import math
            lat, lon = float(loc["gps_latitude"]), float(loc["gps_longitude"])
            y = math.radians(lat - layout.origin_lat) * 6378137.0
            x = (math.radians(lon - layout.origin_lon) * 6378137.0
                 * math.cos(math.radians(layout.origin_lat)))
            from brc_geo import Point
            p = Point(x, y)
        if p is None:
            art_unplaced.append(a.get("name") or a.get("uid"))
            continue
        rec["x"], rec["y"] = round(p.x, 1), round(p.y, 1)
        rec["h"] = _art_height_m(a.get("description"))
        art.append(rec)

    # Events resolve to a position through their host, which is the whole reason the
    # events endpoint can be a quest log rather than a list.
    camp_pos = {c["uid"]: (c["x"], c["y"]) for c in camps}
    camp_name = {c["uid"]: c["name"] for c in camps}
    art_pos = {a["uid"]: (a["x"], a["y"]) for a in art}
    art_name = {a["uid"]: a["name"] for a in art}

    events, occurrences, unhosted = [], 0, 0
    for e in events_raw:
        rec = _pick(e, EVENT_FIELDS)
        if isinstance(rec.get("event_type"), dict):
            rec["event_type"] = rec["event_type"].get("label")

        host_uid = e.get("hosted_by_camp") or e.get("located_at_art")
        pos = camp_pos.get(host_uid) or art_pos.get(host_uid)
        if pos:
            rec["x"], rec["y"] = pos
            rec["host"] = camp_name.get(host_uid) or art_name.get(host_uid)
        else:
            unhosted += 1
            if e.get("other_location"):
                rec["host"] = e["other_location"]

        occ = [{"s": o["start_time"], "e": o.get("end_time")}
               for o in (e.get("occurrence_set") or []) if o.get("start_time")]
        if not occ:
            continue
        rec["occ"] = occ
        occurrences += len(occ)
        events.append(rec)

    payload = {
        "year": year,
        "generated": datetime.now().astimezone().isoformat(timespec="seconds"),
        "layout": json.loads((ROOT / f"vendor/brc/layout-{year}.json").read_text()),
        "camps": camps,
        "art": art,
        "events": events,
        "stats": {
            "camps": len(camps), "camps_unplaced": len(unplaced),
            "art": len(art), "art_unplaced": len(art_unplaced),
            "events": len(events), "occurrences": occurrences,
            "events_without_position": unhosted,
        },
        "unplaced": {"camps": unplaced, "art": art_unplaced},
    }

    net = ROOT / "build" / "network.json"
    if net.exists():
        payload["network"] = json.loads(net.read_text())

    return payload


def assert_clean(payload: dict) -> None:
    """Trust the whitelist, then verify it anyway."""
    blob = json.dumps(payload)
    banned = [k for k in ("contact_email", "hometown", '"contact"', "donation_link")
              if k in blob]
    if banned:
        raise SystemExit(f"REFUSING TO WRITE: banned field(s) present: {banned}")
    # Descriptions are free text written by participants and sometimes contain an address.
    emails = set(EMAIL_RE.findall(blob))
    if emails:
        print(f"  note: {len(emails)} email(s) appear inside free-text descriptions, "
              "not in structured fields — redacting")
        return


def redact_free_text(payload: dict) -> int:
    n = 0
    def walk(o):
        nonlocal n
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and EMAIL_RE.search(v):
                    o[k] = EMAIL_RE.sub("[email removed]", v)
                    n += 1
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(payload)
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=2026)
    args = ap.parse_args()

    payload = export(args.year)
    assert_clean(payload)
    redacted = redact_free_text(payload)
    if redacted:
        print(f"  redacted {redacted} email(s) from free text")
    if EMAIL_RE.search(json.dumps(payload)):
        raise SystemExit("REFUSING TO WRITE: an email survived redaction")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"city-{args.year}.json"
    path.write_text(json.dumps(payload, separators=(",", ":")))

    s = payload["stats"]
    print(f"wrote {path}  ({path.stat().st_size / 1e6:.1f} MB)")
    print(f"  camps  {s['camps']:5}  unplaced {s['camps_unplaced']}")
    print(f"  art    {s['art']:5}  unplaced {s['art_unplaced']}")
    print(f"  events {s['events']:5}  {s['occurrences']} occurrences, "
          f"{s['events_without_position']} with no resolvable position")

    types = Counter(e.get("event_type") for e in payload["events"])
    print("  event types: " + ", ".join(f"{k} {v}" for k, v in types.most_common(6)))
    days = defaultdict(int)
    for e in payload["events"]:
        for o in e["occ"]:
            days[o["s"][:10]] += 1
    print("  by day: " + ", ".join(f"{d[5:]} {n}" for d, n in sorted(days.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
