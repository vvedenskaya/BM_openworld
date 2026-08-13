"""Validate our geocoder against iBurn's published coordinates.

The 2024 archive was geocoded by iBurn's JS implementation against the 2024
layout, so their `gps_latitude`/`gps_longitude` are an independent answer to the
same question. Agreement in metres is the measurement that matters; a camp
parcel is 30-60 m across, so anything inside a few metres is exact for our
purposes and anything above ~20 m is a parsing bug.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brc_geo import Geocoder, Layout  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def metres_between(lat1, lon1, lat2, lon2):
    dlat = math.radians(lat2 - lat1) * 6378137.0
    dlon = math.radians(lon2 - lon1) * 6378137.0 * math.cos(math.radians(lat1))
    return math.hypot(dlat, dlon)


def main() -> int:
    layout = Layout.load(ROOT / "vendor/brc/layout-2024.json")
    coder = Geocoder(layout)
    camps = json.loads((ROOT / "data/archive/2024-camp.json").read_text())

    errors: list[float] = []
    unparsed: list[tuple[str, str]] = []
    far: list[tuple[str, str, float]] = []
    no_reference = 0

    for c in camps:
        s = c.get("location_string") or ""
        loc = c.get("location") or {}
        if not s.replace(" None None", "").strip():
            continue
        p = coder.forward(s)
        if p is None:
            unparsed.append((c["name"], s))
            continue
        ref_lat, ref_lon = loc.get("gps_latitude"), loc.get("gps_longitude")
        if ref_lat is None or ref_lon is None:
            no_reference += 1
            continue
        lat, lon = layout.to_latlon(p)
        d = metres_between(ref_lat, ref_lon, lat, lon)
        errors.append(d)
        if d > 20:
            far.append((c["name"], s, d))

    total = len([c for c in camps if (c.get("location_string") or "").replace(" None None", "").strip()])
    parsed = total - len(unparsed)
    print(f"addresses           {total}")
    print(f"parsed              {parsed}  ({parsed / total:.1%})")
    print(f"compared            {len(errors)}   (no reference coords: {no_reference})")
    if errors:
        errors.sort()
        print(f"median error        {statistics.median(errors):.2f} m")
        print(f"p95 error           {errors[int(len(errors) * 0.95)]:.2f} m")
        print(f"max error           {errors[-1]:.2f} m")
        print(f"within 5 m          {sum(1 for e in errors if e <= 5) / len(errors):.1%}")

    if unparsed:
        print(f"\nunparsed ({len(unparsed)}):")
        for name, s in unparsed[:15]:
            print(f"  {s!r:44} {name}")
        forms = Counter(s for _, s in unparsed)
        print("  distinct forms:", len(forms))

    if far:
        print(f"\ndisagreements over 20 m ({len(far)}):")
        for name, s, d in sorted(far, key=lambda r: -r[2])[:15]:
            print(f"  {d:8.1f} m  {s!r:34} {name}")

    ok = parsed / total >= 0.98 and (not errors or statistics.median(errors) < 5)
    print("\nPASS" if ok else "\nFAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
