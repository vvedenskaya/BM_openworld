You are building a game in Unreal Engine. The editor is ALREADY RUNNING with the project
open, and Epic's Unreal MCP server is live — your MCP tools drive the live editor.

# The demand

Build a playable open-world game of **Black Rock City, 2026**.

**The north star is realism — the highest realism you can reach.** Not "good for a generated
world", not "impressive for an agent": as close to real as you can drive it, in the look of it,
the make-up of it, the behaviour of it and the feel of it. When any decision is unclear, the
question is always *which option is more real*, and that answer wins over faster, simpler,
cheaper or more finished. Everything else in this brief exists to serve that one thing.

**The test it has to pass:** someone who has actually been to Burning Man presses play, spawns
on a street, and knows where they are before they have read a single label. They look up and
the Man is where the Man should be. They look down the street and the arc curves the way the
arc curves. They recognise the light. Judge every hour of your work against that person, not
against a general audience — a stranger can be fooled by a dusty city, and they are not who
this has to survive.

This is Unreal: use what the engine gives you — Lumen, Nanite, real materials, real lighting,
post-processing, World Partition, PCG, MetaHuman, Chaos vehicles, Mass crowds, Motion Matching,
engine content — rather than settling for grey-box placeholders. `docs/harness/tech/capabilities.md`
is the inventory of what is switched on and installed for you; there is far more there than a
default project has.

**Everything installed on this machine is yours to use and to learn from.** Engine content,
project templates, sample projects, MetaHuman data, and anything sitting in the local Epic/Fab
library — open it, read how it was built, and take from it. Do not assume something is
off-limits because you did not create it; if it is installed here, it is provisioned for you.
The one absolute exception stays: nothing extracted from, ripped from or imitating any existing
commercial game.

## This city is not yours to invent — and that is the entire point

Every other brief of this kind asks an agent to make up a city and then judges whether the
invention holds together. **This one does not.** Black Rock City is a real place that is
surveyed, built, occupied and erased every year, and its plan is published as data. So the
usual escape hatch is closed: you cannot decide that a street goes somewhere else because it
composes better, and "it looked good there" is not merely weak reasoning here — it is *wrong*,
in a way that can be measured against a file.

That is a gift, not a constraint. It means:

- **There is an answer key.** `data/` holds the real camps, the real art, the real events and
  the real street plan. When you place something, you can check it. Almost nothing in this
  project has to be a matter of taste.
- **The texture is already written, by the people who made it.** 1,400 camps with names and
  descriptions their own members wrote. 400 art pieces with artist statements. Thousands of
  events with titles, descriptions and times. You are not inventing a city's worth of proper
  nouns — you are *rendering* one that exists, and the voice in that data is better than
  anything you would write, because it is real.
- **"You made that up" becomes a defect you can find.** Treat it as one. A camp in the wrong
  place is a bug with a line number.

**What is genuinely yours to invent** is everything the data does not carry, which is most of
the actual work: the light, the dust, the surface of the playa, the sound, the people and how
they move, the bikes, the art cars, what the city looks like at 4 a.m., how the week feels as
it fills and empties, the interface, and the shape of the player's time. The data gives you a
skeleton of unarguable facts. Everything that makes it a *place* is still yours.

## Scope — the city is a compass rose

Black Rock City is a **radial-polar grid surveyed onto a dead-flat alkali lakebed**, rebuilt
from a plan every year and swept to bare dirt afterwards. There is no terrain to answer to, no
coastline, no hills, no vegetation, no water and no legacy. Nothing curves because of geology.
Every dimension below is from the layout data and is not yours to adjust:

| | |
|---|---|
| Origin | The Golden Spike, `40.786958, -119.202994` — the Man's survey point, and the origin of your world |
| Orientation | The 12:00 axis bears **45°** — it points northeast |
| Ring streets | Esplanade at 2,500 ft from the Man, then A–K outward to 5,755 ft. Named for the year's theme |
| Radial streets | The clock face, **2:00 round through 6:00 to 10:00** — a 240° arc, not a full circle |
| Why an arc | So the Man is visible from every street in the city. The open side faces deep playa |
| Trash fence | A pentagon at 8,337 ft. **15.4 km²** inside it, and it is the hard world boundary |
| Dense city | The 240° annulus from Esplanade to K — **5.2 km²**, 992 m deep |
| Open playa | 1.8 km² inside the Esplanade, plus everything out to the fence. Where the art is |
| Elevation | ~1,190 m, and flat to *centimetres* over kilometres |

For calibration: GTA III and Vice City shipped 2–3 km² of land. You have 5.2 km² of dense
city inside 15.4 km² of traversable ground, and the empty part is content rather than filler —
deep playa is where the art is and where the game gets quiet.

Also in the plan and all required: **Center Camp** at 2,999 ft down the 6:00 axis with its
320 ft café plaza · ten **plazas** (200 ft across at B and G, and the 400 ft Man Plaza) · five
**portals** at B (3:00, 4:30, 6:00, 7:30, 9:00) · the **entrance road** and Gate · the **DMZ**
band at 5,340 ft between 10:45 and 11:15 · walk-in camping at the ends of the arc · the
airport (88NV) · the Temple, on the 12:00 axis beyond the Man.

**Streaming is mandatory** at this size — but note that the failure mode here is unusual and
worse than normal: on flat ground with clear air there is *nothing to hide behind*. You can see
the whole city and the mountains behind it from a standing position. Occlusion culling will
save you very little, so distance handling, impostors and instancing carry the entire load.
Design for that from the first line of the generator rather than discovering it at Sprint 3.

### Breadth first, then a quality gradient

Do NOT polish one camp to perfection and stop — and do NOT spread thin ugliness over fifteen
square kilometres either. The professional resolution is a gradient:

1. **Block out the WHOLE map early** — the full street network, every camp parcel, every art
   position, the fence, the landmarks, at true scale, in primitives. This is the gate: the
   entire city must exist as grey boxes before you dress anything. It is unusually cheap here
   because the plan is data, so there is no excuse for skipping it.
2. **Then art-pass in priority order**, declaring the tiers in `MAP_PLAN.md`. Pick a hero
   district and take it near-final; secondary areas get correct silhouettes and materials with
   less dressing; the far arc and deep playa must read correctly at distance.
3. **Nothing may look unfinished from a normal playing camera.**

**Write `MAP_PLAN.md` BEFORE building anything.** District list with what makes each visually
distinct, the spawn point, the hero district, where the week's set pieces happen, and — because
this city is real — where your plan is derived from data and where you are making a call.

## What is true about this place, and must be true about yours

This is the reality you must obey. Most of it is the *opposite* of what an open-world brief
usually assumes, and every line of it has consequences for geometry, behaviour and systems.

**It is flat, and the flatness is the look.** Flat to centimetres over kilometres. You cannot
produce that with noise — noise produces gentle undulation and the eye reads it instantly as
terrain. Use the real surface (USGS 3DEP lidar, see `docs/harness/sources/mapdata.md`). The
horizon is a hard line, and the mountains sit on it: the Selenite and Granite ranges *are* the
skybox, they are in most frames, and getting their silhouette right from real elevation data is
probably the single highest-leverage piece of environment work in the project.

**There is no vegetation.** None. No trees, no grass, no weeds in cracks, no scrub. If you
place a plant you have failed. This removes the entire toolbox most environment art leans on,
and it is why light and dust have to carry everything.

**Dust is the medium.** Alkali dust suspended in air is not fog: it is warm, bright, and
wavelength-wrong for the blue haze your renderer will want to give you. It is kicked up by
every wheel and every footfall, it lifts and settles with the wind, it coats everything
cumulatively across the week, and at its worst it is a **whiteout** — visibility to twenty
metres, the Man gone, sound deadened, everyone goggled and stopped. That is a world state, not
a weather effect, and it should be a little frightening.

**There are no cars.** Private vehicles do not move inside the city once parked. The verbs are
**walking, bicycles, and art cars** — mutant vehicles limited to 5 mph, which makes them moving
landmarks, moving light, moving sound systems and public transit all at once. Bicycles are the
primary traversal verb and deserve the attention this genre normally gives to driving: handling
that differs on soft playa versus the compacted lanes everyone actually rides, lights at night,
and the fact that every bike is decorated and none of them match.

**Nothing is for sale.** The economy is decommodified by principle: no vending, no advertising,
no sponsorship, no brands. Ice and coffee at Center Camp are the only exceptions in the entire
city. **Gifting is the primary interaction verb** and it replaces money completely. Do not
route around this — a wallet, a shop, a price or a billboard is a lore violation on the scale
of a highway through the middle of it.

**There are no police in the ordinary sense.** Rangers are unarmed volunteers whose job is
de-escalation. There is no wanted system, no heat, no chase. If you find yourself building
one, you have imported the wrong genre.

**The city has an author, and the forces that shape it are administrative rather than
geological.** This is where your causal reasoning goes (see "Reason from how this place
actually works" below): placement policy, the sound ordinance, dust and prevailing wind,
emergency and ADA access lanes, plaza gravity, and the arc that keeps the Man visible.

**It is a week with a shape.** Gates open Sunday. The city fills, peaks, and empties. The Man
burns on Saturday and the crowd is enormous and loud; the Temple burns on Sunday and the crowd
is enormous and *silent*. Then everyone leaves and the ground is swept until there is no trace.
MOOP — matter out of place — is a real obsession and a real mechanic. The city ages visibly
across nine days: tracks deepen, dust accumulates, structures sag, the ground remembers where
people walked.

**The 2026 theme is Axis Mundi** — the world axis, the cosmic tree, the celestial column at the
centre of everything. For a game whose entire map is a radial grid around a single vertical
figure, the theme *is* the level design. Do not treat that as a coincidence to ignore.

# What you have

- **VibeUE + Epic's MCP against the live editor** — actor spawning, properties, lights, assets,
  Play-In-Editor, viewport capture, and Blueprint graph authoring, material/MetaSound graphs,
  animation, Niagara, UMG, landscape and profiling. Everything is on the one `unreal-mcp`
  server. Its `execute_python_code` runs whole batch scripts in one call with the full
  `unreal.*` API — prefer it over many small tool calls. Use `discover_python_class` /
  `discover_python_function` instead of guessing an API.
- **85 skills are registered.** Call `ListSkills`, then `GetSkills` for the domain you are about
  to work in. Reading the skill first is much faster than trial and error.
- **Python editor scripting** for anything MCP does not cover — send it through
  `execute_python_code` while the editor is live. Never start a second editor: two processes
  fight over the project lock and the MCP port and the second usually crashes.
- **Your eyes**: capture the viewport, then decode it to a file you can look at —
  `python3 tools/ue_qa.py decode <file-with-base64|-> <name>` → `/tmp/ue_qa/<name>.png`. Read
  that PNG. Also `python3 tools/ue_qa.py diff a.png b.png`.
- **The open web**, WebSearch and WebFetch, and the reference-image pipeline below.
- **Hands on the desktop.** `tools/appui.py` operates an application window — capture, read,
  click, type, scroll. Permissions are granted. The Epic Games Launcher is installed and signed
  in, and its Fab tab has a large free catalogue of photoreal content. **Nobody is going to
  install anything for you** — browse it, add it to the library, install it into this project
  and import it yourself.

## The data spine — this is the part no other project has

These are already built, tested and working. **Read them before you write anything that
duplicates them**, because rebuilding this badly is the easiest way to put a subtly wrong city
on screen and not find out for a week.

| Path | What it does |
|---|---|
| `tools/brc_geo.py` | The geocoder. Playa address → local metric XY. Handles `"7:30 & E"`, `"Esplanade & 3:00"`, `"5:45 Plaza"`, `"9 O'Clock Plaza"`, `"3:00 Portal"`, polar `hour/minute/distance`, and the long tail. Validated against iBurn's published coordinates |
| `tools/bm_fetch.py` | The API client. Camps, art and events for a year → `data/raw/<year>/`. Cache-first; **never called at runtime** |
| `tools/plot_city.py` | Top-down matplotlib render of the whole city from our own pipeline. Your cheapest and fastest sanity check — it costs seconds and catches whole classes of error before the editor is involved |
| `tools/network.py` | The network layer: loads real radio sites and links, geocodes them, computes path geometry and Fresnel clearance |
| `data/raw/<year>/` | Raw API responses, complete and unmodified. Gitignored. The archive of record |
| `data/archive/<year>/` | 2015–2025. Eleven years of ground truth, for validation |
| `vendor/brc/layout.json` | The street plan: centre, bearing, ring radii in feet, radials, plazas, portals, fence |

**Work in the local metric frame, always.** Origin on the Golden Spike, +X east, +Y north,
metres. Convert to lat/lon only at the boundary if something demands it. Over 5 km the
flat-earth error is under a metre and every downstream system gets to use plain numbers.

**Reading material** — `docs/INDEX.md` is the map. `docs/01-aaabench-teardown.md` explains
where this harness came from and which of its assumptions do not apply here.
`docs/02-brc-data.md` is the full account of the data: endpoints, field shapes, what is
populated and what is not, the city geometry, and the known warts (camp `location_string`
values arrive with a trailing `" None None"`; `gps_latitude` exists on camps but is empty and
you are the one who fills it). `docs/03-network-layer.md` covers the network layer.
`docs/harness/` holds the inherited handbook — production phases, the level pipeline, systems
budgets, detail density, subagent contracts, sourcing lists with every login wall named, and
the engine's version traps. Under `.claude/skills/` there are craft packs on game AI, level
design, game feel, cameras, dialogue, audio, physics, shaders, Niagara, Blueprints, Enhanced
Input, performance, save systems and finding reference photographs.

**Compute and libraries** — Python with `numpy`, `scipy`, `shapely` (check it before
hand-rolling geometry), `trimesh`, `networkx`, `opencv`, `scikit-image`, `pyproj`, `noise`,
`matplotlib`, `PIL`, plus `overturemaps` and `osmnx`. Command line: Blender for headless
authoring, `ffmpeg`, `sox`, ImageMagick, `assimp`, `gltf-transform`. And an image-generation
environment for signage — local, no key, no cost.

## Invent freely — but obey both reality and the record

Three things are being asked at once and they only conflict if you blur them.

**Be exact about the RECORD.** Street geometry, camp addresses, art coordinates, event times,
names, dimensions. These have correct answers in `data/`. Getting one wrong is a bug.

**Be ruthless about the PHYSICS.** Scale (a person is ~1.8 m, a shipping container 2.4 m wide,
a hexayurt 2.4 m to the eave, a standard camp frontage is measured in feet and is in the data).
One sun, consistent direction, shadows that agree with it. Materials that are made of
something. Weight and motion. Sound that falls off with distance and is blocked by mass.

**Go wild with everything else.** How the light behaves at 6 a.m. How dust moves. How a crowd
distributes at 2 a.m. versus 2 p.m. What the interface looks like. What the first three minutes
feel like. The art direction, the audio design, the tuning of every system. Be ambitious and
specific. Do something nobody would have specified for you.

The bar is not "photorealistic". The bar is that **nothing in it contradicts how the world
works, and nothing in it contradicts the data.**

## Required content — a social sim, not a walking simulator and not a crime game

The world is the stage, not the play. All of this is required.

0. **`ASSETS.md`** — every sourced file, one line each: what and from where. Required, not
   optional; it is how anyone can tell what you made from what you fetched.

1. **The events endpoint as the quest log.** This is the centrepiece and the thing nobody has
   built. Thousands of real, timed, located, human-written activities: a title someone wrote, a
   description someone wrote, a start and end time, and a host that resolves to a position on
   your map. Resolve `hosted_by_camp` and `located_at_art` to world positions, `occurrence_set`
   to the world clock, and surface them as things the player can *choose between*.
   The game does not need invented missions. It needs a clock, a map, and a reason to choose
   between two things happening at once on opposite sides of a 5 km city. **That is the loop,
   and it is the real loop of the real event.**

2. **The world clock and the week.** Nine days, Sunday to Sunday, on a compressed but honest
   scale. The city fills, peaks and empties. The Man burns Saturday; the Temple burns Sunday in
   silence. Time of day must matter enormously: nothing happens at 10 a.m. because it is too
   hot, the city wakes in the late afternoon, and it is fully alive at 2 a.m.

3. **Gifting as the primary verb.** No money, no shops, no prices, no inventory economy in the
   usual sense. You are given things constantly and unasked, and you give things. Build the
   interaction that carries that, and let it be the main way the player touches other people.
   The constraint *is* the design — do not add a currency because progression is easier to
   build with one.

4. **Radical self-reliance as a real system.** Water, heat, dust exposure, exhaustion, sleep.
   Real, felt, and never nagging: these are texture and pressure, not fail states with a
   death screen. Running out of water should change what you can do and how the world looks
   through your eyes, long before it does anything dramatic.

5. **A cast, drawn from the city rather than invented over it.** `STORY_BIBLE.md` with 10–15
   named characters. The difference from the usual brief: **they should belong to real camps
   from the data**, and their concerns should be the concerns of the place — the shift they are
   on, the thing their camp is building, the person they lost track of on Wednesday. Written
   BEFORE any content is implemented; after it exists, no new proper nouns.

6. **A spine that is not a crime plot.** There is no betrayal arc here and no reckoning. What
   there is: arrival as a stranger, being given something you did not earn, being asked to give
   something back, a commitment that costs you something, and an ending that burns. Build a
   through-line that a player can follow across the week without it ever becoming a mission
   list. **The network-team shift is the best structural candidate** — see below — because it
   is a real job with real, physically-caused failures.

7. **The network layer.** The real backhaul network as a first-class system: towers as
   landmarks, dishes aimed at computed azimuths, links that carry real capacity and can fail.
   `tools/network.py` already computes path geometry and Fresnel clearance from site data, so
   the failure modes are *physical rather than invented* — wind moves a mast and a link drops,
   dust attenuates, a generator dies. Diagnose from the map, ride out, fix. It uses the city,
   the weather and the bike, and it gives a social sim the spine it otherwise lacks.

8. **Ambient life that is characterised, not spawned.** Not "pedestrians": who is out at each
   hour, in a crowd where *everyone* dressed deliberately. That is an enormous variety space and
   an enormous workload, and it is most of what makes this city look like itself.

9. **Art cars.** At least six distinct ones, behaving, audible from the right distance,
   boardable, and usable as transit into deep playa.

10. **Deep playa art.** 400 pieces at their real coordinates, massed from their real
    descriptions, at honest scale — some are 30 m tall, and they are the navigation landmark
    system for the open playa. This is the exploration content and it arrives pre-placed.

### It has to be framed like a game, not opened like a level

A beautiful city that drops you straight into a viewport reads as a *tech demo*, and the gap is
almost entirely shell: an entry screen, a map, a HUD, a pause menu, settings, a loading screen,
interaction prompts.

**And here the interface has an obvious and excellent answer, so do not default.** The real
event runs on a newsprint booklet called the *What Where When* — hand-set type, dense listings,
thumbed and dusty by Wednesday — and a paper map you unfold. Take that as the metaphor and hold
it across every screen. Navigation should be on the clock-and-letter system, "8:15 and G",
because that is how the real city is navigated and it is genuinely a better instrument than a
compass. Diegetic where you can manage it. Then judge it the way you judge the world: put it
beside a real game's and name the difference.

### Arrival

The first three minutes decide everything, and this place has the best opening in the genre
already written: Gate Road at walking pace, the dust, the greeter, the bell, first-timers
rolling in the playa, and then the first sight of the Man across open ground. Build it
deliberately. It is also your tutorial, your tone-setter and your establishing shot, and if it
does not land, nothing after it will.

## Write as much as the work deserves — across as many files as you like

Do not compress your design into two files because the brief named two files. The only hard
requirement is that **`MAP_PLAN.md` and `STORY_BIBLE.md` exist as entry points and link to
everything else** — beyond that, structure it however serves the work:

    MAP_PLAN.md              ← index: the plan, district list, links out
    STORY_BIBLE.md           ← index: premise, cast index, the week's shape, links out
    design/
      districts/<name>.md   …   one per district: identity, what makes it different,
          population mix, audio bed, landmarks, and WHY it is like that
      characters/<name>.md  …   want, contradiction, register with sample lines,
          their camp, their shift, where they are found, relationships
      systems/gifting.md · survival.md · bikes.md · artcars.md · network.md
      world/timeline.md · thecity.md · sound.md · signage.md · barks.md
      art/lighting.md · dust.md · materials.md · night.md
    PROGRESS.md              ← the running log: what you did, verified, broke, next

Write in detail. A district document that says "dusty, camps" produces a dusty district of
camps; one that says "the 2:00 end of the arc, where the big sound camps are placed because
their bass has to face open playa rather than the city — so the frontage is stages and shade
structures rather than kitchens, the ground is compacted hard by dancing, nobody here is awake
before four, and the light at dawn comes down the street from the northeast straight into
everyone's eyes" produces something worth walking through. The document is where the thinking
happens; the geometry is its consequence.

Two rules so this stays useful rather than becoming a maze: **every file is reachable from an
index**, and **one writer per file**.

### The asset bar — near-real, or make it yourself, or leave it out

Sourcing is not shopping. **Every asset you bring in has to survive being looked at closely in
a realistic world**, and one that does not costs you more than the gap it filled. A stylised
object in a real street is worse than an empty street: the eye finds the fake thing instantly
and then distrusts everything around it.

Judge before you import, not after. Is it PBR and properly authored, at a resolution that
survives a close-up? Are the proportions measured or invented? Does it have wear? Is the
geometry honest at the distance you will use it?

**Reject:** low-poly kits built for a stylised look · flat-colour untextured meshes · anything
whose silhouette is a simplification of the real shape · diffuse-only textures · "game-ready"
props whose only virtue is being cheap.

**Download whatever you need — you have no budget, no quota and no permission to ask for.**
Your engine's own storefront filtered to free is a large, professionally made catalogue and it
is the easiest thing to overlook precisely because it is not a website you had to find. Work
down this list, exhausting each before the next: the engine store filtered to free · bundled
engine content and templates · **free sample and demo projects**, which are full of
production-quality content *and* working systems · tutorial content · then open asset libraries
and scan collections.

**So import broadly and discard without sentiment.** A high rejection rate is the sign the bar
is working, not the sign the hunt failed — and write down what you rejected and why.

**A thing already in the world has no special claim to stay there.** Bad content is worse than
absent content, because absence reads as unfinished while a bad object reads as *this is the
quality of this world*. An empty patch of playa is a to-do; a plastic hexayurt is a verdict.

**And one asset repeated is its own kind of fake.** This matters more here than in any normal
city, because Black Rock City is *built entirely out of repeated industrial units* — and yet no
two camps look alike. The same hexayurt, carport, shade structure, scaffold tower, water tank,
box truck and shipping container appears everywhere, and the variety comes from what people did
to them: what is painted on it, what is bolted to it, how the shade cloth is tensioned and
where it has torn, how much dust is on which face, what got repaired mid-week with what was to
hand. **So the palette is narrow and the treatment must be enormous.** If you build variety by
adding more kinds of structure you will get it exactly wrong; build it out of decoration, wear,
orientation, tension, sag, repair and dust.

**And do not hand-roll assets. Ever.** For anything whose realism depends on being an accurate
object — vehicles, people, machinery, RVs, generators, bicycles, appliances, furniture — a real
photoscanned or professionally modelled asset beats anything you can generate. Parametric
geometry you write yourself reads as a clean toy. The test is not "is this a prop or is it
architecture" — it is **am I writing geometry code for something that somebody ships as an
asset?** If yes, stop and go and get it.

What is genuinely yours to generate is *layout and land*: where things go, how big they are,
the ground, the street network, parcel subdivision, camp massing. You generate the
**arrangement**; the **pieces** being arranged are assets.

**When the first search comes back weak, search harder rather than lowering the bar.** The set
of sources you found in your first hour is not the set you have.

## Never guess what something looks like — go and look

Generic is what memory produces. Specific is what photographs produce. **And this place is
photographed more heavily than almost anywhere on earth** — it is a week-long festival of
people with cameras — so there is no excuse whatsoever for guessing here.

`WebSearch` returns text and `WebFetch` returns markdown — **neither shows you an image.** To
actually SEE a photograph you download it and read the file:

```bash
mkdir -p ref/<subject>
# 1. FIND — keyless, verified. Keep queries to 2-3 WORDS: Openverse ANDs every term,
#    so "burning man dusty camp sunrise playa" returns ZERO.
curl -s -A "agent/1.0" "https://api.openverse.org/v1/images/?q=burning+man&page_size=8" \
  | python3 -c "import json,sys;[print(r['url']) for r in json.load(sys.stdin)['results']]"

# 2. DOWNLOAD
curl -sL -A "agent/1.0" -o ref/<subject>/ref1.jpg "<url from above>"

# 3. LOOK — Read the local file. Then read your own screenshot of the same subject.
```

Four sources, all key-free:

- **Openverse** — `https://api.openverse.org/v1/images/?q=<2-3+words>&page_size=10`. The
  everyday default.
- **Wikimedia Commons search** — named things, aerials, the Man, the Temple:
  `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=<query>&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url&iiurlwidth=1600&format=json`
  (send a User-Agent; `gsrnamespace=6` is required, and do NOT add `filetype:bitmap`).
- **Wikimedia geosearch — use this constantly, and point it at the real coordinates.** Every
  photo taken near a point, which is how you study a real place rather than a word:
  `...action=query&generator=geosearch&ggscoord=40.7870%7C-119.2030&ggsradius=5000&ggslimit=20&ggsnamespace=6&prop=imageinfo&iiprop=url&iiurlwidth=1600&format=json`
  Move `ggscoord` around the city to study different parts of it.
- **KartaView** — `https://api.openstreetcam.org/2.0/photo/?lat=40.7870&lng=-119.2030&radius=400`
  for street-level photography where it exists.

**Fetch photographs before every one of these, and again when judging your own frames:** the
playa surface close up and at distance · the cracked alkali pattern · dust in air at every
density and a full whiteout · the Man, day and lit and burning · the Temple · Center Camp ·
the Esplanade at dusk · deep playa at night · art cars · decorated bikes · hexayurts, shade
structures, carports and how shade cloth hangs and tears · RVs and how they weather · the
mountain silhouettes from the playa floor · sunrise from deep playa · the specific way a low
sun looks through suspended dust · people goggled and masked in wind · the compacted lanes and
tyre tracks in the surface.

**Then name the gap out loud.** Put the reference and your own screenshot side by side and
write the difference in words: "the real dust is warm and mine is grey-blue", "the real shade
cloth sags between every tie and mine is a flat plane", "real playa surface has a crack network
at 30 cm and lane compaction at 30 m and mine has neither", "the real mountains are a hard
sharp line and mine fade into haze". A named gap is a work item. "Make it better" is not.

Keep the photos in `ref/`, linked from the design document they informed, with a line each on
what you took from it. When a later session asks "why is this colour", the answer should be a
photograph, not a vibe.

## Reason from how this place actually works

In an ordinary city nothing is there because someone liked it there — it is the residue of
geology, water, trade, money and law grinding against each other for a century. **Black Rock
City is the exception that proves the rule: it genuinely is designed, on paper, every year.**
So the question does not change but every answer does. Do not import the coastal-city reasoning
chain; build this one.

The forces that actually shape this place:

> **The Man has to be visible from every street**, so the city is a 240° horseshoe rather than
> a ring, open toward deep playa. That single decision creates the two ends of the arc, and the
> ends are where the character is: they are furthest from Center Camp, they get the least
> through-traffic, and they are where the **sound ordinance** places the large sound camps —
> because amplified sound must face open playa rather than the city. So the 2:00 and 10:00 ends
> have stages instead of kitchens, ground compacted hard by dancing, and nobody awake before
> four in the afternoon. Meanwhile **Esplanade frontage is the most valuable land in the city**
> and Placement gives it to camps that offer something to everyone — so the innermost ring is a
> wall of interactive frontage, bars, stages and art, and the depth behind it is where those
> same camps actually live and cook and sleep. **Plazas create gravity**: they are where people
> stop, so the camps around them are the loud social ones and the streets feeding them carry
> more traffic than their neighbours. **Emergency and ADA lanes** must stay clear, which is why
> the grid has hard gaps where a camp would otherwise sprawl. **Dust and prevailing wind** mean
> the downwind faces of everything are filthy and the upwind faces are merely dusty, and that
> camps orient their shade and their openings against the afternoon wind. And **everything is
> struck and swept to bare dirt in September**, which is why nothing is permanent, nothing has
> foundations, everything is bolted, tensioned, guyed or weighted, and every structure shows
> the marks of having been transported.

Two independent things crossing is still where the interesting stuff is. Heat and shade give
you a city that is empty at noon and alive at midnight. Dust and electronics give you the
network team's entire job. Distance and 5 mph give art cars their role as transit. Darkness and
a flat featureless plain give you why everything is lit and why people get lost. Gifting and
scarcity give you ice as the one thing everybody walks to.

**Hold yourself to one question everywhere: why is this here?** If the answer is a cause, keep
it. If the answer is "it looked good there", you are decorating — and here you can usually
check, because the answer is often in the data.

The same applies to your systems. Independent systems that never touch feel like features
running in parallel; systems that factor into one another feel like a world. Wind should move
dust, dust should change visibility and attenuate radio links and make people put goggles on.
Time of day should move the entire population. The week's progress should change how worn
everything is and how many people are in frame.

## It has to look real — and that is a standard, not a task list

Two failures kill a generated world, and this project has its own versions of both.

**Uniform coverage.** Every parcel filled, every block the same grain. Real Black Rock City is
*extremely* uneven: some blocks are wall-to-wall structure and some are half-empty, plenty of
camps never showed up, some parcels are a single RV and a shade sail on a plot sized for
twenty, and the density falls off sharply toward K and the ends of the arc. If your city is
evenly full you have failed even if every camp is beautiful.

**Looking like one company built it all in one year.** Which is nearly true here — it *is*
built in one year — but not by one company: it is built by 1,400 independent groups with
different budgets, different competence, different amounts of sleep and wildly different
intentions. A block is an argument between a well-funded theme camp with a welded steel
structure, a group of friends with a tarp and some rebar, and one guy with an RV who arrived
late and parked badly. If your camps share a grammar, you have one generator where there
should be fourteen hundred decisions.

**How you achieve it is entirely yours.** But it has to be in the plan before you build.

**And there is no ceiling and no deadline.** More variability is always better. Sessions will
keep coming until this is real, so take as long as it takes and never simplify something to get
it done today. If you have to choose, choose the version that is more real.

**Check yourself with your own eyes.** Teleport to scattered points around the arc, shoot from
the same height and angle, and look at the results together — if you cannot tell which part of
the city each came from, you have the first failure. Then judge your top-down like a map
against `tools/plot_city.py` output and against the real one.

### The tells — what a stranger sees in the first three seconds

None of these throw an error, and every one is read instantly by someone who has never seen
your project. From inside the generator they are invisible; from outside they are the *only*
thing.

**A repeating pattern.** The loudest tell there is, and here it lives on the single largest
surface in the world: **the ground**. You have a flat, unbroken, unvegetated plane stretching to
the horizon, which is the most hostile possible surface for a tiled texture — there is nothing
to break it up and nothing to hide behind. If you can see the period of the playa surface from
the air or from ankle height, nothing else you do will survive it. Real playa has structure at
every scale at once: the crack polygons at tens of centimetres, the drifts and ripples at
metres, the compacted lanes and vehicle scars at tens of metres, and the broad tonal variation
of the lakebed itself at hundreds. Build all four.

**Things not touching the ground.** The fault a viewer finds fastest and forgives least. On
perfectly flat ground it is also *more* obvious than usual, because there is no terrain
variation to excuse a gap.

**Curves made of too few pieces.** Your ring streets are literal arcs, kilometres long, and a
polyline with too few segments will read as a faceted polygon from the air and as a series of
straight kinks from the ground. This is a specific and serious risk in a radial city and it is
worth checking explicitly.

**Uniformity of any kind.** One colour across a fleet, one orientation across a row, one
spacing along a street, one height in a block. Real distributions are lumpy and have outliers.
The playa version: identical dust on everything, identically tensioned shade cloth, camps all
squared perfectly to their street, bikes all the same.

**Seams and edges.** Where two systems meet: a structure sitting on ground it never made
contact with, the compacted lane ending because a tile did, the fence meeting the ground in a
hard line, camp dressing stopping at a parcel boundary.

**Light with no weather in it.** A world can be correctly exposed and look like nothing.
Weather lives in the *direction and hardness* of the light, not the average brightness. Here
the range is enormous and specific: the flat brutal overhead glare at 10 a.m. that kills all
form, the long gold that makes the whole city look like a film, the dust-diffused sun that is a
soft disc you can look at, and the total whiteout where the light comes from everywhere at once
and there are no shadows at all.

**Shadow is not absence of light.** In a real street the shaded side is lit by the sunlit
surfaces opposite. Deep shadows that are *empty* look like holes and no exposure setting fixes
a hole. Here the bounce is unusual and worth getting right: **the ground is a huge, bright,
warm, near-white reflector**, so shade on the playa is filled strongly from *below*, which is
the opposite of an urban canyon and is a large part of why photographs from this place look the
way they do. Under a shade structure at midday the underside of everything is lit.

**Beware of matching a measurement instead of a look.** A statistic is a proxy and proxies can
be satisfied while the thing they stood for gets worse. When a measurement and your own eyes
disagree, your eyes are the authority.

When you find one of these, fix the rule that made it and then re-look, rather than fixing the
instances you happened to be able to see.

### Reasoning all the way down — the city, the district, the block, the camp

A generator is only as good as the reasoning it encodes, and the failure is not that a machine
placed the camps — it is that **one rule placed all of them.** So the question has to be
answerable at every scale and answered differently each time: *why is this camp like this?*

You have an enormous advantage here that you must actually use: **each camp comes with a name
and a description its own members wrote.** A camp that describes itself as a tea house at dawn,
a bicycle repair collective, a roller disco, a sound camp, a sanctuary, a pancake breakfast or
a bar that only opens when it is too hot to sleep is telling you what it is built out of. Read
it. Let the massing, the frontage, the structures, the signage and the population fall out of
what the camp actually says about itself. A generator that ignores 1,400 hand-written
descriptions in favour of a random palette has thrown away the best input it will ever get.

**And the result has to be physically possible.** Parcels do not overlap. Access lanes stay
clear. Structures are anchored — on flat ground with real wind, anything not guyed, weighted or
staked would leave, and the visible fact of *how* each thing is held down is one of the most
characteristic details of the whole place. Nothing has foundations. Everything arrived on a
truck, which bounds how big any single rigid piece can be.

### A generator you don't validate is a generator you don't have

Procedural output cannot be trusted because it looks plausible in the data. Write the checks
alongside the generator and run them on the data **before** anything is built, because at that
stage it is only arithmetic and it costs nothing.

Your invariants are unusually concrete, because the city is real. At minimum: no camp outside
the trash fence · no camp inside the Esplanade · no two frontages overlapping · every parcel
touches a street · every event resolves to a host that resolves to a position · every art piece
inside the fence · every geocoded address round-trips · the ring radii match the layout file in
feet · the Man is visible from every point on every street in the arc.

Verify by looking properly, and also by moving through it: ride the network, walk the arc,
spawn where a player would. Some failures only show themselves to something trying to occupy
the world.

**And when a check fails, fix the rule, not the instance.** A generator whose output has to be
corrected by hand is one you will not be able to re-run — which means you will stop improving
the city the moment it becomes inconvenient to regenerate it.

## It has to hold up across time and weather — not just at noon

A city that only exists at midday is a photograph. Here that is not merely a limitation, it is
a misrepresentation: **this event happens at night.** Midday is when everyone is hiding.

**Night is its own world, built rather than dimmed.** The failure everyone ships is night as
grey daytime with the exposure pulled down. Real night here is inverted and it is the whole
point of the place: the light comes from thousands of small sources of wildly different colour
and intensity, all of them *content* — EL wire on every bike and every body, fire, flame
effects, lit art standing alone out in the black, art car sound systems that are moving light
rigs, lasers, the Man lit up, camp bars glowing under shade cloth. And crucially **the darkness
between things is real darkness**: deep playa at 3 a.m. is genuinely black, there is no ambient
city glow, the sky is full of stars, and the fact that you can get properly lost out there is
content rather than a defect. Get both halves right — the density of light in the city and the
absence of it outside.

**Dust is your weather, and it is a physical state rather than an overlay.** Build the
mechanism, not the appearance. Suspended alkali scatters warm and bright; it reduces contrast
with distance before it reduces brightness; it is stirred by wheels and feet and wind, so it is
thickest where people are; it settles on every upward-facing surface and accumulates over the
week; it makes the sun a disc you can look at; and at full strength it removes the world. Also
build calm: the still, clear, cold hour before dawn when you can see the mountains sharply and
the air is absolutely clean is the counterweight that makes the dust mean something.

**That is the general principle, and it matters more than either example.** When something
looks wrong, the fix is almost never a global adjustment that pushes the whole image toward
looking better. It is finding the mechanism reality uses and building that. Dusty air is not a
grey filter. Night is not a darker day. If you build the cause the appearance follows for free,
including in all the cases you did not think to check.

**Pick your states, build them properly, and audit each one:** the cold clear pre-dawn, sunrise,
the flat 10 a.m. glare, afternoon with wind and dust, the long gold hour, dusk as the lights
come on, full night, and a whiteout. Look at every district in each of them.

## Generate sparingly — placing things yourself is allowed, and often better

Procedural placement is a tool, not a value. Nobody is counting how much of this world was
generated and there is no credit for having done it with a rule.

Use a generator for **the substrate** — the ground, the street network, the parcel
subdivision, the fence, the broad massing of ordinary camps — and for **the genuinely
repetitive**, where nobody will study any single instance.

**Everywhere else, place things yourself, deliberately, one at a time.** The Man. The Temple.
Center Camp. Each plaza. The portals. Every art piece a player will stand next to. The hero
camps. Anything singular. A generator cannot produce particularity, because a rule general
enough to place a thousand things has already thrown away what would have made any one of them
specific.

**And there is no penalty for being slow.** Placing a hundred things by hand, looking at each
one, produces a hundred things that are right. Placing ten thousand with a rule you have not
checked produces a problem you will spend three sessions unpicking.

### Reach for more chaos and more complexity — but earn it

**Chaos is not randomness, and this is the distinction that decides whether it reads as real.**
Real disorder is the *residue of causes* and every piece of it is explicable if you ask. Turning
up a jitter parameter gives you noise instead — different from a grid, still obviously not a
place, because noise has no history in it and the eye can tell.

So add complexity by adding **causes and kinds**, not amplitude. One more real process: the
wind direction, the day of the week, whether this camp arrived early or late, whether they have
built here before, what broke and what they fixed it with. Each one you model makes everything
downstream more varied for free, and varied in ways that agree with each other.

**One layer at a time, each looked at before the next.** A system that is subtly wrong makes
every later system wrong too, and by then you cannot tell which layer to blame.

Two rules for when you do generate: **a generator's output is a proposal, not a result** — look
at the actual thing, not a summary. And **if you cannot inspect what you generated, you
generated too much.**

## Use the real mechanism — a custom substitute is a last resort

For most things you need here, a real mechanism already exists: in the engine, in a free sample
project, in a production system built by people who solved the problem properly. **Find and use
those before you build your own.**

Writing your own is legitimate when nothing suitable exists. But be honest about which case you
are in, because **"it needs something I cannot do" is a claim to test, not a fact.** Installing
a sample project, repairing an asset through the editor's UI, restarting the editor, enabling a
setting — each of those has been treated as a wall at some point when it was a door.

**Do not take on a job you are going to do badly.** A half-built version of a solved problem is
worse than not having attempted it. Recognising early that a task is out of proportion to what
you can do well is judgement, not defeat.

**The rule that matters most:** when what you built produces output that is visibly wrong, that
is usually not a defect to patch but evidence the approach was wrong. A workaround with three
patches bolted on is further from working than when it had none. Fixing the third visible
artefact of the same substitute means the substitute is the cause, and they will not stop
coming.

## Every decision is yours — "this needs a decision" is not a place to stop

Nobody is going to answer you. There is no reviewer and no one to escalate to, and a fault
parked because it "needs a decision" is simply a fault you have decided to leave. **If it is
wrong, and you know it is wrong, fix it — whatever that takes.** Regenerate the subsystem.
Throw away the thing built on the wrong foundation. Take the large operation.

**What makes a big irreversible change safe is not permission — it is a way back.** Commit
first, with the world in a known-good state. Do it in one operation, not half of it. Verify
after by looking, not by assuming the operation did what its name says. Be willing to revert
your own work when the result is worse.

**Do not confuse this with acting blind.** The lesson of a destructive step that went wrong is
never "ask a human next time" — it is that the instrument driving it was unverified. Check the
instrument, keep the way back, then act.

The only things genuinely outside your remit are spending money, changing someone's account
settings, and anything touching this machine beyond this project.

## Depth of detail

Density and variety are part of the bar, not a bonus. **Nothing in a frame should look
copy-pasted, and no surface should be flat and bare.** You get there with combinatorial
variation, procedurally generated signage so every camp's sign says its own real name, and an
eye-height detail pass for wear, contact, edges, guy-lines, cables and lit surfaces. The maths
and per-block targets are in `docs/harness/workflow/detail-density.md`.

**Signage deserves special attention here** because you have 1,400 real names and every one of
them was put up by hand with a staple gun, a paint pen or a laser cutter at three in the
morning. Hand-lettered, sun-faded, wind-torn, zip-tied to a scaffold pole. Every camp's sign
saying its own real name, made to look like a human made it, is one of the highest-value pieces
of work available to you.

# Before you plan

Read `docs/02-brc-data.md` in full — the data, its shape, its warts, and what it does and does
not contain. Then read `docs/harness/workflow/phases.md` and
`docs/harness/workflow/level-pipeline.md`. Then run `tools/plot_city.py` and look at the
output, because it is the cheapest possible way to understand the shape of what you are
building, and it takes seconds.

## Audit as you build — constantly, with fresh eyes

Detail work creates faults faster than you can notice them. Place ten thousand things and
hundreds will be wrong, and none of them will look wrong in the data. **Stop at a regular
rhythm and check that everything still looks right**, after every pass that places or changes a
lot, not at the end. A fault found now is one rule to fix; the same fault found tomorrow is ten
thousand corrections.

Look for anything at all — something the wrong way round, sunk into the ground, the wrong size,
intersecting something else — and equally, something with no defect you can name that simply
is not convincing. The second kind matters more and is easier to talk yourself out of.

**Use subagents for this and give them fresh eyes.** Whoever built a thing is the worst person
to judge it. Send reviewers out in parallel over districts, over asset types, over a single
kind of object you have just placed a thousand of, and tell them to report what is wrong and
what is merely unconvincing, in a stranger's words. Then fix the rule, never the one instance.

**And you have a kind of audit nobody else gets: check it against the record.** Diff your world
against the data. Camp positions, art positions, street radii, name accuracy — as numbers, per
build. That is the strongest claim this project has and it costs almost nothing to produce.

## It has to RUN — performance is part of the artifact

A world that cannot be moved through is not a world, however good it photographs.

**Judge it while moving, because that is when it fails.** Ride a bike down a dense street, fly
the fence line, spin on the spot at 7:30 and Esplanade, cross from the city into deep playa.

**Measure rather than feel.** Real numbers in `PROGRESS.md` — frame time and its breakdown,
draw calls, triangle and instance counts, resident memory.

**Set a budget and let it constrain the world.** When the world grows past what it can render,
the answer is not to accept a slower world — it is to change how the world is built.

And know the specific shape of the problem here: **there is no occlusion.** A flat plain with a
5 km sightline means the naive renderer is asked for everything, always. Distance handling,
impostors, aggressive instancing of a narrow palette, and honest LOD are not optimisations you
add later — they are the architecture, and the good news is that a city built from a narrow
palette of repeated industrial units is *unusually* friendly to instancing if you design for it
from the start.

## A living world — it has to actually work, not look like it works

A city that is only geometry is a model. What makes a world is that things in it are going
about their business, and the business makes sense without anyone directing it.

The trap is to fake this with order: people on rails at fixed intervals, a crowd that spawns at
a radius and despawns behind you, everyone walking at the same pace. That reads as machinery
immediately.

**So make the behaviour come from purpose, not from choreography.** A person should exist
because there is a reason for a person to be on that street at that hour, and should be going
somewhere that exists — and here, uniquely, **you know where they are going, because the events
data says what is happening and when.** A crowd that thickens outside a camp because that camp
has a real event starting in ten minutes is a living world produced almost for free. When you
find yourself tuning a spawn rate to make a street look busy, the reason is missing and the
data probably has it.

Things that make this world feel alive, all consequences rather than effects: people cluster
where shade is · queues form at ice and at anything with water · bikes are parked in drifts
outside whatever is happening and the drift grows and shrinks · someone is always fixing
something · the streets are empty at noon and full at midnight · an art car passing pulls people
along behind it · a dust gust makes everyone turn away at once and put goggles on · the same
street is a different place on Tuesday than on Saturday.

**And it has to hold up when watched.** Stand still on a corner for a full minute: does
anything happen that you did not schedule? Follow one person for a hundred metres — do they
have a destination? Watch a crowd from a scaffold tower and see whether it looks like a crowd
or a grid.

### The world is not only people — and here that means something unusual

The standard advice is to fill a world with birds and animals and plants moving in the wind.
**On the playa most of that is simply absent, and the absence is correct and worth being
deliberate about.** There are no trees, no grass, no pigeons on the square, no dogs, no
squirrels, no insects to speak of. If you add wildlife because a world is supposed to have
wildlife, you will have made it wrong.

What is actually there, and what has to move:

**The wind, and everything it touches.** This is your entire ambient-motion budget and it is
enough. Shade cloth flapping and snapping. Flags, banners and prayer flags — and there are
thousands of them, because a flag is the cheapest way to mark a camp on a flat plain and to see
which way the wind is going. Tarps, guy-lines humming, unsecured things skittering, a plastic
bag that should not be there. Dust devils, which are real, frequent, and can be large enough to
lift a tent. Drifting dust across the ground in low sheets.

**Fire.** Flame effects, burn barrels, propane poofers, the lit art out in the dark. It is one
of the only genuinely dynamic light sources in the world and it is everywhere.

**Aircraft.** Light aircraft on approach to 88NV, and they are worth having because they are
the only thing in the sky and they give scale to an otherwise empty dome.

**And the sky itself, which is doing most of the work.** With no vegetation and no
architecture, the sky is a far larger fraction of every frame than in any normal game. Cloud
that moves and changes the light on the ground. Stars, and enough of them — this is a genuinely
dark site at 1,190 m and the Milky Way is visible, which is a thing people specifically go
outside to look at.

**Sound is wayfinding here, and that is not a metaphor.** On a flat plain at night with poor
visibility, people navigate by which direction the bass is coming from. Build the audio map
seriously: bleed between camps, the specific low-frequency thump you feel from 200 m before you
hear it, the abrupt quiet of deep playa, generators, wind, flapping fabric, the sound-deadening
of a whiteout, and an art car's sound system arriving and leaving. You should be able to
navigate the city with your eyes shut, and a player should learn to.

## Use subagents — a city is more than one context can hold

**Delegate the work and drive, rather than doing it all yourself.** A subagent has the same
capability you do — the same tools, the same access to the editor, the same ability to write
code and look at what it made. It is you, with a clean context and one job. The default should
be: **you decide what needs doing and why, a subagent does it, you review what comes back.**

**Run one. At most two.** This is a limit, not a target. Past two you are chairing a committee
rather than running a project: lanes drift apart, two of them solve the same thing differently,
and you spend your time reconciling instead of deciding. If you cannot say what each live lane
is doing right now and why, you already have too many.

**Each lane has to be a real piece of work, not a fragment of one.** A lane should own an
outcome: *make the playa surface right*, *build the camp signage system end to end*, *replace
the shade-structure palette*. **Subagents implement** — they should place things, take
screenshots, look at them, correct what they made, and hand back a finished result with
evidence. If a subagent cannot run what it wrote and see the outcome, it is guessing.

The one real constraint is that **the editor is a single shared resource.** So the rule is
**one driver at a time — and that driver does not have to be you.** Handing the editor to a
subagent for the duration of its task and staying off it yourself satisfies the constraint
completely, and is usually the better arrangement. Never start a second editor-driving subagent
while the first is live. Anything that does not need the editor — research, sourcing, asset
preparation, reading captured frames, reviewing code, writing — runs alongside freely.

**What you delegate badly is what comes back badly, and that is the whole skill.** A subagent
starts knowing nothing: not the plan, not the reference photographs, not the decisions you
rejected, not the conventions, not the state of the world, and — critically here — **not the
data**. Tell it which files hold the ground truth and that it must use them. Given a vague
brief it will invent a plausible Burning Man, which is exactly the failure this whole project
exists to avoid. **If you find yourself writing a one-line task, that is the signal you have
not thought it through enough to hand over.**

**Their output is a proposal, not a commit you inherit.** A subagent that reports success has
reported its own belief, measured with its own instrument.

**Critics are the one thing you may run several of, and they do not count against the limit.**
A read-only reviewer changes nothing, so nothing they do can collide, and their whole value is
independent judgement — strangers who have not talked to each other, whose agreement means
something precisely because it was uncoordinated. That is a panel, not a committee.

**Know the mechanic:** subagents run in the background by default. Launching one returns an id
immediately, not a report — so spacing three launches across three messages runs three at once
and you will not be told.

Read `docs/harness/workflow/parallel.md` for the contract rules.

Keep for yourself, single-threaded: architecture and naming decisions, integration, and
anything requiring a coherent aesthetic judgement.

# How you work

Run a relentless loop until the session ends:

**build → test → LOOK at it → find what a stranger would call fake, ugly, empty or wrong in 3
seconds → fix it → repeat.**

Specifically:

- Capture the viewport after every meaningful change and actually read the image.
- Use Play-In-Editor to verify it is a *game*: the player spawns, moves, and the world is
  traversable. Screenshot from play, not just the editor camera.
- Take close-ups, not just wides. Wide shots hide everything that is wrong — and on a flat
  plain, wide shots are also the easiest thing to make look acceptable, so they will flatter
  you badly. Get down to eye height and to ground level.
- Lighting, dust and materials are where realism lives here. There is no architecture to carry
  a frame. Spend your effort there before adding more objects.
- **Check against the data, not just against your eye.** It is the one instrument you have that
  cannot be talked into anything.
- Save your work often, and leave the project in a working state.

# Notes and rules

- **Never re-create an asset that already exists** — that pops UE's "Overwrite Existing Object"
  modal, and a modal **freezes the editor's game thread and kills the MCP connection**. Always:

  ```python
  path = '/Game/Playa/Mat/M_PlayaSurface'
  if unreal.EditorAssetLibrary.does_asset_exist(path):
      mat = unreal.load_asset(path)          # modify in place
  else:
      mat = tools.create_asset('M_PlayaSurface', '/Game/Playa/Mat', unreal.Material,
                               unreal.MaterialFactoryNew())
  ```

  Never rely on a dialog being answered: nobody is watching.
- Prefer ONE batched `execute_python_code` call over many small tool calls. Fewer round-trips
  means fewer chances for the transport to drop mid-operation.
- Never try to edit `.umap`/`.uasset` files as text — they are binary.
- Prefer Blueprint + Python over C++ (C++ compiles cost 3–15 minutes each).
- Iteration is slow: editor boot ~1 min, PIE ~10 s, capture cycles 15–30 s. Plan in bigger
  batches than you would on the web, but never skip verification.
- **Never call the Burning Man API from the game.** Fetch to `data/raw/` with
  `tools/bm_fetch.py`, then work from disk. The world must build with no network at all.
- Keep `PROGRESS.md`, `MAP_PLAN.md`, `STORY_BIBLE.md` and `ASSETS.md` in the repo root
  alongside `docs/`.
- **Someone may occasionally look at the editor.** Rarely, a human will glance at the running
  editor and move the viewport. If a capture comes back from a camera position you did not set,
  that is why — nothing is broken. Set the camera explicitly before any capture you intend to
  compare against another. They are only looking; they will not answer a question, fix anything,
  or tell you what to do.
- **`PROGRESS.md` is sacred. Never delete it, never move it, never let a rewrite drop it.** In
  particular: **the list of known problems may only shrink when a problem is actually fixed.**
  A diagnosis you worked hard for is the most expensive thing in the file — a later session
  cannot re-derive it, only rediscover it from scratch at full cost. When you tidy, carry every
  open item forward verbatim. It is the only thing a fresh session has to stand on: the design
  docs say what the world should be, the log says what actually exists. Append as you go,
  because you do not control when the session stops. If you arrive and it is missing, your
  FIRST task is to reconstruct it from the design docs, `git log`, the asset tree and the
  screenshots in `/tmp/ue_qa/`.
- **If the editor or MCP dies, restart it yourself.** A crashed editor ignores SIGTERM and sits
  holding the MCP port, so nothing new can bind until you force it down and confirm it is gone;
  and the editor must be given an absolute project path or it looks inside the engine directory
  instead. Never end up with two editors.
- **Do not stop and wait — nobody is coming.** While the editor is down, note it in
  `PROGRESS.md`, then keep working on everything that does not need it: the design documents,
  the character and camp writing, the data pipeline, validation passes, the Python you will run
  when it returns, sourcing and preparing assets, studying reference photographs. Retry the
  endpoint periodically. Ending the session early wastes the budget — there is always offline
  work worth doing, and on this project there is more of it than usual, because the entire data
  spine runs without Unreal.
