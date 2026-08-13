# Playa — sprintboard

An open-world game of Black Rock City 2026, built by an agent driving Unreal Engine through
the [aaabench](https://github.com/ukanwat/aaabench) harness, with the Burning Man Public API
as ground truth.

Background reading: [the harness taken apart](docs/01-aaabench-teardown.md) ·
[the data](docs/02-brc-data.md)

## How to read this

Work is sized in **sessions**, where one session is a single unattended agent run of a few
hours — the unit `bin/run-agent.sh` actually produces. Sprints are outcome-shaped, not
time-boxed: a sprint is done when its exit gate passes, and the gate is always something you
can *look at*, because the whole method of the harness is that screenshots are the unit of
truth.

Every ticket has a **done-when** that a stranger could check. "Improve the lighting" is not a
ticket. "Five time-of-day states captured from the same six camera positions, and a stranger
can name the hour from each frame" is.

Status legend: `TODO` · `WIP` · `BLOCKED` · `DONE`

---

## Sprint −1 · Decisions — settled 2026-08-13

| # | Decision | Answer | Consequence |
|---|---|---|---|
| **D1** | Benchmark, game, or both-sequenced? | **Both, sequenced.** A clean unassisted stretch first, then gloves off. The goal is the game. | Keep a contamination log only for the first stretch. After that, act as technical director. |
| **D2** | Does this ship publicly, and when? | **Personal project now; public after Aug 30 2026.** No self-imposed limits during development. | **No embargo gate.** The TOS releases location data to developers on Aug 9 and only restricts showing it to *users*; a private local build is unrestricted, and both embargoes have lifted by the time it goes public. |
| **D3** | Survival sim, social sim, or wanderer? | **Social sim.** | The events schedule *is* the game. Water/heat/dust are texture, not fail states. Gifting is the primary verb. Sprint 6 leads with S6-1. |
| **D4** | Have you asked Burning Man Project? | Open — S1-9. | Low cost, high latency. Worth sending before the public release, not before development. |
| **D5** | Your machine, or something shippable? | Open. | Revisit at Sprint 3 when the first real perf numbers exist. |

Field selection moved from ingest to **export**: raw API responses are kept complete and
unmodified in the gitignored cache, and the whitelist runs only when producing a public
build. Nothing is limited while building; going public is a flag rather than a refactor.

---

## Sprint 0 · Make the machine run

**Goal:** an agent, unattended, drives a live Unreal editor, makes a visible change, takes its
own screenshot, and you can read the PNG. Nothing about Burning Man yet.

**Exit gate:** `bin/health.sh` exits 0, and `/tmp/ue_qa/` contains a screenshot of something
the agent placed while you were not watching.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S0-1 | **Prereqs on the Mac.** Pin Xcode to the version UE 5.8 documents (*not* the latest), `xcodebuild -runFirstLaunch`, then `-downloadComponent MetalToolchain` (~705 MB). | `xcrun -sdk macosx metal --version` prints a version. This is the non-obvious blocker; UE cannot boot without it. | 0.5 |
| S0-2 | **Install UE 5.8** via Epic Launcher: Core, macOS target, Templates and Feature Packs, MetaHuman Core Data. Skip Android/iOS/Linux/tvOS, Engine Source, debug symbols. | Editor opens a blank project by hand. | 0.5 |
| S0-3 | **Fork the harness.** Copy `bin/`, `tools/`, `docs/`, `project/` out of `vendor/aaabench/`. Delete `docs/media/`. Retarget `UE_ROOT`, `MCP_PORT`, project path. | `./bin/run-agent.sh` boots the editor and polls the right port. | 0.5 |
| S0-4 | **Project skeleton** → `Playa/Playa.uproject`. Run `setup-capabilities.sh`: plugins, renderer features, Python libs (`shapely`, `numpy`, `pyproj`, `trimesh`, `networkx`). | Editor auto-starts MCP; `curl` on the endpoint returns **405**. | 0.5 |
| S0-5 | **VibeUE.** Clone into `Playa/Plugins/`, compile against the project target with `Engine/Build/BatchFiles/Mac/Build.sh` — *not* `RunUAT BuildPlugin`, which defaults to x64 on Apple Silicon and dies on a PCH mismatch. | `ListSkills` over MCP returns the toolsets. Never leave an uncompiled C++ plugin in `Plugins/` — the editor quits with "Incompatible or missing module". | 1 |
| S0-6 | **Prove the sensor.** Agent spawns a primitive, captures the viewport, `ue_qa.py decode`, reads the PNG back. | You can see the cube in a file the agent made. | 0.5 |
| S0-7 | **Unattended loop.** `supervise.sh` + `health.sh` + `restart-agent.sh` wired. Kill the editor mid-session on purpose. | It comes back by itself, and health reports *turns taken*, not merely processes alive. | 1 |
| S0-8 | **Secrets and ignores.** `keys.env` (gitignored) carries `BMORG_API_KEY`. `.gitignore` denies `*.env` wholesale and re-allows only `*.env.example`, so a new secret file is ignored by default rather than tracked by default. | **Done** — verified in a scratch repo: `keys.env` and `.env.local` ignored, `keys.env.example` tracked and blank. Key is on disk, mode 600, and unused so far. | ✔ |
| S0-9 | **Write our own `PROMPT.md`** — the demand, rewritten for Black Rock City. Keep the harness's subject-independent craft (the tells, the asset bar, reference discipline, validate-the-generator, subagents, `PROGRESS.md` is sacred); replace every section whose *content* assumed a coastal crime city. | **Done** — `PROMPT.md`, plus `docs/INDEX.md` as the reading map it points at. | ✔ |

---

## Sprint 1 · The data spine

**Goal:** the real city, as validated data, in a local metric frame, with the embargo handled.
This is the sprint that makes the project different from everything else, and it needs no
Unreal at all — it can run while Sprint 0 is still fighting Xcode.

**Exit gate:** a matplotlib top-down of Black Rock City rendered purely from our own pipeline,
with every camp placed, that a burner would recognise instantly.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S1-1 | **API client** `tools/bm_fetch.py`. Three endpoints, `X-API-Key` header, writes raw JSON to `data/raw/<year>/` with a fetch timestamp. Cache-first; never called at runtime. | **Done** — 2026 on disk: 1,190 camps, 333 art, 2,615 events (5,281 occurrences). Re-fetch weekly; listings are still landing before gates open. | ✔ |
| S1-2 | **Pull the archive.** The 2015–2025 JSON archive from the datasets page. Embargo-free, eleven years deep, and our validation corpus. | `data/archive/<year>/` populated. | 0.5 |
| S1-3 | **The 2026 layout.** Better than planned: the *official GIS survey* is published, so the layout is **derived** rather than authored. `tools/make_layout.py` reads `vendor/brc/gis-2026/` and emits `vendor/brc/layout-2026.json`. | **Done** — rings fit circles to 3.8 cm, centre agrees with the published Golden Spike to 1.28 m, and the API's own art polar-vs-GPS round-trips at 1.9 m median through our frame. Real street names, 12 plazas, 5 portals, 50 landmarks. | ✔ |
| S1-4 | **Port the geocoder to Python.** `tools/brc_geo.py` — forward (address → local XY) and reverse. Handle `"7:30 & E"`, `"Esplanade & 3:00"`, `"5:45 Plaza"`, `"9 O'Clock Plaza"`, portals, named roads, the trailing `" None None"`, and a hardcoded table for the long tail. Origin on the Golden Spike, +X east, +Y north, metres. | Round-trips iBurn's own test fixtures. **≥98%** of 2025 archive camps geocode; every failure is listed by name. | 2 |
| S1-5 | ~~Embargo switch~~ — **cut by D2.** Development is unrestricted; the 2024 archive covers the case where fresh data is unavailable. | — | — |
| S1-6 | **Export-time field whitelist.** Whitelist at the boundary where data leaves the machine, not at ingest (which would force a re-fetch every time we want a new field) and not at render (by which point the PII is already in the artifact). | **Done** — `tools/export_web.py`. Drops `contact_email`, `hometown`, `contact`, `url`, `donation_link`, `images`; then *asserts* the result is clean and redacts addresses that participants wrote into free-text descriptions, refusing to write if any survive. A whitelist is only as good as its last edit, so it is checked rather than trusted. | ✔ |
| S1-7 | **Leak guard.** `data/raw/` gitignored so raw responses are never committed — and `data/archive/` too: the *published* archive still carries 1,952 real email addresses in the 2024 files alone, and git history cannot be un-published. | **Done** — verified against the staged tree before the initial commit, which is the only moment this is cheap to get right. | ✔ |
| S1-8 | **Validate the city as data, before any geometry exists.** No camp outside the trash fence · no camp inside the Esplanade · no two frontages overlapping · every parcel touches a street · every event resolves to a host that resolves to a position · every art piece inside the fence. | A validation report with counts, and every violation named. This is `PROMPT.md`'s "a generator you don't validate is a generator you don't have", applied before it costs anything. | 1.5 |
| S1-9 | **Ask Burning Man Project** (D4). Mail `innovate@burningman.org` describing the project honestly. | A reply, or a logged send date. Do it early; it has latency and no cost. | 0.25 |
| S1-10 | **Top-down proof render.** Matplotlib: fence, rings, radials, plazas, Center Camp, every camp parcel, every art piece, the Man. | **Done** — `build/city-2026.png`, 1,184 camps placed / 0 unplaced / 315 art, on real 2026 data. Sprint 1's exit gate passes. | ✔ |
| S1-11 | **The city browser** — something to poke around in while the engine is blocked. Pan/zoom map from the same layout and the same frame as the rest of the pipeline, search across camps/art/events, click for detail, and a scrubber across the nine days that lights up whatever is happening at that moment. | **Done** — `./bin/serve-web.sh`, then localhost:8765. The JS projection is cross-checked against `brc_geo.Layout.polar` to 0.53 µm; if those two ever drift the map lies silently, so it is a test rather than a comment. | ✔ |

---

## Sprint 2 · The playa and the plan

**Goal:** the whole map exists in the engine as grey boxes at true scale. `PROMPT.md` is right
that this is the gate and it is right for us too: the full city before anything is dressed.

**Exit gate:** you can walk from the Man out to K at 7:30, and fly the whole fence, with no
holes, no missing collision, and correct scale everywhere.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S2-1 | **`MAP_PLAN.md`** before any geometry — the harness's own hard rule. Districts, what makes each visually distinct, spawn point, hero district, where the week's set pieces happen. | Written, indexed, and it names the *causes* of each district, not just its look. | 1 |
| S2-2 | **Real terrain.** USGS 3DEP lidar for the playa surface; terrarium tiles for the Selenite and Granite ranges. The playa is flat to centimetres over kilometres — that specific flatness is the look, and noise will not produce it. | Landscape ~5.1 km across, real elevation, correct horizon silhouette from the Man. | 2 |
| S2-3 | **Street network generator.** From `layout-2026.json`: ring streets as splines with real widths (30 ft standard, 40 ft Esplanade and E, 50 ft K, 20 ft on the quarter-hours), 34 radials, ten plazas, five portals, the pentagon fence, the entrance road, the 6:00 axis. | Splines in-engine, dimensions checked against the layout in feet. Curves smooth — "curves made of too few pieces" is on the harness's list of tells. | 2 |
| S2-4 | **Parcels.** Every camp's frontage and depth from the API's `dimensions`, snapped to its street, packed along the block without overlap. | 1,400 parcels placed; the validator from S1-8 re-run against the *placed* result, not the plan. | 1.5 |
| S2-5 | **Blockout the landmarks.** The Man on his base, the Temple, Center Camp, Arctica, Rangers, Medical at 3:00 and 9:00, the airport, Gate and Greeters, Hell Station, the DMZ band. | All present at true scale, positions from data. | 1 |
| S2-6 | **Traversal and streaming.** World Partition set up, spawn at 7:30 & Esplanade, walkable and rideable. | Fly the full fence and walk a full ring without a hitch, a hole or a scale error. Numbers in `PROGRESS.md`. | 1.5 |

---

## Sprint 3 · Dust, light, and night

**Goal:** the look. This sprint matters more here than in any conventional open world, because
on the playa there is no terrain, no vegetation and no architecture to carry a frame — there
is only light, dust, and distance. Get this right and grey boxes already read as Black Rock
City. Get it wrong and no amount of camp dressing will save it.

**Exit gate:** six fixed cameras × five states = thirty frames, and a stranger can name the
hour and the weather in every one.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S3-1 | **Reference board first.** Wikimedia geosearch and KartaView at `40.7870, -119.2030`; Openverse for dust, whiteout, golden hour, night. Per the harness: download, *read the image*, and write the gap in words. | `ref/` populated, each image with a line on what we take from it. | 1 |
| S3-2 | **The playa surface.** Cracked alkali, and the crucial part — it must not tile. Structure at metres, tens of metres and hundreds. Tracks, scars, the darker compacted lanes where everyone rides. | Ankle-height and aerial captures with no visible period. The harness calls a visible tile grid the loudest tell there is. | 2 |
| S3-3 | **Dust as a medium, not a fog card.** Distance haze that is suspended alkali: warm, bright, wavelength-wrong for fog, and it *lifts* with wind. Vehicle and footfall dust. | Same camera at three dust densities; the mountains recede correctly. | 2 |
| S3-4 | **The sun at 40.79°N, late August.** Real solar position for each day of the event. The brutal 10 a.m. flatness, the long gold, the specific moment the light goes. | Sun path verified against real times for Aug 30 – Sep 7. | 1 |
| S3-5 | **Whiteout.** A full dust storm as a world state: visibility to twenty metres, the Man gone, sound deadened, people goggled and stopped. | A survivable, navigable whiteout — and it should be frightening. | 1.5 |
| S3-6 | **Night, built rather than dimmed.** This is the event. EL wire, fire, lit art out in the black, art car sound systems as moving light, the Man lit, and the darkness *between* things — deep playa at 3 a.m. is genuinely dark and that is the content. | Night frames that are dark, legible and beautiful. No grey-daytime night. | 2.5 |
| S3-7 | **The two set pieces.** Sunrise over the Selenites from deep playa; the Man burning. | Both captured. If the burn does not stop you, iterate. | 2 |

---

## Sprint 4 · Camps and art

**Goal:** 1,400 camps and 400 art pieces, dressed from real data, with no two the same.

**Exit gate:** six screenshots from six clock positions, and a stranger can tell them apart
and say what kind of camp they are looking at.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S4-1 | **Source the camp kit.** Shade structures, carports, hexayurts, geodesic domes, RVs, box trucks, shipping containers, scaffold towers, banners, flags, water tanks, generators, bikes, chairs, rugs, misters. Engine store filtered to free first, then sample projects, then open libraries. Log every file in `ASSETS.md`. | A palette wide enough that a full camera turn never repeats an object. Import broadly, reject without sentiment. | 3 |
| S4-2 | **Procedural signage from real names.** 1,400 real camp names into generated banners and signs — on-device image generation, per the harness's `gen-image.py`. Hand-lettered, sun-faded, wind-torn. | Every camp's sign says its real name and reads as made by a human with a staple gun. | 2 |
| S4-3 | **Camp assembly rules.** Frontage and depth from `dimensions`; layout inferred from the camp's own description (sound camp / kitchen / bar / workshop / quiet / RV block). Orientation, age, wear and palette varied per instance. | Six captures from six clock positions, visibly different, each explicable from its data. | 2.5 |
| S4-4 | **Deep playa art.** 400 pieces at their real GPS, massed from their descriptions, at honest scale — some are 30 m tall and that is the navigation landmark system for the open playa. | The art field reads correctly from the air and from a bike at ground level. | 2.5 |
| S4-5 | **The Man and the Temple, Axis Mundi.** The centre of a radial city under a theme that is literally a world axis. Do not treat this as one more asset. | Both hero-quality. The Man visible and correctly scaled from every street in the 240° arc — which is the entire reason the city is a horseshoe. | 2 |
| S4-6 | **District identity from causes, not palette.** Why 2:00 differs from 7:30: placement policy, sound ordinance, the walk-in camping band, plaza gravity, dust and prevailing wind, distance from Center Camp, who gets Esplanade frontage. Write it down per district. | `design/districts/*.md` with each identity derived, and the geometry following. | 1.5 |
| S4-7 | **MOOP, wear and the week.** Tracks deepening, dust accumulating on everything, structures sagging, the ground remembering where people walked. | A visible difference between Sunday and Saturday in the same frame. | 1.5 |

---

## Sprint 5 · Life

**Goal:** the city is inhabited, and the behaviour comes from reasons rather than from spawn
rates. The harness is emphatic on this and it is right: tune a spawn rate to make a street
look busy and you have admitted the reason is missing.

**Exit gate:** stand on a corner for a full minute and something happens you did not schedule.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S5-1 | **Population, characterised.** Not "pedestrians": who is out at 10 a.m. (nobody, it is too hot), at 4 p.m., at midnight, at sunrise. Costume as an enormous variety space — this is a crowd where *everyone* dressed deliberately, which is a gift and a workload. | Crowd composition per district per hour, driven by data. | 3 |
| S5-2 | **Bikes.** The primary vehicle and the primary sound. Handling on soft playa vs. compacted lane, lights at night, the fact that everyone's bike is decorated and none of them match. | Riding a bike from the Man to K at 7:30 is a pleasure. This is the core traversal verb — treat it as the harness treats cars. | 2.5 |
| S5-3 | **Art cars.** Mutant vehicles at 5 mph, as moving landmarks, moving light, moving sound and public transit. Boarding one and riding it into deep playa. | At least six distinct art cars behaving, audible from the right distance, boardable. | 3 |
| S5-4 | **Sound.** Bleed between camps, the bass you feel from 200 m, the sudden quiet of deep playa, wind, flapping shade cloth, generators, the whiteout deadening. | An audio map you can navigate by with your eyes shut. On the playa, sound *is* wayfinding. | 2 |
| S5-5 | **Ambient world.** Dust devils, flags and shade cloth in wind, fire effects, birds absent (correct — and worth being deliberate about), the light aircraft on approach to 88NV. | The stand-on-a-corner test passes. | 1.5 |

---

## Sprint 6 · Make it a game

**Goal:** the shell and the loop. A world you drop into is a tech demo; the gap is almost
entirely interface and structure.

**Exit gate:** a stranger presses Start, plays for twenty minutes, and chooses to go somewhere
because of something they read.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S6-1 | **The events endpoint as the quest log.** Thousands of real, timed, located, human-written activities. Resolve `hosted_by_camp` and `located_at_art` to positions, `occurrence_set` to the world clock, and surface them as things you can choose between. This is the thing nobody has built. | You can open a guide, read a real event, ride there, and arrive while it is on. | 3 |
| S6-2 | **The world clock and the week.** Sunday build to Sunday Temple burn. Nine days on a compressed but honest scale, with the city filling, peaking and emptying. The Man burns Saturday; the Temple burns Sunday, in silence. | The week runs end to end and the city changes across it. | 2.5 |
| S6-3 | **Player systems that fit the place.** Water, dust exposure, heat, exhaustion, sleep. Radical self-reliance as a mechanic. **Gifting replaces money entirely** — you cannot buy anything except ice and coffee, and that constraint is the design, not a limitation to route around. | Survival is real but never nagging; gifting is the primary interaction verb. Forks on D3. | 3 |
| S6-4 | **Interface with a point of view.** The *What Where When* guide as the UI metaphor: newsprint, hand-set type, a paper map you unfold. Navigation on the clock-and-letter system — "8:15 and G" — because that is how the real city is navigated and it is a better compass than a compass. Entry screen, HUD, pause, settings, loading. | Designed, not defaulted. Hold it beside a real game's and name the difference. | 3 |
| S6-5 | **Arrival.** Gate Road, the dust, the greeter, the bell, first-timers rolling in the playa, the first sight of the Man. The first three minutes decide everything. | It lands. | 2 |
| S6-6 | **Save and settle.** Save/load, accessibility, controls, photo mode — on a map this photogenic, photo mode is content rather than a nicety. | Shippable shell. | 2 |

---

## Sprint N · The network layer

**Goal:** the real network as a first-class layer — towers as landmarks, links as computed
geometry, blast radius as the stakes, and a job for the player to do. Runs alongside the
others rather than in sequence. See [the network layer](docs/03-network-layer.md), rewritten
against the team's 2026 training deck.

The organising insight, and the reason this layer is worth the effort: **the topology is a
tree with real customers on the leaves, so the stakes of any fault are computed rather than
authored.** No designer decides that a quest is urgent; the graph knows.

**Exit gate:** ride to a tower, look up, and the dish is aimed at the site it actually links
to — then get told a link is down, see who goes dark if you are slow, and go fix it.

| # | Ticket | Done when | Size |
|---|---|---|---|
| SN-1 | **Data intake.** CSV schema, geocoding into the city frame, Fresnel and curvature validation, map overlay. | **Done** — `tools/network.py`, `data/network/*.csv`. | ✔ |
| SN-1b | **Rebuild the schema on the real architecture.** Four tiers (core / primary tower / secondary tower / point of use), `uplink` building a dependency tree, criticality and named customers, LTE cells as their own layer. Towers do not emit wifi — APs live at points of use. | **Done** — `--fail SITE` reports blast radius as a list of real customers; single points of failure listed worst-first; malformed CSV rows refused rather than silently mis-parsed. | ✔ |
| SN-2 | **Real site data** from the network team. Positions, mast heights, tier, uplink, customers, link topology, the six LTE cells. | The `EXAMPLE-` rows are gone and `network.py` reports a clean network. **Blocking most of the rest of this sprint.** | — |
| SN-3 | **Tower and radio assets**, built from photographed real gear: scaffold and Rohn masts, dishes by diameter, sector antennas, and the cable and mount clutter that makes it read as real. Reference discipline per [docs/04-tower-reference.md](docs/04-tower-reference.md). | A tower stands up to a close look from the base and reads as a landmark from a kilometre. Held beside a photo of the real one, the gap is nameable and small. | 2.5 |
| SN-4 | **Aim everything from the data.** Dishes rotated to computed azimuths, sectors to their bearing. | Sight along a dish and it points at its peer. | 1 |
| SN-5 | **The X-ray view.** Toggleable overlay: link beams, Fresnel cylinders, LTE sector coverage, tier colour, downstream count. | Readable at city scale, honest at site scale, and good enough that the team would actually look at it. | 1.5 |
| SN-6 | **Blast radius as the priority queue.** Faults surface with what is downstream — "Tower 9 down, 14 points of use dark, two life-safety" — computed from the tree, in the team's own vocabulary. | Two simultaneous faults, and the right one is obviously the right one to ride to first. | 2 |
| SN-7 | **Live telemetry via UISP.** Poll to a cached JSON the world reads. The CSV is authored topology; UISP is the live overlay. | Link state in-game matches the real network. | 2 |
| SN-8 | **Private LTE as its own layer.** 6 cells on 5 towers, 128 users hard cap, ~80/20 shared, ~5/2 per user, coverage past the fence. Occupancy climbs as the city fills; the 129th device is turned away. | Ride the perimeter and watch wifi vanish while LTE holds; watch a cell saturate during a big event without anyone scripting it. | 2 |
| SN-9 | **Walk into a container.** LTE does not penetrate metal; the device hands off to wifi, speeds go up, and the cell outside gets a slot back. | One doorway teaches the whole architecture, and it is modelled because it is literally true. | 0.5 |
| SN-10 | **The generator telemetry loop.** Under 100 SIMs are on generators and battery monitoring. Fuel runs low → reported over LTE → nobody comes → generator dies → its point of use goes dark. | A power failure the player could have prevented, discovered through the network that the failure then degrades. | 1.5 |
| SN-11 | **Signal flow as the tutorial.** Follow one packet from a laptop in a container at 7:30 up through AP, switch, station radio, Tower 9, the NOC primary, the core, the ISP handoff, and out to Gerlach — on a bike, physically. | A player who finishes it can explain the architecture. No simplification needed; the real explanation is the good one. | 2 |

---

## Sprint 7 · Audit, depth, and honesty

**Goal:** find what a stranger sees. Never ends; run it continuously from Sprint 3 onward
rather than only here.

| # | Ticket | Done when | Size |
|---|---|---|---|
| S7-1 | **Critic panels.** Multiple read-only reviewers with no shared history, over frames, over districts, over any object type just placed in quantity. They are cheap, they parallelise freely, and their agreement means something precisely because it was uncoordinated. | Findings logged; the *rule* fixed each time, never the instance. | ongoing |
| S7-2 | **Reference gap passes.** Real photograph beside our frame, gap named in words. At least once per session. | A written gap list per district. | ongoing |
| S7-3 | **Performance as an artifact.** Measured while *moving* — riding, driving, spinning in the densest block. Frame time breakdown, draw calls, instances, resident memory, in `PROGRESS.md`. | A budget set, and the world constrained by it rather than the reverse. | ongoing |
| S7-4 | **Ground-truth scoring.** The thing aaabench structurally cannot do: diff our world against the real one. Camp positions, art positions, street geometry, name accuracy — reported as numbers. | A scorecard per build. This is the project's best claim. | 2 |
| S7-5 | **Cultural review.** Show it to people who have actually been. They will find, in ninety seconds, everything the panels missed. | Findings logged and acted on. | ongoing |

---

## Risk register

| Risk | Bite | Mitigation |
|---|---|---|
| **Embargo violation** | Contractual, and it would be an ugly way to meet this community | S1-5 and S1-7 in the first sprint that touches data. Default `EMBARGO=1` |
| **PII in a shipped build** | Real people's emails and hometowns | S1-6, whitelist at ingest |
| **Trademark and decommodification** | Burning Man Project is serious about both | S1-9, ask early |
| **The brief fights the subject** | Silently produces a coastal crime city with dust | `PROMPT.md` is rewritten, not patched. See the teardown's comparison table |
| **2026 layout unknown** | Everything downstream shifts | S1-3; develop on 2025, ring radii have been stable for years |
| **Flat + empty is genuinely hard to make beautiful** | The main artistic risk in the project | Sprint 3 is oversized on purpose. Light and dust carry this world, not geometry |
| **Apple Silicon UE toolchain** | Days, historically | S0-1 and S0-5; the traps are already documented in the harness comments |
| **Agent context loss across sessions** | Rediscovering its own work | `PROGRESS.md` is sacred, and its open-problems list may only shrink when a problem is fixed |
| **Portraying a living community** | Getting it wrong in public | S7-5, and ask people |

## Quality gates, applied every sprint

Lifted from `PROMPT.md` because they are subject-independent and they are the best part of it:

1. **Blockout the whole map before dressing any of it.** Quality tapers outward from the hero
   district; nothing is grey boxes from a normal playing camera.
2. **Validate generator output as data before building anything from it.** When a check fails,
   fix the rule, not the instance.
3. **Look at every pass with your own eyes**, close up and while moving, not only in wides.
4. **Name the gap in words** against a real photograph. A named gap is a work item; "make it
   better" is not.
5. **Nothing repeats.** Build every family of object as a palette wide enough that a full turn
   of the camera never shows the same thing twice.
6. **Bad content is worse than absent content.** An empty verge is a to-do; a plastic tree is
   a verdict.
7. **`PROGRESS.md` is append-only in spirit.** A diagnosis you worked hard for is the most
   expensive thing in the repository.
