# PROGRESS

The running log. Append as you go; never delete. The open-problems list may only shrink when
a problem is actually fixed — a diagnosis is the most expensive thing in this file, because a
later session cannot re-derive it, only rediscover it at full cost.

---

## 2026-08-13 — data spine stood up

**Decisions settled** (D1 both-sequenced, D2 personal-now/public-after-Aug-30, D3 social sim).
See the decision table in `SPRINTBOARD.md`. The embargo gate was cut: the TOS releases location
data to developers on Aug 9 and only restricts showing it to users, so a private build is
unrestricted, and both embargo dates have passed by the time this goes public.

**Built**

- `tools/brc_geo.py` — the iBurn forward geocoder ported to Python, working in a local ENU
  frame anchored on the Golden Spike (+X east, +Y north, metres). Handles all eleven address
  forms observed in real data.
- `tools/test_brc_geo.py` — validation against iBurn's own published coordinates.
- `tools/bm_fetch.py` — API client. `X-API-Key` header, cache-first, writes complete raw
  responses to the gitignored `data/raw/<year>/`.
- `tools/plot_city.py` — the top-down proof render.
- `.venv` with matplotlib, numpy, shapely. Note `MPLCONFIGDIR=/tmp/mpl` is needed or matplotlib
  rebuilds its font cache on every run and costs 20 s.

**Verified**

Geocoder against all 1,415 addressed camps in the 2024 archive:

```
parsed          1415  (100.0%)
median error    1.07 m
p95 error      22.69 m
max error      54.53 m
within 5 m      94.0%
```

Proof render at `build/city-2024.png` — 1,415 camps placed, 0 unplaced, 328 art installations.
Instantly recognisable as Black Rock City. **Sprint 1's exit gate passes on real data.**

**Data on disk**

2024 camp/art/event pulled from the iBurn-Data mirror (`data/archive/`): 1,433 camps,
333 art, 4,469 events carrying 8,786 timed occurrences across 19 event types. 2025 was not
mirrored at the path tried; the official 2015–2025 JSON archive still needs pulling (S1-2).

**Findings worth keeping**

- `camp.landmark` is populated on **1,431 of 1,433** camps and is a human-written description
  of what the camp physically looks like: *"Large Dark Sparkle banner, lit at night"*,
  *"Parklet w/ green grass and rad waste burn barrel"*, *"Neon 'Gong Wrong' sign"*. This is a
  per-camp set-dressing brief written by the people who built the camp. It was not in the
  schema I expected and it is probably the single most valuable field in the whole API for
  Sprint 4.
- `camp.location.exact_location` gives frontage side and orientation — *"Mid-block facing man"*
  (422), *"Mid-block facing mountain"* (368), *"Corner - facing man & 2:00"* (151). That
  resolves which side of the block a parcel sits on and which way it faces, which is exactly
  the ambiguity S2-4 would otherwise have had to guess.
- `camp.location.dimensions` is exact in feet (`"100 x 100"` is the modal parcel).
- Ring radii are stable year to year: 2024 vs 2025 differ only at G (4820→4825) and
  K (5740→5755). The Golden Spike moves more than the streets do — 2024 was
  −119.204101, 2025 −119.202994, about 93 m apart.
- Art carries polar coordinates (`hour`, `minute`, `distance`) *and* real GPS on 328/333.
  Camps carry neither and must be geocoded from `location_string`.

**Open problems**

1. Plaza and portal addresses resolve to a point where the real address names an area or a
   road. Plaza fixes disagree with iBurn by ~25 m, portals by ~55 m; 165 camps are affected
   (88 plaza + 77 portal). Not chased further because iBurn's own value is also an
   approximation — but if camps visibly collide near plazas in Sprint 2, this is the cause.
2. 2026 layout not yet authored (S1-3). Everything currently runs on 2024/2025 layouts.
3. The 2015–2025 official JSON archive is not downloaded (S1-2); only the 2024 mirror is.
4. Camp parcels in the proof render are centred on the intersection point and therefore
   overlap along a block. Real frontage packing is S2-4 and is not done.
5. Nothing has touched Unreal yet. All of Sprint 0 is outstanding.

---

## 2026-08-13 — harness forked, network layer added

**Harness (S0-3, done).** `bin/`, `.claude/skills/`, the upstream handbook (`docs/harness/`),
`ue_qa.py` and the project skeleton copied in and retargeted to `Playa/`. The engine path now
auto-detects the newest installed UE and honours `UE_ROOT` instead of hardcoding 5.8. All
seven scripts parse; `run-agent.sh` fails cleanly with a useful message and no leaked lock
when no engine is present.

Caught in the fork: upstream's checked-in `project/.mcp.json` points at port **8000** while
`run-agent.sh` defaults `MCP_PORT` to **8123**, so the agent and the runner would have been
watching different ports. Standardised on 8000 — the editor's own default, which needs no ini
key — after confirming both ports are free on this machine. If 8000 is ever taken, three
places must change together: Editor Preferences, `Playa/.mcp.json`, and `MCP_PORT`.

**Network layer (SN-1, done).** A new workstream, at the operator's request: the real backhaul
network as a layer of the world. `data/network/sites.csv` and `links.csv` take positions in any
of three forms (playa address, GPS, or polar), resolve them through the same geocoder into the
city frame, and `tools/network.py` computes path length, both azimuths, first Fresnel radius
and earth-curvature bulge, then flags links whose mast heights do not clear 60% of F1.
`plot_city.py --network` overlays sites, coverage wedges and backhaul.

This is worth more than a visualisation. It gives the player a *role*, which the social-sim
frame otherwise lacks — being on shift when a link drops — and the fail states fall out of
physics the tool already computes rather than being invented.

**Open problems (carried forward, plus new)**

6. `data/network/*.csv` still contains three placeholder rows I invented to demonstrate the
   format. They must be replaced with real sites; `network.py` warns while they remain.
7. Live telemetry is unresolved — needs to know which system holds the data (UISP, LibreNMS,
   Zabbix, Meraki). Static schema works meanwhile and the fields would not change.

**Next**

`PROMPT.md` — the demand, rewritten for Black Rock City. It is now the only thing blocking an
agent run, since the harness is ready and Sprint 0's remainder is machine setup.

---

## 2026-08-13 — secrets hardened, `PROMPT.md` written

**Secrets (S0-8, done).** The API key arrived in `keys.env.example` — the tracked template,
and not the file `bm_fetch.py` reads, so it was both exposed-by-default and inert. Moved to
`keys.env`, mode 600; the template is blank again and now also carries the UISP fields.
`.gitignore` rewritten to deny `*.env`, `.env.*`, `*.key` and `*.pem` and re-allow
`*.env.example` by name — deny-then-allow, so the next secret file anyone adds is ignored
without having to remember to list it. Verified in a scratch repo rather than by reading the
patterns. Nothing had been committed: the repo had no history at all at that point.

The key has **not been spent yet** — no 2026 fetch has run. Everything to date is on the 2024
archive mirror.

**`PROMPT.md` (S0-9, done).** The demand, rewritten. Roughly half of upstream's brief is
subject-independent craft and is kept close to its original wording — the tells, the asset bar,
reference discipline, validate-the-generator-before-you-build, generate-sparingly, use-the-real-
mechanism, every-decision-is-yours, subagent contracts, the working loop, and `PROGRESS.md` is
sacred. Everything whose *content* assumed a coastal crime city is replaced.

The structural change that matters: upstream's agent invents a city and is graded on whether the
invention coheres. Ours has an answer key, so the brief now opens by saying so — "this city is
not yours to invent" — and pushes that consequence through the whole document. Validation
invariants become concrete and checkable (no camp outside the fence, ring radii match the layout
in feet, the Man visible from every street in the arc). Camp dressing is directed at
`camp.landmark` and `camp.description` rather than at a palette. Crowd behaviour is directed at
the events schedule, which already knows where people are going.

Sections rewritten from scratch because the subject inverts them:

- **Scope** — the compass rose, the 240° arc, real radii, and *why* the arc is open.
- **The causal chain** — placement policy, sound ordinance, Esplanade frontage value, plaza
  gravity, access lanes, wind and dust, and the fact that it is all struck in September. Replaces
  upstream's deep-water → port → rail → money reasoning.
- **Asset variety** — inverted. The palette here is genuinely narrow (the same hexayurts,
  containers, carports and scaffold everywhere) and variety must come from decoration, wear,
  tension, sag, repair and dust. Building variety by adding structure types would be exactly
  wrong, which is the opposite of upstream's advice.
- **Occlusion** — called out as an architectural constraint. A flat plain with a 5 km sightline
  gives the renderer nothing to cull, so distance handling and instancing are the architecture
  rather than a later optimisation pass.
- **Bounce light** — the playa is a huge bright near-white reflector, so shade is filled from
  *below*. Opposite of the urban-canyon case upstream describes.
- **"The world is not only people"** — upstream says fill it with birds and plants. Here that is
  a defect. The ambient-motion budget is wind on fabric, dust devils, fire, aircraft, and sky.
- **Required content** — no crime arc, no wanted system, no economy. Events-as-quest-log, the
  nine-day clock, gifting as the primary verb, self-reliance as pressure rather than fail state,
  the network-team shift as the spine, and the *What Where When* as the interface metaphor.

Also written: `docs/INDEX.md`, the reading map `PROMPT.md` points at. It flags which inherited
harness documents are city-biased (`world-inventory.md`, `game-content.md`) so the agent
translates them instead of following them.

**Open problems (carried forward)**

1–7 unchanged. Plus:

8. `PROMPT.md` is unexercised. Every claim in it about what the harness provides is inherited
   from upstream's environment, not verified against this machine — no editor has booted yet, so
   the tool names, the 85 skills and `capabilities.md` are all still assertions.
9. A blocked `git init` left a partial `.git/` that git does not recognise as a repository. A
   real `git init` will complete it; nothing is lost.

**Next**

Sprint 0's remainder is machine setup (Xcode/Metal toolchain, UE install, VibeUE compile) and
is the long pole. UISP exporter for SN-7 is specified but deliberately not started.

---

## 2026-08-13 — real 2026 data (S1-1 done)

First fetch against the live API. `data/raw/2026/`:

```
camp    1,190      art  333      event  2,615  (5,281 timed occurrences)
```

**The whole pipeline ran on real 2026 data on the first attempt.** `build/city-2026.png` —
1,184 addressed camps placed, 0 unplaced, 315 art. Recognisably Black Rock City.

**Resolution rates, measured not assumed**

| | |
|---|---|
| Camps with an address | 1,184 of 1,190 (6 carry none at all) |
| Addresses that geocode | **1,184 / 1,184 — 100%** |
| Art carrying real GPS | **333 / 333 — 100%** |
| Art outside the trash fence | 0 |
| Events resolving to a place | 2,613 / 2,615 — 2,456 via `hosted_by_camp`, 62 via `located_at_art`, 95 via `other_location` text |

That last row is the one that matters: **99.9% of events resolve to a position on our map.**
The events-as-quest-log premise in `PROMPT.md` is no longer an assumption.

**Fixed**

`brc_geo.py` failed 4 camps on a form not present in the 2024 archive:
`"10:00 & 10:00 B Plaza"` — the clock stated twice, bare and again inside the plaza name, so
neither side of the `&` is a ring street and the intersection form cannot resolve it. Added as
a *fallback* after `_intersection` returns None rather than by reordering the checks, so
addresses that already resolved keep their previous answer. Confirmed: the 2024 validation is
byte-identical (median 1.07 m, p95 22.69 m, max 54.53 m, 94.0% within 5 m). 2026 now 100%.

`plot_city.py` silently fell back to the 2025 layout while its caption claimed
`layout-2026.json`, so the render asserted a provenance it did not have. It now warns on stderr
and stamps the fallback on the image. Also taught it to prefer `data/raw/<year>/` over the
archive mirror, since the live cache and the archive have different layouts on disk.

**Findings worth keeping**

- **2026 is much smaller than 2024 in the data, and it is probably not smaller in reality.**
  1,190 camps vs 1,433, and 2,615 events vs 4,469 — events are down 41%. Gates open Aug 30 and
  the public camp map is not published until Aug 24, so listings are still landing. **Re-fetch
  weekly until the event**, and do not treat today's counts as final when sizing anything.
- Art is fully surveyed for 2026: every one of the 333 pieces carries real GPS, which was not
  true of the 2024 mirror (328/333). Deep playa needs no geocoding at all.
- 5,281 occurrences across 2,615 events — events recur, so the world clock has roughly twice as
  many scheduled moments as there are event records.

**Open problems (carried forward)**

1–9 unchanged except: #1 (plaza/portal tolerance) is unchanged and still the residual; the 4
new failures were a distinct parsing bug and are fixed.

10. ~~The 2026 layout is missing.~~ **Fixed below.**

---

## 2026-08-13 — the real 2026 survey (S1-3 done)

Went looking for the 2026 BRC Plan to hand-author a layout file and found something better:
**Burning Man publishes the actual GIS export from the operation that surveys the city.**
[burningmantech/innovate-GIS-data](https://github.com/burningmantech/innovate-GIS-data),
public, no key. 2026 is complete. Vendored to `vendor/brc/gis-2026/`: street centrelines and
outlines, city blocks, plazas, trash fence, DMZ, gate road, toilets, and 60 named CPN points.

So `tools/make_layout.py` **derives** `vendor/brc/layout-2026.json` instead of anyone typing
it. Re-runnable when the GIS updates.

**It is a machine survey, and it proves it.** Fitting each of the twelve ring streets
independently: worst circle residual **3.8 cm**, and all twelve share a centre to **1.6 cm**.
That is not a redrawing of a plan, it is the measured city.

**Three independent things agree on the origin**, which is the check worth having:

| | |
|---|---|
| Published Golden Spike (innovate.burningman.org, Apr 16) | `40.783242, -119.207871` |
| Least-squares centre of all 12 ring streets in the GIS | `40.783248, -119.207884` |
| Distance between them | **1.28 m** |

And an end-to-end check that touches nothing of iBurn's: art records carry *both* polar
coordinates and GPS, so pushing the API's own polar values through our survey-derived frame
and comparing to the API's own GPS gives **median 1.9 m, p95 3.8 m, max 7.2 m** across all 315
pieces. Origin, bearing and projection are all confirmed.

**The Golden Spike moved 583 m southwest** from 2025. That is six times the 2024→2025 move, and
it means every absolute coordinate we had been rendering was wrong by more than the width of
the city's camping depth. Relative geometry was fine, which is exactly why this would have
survived a casual look and broken the moment real GPS or terrain was involved.

**2026 street names** (theme Axis Mundi): Ararat, Bodhi, Ceiba, Delphi, Eternal, Fulcrum,
Great Oak, Heiau, Iroko, Jiba, Kundalini. Note a third-party map publishes *Chomolungma* for C;
both official sources say **Ceiba**, so the third party is wrong. Checked because the two
disagreed rather than because anything looked off — worth keeping as a habit.

**Real changes to the 2026 city, confirmed against the survey rather than inferred from prose**

- **Two new B plazas at 2:00 and 10:00**, on the large-scale-sound avenues. Non-standard: 267
  and 266 ft across against the usual 200, and centred at 2:05 and 9:55 rather than on the
  hour. Twelve plazas now.
- **J runs only 2:30→9:30.** The plan's "double-wide blocks between 2:00–2:30 and 9:30–10:00
  between I–K" is built by *omitting the J ring* in those wedges, giving a combined I-to-K
  block. The prose does not say whether it means width or depth; the geometry does.
- Fence at **8,284 ft** (mean of five pentagon corners, one exactly at 12:00) vs 8,337 in the
  2025 file. Ring radii shifted ±5 ft on seven of twelve rings.
- **A second music zone, DMZ2**, at 6,750 ft @ 2:00.
- 50 landmarks with real positions — the Man, Temple, Center Camp, Playa Info, Artery, Media
  Mecca, Ranger HQ plus Berlin and Tokyo, three ESD stations, four Arctica outlets, the DMV,
  Recycle Camp, Yellow Bike Project, Hell Station, Greeters, Gate Actual, Box Office, Will
  Call, Census, the airport, Walk-In Camp. **That is most of S2-5's placement list, surveyed.**

`build/city-2026.png` re-rendered on the real layout: 1,184 camps, 0 unplaced, correct street
names, correct fence. All 1,184 addresses still geocode.

**Open problems**

1–9 as before (minus 10, resolved). Plus:

11. `make_layout.py` snaps ring radii to the nearest 5 ft and plaza distances to the nearest
    ring within 30 ft. Both match how the city is actually laid out, but they are *my*
    assumptions about the survey rather than the survey's own statement. If anything ever
    looks 5 ft off, look here first.
12. `city_blocks.geojson` (1.5 MB) is vendored but unused. It is the authoritative parcel
    geometry and should drive S2-4 instead of packing camps along a street by frontage — that
    would replace an inference with a measurement.
13. `street_outlines.geojson` is likewise unused and is the real road *surface* polygons,
    which S2-3 should build from rather than extruding splines by width.

---

## 2026-08-13 — the network layer, rebuilt on the real architecture

The network team's 2026 morning training deck landed, and it invalidated the shape of the
schema I had guessed at. Worth recording precisely what was wrong, because the correction
is the interesting part.

**What I had:** a flat list of sites with a `type` column — `major_tower`, `secondary_tower`,
`repeater`, `ap`, `client` — and links between them. A graph with labels.

**What is true:** a four-tier hierarchy where the tier *is* the severity model.

- **Cores** are the only places traffic can gateway to the public internet. They aggregate
  ISP handoffs and cross-city links and host DNS, DHCP and app servers. Three of them: NOC,
  BIZ, and a smaller one at ESD MRS dedicated to BRC 911 and the Bearcom voice radio system.
- **Primary towers** are colocated with a core and distribute out.
- **Secondary towers** are fed by primaries and re-send to points of use too far to reach a
  primary directly. Named: Tower 3, Tower 9, Airport, Box, HEAT.
- **Points of use** are where users are: station radio, switch, and the access points.

The correction that matters most: **towers do not emit participant wifi.** My schema had `ap`
as a site type, which put access points on masts. They belong to points of use. Roughly 200
structures, 300+ hand-installed devices, 10,000 user devices.

**Why this changes the design and not just the CSV.** The tiers are a tree, and the deck
grades outage severity by position in that tree — "large blast radius" for a core, "only
those points of use it serves" for a secondary. Add real customers on the leaves and the
stakes of any fault become *computable*. `network.py --fail TWR-9` now answers "what goes
dark" with a list of real places and a worst-criticality, not a number. That is a quest
generator that no designer has to write, and it is the strongest argument yet for this layer
existing at all.

The stake above it is also not invented: *"We are BRC's lifeline, with many of our services
required by the event's permit with the BLM in order for this event to occur."*

**Private LTE is new for 2026 and is a genuinely separate layer**, not another link type. It
behaves oppositely to backhaul at every point: wide-area vs aimed, mobile vs fixed, device vs
structure, congestion-limited vs geometry-limited. 6 cells on 5 towers, Band 48, 128
simultaneous users per cell hard (the 129th is turned away), ~80/20 Mbps shared, ~5/2 per
user enforced, under 300 SIMs — about 200 staff and under 100 on generators and battery
telemetry. Coverage in most outdoor locations including outside the trash fence, and none
inside a metal container, which is by design because containers make excellent points of use
and devices inside one hand off to wifi and free the cell.

Two things fell out of that which I would not have invented and would not want to lose:

- The 128-user cap is week-shaped for free. Cells saturate wherever the city is dense, so the
  load pattern is the shape of the event rather than a difficulty curve.
- Generators are on LTE telemetry, so a generator reports that it is dying over a network
  that its own death will degrade — and the point of use it powers may be a clinic. That loop
  is real, and it connects the network layer to the power layer without contrivance.

**Shipped**

- `data/network/sites.csv` rebuilt: `tier`, `uplink`, `criticality`, `customers`.
- `data/network/lte_cells.csv` — new, the six cells and their limits.
- `data/network/links.csv` — added `role` and `redundant`.
- `tools/network.py` rebuilt: tree construction with cycle and inversion detection,
  `downstream()` / `impact()`, `--fail SITE`, single-points-of-failure report worst-first,
  LTE cells, and JSON export carrying per-site impact. Fresnel and curvature math unchanged.
- `docs/03-network-layer.md` rewritten as design rather than summary — eleven ideas, each
  traceable to something in the deck.
- `docs/04-tower-reference.md` — new, the photography brief.
- Sprintboard Sprint N expanded from 7 tickets to 12.

**Caught by the placeholders.** My own example rows had a column off-by-one: a missing comma
put `18` in `dist_ft` instead of `mast_height_m`, and shifted `customers` into `criticality`.
It parsed cleanly and reported confident nonsense. `_rows()` now refuses any row whose column
count does not match the header, because these files are hand-edited and this failure mode is
silent. That is the whole argument for placeholder rows that are obviously fake but
structurally real.

**Open problems** — 11–13 as before. Plus:

14. Everything in Sprint N past SN-2 is blocked on real site data. The model is only as good
    as the topology, and right now the topology is four fake rows.
15. `impact()` assumes a strict tree — one uplink per site. The deck says secondary towers
    "receive service from one or more primary towers", so real redundancy is a DAG, not a
    tree. The `redundant` flag on links is a stopgap that records the fact without modelling
    it. When real data arrives and a site genuinely has two uplinks, blast radius has to
    become "what has no remaining path to a core", which is a different and correct
    computation. Do not paper over this with a second `uplink2` column.

---

## 2026-08-13 (later) — first commit, and something to actually look at

**Caught a PII problem in the last second before it became permanent.** Staging everything
for the initial commit, a scan of the staged tree turned up **1,952 real email addresses** in
`data/archive/2024-*.json`. That data is *published* by Burning Man, so it felt safe, but two
things make committing it a mistake: this repo goes public after Aug 30, and git history is
permanent — a later `rm` does not remove it, only a history rewrite does. The archive is one
command to re-download, so versioning it bought nothing and risked everything.

`data/archive/` is now ignored alongside `data/raw/`. The initial commit went in clean: 192
files, zero email addresses in the staged tree, verified rather than assumed. The lesson is
that the *only* cheap moment to get this right is before the first commit, and this project
happened to still be at that moment. It will not be again.

**S1-6 done properly rather than deferred.** `tools/export_web.py` runs the field whitelist
at the boundary where data leaves the machine. Not at ingest — that forces a re-fetch every
time we want a field back. Not at render — by then the PII is in the artifact. The export
drops `contact_email`, `hometown`, `contact`, `url`, `donation_link` and `images`, then
*asserts* the output is clean and refuses to write if anything survives. It also redacts
addresses participants typed into their own free-text descriptions, which a field whitelist
by definition cannot catch.

**S1-11, new: the city browser.** The answer to "is there anything I can poke around in yet".
`./bin/serve-web.sh` → localhost:8765.

- Pan/zoom map drawn from `layout-2026.json` in the same ENU frame as everything else.
- 1,184 camps, 315 art, 2,615 events / 5,281 occurrences, searchable.
- Click anything for detail, including every event hosted there.
- A scrubber across the nine days that lights up whatever is happening at that moment —
  which is the first real look at S6-1's claim that the events endpoint can be a quest log.
- Network overlay, disabled until real site data exists rather than showing placeholders.

Export is 1.9 MB. Six camps and eighteen art pieces still fail to place; 97 events resolve to
no position because their host is neither a camp nor an art piece.

**Verification, and its limit.** The JS projection is a hand port of `Layout.polar`, which is
exactly the kind of duplication that rots silently — a map that is wrong by a constant offset
looks completely fine. So it is cross-checked numerically against the Python over seven
positions and agrees to 0.53 µm. The render path was also executed under Node against a
recording canvas stub over the real dataset: no runtime errors, and the draw-call counts
cross-check (50 landmarks × 2 frames = 102 `fillText`).

What that does *not* prove is that it looks right. Headless Chromium is blocked by the
sandbox, so nobody has actually looked at a pixel of it yet.

**Open problems** — 11–15 as before. Plus:

16. The web projection is duplicated logic. It is tested now, but the right fix eventually is
    to emit the derived geometry from Python into the export and have the JS draw rather than
    compute. Two implementations of one projection is a standing liability.
17. Nobody has visually confirmed the browser renders correctly. Logic is verified; appearance
    is not.
18. 97 events have no resolvable position, and 6 camps / 18 art still do not place. Small, but
    S1-8's validator should name every one of them rather than counting them.

---

## 2026-08-13 (evening) — WebGL 3D city on the laptop that cannot run Unreal

The Intel Mac cannot run UE 5.8. Rather than wait on hardware, the existing 2D
browser is now a 3D city in the same ENU frame, served the same way
(`./bin/serve-web.sh` → localhost:8765). Three.js r160 is vendored under
`web/vendor/` so this works on playa with no CDN.

What you should see from the spawn at 7:30 & Esplanade: the Man ahead, a
horseshoe of camp boxes with real frontage×depth (1,174 of 1,184 camps had
dimensions in the API), ring and radial streets as ground ribbons, art as
cyan pillars scaled from heights mentioned in their descriptions, and dust
fog. Scrub the week and the sun moves; night makes art and live events glow.
Amber dots are whatever is happening at that moment.

Walk with WASD, orbit with drag, click a camp, R for overhead.

This is a blockout, not a game. Shade structures are boxes, the Man is three
primitives, there is no dust devil and no bike. It is the thing that can run
on this machine and be shared as a URL later, and it is built from the same
data the Unreal world will use when there is a machine that can hold it.
