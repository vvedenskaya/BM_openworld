"""The BRC network as a layer of the world: sites, the dependency tree, backhaul link
geometry, LTE cells, and what actually goes dark when something fails.

    python3 tools/network.py                     # validate and report
    python3 tools/network.py --fail TWR-9        # what breaks if this site drops
    python3 tools/network.py --json build/network.json

Two models, because the real network has two layers that behave oppositely.

**Backhaul** is point to point, fixed and aimed, and serves structures. Black Rock City
is the rare deployment where textbook propagation is honest — flat to centimetres over
kilometres, no vegetation, nothing above three storeys, dry air — so link geometry is
computed from first principles rather than approximated:

    first Fresnel radius   F1 = 8.657 * sqrt(d_km / f_GHz)      metres
    earth bulge (k=4/3)    h  = d1*d2 / (2 * k * R_earth)       metres

A link is conventionally healthy with 60% of F1 clear. Over a 5 km path the bulge is only
~0.4 m while F1 at 5 GHz is ~8.7 m, so mast height decides everything — which is exactly
what is true on site.

**Blast radius** is the other half, and it is the part that makes this a game rather than
a diagram. The network is a tree: cores gateway to the internet, primary towers hang off
cores, secondary towers off primaries, points of use off either. Kill a node and
everything beneath it goes with it. The team's own training deck frames severity exactly
this way, so the stakes of any given fault are *computed from the topology* rather than
invented by a designer — and because sites carry their real customers, the answer comes
back as "fourteen points of use, two of them life-safety", not as a number.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from brc_geo import Geocoder, Layout, Point  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "data" / "network"
EARTH_R = 6371000.0
K_FACTOR = 4.0 / 3.0
FRESNEL_TARGET = 0.6

TIERS = ("core", "primary_tower", "secondary_tower", "pou")
CRITICALITY_RANK = {"life_safety": 0, "event_critical": 1, "operations": 2, "participant": 3}


@dataclass
class Site:
    site_id: str
    name: str
    tier: str
    uplink: str
    pos: Point
    mast_height_m: float
    structure: str
    power: str
    criticality: str
    customers: list[str]
    notes: str
    source: str
    children: list["Site"] = field(default_factory=list)

    @property
    def is_tower(self) -> bool:
        return self.tier in ("primary_tower", "secondary_tower")


@dataclass
class Link:
    link_id: str
    a: Site
    b: Site
    role: str
    band_ghz: float
    antenna_a: str
    antenna_b: str
    capacity_mbps: float | None
    status: str
    redundant: bool
    notes: str
    distance_m: float = 0.0
    az_a_deg: float = 0.0
    az_b_deg: float = 0.0
    fresnel_r_m: float = 0.0
    bulge_m: float = 0.0
    clearance_m: float = 0.0
    required_m: float = 0.0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


@dataclass
class Cell:
    cell_id: str
    site: Site
    band: str
    az_deg: float | None
    beamwidth_deg: float
    max_users: int
    cap_down_mbps: float
    cap_up_mbps: float
    user_cap_down_mbps: float
    user_cap_up_mbps: float
    notes: str


def _rows(path: Path, errs: list[str] | None = None) -> list[dict]:
    """Read a CSV, skipping the leading comment block.

    Checks the column count per row. These files are hand-edited, and a missing comma
    silently shifts every later value into the wrong field — which parses fine and then
    lies. Better to refuse it.
    """
    if not path.exists():
        return []
    lines = [ln for ln in path.read_text().splitlines() if not ln.lstrip().startswith("#")]
    out = []
    for n, row in enumerate(csv.DictReader(lines), start=2):
        if not any((v or "").strip() for v in row.values() if isinstance(v, str)):
            continue
        if errs is not None:
            if None in row:
                errs.append(f"{path.name} line {n}: too many columns — check for a stray comma")
                continue
            missing = [k for k, v in row.items() if v is None]
            if missing:
                errs.append(f"{path.name} line {n}: missing columns {missing} — "
                            "every field needs its comma even when empty")
                continue
        out.append(row)
    return out


def _num(row: dict, key: str) -> float | None:
    v = (row.get(key) or "").strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def _str(row: dict, key: str, default: str = "") -> str:
    return (row.get(key) or default).strip()


def load_sites(layout: Layout, coder: Geocoder, path: Path) -> tuple[dict[str, Site], list[str]]:
    sites: dict[str, Site] = {}
    errs: list[str] = []
    for row in _rows(path, errs):
        sid = _str(row, "site_id")
        if not sid:
            continue
        if sid in sites:
            errs.append(f"{sid}: duplicate site_id")
            continue

        pos: Point | None = None
        addr = _str(row, "location_string")
        lat, lon = _num(row, "lat"), _num(row, "lon")
        hour, dist = _num(row, "hour"), _num(row, "dist_ft")

        if addr:
            pos, source = coder.forward(addr), f"address {addr!r}"
            if pos is None:
                errs.append(f"{sid}: could not geocode {addr!r}")
                continue
        elif lat is not None and lon is not None:
            y = math.radians(lat - layout.origin_lat) * 6378137.0
            x = (math.radians(lon - layout.origin_lon) * 6378137.0
                 * math.cos(math.radians(layout.origin_lat)))
            pos, source = Point(x, y), "gps"
        elif hour is not None and dist is not None:
            pos = coder.art_point(int(hour), int(_num(row, "minute") or 0), dist)
            source = "polar"
        else:
            errs.append(f"{sid}: no position — needs location_string, lat/lon, or hour+dist_ft")
            continue

        tier = _str(row, "tier", "pou")
        if tier not in TIERS:
            errs.append(f"{sid}: tier {tier!r} is not one of {TIERS}")

        mast = _num(row, "mast_height_m")
        if mast is None:
            if tier != "core":  # a core is a room, not a mast
                errs.append(f"{sid}: no mast_height_m — links to it cannot be checked")
            mast = 0.0

        sites[sid] = Site(
            site_id=sid,
            name=_str(row, "name") or sid,
            tier=tier,
            uplink=_str(row, "uplink"),
            pos=pos,
            mast_height_m=mast,
            structure=_str(row, "structure"),
            power=_str(row, "power"),
            criticality=_str(row, "criticality", "participant"),
            customers=[c.strip() for c in _str(row, "customers").split(";") if c.strip()],
            notes=_str(row, "notes"),
            source=source,
        )
    return sites, errs


def build_tree(sites: dict[str, Site]) -> list[str]:
    """Wire uplinks into parent/child and reject anything that is not a tree."""
    errs: list[str] = []
    for s in sites.values():
        if not s.uplink:
            if s.tier != "core":
                errs.append(f"{s.site_id}: tier {s.tier} with no uplink — it is fed by nothing")
            continue
        parent = sites.get(s.uplink)
        if parent is None:
            errs.append(f"{s.site_id}: uplink {s.uplink!r} is not a site")
            continue
        if TIERS.index(parent.tier) > TIERS.index(s.tier):
            errs.append(f"{s.site_id} ({s.tier}) is fed by {parent.site_id} ({parent.tier}) "
                        "— that inverts the hierarchy")
        parent.children.append(s)

    # Cycles: walk up from every node and see whether we reach a core.
    for s in sites.values():
        seen, cur = set(), s
        while cur.uplink:
            if cur.site_id in seen:
                errs.append(f"{s.site_id}: uplink chain contains a cycle")
                break
            seen.add(cur.site_id)
            cur = sites.get(cur.uplink)
            if cur is None:
                break
    return errs


def downstream(site: Site) -> list[Site]:
    """Everything that loses service if this site does. The blast radius."""
    out, stack = [], list(site.children)
    while stack:
        s = stack.pop()
        out.append(s)
        stack.extend(s.children)
    return out


def impact(site: Site) -> dict:
    below = downstream(site)
    affected = ([site] if site.tier == "pou" else []) + [s for s in below if s.tier == "pou"]
    customers = [c for s in affected for c in s.customers]
    worst = min((CRITICALITY_RANK.get(s.criticality, 3) for s in affected), default=3)
    by_crit: dict[str, int] = defaultdict(int)
    for s in affected:
        by_crit[s.criticality] += 1
    return {
        "sites_below": len(below),
        "pous_dark": len(affected),
        "customers": customers,
        "worst_criticality": next(k for k, v in CRITICALITY_RANK.items() if v == worst),
        "by_criticality": dict(by_crit),
    }


def bearing_deg(a: Point, b: Point) -> float:
    return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360.0


def load_links(sites: dict[str, Site], path: Path) -> tuple[list[Link], list[str]]:
    links: list[Link] = []
    errs: list[str] = []
    for row in _rows(path, errs):
        lid = _str(row, "link_id")
        if not lid:
            continue
        a, b = sites.get(_str(row, "site_a")), sites.get(_str(row, "site_b"))
        if a is None or b is None:
            errs.append(f"{lid}: references a site not in sites.csv")
            continue
        band = _num(row, "band_ghz") or 5.0

        lk = Link(
            link_id=lid, a=a, b=b,
            role=_str(row, "role", "station"),
            band_ghz=band,
            antenna_a=_str(row, "antenna_a"),
            antenna_b=_str(row, "antenna_b"),
            capacity_mbps=_num(row, "capacity_mbps"),
            status=_str(row, "status", "up"),
            redundant=_str(row, "redundant").lower() in ("y", "yes", "true", "1"),
            notes=_str(row, "notes"),
        )

        d = math.hypot(b.pos.x - a.pos.x, b.pos.y - a.pos.y)
        lk.distance_m = d
        lk.az_a_deg = bearing_deg(a.pos, b.pos)
        lk.az_b_deg = bearing_deg(b.pos, a.pos)

        if d > 1.0:
            lk.fresnel_r_m = 8.657 * math.sqrt((d / 1000.0) / band)
            lk.bulge_m = (d / 2) ** 2 / (2 * K_FACTOR * EARTH_R)
            lk.clearance_m = (a.mast_height_m + b.mast_height_m) / 2.0 - lk.bulge_m
            lk.required_m = FRESNEL_TARGET * lk.fresnel_r_m
            if lk.clearance_m < lk.required_m:
                lk.problems.append(
                    f"{lk.required_m - lk.clearance_m:.1f} m short of {FRESNEL_TARGET:.0%} "
                    f"Fresnel (needs {lk.required_m:.1f} m, has {lk.clearance_m:.1f} m)"
                )
        else:
            lk.problems.append("endpoints are at the same place")
        links.append(lk)
    return links, errs


def load_cells(sites: dict[str, Site], path: Path) -> tuple[list[Cell], list[str]]:
    cells, errs = [], []
    for row in _rows(path, errs):
        cid = _str(row, "cell_id")
        if not cid:
            continue
        site = sites.get(_str(row, "site_id"))
        if site is None:
            errs.append(f"{cid}: site_id {_str(row,'site_id')!r} is not a site")
            continue
        cells.append(Cell(
            cell_id=cid, site=site, band=_str(row, "band", "b48"),
            az_deg=_num(row, "az_deg"),
            beamwidth_deg=_num(row, "beamwidth_deg") or 360.0,
            max_users=int(_num(row, "max_users") or 128),
            cap_down_mbps=_num(row, "cap_down_mbps") or 80.0,
            cap_up_mbps=_num(row, "cap_up_mbps") or 20.0,
            user_cap_down_mbps=_num(row, "user_cap_down_mbps") or 5.0,
            user_cap_up_mbps=_num(row, "user_cap_up_mbps") or 2.0,
            notes=_str(row, "notes"),
        ))
    return cells, errs


def load(year: int = 2026):
    path = ROOT / f"vendor/brc/layout-{year}.json"
    if not path.exists():
        path = ROOT / "vendor/brc/layout.json"
    layout = Layout.load(path)
    coder = Geocoder(layout)
    sites, e1 = load_sites(layout, coder, NET / "sites.csv")
    e2 = build_tree(sites)
    links, e3 = load_links(sites, NET / "links.csv")
    cells, e4 = load_cells(sites, NET / "lte_cells.csv")
    return layout, sites, links, cells, e1 + e2 + e3 + e4


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--fail", metavar="SITE_ID", help="report the blast radius of losing a site")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    layout, sites, links, cells, errs = load(args.year)
    by_tier = defaultdict(list)
    for s in sites.values():
        by_tier[s.tier].append(s)

    if not args.fail:
        print(f"{len(sites)} sites   {len(links)} links   {len(cells)} LTE cells")
        print("  " + "  ".join(f"{t}={len(by_tier[t])}" for t in TIERS))

        placeholders = [s for s in sites.values() if s.site_id.startswith("EXAMPLE-")]
        if placeholders:
            print(f"\n  {len(placeholders)} placeholder rows still present — "
                  "replace with real sites")
        if errs:
            print("\nerrors:")
            for e in errs:
                print(f"  {e}")

    if args.fail:
        s = sites.get(args.fail)
        if s is None:
            raise SystemExit(f"no such site: {args.fail}")
        imp = impact(s)
        print(f"\n=== if {s.name} ({s.site_id}, {s.tier}) drops")
        print(f"  {imp['sites_below']} sites below it, {imp['pous_dark']} points of use dark")
        print(f"  worst criticality affected: {imp['worst_criticality']}")
        for k, v in sorted(imp["by_criticality"].items(),
                           key=lambda kv: CRITICALITY_RANK.get(kv[0], 3)):
            print(f"    {k:16} {v}")
        if imp["customers"]:
            print("  customers offline:")
            for c in imp["customers"]:
                print(f"    - {c}")
        return 0

    if sites:
        print("\nsites, by tier")
        for tier in TIERS:
            for s in sorted(by_tier[tier], key=lambda s: s.pos.r):
                imp = impact(s)
                tail = (f"  -> {imp['pous_dark']} POU dark ({imp['worst_criticality']})"
                        if imp["pous_dark"] else "")
                print(f"  {s.tier:16} {s.site_id:18} {s.mast_height_m:5.1f} m  "
                      f"{s.pos.r:6.0f} m from the Man{tail}")

    if links:
        print("\nlinks")
        for lk in sorted(links, key=lambda l: -l.distance_m):
            print(f"  {'ok ' if lk.ok else '!! '}{lk.link_id:16} {lk.role:12} "
                  f"{lk.a.site_id} -> {lk.b.site_id:18} {lk.distance_m/1000:5.2f} km  "
                  f"{lk.band_ghz:>4.0f} GHz  az {lk.az_a_deg:5.1f}/{lk.az_b_deg:5.1f}  "
                  f"F1 {lk.fresnel_r_m:4.1f} m")
            for p in lk.problems:
                print(f"       {p}")

    if cells:
        total = sum(c.max_users for c in cells)
        print(f"\nLTE: {len(cells)} cells on "
              f"{len({c.site.site_id for c in cells})} towers, "
              f"{total} simultaneous device slots, "
              f"{sum(c.cap_down_mbps for c in cells):.0f} Mbps aggregate down")

    # Single points of failure worth knowing about before the event, not during it.
    spof = []
    for s in sites.values():
        if s.tier == "pou":
            continue
        imp = impact(s)
        has_alt = any(lk.redundant for lk in links if lk.b.site_id == s.site_id)
        if imp["pous_dark"] > 0 and not has_alt:
            spof.append((imp["worst_criticality"], -imp["pous_dark"], s, imp))
    if spof:
        print("\nsingle points of failure (no redundant uplink), worst first")
        for _, _, s, imp in sorted(spof, key=lambda t: (CRITICALITY_RANK[t[0]], t[1])):
            print(f"  {s.site_id:18} {imp['pous_dark']:3} POU  {imp['worst_criticality']}")

    bad = [lk for lk in links if not lk.ok]
    if bad:
        print(f"\n{len(bad)} link(s) will not close as specified. Raise a mast or shorten the hop.")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({
            "frame": "local ENU metres, origin at the Golden Spike, +X east, +Y north",
            "sites": [{
                "site_id": s.site_id, "name": s.name, "tier": s.tier, "uplink": s.uplink,
                "x": round(s.pos.x, 2), "y": round(s.pos.y, 2),
                "mast_height_m": s.mast_height_m, "structure": s.structure,
                "power": s.power, "criticality": s.criticality, "customers": s.customers,
                "impact": impact(s),
            } for s in sites.values()],
            "links": [{
                "link_id": lk.link_id, "a": lk.a.site_id, "b": lk.b.site_id, "role": lk.role,
                "band_ghz": lk.band_ghz, "antenna_a": lk.antenna_a, "antenna_b": lk.antenna_b,
                "distance_m": round(lk.distance_m, 1),
                "az_a_deg": round(lk.az_a_deg, 2), "az_b_deg": round(lk.az_b_deg, 2),
                "fresnel_r_m": round(lk.fresnel_r_m, 2), "capacity_mbps": lk.capacity_mbps,
                "status": lk.status, "redundant": lk.redundant, "healthy": lk.ok,
            } for lk in links],
            "lte_cells": [{
                "cell_id": c.cell_id, "site_id": c.site.site_id, "band": c.band,
                "x": round(c.site.pos.x, 2), "y": round(c.site.pos.y, 2),
                "az_deg": c.az_deg, "beamwidth_deg": c.beamwidth_deg,
                "max_users": c.max_users,
                "cap_down_mbps": c.cap_down_mbps, "cap_up_mbps": c.cap_up_mbps,
                "user_cap_down_mbps": c.user_cap_down_mbps,
                "user_cap_up_mbps": c.user_cap_up_mbps,
            } for c in cells],
        }, indent=2))
        print(f"\nwrote {args.json}")

    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
