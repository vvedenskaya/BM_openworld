# Black Rock City: the data we can build a world out of

Everything here was confirmed against a primary source or against working client code.
Anything I could not verify is marked **[unverified]**.

## 1. The Burning Man Public API

**Base:** `https://api.burningman.org/api/`
**Auth:** header `X-API-Key: <key>` (not a query parameter — the legacy
`playaevents.burningman.org/api/0.2/...` API used `?api_key=` and is superseded).
**Key request:** <https://api.burningman.org/> · **Docs and terms:** <https://innovate.burningman.org/>

Three endpoints, each returning a flat JSON array:

```
GET https://api.burningman.org/api/camp?year=2026
GET https://api.burningman.org/api/art?year=2026
GET https://api.burningman.org/api/event?year=2026
```

Confirmed from iBurn's `fetch_and_geocode.js`, which is the reference client and is in
active use. Scale, from recent years: roughly 1,400 camps, 400 art installations and
**3,000–4,000 events** [unverified for 2026 — count on fetch].

### Field shapes

`camp` — identity and a **playa address string, not coordinates**:

```
uid  name  year  url  contact_email  hometown  description
location_string          e.g. "7:30 & E"  ·  "Esplanade & 3:00"  ·  "5:45 Plaza"
location { string, frontage, intersection, intersection_type, dimensions,
           gps_latitude, gps_longitude }     ← gps_* are NOT populated; you fill them
images[]
```

The `gps_latitude` / `gps_longitude` keys exist on `location` but the API leaves them
empty for camps. iBurn's pipeline geocodes `location_string` locally and writes them back.
Note the real-world wart their code handles: strings arrive with a trailing `" None None"`
that must be stripped before parsing.

`art` — **already carries real GPS**:

```
uid  name  year  url  artist  hometown  description  category  program
donation_link  guided_tours  self_guided_tour_map
location { gps_latitude, gps_longitude, hour, minute, distance, category }
location_string   images[{ thumbnail_url, gallery_ref }]
```

`art` is the richer record and the only one with survey-grade positions, because
installations are individually placed rather than assigned a street address.

`event` — **this is a quest log and nobody has treated it as one**:

```
uid  title  description  print_description  event_type { id, label, abbr }
year  slug  url  all_day
hosted_by_camp     → camp uid      ← resolves to a place, via the camp geocode
located_at_art     → art uid       ← resolves to a place, via real GPS
other_location  check_location  contact
occurrence_set [ { start_time, end_time } ]    ← ISO timestamps, often several per event
```

Every event is a titled, described, timed thing happening at a resolvable location, written
by a human who meant it. Thousands of them, spread across nine days. That is the single most
valuable object in this entire project and it is discussed properly in §5.

### Rate limits and pagination

Not documented publicly [unverified]. iBurn does one unpaginated GET per resource per sync
and gets the full array back, so treat it as: fetch whole, cache to disk, never call it from
the game at runtime.

## 2. The legal and ethical constraints — read before you write any code

From the [Terms of Service](https://innovate.burningman.org/terms-of-service-for-burning-man-apis-and-datasets/)
and the [APIs page](https://innovate.burningman.org/apis-page/). These are hard dates, not
guidance, and two of them fall inside our build window.

**2026 schedule:**

| | Released to developers | May be shown to users |
|---|---|---|
| Camp location fields | Aug 9, 2026 (passed) | **Aug 23, 2026, 12:00 am PDT** |
| Art location fields | Aug 9, 2026 (passed) | **Aug 30, 2026, 12:00 am PDT** (gates open) |

Until those moments, location data is contractually **Confidential Information**. Today is
Aug 12, 2026 — so if anything ships or is demoed publicly before Aug 23, it cannot contain
real camp positions, and before Aug 30 it cannot contain real art positions.

Three engineering consequences, all cheap now and expensive later:

1. **An embargo switch, from the first commit.** One flag that governs whether the build
   bakes real positions or scrambled ones. iBurn already models the answer: their
   `mock_locations.js` takes the *previous* year's location strings and geocodes them against
   the *current* year's layout, which gives you a statistically honest city with no
   confidential data in it. Build that first and develop against it.
2. **Never commit location data.** Raw API responses go in a gitignored cache directory. A
   pre-commit check should fail on `gps_latitude` appearing in a tracked file.
3. **Strip PII.** The camp and art records include `contact_email` and `hometown` for real
   named people. None of that belongs in a shipped game under any flag. Whitelist the fields
   you carry — name, description, dimensions, category — rather than blacklisting.

There is also a question the TOS does not answer, and you should answer it before launch:
the terms contemplate "an application for use by participants". A commercial open-world game
built on participants' descriptions of their own camps is a different thing, and the polite
and probably necessary move is to mail `innovate@burningman.org` and ask. Burning Man Project
is famously protective of its marks and of decommodification. Sprint 1 has a ticket for it.

## 3. The city geometry — 5 KB of JSON is the entire street plan

Black Rock City is the only city on earth whose complete survey fits in a file you can read
in one sitting, because it is rebuilt from that file every year. iBurn maintains it:

- Layout files: `iBurn-Data/data/<year>/layouts/layout.json` — vendored at `vendor/brc/layout.json` (2025)
- Generator + geocoder: <https://github.com/iBurnApp/BlackRockCityPlanner> (Node, MIT)

### What the layout says (2025 values)

```
center       40.786958, -119.202994     the Golden Spike — the Man's survey point
bearing      45                         the 12:00 axis points northeast
fence_distance  8337 ft                 trash fence pentagon
road_width   30 ft                      50 ft on K, 40 ft on Esplanade and E, 20 ft on the half-hours
```

Concentric ring streets, radius in **feet from the Man**, alphabetical, renamed every year to
the theme (2025 was science-fiction authors):

| | Esplanade | A | B | C | D | E | F | G | H | I | J | K |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ft | 2500 | 2940 | 3220 | 3500 | 3780 | 4060 | 4540 | 4825 | 5100 | 5380 | 5560 | 5755 |
| m | 762 | 896 | 981 | 1067 | 1152 | 1237 | 1384 | 1471 | 1554 | 1640 | 1695 | 1754 |

Radial streets on the clock face: the whole hours and half hours from **2:00 round through
6:00 to 10:00**, plus quarter-hour streets that only exist in the outer band from F to K
(34 radials in total). The arc is 240° — the city is a horseshoe open toward deep playa, so
that the Man is visible from every street.

Also in the file: five **portals** (3:00, 4:30, 6:00, 7:30, 9:00 at B), ten **plazas** (200 ft
diameter at B and G, plus the 400 ft Man Plaza), **Center Camp** at 2,999 ft down the 6:00
axis with a 320 ft café plaza, the **entrance road** and a **DMZ** band at 5,340 ft between
10:45 and 11:15.

### Derived scale — this is a well-sized open world

Computed from the layout, not estimated:

| | |
|---|---|
| Trash fence pentagon | **15.4 km²**, 2,987 m per side |
| Dense built city (the 240° annulus, Esplanade→K) | **5.2 km²** |
| Open playa inside the Esplanade | 1.8 km² |
| Depth of camping from Esplanade to K | 992 m |
| Ring spacing | 85 m typical; 134 m Esplanade→A, 146 m E→F (the two big lanes) |
| World extent needed in engine | ~5.1 km across → 510,000 uu. Fine for World Partition |

For calibration against `PROMPT.md`'s own numbers: GTA III and Vice City shipped 2–3 km² of
land; GTA V has ~48 km². We have 5.2 km² of *dense* city inside 15.4 km² of traversable
ground. That is Vice City density on a Just Cause footprint, and the empty part is the point
rather than filler — deep playa is where the art is.

### Geocoding a playa address

The forward geocode is trivial maths once you have the layout, and iBurn's `forward.js`
is the reference implementation. Port it to Python (we need it inside the UE editor) rather
than shelling out to Node.

```
hour:minute  →  θ = bearing + (hour + minute/60) × 30°     (clock, so 30° per hour)
street ref   →  r = layout.cStreets[ref].distance          (feet from the Golden Spike)
```

The forms that appear in real `location_string` values, all of which must parse:
`"7:30 & E"`, `"E & 7:30"`, `"Esplanade & 3:00"`, `"5:45 Plaza"`, `"9 O'Clock Plaza"`,
`"3:00 Portal"`, `"Rod's Road"`, `"Center Camp Plaza"`, plus free-text one-offs that need a
hardcoded lookup table — iBurn's `prepare.js` carries exactly such a table, which tells you
the long tail is real.

**Work in a local ENU frame, not in lat/lon.** Anchor the origin on the Golden Spike, +X east,
+Y north, and convert once at the boundary. A 5 km world is small enough that the flat-earth
error is under a metre, and every downstream system gets to use plain metres.

### 2026 specifics — all confirmed

**The full 2026 survey is published and vendored**, which is better than the layout file this
section originally anticipated. `vendor/brc/gis-2026/` holds the GeoJSON export from the
mapping operation that actually builds the city — street centrelines and outlines, plazas,
city blocks, the trash fence, the DMZ, portable toilets, gate road, and 60 named points of
interest. Source: [burningmantech/innovate-GIS-data](https://github.com/burningmantech/innovate-GIS-data),
public, no key. `tools/make_layout.py` derives `vendor/brc/layout-2026.json` from it.

**Golden Spike: `40.783242, -119.207871`** (published Apr 16). That is **583 m southwest of
the 2025 spike** — a much larger move than 2024→2025, which was 93 m. Independently, a
least-squares fit of all twelve ring streets in the GIS puts the centre at
`40.783248, -119.207884`, **1.28 m** from the published value, so the two agree.

The survey is a machine export, not a redrawing: the ring streets fit circles to a **3.8 cm**
residual and all twelve share a centre to **1.6 cm**.

**2026 ring radii, in feet** — measured from the survey, with the change from 2025:

| | Esp | A | B | C | D | E | F | G | H | I | J | K |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026 | 2500 | 2935 | 3215 | 3495 | 3775 | 4060 | 4545 | 4825 | 5105 | 5385 | 5565 | 5755 |
| vs 2025 | — | −5 | −5 | −5 | −5 | — | +5 | — | +5 | +5 | +5 | — |

**2026 street names** (theme: Axis Mundi — notional centres of the world), from the
[BRC Plan](https://burningman.org/black-rock-city/black-rock-city-2026/2026-black-rock-city-plan/)
and the [Journal](https://journal.burningman.org/2026/04/black-rock-city/building-brc/streets-of-brc-2026/):

> A **Ararat** · B **Bodhi** · C **Ceiba** · D **Delphi** · E **Eternal** · F **Fulcrum** ·
> G **Great Oak** · H **Heiau** · I **Iroko** · J **Jiba** · K **Kundalini**

Note: at least one third-party map publishes **Chomolungma** for C. Both official sources say
**Ceiba**. Take the official ones.

**What changed in the city plan for 2026, confirmed against the survey:**

- **Two new B plazas, at 2:00 and 10:00**, on the large-scale-sound avenues. They are *not*
  standard: 267 ft and 266 ft across against the usual 200 ft, and their centres sit at 2:05
  and 9:55 rather than on the hour. Twelve plazas total.
- **J is missing between 2:00–2:30 and 9:30–10:00.** J runs only 2:30→9:30, which is how the
  plan's "double-wide blocks between I–K" is actually built: the ring is omitted, giving a
  combined I-to-K block in those two wedges. The prose is ambiguous about whether this means
  width or depth; the survey settles it.
- **Trash fence at 8,284 ft** (mean of the five pentagon corners, one of which sits exactly at
  12:00), against 8,337 ft in the 2025 layout file.
- **A second music zone, DMZ2**, at 6,750 ft @ 2:00, alongside the original DMZ at
  5,600–6,300 ft between roughly 10:37 and 11:07.
- Center Camp Plaza is 520 ft across, centred 2,997 ft down the 6:00 axis.
- Esplanade is broken between 5:35 and 6:25 for Center Camp; A through I run the full 2:00–10:00.

**Landmarks come free.** The 60 CPN points include the Man, the Temple, Center Camp, Playa
Info, Artery, Media Mecca, Ranger HQ and the Berlin/Tokyo stations, three ESD stations, four
Arctica outlets, the DMV, Recycle Camp, Yellow Bike Project, Hell Station, Greeters, Gate
Actual, Box Office, Will Call, Census, the airport and Walk-In Camp — each with a real
position. That is most of S2-5's placement list, surveyed.

**Verification that does not depend on iBurn.** Art records carry both polar coordinates and
GPS. Pushing the API's own polar values through our survey-derived frame lands **1.9 m median,
7.2 m max** from the API's own GPS across all 315 pieces — an end-to-end check of the origin,
the bearing and the projection.

Event dates: **August 30 – September 7, 2026**. Theme: **Axis Mundi**, authored by Stuart
Mangrum — "interconnectedness, shared social realities, and our ties to the natural world".
For a game whose entire map is a radial grid around a single vertical figure, the theme *is*
the level design.

Event: **August 30 – September 7, 2026**. Theme: **Axis Mundi** — "interconnectedness,
shared social realities, and our ties to the natural world", authored by Stuart Mangrum.
A world axis, a cosmic tree, a celestial column at the centre of everything. For a game whose
entire map is a radial grid around a single vertical figure, that is an unreasonably good
piece of luck: the theme *is* the level design.

## 4. Everything else that is published

From <https://innovate.burningman.org/datasets-page/>:

| Dataset | Released | What it gives us |
|---|---|---|
| JSON archive of camps, art, events **2015–2025** | March 1 | Eleven years of ground truth. Training and validation data, and a legitimate embargo-free development corpus |
| BRC Plan + Golden Spike | ~April 16 | The authoritative 2026 layout and street names |
| **GIS mapping data** | ~July 6 | Shapefiles/GeoJSON — the real survey, not a reconstruction |
| Art Discovery Audio Guide | Aug 7 | Narration about individual pieces. Diegetic audio, ready-made |
| Public camp map PDF + geocoded GeoJSON | Aug 24 | iBurn's Ballinger and Brodsky geocode the PDF to GeoJSON each year |

And from aaabench's own `docs/sources/mapdata.md`, all keyless, all applicable to the real
Black Rock Desert:

- **USGS 3DEP lidar** (anonymous S3 `usgs-lidar-public`) — the actual playa surface. It is
  flat to within centimetres over kilometres, and *that specific flatness* is a look you
  cannot fake with noise.
- **NAIP aerial** via Microsoft Planetary Computer's anonymous token — real playa ground
  texture, including the tracks and scars left by previous years.
- **Terrarium elevation tiles** — the surrounding Selenite and Granite ranges, which are the
  entire horizon and therefore most of every screenshot.

The mountains matter more than they sound. On the playa there is nothing to look at between
you and them, so the ring of ranges *is* the skybox, and getting their silhouette right from
real elevation data is probably the highest-leverage single piece of environment work in the
project.

## 5. What the data actually unlocks, in game terms

This is the part worth arguing about, so here is the argument.

**The events endpoint is a hand-authored quest log with a few thousand entries.** Every one
has a title someone wrote, a description someone wrote, a start and end time, and a host that
resolves to a position on the map. No open-world game has ever shipped with a schedule of
real, timed, located, human-written activities at that density, because generating them
convincingly is exactly the thing generators cannot do — and here they arrive for free, with
the voice intact. The design consequence: the game does not need invented missions. It needs
a *clock*, a *map*, and a reason to choose between two things happening at once on opposite
sides of a 5 km city. That is the loop, and it is the real loop of the real event.

**The camp list is a city of 1,400 authored places.** Names, descriptions, dimensions and
frontage. Enough to drive procedural signage where every sign says something real, enough to
size every parcel correctly, and enough that district character emerges from the data instead
of from a palette you picked.

**The art list is the deep playa.** 400 pieces with real coordinates and artist statements,
scattered across the open ground inside the fence. It is the exploration content, it is
pre-placed, and it comes with descriptions detailed enough to drive massing.

**The archive is the answer key.** Eleven years of it. You can validate the generator against
a real year, and you can measure the thing aaabench can only assert — whether the world the
agent built matches the world that existed.

What the data does *not* give you, and what therefore has to be designed: the people, the
dust, the light, the sound, the bikes, the art cars, and the week's arc from an empty grid on
Sunday to a burning effigy on Saturday. That is the actual creative work, and it is where the
sprintboard puts its weight.
