"""Derive a layout file for one year from Burning Man's official GIS survey.

    python3 tools/make_layout.py --year 2026

Reads `vendor/brc/gis-<year>/*.geojson` — the survey exported from the mapping
operation that actually builds the city — and writes `vendor/brc/layout-<year>.json`
in iBurn's schema, so it is a drop-in for `brc_geo.Layout`.

Why derive rather than hand-author: the survey is the ground truth, it is a machine
export (the ring streets fit circles to a 4 cm residual), and it carries things a
hand-written layout never would — the exact diameter of each plaza, the real
pentagon orientation of the trash fence, and sixty named landmarks with coordinates.
Hand-typing any of that is a chance to be wrong about a city we can simply measure.

Source: https://github.com/burningmantech/innovate-GIS-data (public, no key).
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FT = 0.3048

# The city is surveyed on a 45 degree axis: 12:00 points northeast. The GIS agrees
# to 0.003 deg, which is noise, so the design value is used rather than the fit.
BEARING = 45.0

RING_ORDER = ["ESP", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]

# Ring streets are renamed to the theme every year. The survey carries only the
# letter, so the names come from the published city plan.
RING_NAMES = {
    2026: {  # theme: Axis Mundi. burningman.org/.../2026-black-rock-city-plan/
        "ESP": "Esplanade", "A": "Ararat", "B": "Bodhi", "C": "Ceiba",
        "D": "Delphi", "E": "Eternal", "F": "Fulcrum", "G": "Great Oak",
        "H": "Heiau", "I": "Iroko", "J": "Jiba", "K": "Kundalini",
    },
}


def coords(geom: dict) -> list:
    t, c = geom["type"], geom["coordinates"]
    if t == "Point":
        return [c]
    if t == "LineString":
        return c
    if t == "MultiLineString":
        return [p for part in c for p in part]
    if t == "Polygon":
        return [p for ring in c for p in ring]
    if t == "MultiPolygon":
        return [p for poly in c for ring in poly for p in ring]
    return []


class Frame:
    """Local ENU metres about a origin. Flat-earth: over 5 km the error is sub-metre."""

    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = lat0, lon0
        r = math.radians(lat0)
        self.mpd_lat = 111132.92 - 559.82 * math.cos(2 * r) + 1.175 * math.cos(4 * r)
        self.mpd_lon = 111412.84 * math.cos(r) - 93.5 * math.cos(3 * r)

    def enu(self, lon: float, lat: float) -> tuple[float, float]:
        return ((lon - self.lon0) * self.mpd_lon, (lat - self.lat0) * self.mpd_lat)

    def latlon(self, x: float, y: float) -> tuple[float, float]:
        return (self.lat0 + y / self.mpd_lat, self.lon0 + x / self.mpd_lon)


def fit_circle(P: np.ndarray) -> tuple[float, float, float]:
    """Least-squares circle. Returns centre x, centre y, radius, all in metres."""
    A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
    cx, cy, c = np.linalg.lstsq(A, (P**2).sum(1), rcond=None)[0]
    return float(cx), float(cy), math.sqrt(c + cx * cx + cy * cy)


def clock(x: float, y: float) -> tuple[int, int]:
    """Local ENU to the city's clock convention. Inverse of Layout.polar."""
    a = (math.degrees(math.atan2(x, y)) - BEARING) % 360
    h = a / 30.0
    hh, mm = int(h), int(round((h - int(h)) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    hh = hh % 12
    return (12 if hh == 0 else hh, mm)


def clock_str(x: float, y: float) -> str:
    h, m = clock(x, y)
    return f"{h}:{m:02d}"


def hours_of(x: float, y: float) -> float:
    """Continuous clock hours in [0, 12), for finding gaps in an arc."""
    return ((math.degrees(math.atan2(x, y)) - BEARING) % 360) / 30.0


def arc_segments(P: np.ndarray, gap_h: float = 0.2) -> list[list[str]]:
    """Split a ring's points into contiguous arcs, so gaps (Center Camp, the open
    side of the horseshoe) survive into the layout instead of being paved over."""
    hs = sorted(hours_of(x, y) for x, y in P)
    if not hs:
        return []
    runs, start, prev = [], hs[0], hs[0]
    for h in hs[1:]:
        if h - prev > gap_h:
            runs.append((start, prev))
            start = h
        prev = h
    runs.append((start, prev))
    # The arc may wrap through 12:00; stitch the first and last runs if so.
    if len(runs) > 1 and runs[0][0] < gap_h and (12.0 - runs[-1][1]) < gap_h:
        runs[0] = (runs[-1][0] - 12.0, runs[0][1])
        runs.pop()

    def fmt(h: float) -> str:
        h %= 12.0
        hh, mm = int(h), int(round((h - int(h)) * 60))
        if mm == 60:
            hh, mm = hh + 1, 0
        hh %= 12
        return f"{12 if hh == 0 else hh}:{mm:02d}"

    return [[fmt(a), fmt(b)] for a, b in runs if (b - a) > 0.02]


def nearest_ring(ft: float, rings: dict[str, float], tol: float = 30.0):
    """Name the ring a radius sits on, so segments read 'esplanade' not 2500."""
    best = min(rings.items(), key=lambda kv: abs(kv[1] - ft))
    return best[0] if abs(best[1] - ft) <= tol else round(ft)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--spike", type=str, default=None,
                    help="published Golden Spike 'lat,lon', for cross-checking the fit")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    gis = ROOT / f"vendor/brc/gis-{args.year}"
    if not gis.exists():
        raise SystemExit(f"No GIS data at {gis}. Download it from\n"
                         "  https://github.com/burningmantech/innovate-GIS-data")
    load = lambda n: json.loads((gis / f"{n}.geojson").read_text())["features"]

    # Provisional frame, refined below once the true centre is known.
    spike = tuple(float(v) for v in args.spike.split(",")) if args.spike else None
    seed = spike or (40.783242, -119.207871)
    fr = Frame(*seed)

    streets = load("street_lines")

    # --- centre: every ring fitted independently, then averaged. Their agreement
    # is the check that this is a real survey and not a redrawing.
    per_ring = defaultdict(list)
    for f in streets:
        p = f["properties"]
        if p["kind"] == "annular":
            per_ring[p["name"]] += [fr.enu(*q[:2]) for q in coords(f["geometry"])]

    fits, resid = {}, {}
    for name, pts in per_ring.items():
        P = np.array(pts)
        cx, cy, r = fit_circle(P)
        fits[name] = (cx, cy, r)
        resid[name] = float(np.std(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r))

    cx = float(np.mean([v[0] for v in fits.values()]))
    cy = float(np.mean([v[1] for v in fits.values()]))
    scatter = float(np.hypot(np.std([v[0] for v in fits.values()]),
                             np.std([v[1] for v in fits.values()])))
    lat0, lon0 = fr.latlon(cx, cy)
    fr = Frame(lat0, lon0)          # re-centre; everything below is about the Man

    print(f"centre        {lat0:.6f}, {lon0:.6f}")
    print(f"  ring fits agree to {scatter*100:.1f} cm; "
          f"worst circle residual {max(resid.values())*100:.1f} cm")
    if spike:
        d = math.hypot(cx, cy)
        print(f"  published Golden Spike is {d:.2f} m away "
              f"({'consistent' if d < 5 else 'CHECK THIS'})")

    # --- ring streets
    widths, ring_pts = {}, defaultdict(list)
    for f in streets:
        p = f["properties"]
        if p["kind"] == "annular":
            widths[p["name"]] = p.get("width_ft")
            ring_pts[p["name"]] += [fr.enu(*q[:2]) for q in coords(f["geometry"])]

    names = RING_NAMES.get(args.year, {})
    rings_ft, cstreets = {}, []
    for key in RING_ORDER:
        if key not in ring_pts:
            continue
        P = np.array(ring_pts[key])
        _, _, r = fit_circle(P)
        ft = round(r / FT / 5) * 5          # the survey is laid out on 5 ft steps
        ref = "esplanade" if key == "ESP" else key.lower()
        rings_ft[ref] = ft
        entry = {"distance": ft, "segments": arc_segments(P), "ref": ref,
                 "name": names.get(key, key)}
        if widths.get(key):
            entry["width"] = widths[key]
        cstreets.append(entry)
        print(f"  {ref:10} {ft:5} ft  w={widths.get(key)}  {entry['segments']}")

    # --- radial streets, grouped by identical extent and width
    radial = defaultdict(list)
    for f in streets:
        p = f["properties"]
        if p["kind"] in ("avenue", "path"):
            radial[(p["name"], p.get("width_ft"))] += [fr.enu(*q[:2])
                                                       for q in coords(f["geometry"])]
    grouped = defaultdict(list)
    for (name, w), pts in radial.items():
        d = np.hypot(*np.array(pts).T) / FT
        lo = nearest_ring(round(float(d.min()) / 5) * 5, rings_ft)
        hi = nearest_ring(round(float(d.max()) / 5) * 5, rings_ft)
        grouped[(json.dumps([[lo, hi]]), w)].append(name)

    def hkey(t: str) -> float:
        h, m = t.split(":")
        return int(h) + int(m) / 60

    tstreets = []
    for (segs, w), refs in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
        e = {"refs": sorted(refs, key=hkey), "segments": json.loads(segs)}
        if w:
            e["width"] = w
        tstreets.append(e)

    # --- plazas. Diameter and centre are measured, not assumed: 2026 introduced
    # two at 2:00 and 10:00 that are a third larger than the standard 200 ft and
    # sit a few minutes off the clock hour.
    plazas = []
    for f in load("plazas"):
        P = np.array([fr.enu(*q[:2]) for q in coords(f["geometry"])])
        pcx, pcy = P.mean(0)
        dia = 2 * float(np.hypot(P[:, 0] - pcx, P[:, 1] - pcy).mean()) / FT
        r_ft = math.hypot(pcx, pcy) / FT
        h, m = clock(pcx, pcy)
        plazas.append({
            "name": f["properties"]["name"],
            "time": f"{h}:{m:02d}",
            "distance": nearest_ring(r_ft, rings_ft),
            "diameter": round(dia / 1) * 1,
        })

    # --- landmarks, portals and the fence, all from the survey's own point layer
    landmarks, portals = [], []
    for f in load("cpns"):
        x, y = fr.enu(*f["geometry"]["coordinates"][:2])
        name = f["properties"]["NAME"]
        h, m = clock(x, y)
        rec = {"name": name, "time": f"{h}:{m:02d}", "distance": round(math.hypot(x, y) / FT)}
        if name.endswith("Portal"):
            portals.append({**rec, "ref": name.replace(" ", "").lower()})
        elif not name.startswith("Point "):        # fence survey marks, not places
            landmarks.append(rec)
    landmarks.sort(key=lambda r: r["name"])
    portals.sort(key=lambda r: hkey(r["time"]))

    F = np.array([fr.enu(*q[:2]) for q in coords(load("trash_fence")[0]["geometry"])])
    fd = np.hypot(F[:, 0], F[:, 1]) / FT
    corners = sorted(zip(fd, F), key=lambda t: -t[0])[:5]
    fence_ft = round(float(np.mean([c[0] for c in corners])))

    D = np.array([fr.enu(*q[:2]) for q in coords(load("dmz")[0]["geometry"])])
    dd = np.hypot(D[:, 0], D[:, 1]) / FT
    dh = sorted(hours_of(x, y) for x, y in D)

    cc = next((p for p in plazas if p["name"].startswith("Center Camp")), None)

    out = {
        "_source": {
            "gis": f"burningmantech/innovate-GIS-data {args.year}/GeoJSON",
            "street_names": "burningman.org 2026 Black Rock City Plan",
            "generated_by": "tools/make_layout.py",
            "centre_from": "least-squares fit of all 12 ring streets",
            "ring_fit_scatter_cm": round(scatter * 100, 1),
            "worst_circle_residual_cm": round(max(resid.values()) * 100, 1),
        },
        "center": {
            "type": "Feature",
            "properties": {"ref": "golden_spike", "name": "The Man"},
            "geometry": {"type": "Point", "coordinates": [round(lon0, 7), round(lat0, 7)]},
        },
        "fence_distance": fence_ft,
        "bearing": BEARING,
        "road_width": 40,
        "dmz": {
            "distance": round(float(dd.min())),
            "depth": round(float(dd.max() - dd.min())),
            "segments": [[f"{int(dh[0])}:{int(round((dh[0]%1)*60)):02d}",
                          f"{int(dh[-1])}:{int(round((dh[-1]%1)*60)):02d}"]],
        },
        "center_camp": {
            "distance": cc["distance"] if cc else 2997,
            "cafe_plaza_radius": round(cc["diameter"] / 2) if cc else 260,
        },
        "cStreets": cstreets,
        "tStreets": tstreets,
        "plazas": plazas,
        "portals": portals,
        "landmarks": landmarks,
    }

    dest = args.out or ROOT / f"vendor/brc/layout-{args.year}.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    print(f"\nfence {fence_ft} ft · {len(cstreets)} rings · {len(tstreets)} radial groups · "
          f"{len(plazas)} plazas · {len(portals)} portals · {len(landmarks)} landmarks")
    print(f"-> {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
