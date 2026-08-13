"""Render Black Rock City from our own pipeline, top down.

The Sprint 1 exit gate: if this image is not instantly recognisable as Black Rock
City, the data spine is wrong and no amount of engine work will save it. Nothing
here touches Unreal — it is the cheapest possible check that the layout, the
geocoder and the API records agree with each other.

    python3 tools/plot_city.py --year 2024 --out build/city-2024.png
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from brc_geo import FEET_PER_METRE, Geocoder, Layout  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

INK = "#e8e2d4"
DUST = "#0f0d0a"
STREET = "#6f6857"
CAMP = "#c9a227"
ART = "#4aa3c7"
MAN = "#e05a3a"
NET = "#7fd67f"
LINK_OK = "#5fbf5f"
LINK_BAD = "#d4553f"


def load_records(resource: str, year: int) -> list[dict]:
    """Prefer the live fetch cache over the archive mirror — the two have different
    layouts on disk and only the archive is committed."""
    for path in (
        ROOT / f"data/raw/{year}/{resource}.json",
        ROOT / f"data/archive/{year}-{resource}.json",
    ):
        if path.exists():
            return json.loads(path.read_text())
    raise SystemExit(
        f"No {resource} data for {year}. Fetch it:\n"
        f"    .venv/bin/python tools/bm_fetch.py --year {year}"
    )


def ring_arc(ax, layout, ft, from_h=2.0, to_h=10.0, **kw):
    pts = [layout.polar(from_h + i * (to_h - from_h) / 240.0, 0, ft) for i in range(241)]
    ax.plot([p.x for p in pts], [p.y for p in pts], **kw)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--layout", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--network", action="store_true", help="overlay network sites and backhaul")
    args = ap.parse_args()

    layout_path = args.layout or ROOT / f"vendor/brc/layout-{args.year}.json"
    layout_is_fallback = not layout_path.exists()
    if layout_is_fallback:
        layout_path = ROOT / "vendor/brc/layout.json"
        print(
            f"warning: no layout for {args.year}; falling back to {layout_path.name}. "
            "Street names and any moved ring are wrong.",
            file=sys.stderr,
        )
    layout = Layout.load(layout_path)
    coder = Geocoder(layout)

    camps = load_records("camp", args.year)
    art = load_records("art", args.year)

    fig, ax = plt.subplots(figsize=(13, 13), facecolor=DUST)
    ax.set_facecolor(DUST)

    # Trash fence: a pentagon, drawn from the layout's fence distance.
    fence_m = layout.fence_ft / FEET_PER_METRE
    verts = []
    for i in range(5):
        a = math.radians(layout.bearing + i * 72)
        verts.append((fence_m * math.sin(a), fence_m * math.cos(a)))
    ax.add_patch(Polygon(verts, closed=True, fill=False, ec=STREET, lw=1.2, ls=(0, (6, 5))))

    # Ring streets. Only the short ref goes on the map — the outer rings are 55 ft
    # apart and full names collide; they get a caption instead.
    for ref, name, ft in layout.ring_order:
        hero = ref in ("esplanade", "k")
        ring_arc(ax, layout, ft, color=INK if hero else STREET, lw=1.6 if hero else 0.9, zorder=2)
        p = layout.polar(10.28, 0, ft)
        ax.text(
            p.x, p.y,
            "Esp" if ref == "esplanade" else ref.upper(),
            color=STREET, fontsize=7, ha="center", va="center", fontfamily="monospace",
        )

    # Radial streets, whole and half hours.
    esp = layout.ring_ft("esplanade")
    k = layout.ring_ft("k")
    for i in range(17):
        h = 2.0 + i * 0.5
        inner = 0 if abs(h - 6.0) < 1e-6 else esp
        a, b = layout.polar(h, 0, inner), layout.polar(h, 0, k)
        ax.plot([a.x, b.x], [a.y, b.y], color=STREET, lw=1.0 if h == int(h) else 0.6, zorder=2)
        if h == int(h):
            lab = layout.polar(h, 0, k + 260)
            ax.text(lab.x, lab.y, f"{int(h)}:00", color=STREET, fontsize=7, ha="center", va="center")

    # Camps, drawn at their real footprint from `location.dimensions`.
    placed = failed = 0
    for c in camps:
        s = (c.get("location_string") or "").replace(" None None", "").strip()
        if not s:
            continue
        p = coder.forward(s)
        if p is None:
            failed += 1
            continue
        placed += 1
        dims = (c.get("location") or {}).get("dimensions") or "50 x 50"
        try:
            w_ft, d_ft = (float(v.strip()) for v in dims.lower().split("x")[:2])
        except ValueError:
            w_ft = d_ft = 50.0
        w, d = w_ft / FEET_PER_METRE, d_ft / FEET_PER_METRE
        # Orient the parcel to the radial it sits on.
        ang = math.degrees(math.atan2(p.x, p.y))
        ax.add_patch(
            Rectangle(
                (p.x - w / 2, p.y - d / 2),
                w,
                d,
                angle=-ang,
                rotation_point="center",
                facecolor=CAMP,
                edgecolor="none",
                alpha=0.55,
                zorder=3,
            )
        )

    # Art, which carries polar coordinates directly.
    art_n = 0
    for a in art:
        loc = a.get("location") or {}
        if loc.get("hour") is None or loc.get("distance") is None:
            continue
        p = coder.art_point(int(loc["hour"]), int(loc.get("minute") or 0), float(loc["distance"]))
        ax.plot(p.x, p.y, marker="o", ms=2.6, color=ART, zorder=4)
        art_n += 1

    # The Man, the Temple and Center Camp.
    ax.plot(0, 0, marker="*", ms=17, color=MAN, zorder=6)
    cc = layout.polar(6, 0, layout.center_camp_ft)
    ax.add_patch(
        Circle((cc.x, cc.y), layout.center_camp_plaza_ft / FEET_PER_METRE,
               fill=False, ec=INK, lw=1.2, zorder=5)
    )

    # Network layer: backhaul links first so the site markers sit on top.
    net_note = ""
    if args.network:
        import network as netmod

        _, sites, links, _ = netmod.load(args.year)
        for lk in links:
            ax.plot(
                [lk.a.pos.x, lk.b.pos.x],
                [lk.a.pos.y, lk.b.pos.y],
                color=LINK_OK if lk.ok and lk.status == "up" else LINK_BAD,
                lw=1.1,
                ls="-" if lk.status == "up" else (0, (4, 3)),
                alpha=0.9,
                zorder=7,
            )
        for s in sites:
            # Sector APs get their coverage arc drawn; towers get a mast marker sized
            # by height, because on flat ground height is the whole story.
            if s.az_deg is not None and s.range_m:
                ax.add_patch(
                    Wedge(
                        (s.pos.x, s.pos.y), s.range_m,
                        90 - s.az_deg - (s.beamwidth_deg or 90) / 2,
                        90 - s.az_deg + (s.beamwidth_deg or 90) / 2,
                        facecolor=NET, alpha=0.16, edgecolor="none", zorder=6,
                    )
                )
            major = s.type in ("major_tower", "secondary_tower")
            ax.plot(
                s.pos.x, s.pos.y,
                marker="^" if major else "s",
                ms=6 + s.mast_height_m * 0.35 if major else 4,
                color=NET, mec=DUST, mew=0.6, zorder=8,
            )
            ax.text(
                s.pos.x, s.pos.y + 90, s.site_id,
                color=NET, fontsize=6, ha="center", va="bottom", fontfamily="monospace", zorder=8,
            )
        unhealthy = sum(1 for lk in links if not lk.ok)
        net_note = (
            f" · {len(sites)} network sites, {len(links)} links"
            + (f", {unhealthy} not closing" if unhealthy else "")
        )

    ax.set_aspect("equal")
    lim = fence_m * 1.04
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.axis("off")

    ax.text(
        -lim * 0.97, lim * 0.93,
        f"BLACK ROCK CITY {args.year}",
        color=INK, fontsize=20, fontfamily="monospace", va="top",
    )
    ax.text(
        -lim * 0.97, lim * 0.845,
        f"{placed:,} camps placed · {art_n} art installations · "
        f"{layout.fence_ft:,.0f} ft to fence{net_note}\n"
        f"rendered from {layout_path.name} + the public API, via tools/brc_geo.py"
        + ("  ⚠ layout is a fallback, street names not 2026" if layout_is_fallback else ""),
        color=STREET, fontsize=8.5, fontfamily="monospace", va="top",
    )

    names = "   ".join(
        f"{ref.upper()} {name}" for ref, name, _ in layout.ring_order if ref != "esplanade"
    )
    ax.text(
        -lim * 0.97, -lim * 0.95,
        f"ring streets   {names}",
        color=STREET, fontsize=7, fontfamily="monospace", va="bottom",
    )

    out = args.out or ROOT / "build" / f"city-{args.year}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=145, facecolor=DUST, bbox_inches="tight", pad_inches=0.3)
    print(f"{placed:,} camps placed, {failed} unplaced, {art_n} art -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
