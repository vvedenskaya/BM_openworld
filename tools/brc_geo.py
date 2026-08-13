"""Black Rock City geocoding, in a local metric frame.

Ports the forward geocoder from iBurn's BlackRockCityPlanner (MIT) to Python so it
can run inside the Unreal editor without shelling out to Node.

The city is polar. Every address is an angle on a clock face plus a distance from
the Golden Spike, so the whole thing is trigonometry once the layout is loaded:

    theta = layout.bearing + (hour + minute/60) * 30 degrees, clockwise from north
    r     = the named ring's distance, in feet from the Golden Spike

Work is done in a local ENU frame anchored on the Golden Spike: +X east, +Y north,
metres. Over a 5 km city the flat-earth error is well under a metre, and every
downstream system gets to use plain metres instead of degrees. `to_latlon` exists
for validating against published coordinates, not for general use.

Accuracy, measured against iBurn's own published coordinates for all 1,415
addressed camps in the 2024 archive (`test_brc_geo.py`): 100% parsed, median
disagreement 1.07 m, 94% within 5 m. The residual sits entirely on plaza and
portal addresses, which name an area or a road rather than a point — a camp
addressed "9:00 G Plaza @ 3:30" is somewhere on a 200 ft rim, and "6:00 Portal"
is somewhere along a road. Those resolve to the rim point and the segment
midpoint respectively, which disagrees with iBurn by ~25 m and ~55 m. Chasing
that further would be matching another implementation's approximation rather
than the ground truth, so it is left as a known tolerance: treat plaza and
portal fixes as accurate to roughly one camp width.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

FEET_PER_METRE = 3.280839895
EARTH_RADIUS_M = 6378137.0

# Ring streets are addressed by their initial in most strings ("D & 3:45") but by
# name in some ("Esplanade & 3:00"), and the names change every year with the theme.
LETTER_RE = re.compile(r"^[A-La-l]$")
TIME_RE = re.compile(r"\b(\d{1,2}):(\d{2})\b")


@dataclass(frozen=True)
class Point:
    """A position in the local ENU frame, metres from the Golden Spike."""

    x: float
    y: float

    @property
    def r(self) -> float:
        return math.hypot(self.x, self.y)


class Layout:
    """The published survey for one year."""

    def __init__(self, data: dict):
        self.raw = data
        lon, lat = data["center"]["geometry"]["coordinates"]
        self.origin_lat = lat
        self.origin_lon = lon
        self.bearing = float(data["bearing"])
        self.fence_ft = float(data["fence_distance"])
        self.road_width_ft = float(data.get("road_width", 30))

        # ref -> feet, keyed by both the letter and the lowercased full name so
        # "D", "d", "Dick" and "esplanade" all resolve.
        self.rings: dict[str, float] = {}
        self.ring_order: list[tuple[str, str, float]] = []
        for c in data["cStreets"]:
            ft = float(c["distance"])
            ref = str(c["ref"]).lower()
            name = str(c.get("name", "")).lower()
            self.rings[ref] = ft
            if name:
                self.rings[name] = ft
            self.ring_order.append((ref, c.get("name", ref), ft))

        cc = data.get("center_camp", {})
        self.center_camp_ft = float(cc.get("distance", 2999))
        self.center_camp_plaza_ft = float(cc.get("cafe_plaza_radius", 320))

        self.plazas = data.get("plazas", [])
        self.portals = data.get("portals", [])

    @classmethod
    def load(cls, path: str | Path) -> "Layout":
        return cls(json.loads(Path(path).read_text()))

    def ring_ft(self, token: str) -> float | None:
        return self.rings.get(token.strip().lower())

    # -- core projection -------------------------------------------------

    def polar(self, hour: float, minute: float, distance_ft: float) -> Point:
        """Clock time and a radius in feet to a local ENU point in metres."""
        deg = self.bearing + (hour + minute / 60.0) * 30.0
        rad = math.radians(deg)
        r_m = distance_ft / FEET_PER_METRE
        return Point(r_m * math.sin(rad), r_m * math.cos(rad))

    def to_latlon(self, p: Point) -> tuple[float, float]:
        """Local ENU metres back to WGS84. For validation against published data."""
        lat = self.origin_lat + math.degrees(p.y / EARTH_RADIUS_M)
        lon = self.origin_lon + math.degrees(
            p.x / (EARTH_RADIUS_M * math.cos(math.radians(self.origin_lat)))
        )
        return lat, lon


def _parse_time(token: str) -> tuple[int, int] | None:
    m = TIME_RE.search(token)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


class Geocoder:
    """Forward geocoding for playa addresses.

    Every form below was observed in real API data; the counts are from the 2024
    camp list (1,415 camps carrying an address):

        777  "D & 3:45"                letter ring, then time
        464  "3:45 & D"                the same, reversed
         70  "7:30 B Plaza @ 3:00"     a position on a plaza's own perimeter
         57  "Esplanade & 3:00"        ring addressed by name
         18  "Center Camp Plaza @ 5:00"
         10  "9:00 Portal None None"   the trailing junk is in the source data
          8  "3:00 Portal & C"
          8  "Esplanade & 6:00 Portal"
          2  "Airport Road None None"
    """

    def __init__(self, layout: Layout):
        self.layout = layout
        # Addresses that are names rather than coordinates. Positions are taken
        # from the layout where it knows them and are otherwise approximated;
        # each one is rare enough that a metre of error is irrelevant.
        self.named: dict[str, Point] = {
            "airport road": layout.polar(5, 0, layout.fence_ft * 0.62),
            "center camp plaza": layout.polar(6, 0, layout.center_camp_ft),
            "the man": Point(0.0, 0.0),
        }

    # -- public ----------------------------------------------------------

    def forward(self, location_string: str) -> Point | None:
        """Parse a playa address. Returns None when it cannot be resolved."""
        if not location_string:
            return None

        # Real strings arrive with a trailing "None None" where the source system
        # stringified two empty fields. iBurn strips it too.
        s = location_string.replace(" None None", "").strip()
        if not s:
            return None

        low = s.lower()

        if low in self.named:
            return self.named[low]
        # Portals are short roads, not points, so they are checked before the
        # generic intersection handling — "Esplanade & 4:30 Portal" names a
        # portal, not the Esplanade.
        if "portal" in low:
            return self._portal(s)
        if "plaza" in low and "@" in low:
            return self._plaza(s)
        if "&" in s:
            p = self._intersection(s)
            if p is not None:
                return p
            # "10:00 & 10:00 B Plaza" states the clock twice, bare and again inside
            # the plaza name, so neither side of the & is a ring street. Fall through
            # to the plaza form rather than giving up. Tried second so that addresses
            # which do resolve as intersections keep their existing answer.
            if "plaza" in low:
                return self._plaza(s if "@" in s else s + " @ 12:00")
            return None
        if "@" in s:
            # "5:30 @ B" — the same intersection with a different separator.
            return self._intersection(s.replace("@", "&"))
        if "plaza" in low:
            return self._plaza(s + " @ 12:00")
        return self.named.get(low)

    def art_point(self, hour: int, minute: int, distance_ft: float) -> Point:
        """Art carries polar coordinates directly rather than a street address."""
        return self.layout.polar(hour, minute, distance_ft)

    # -- forms -----------------------------------------------------------

    def _intersection(self, s: str) -> Point | None:
        left, _, right = s.partition("&")
        left, right = left.strip(), right.strip()

        for a, b in ((left, right), (right, left)):
            # `a` is the ring, `b` is the clock time.
            ft = self.layout.ring_ft(a)
            if ft is None and LETTER_RE.match(a):
                ft = self.layout.ring_ft(a.lower())
            if ft is None:
                continue
            t = _parse_time(b)
            if t is None:
                continue
            hour, minute = t
            if "portal" in b.lower():
                # A portal is a widened opening on the ring at that time; the
                # address still resolves to the ring/time intersection.
                pass
            return self.layout.polar(hour, minute, ft)

        # "3:00 Portal & C" — portal named on the left, ring on the right.
        t = _parse_time(left) or _parse_time(right)
        if t is not None:
            ring_token = right if _parse_time(left) else left
            ft = self.layout.ring_ft(re.sub(r"portal", "", ring_token, flags=re.I).strip())
            if ft is not None:
                return self.layout.polar(t[0], t[1], ft)
        return None

    def _portal(self, s: str) -> Point | None:
        """A portal address, e.g. "6:00 Portal" or "Esplanade & 7:30 Portal".

        A portal is the short radial road joining the Esplanade to the plaza on
        B street, fanning out as it goes. An address on one is a position along
        a road rather than a point, so this returns the midpoint of that segment
        and callers that care should treat it as having a radial tolerance of
        about half the Esplanade-to-B gap.
        """
        t = _parse_time(s)
        if t is None:
            return None
        inner = self.layout.ring_ft("esplanade")
        outer = None
        for p in self.layout.portals:
            if str(p.get("time")) == f"{t[0]}:{t[1]:02d}":
                outer = self.layout.ring_ft(str(p.get("distance")))
                break
        if outer is None:
            outer = self.layout.ring_ft("b")
        if inner is None or outer is None:
            return None
        return self.layout.polar(t[0], t[1], (inner + outer) / 2.0)

    def _plaza(self, s: str) -> Point | None:
        """"7:30 B Plaza @ 3:00" — a point on a plaza's perimeter.

        The plaza sits at a clock time on a ring street; the time after the `@`
        is a bearing on the plaza's own clock, using the same city convention.
        """
        head, _, tail = s.partition("@")
        head, tail = head.strip(), tail.strip()
        at = _parse_time(tail)

        low = head.lower()
        if low.startswith("center camp"):
            centre = self.layout.polar(6, 0, self.layout.center_camp_ft)
            radius_ft = self.layout.center_camp_plaza_ft
        else:
            t = _parse_time(head)
            if t is None:
                return None
            ring_token = TIME_RE.sub("", head)
            ring_token = re.sub(r"plaza|portal|&", "", ring_token, flags=re.I).strip()
            ft = self.layout.ring_ft(ring_token)
            radius_ft = 100.0
            if ft is None:
                # "9:00 Portal" and friends: no ring named, fall back to the
                # portal ring recorded in the layout.
                portal_ring = None
                for p in self.layout.portals:
                    if str(p.get("time")) == f"{t[0]}:{t[1]:02d}":
                        portal_ring = p.get("distance")
                        break
                ft = self.layout.ring_ft(str(portal_ring)) if portal_ring else None
                if ft is None:
                    return None
            centre = self.layout.polar(t[0], t[1], ft)

        if at is None:
            return centre
        offset = self.layout.polar(at[0], at[1], radius_ft)
        return Point(centre.x + offset.x, centre.y + offset.y)


__all__ = ["Layout", "Geocoder", "Point", "FEET_PER_METRE"]
