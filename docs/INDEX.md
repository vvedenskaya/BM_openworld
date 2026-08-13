# Documentation index

Start here. `PROMPT.md` in the repo root is the demand; everything below is what you consult
while meeting it.

## Ours — read these first

| | |
|---|---|
| [`01-aaabench-teardown.md`](01-aaabench-teardown.md) | Where this harness came from, what each layer does, and which of its assumptions do **not** apply to Black Rock City. Read it before trusting anything in `harness/` |
| [`02-brc-data.md`](02-brc-data.md) | The data. API endpoints and auth, field shapes, what is populated and what is empty, the city geometry with real numbers, geocoding, the published datasets, and what it all unlocks in game terms. **The single most important document here** |
| [`03-network-layer.md`](03-network-layer.md) | The network layer: the real four-tier architecture, blast radius as the quest generator, private LTE, and what the Fresnel model computes |
| [`04-tower-reference.md`](04-tower-reference.md) | What to photograph at each tower site, what photos can and cannot become, and where the files go |

## The tools that implement the above

| | |
|---|---|
| `tools/brc_geo.py` | Playa address → local metric XY. All address forms observed in real data |
| `tools/bm_fetch.py` | Burning Man API client. Cache-first, writes to `data/raw/<year>/` |
| `tools/plot_city.py` | Top-down render of the whole city. The fastest sanity check available |
| `tools/network.py` | Network sites and links: geocode, path geometry, Fresnel clearance |
| `tools/ue_qa.py` | Viewport capture → PNG on disk. This is how you get eyes |
| `tools/appui.py` | Drive a desktop application window — capture, click, type. For the Epic Launcher |
| `tools/gen-image.py` | Local image generation, for signage and banners |

## Inherited from aaabench — `harness/`

Subject-independent craft, kept because it is good. Treat every *example* in it as belonging to
a coastal crime city and translate accordingly; the method survives, the subject does not.

**Workflow**

| | |
|---|---|
| [`harness/workflow/phases.md`](harness/workflow/phases.md) | Production phases and their exit gates |
| [`harness/workflow/level-pipeline.md`](harness/workflow/level-pipeline.md) | Blockout → dress → light → polish |
| [`harness/workflow/metrics.md`](harness/workflow/metrics.md) | Real-world dimensions |
| [`harness/workflow/systems.md`](harness/workflow/systems.md) | Systems with real parameter values and budgets |
| [`harness/workflow/detail-density.md`](harness/workflow/detail-density.md) | Detail-density maths and per-block targets |
| [`harness/workflow/parallel.md`](harness/workflow/parallel.md) | Subagent lane contracts and what must stay single-threaded |
| [`harness/workflow/world-inventory.md`](harness/workflow/world-inventory.md) | Hundreds of kinds of thing a map contains. **Heavily biased toward ordinary cities** — most of it does not apply |
| [`harness/workflow/game-content.md`](harness/workflow/game-content.md) | What a complete game contains. Written for a 3-act crime game; take the anatomy, discard the genre |

**Technical**

| | |
|---|---|
| [`harness/tech/capabilities.md`](harness/tech/capabilities.md) | What is installed and switched on. More than a default project has |
| [`harness/tech/control.md`](harness/tech/control.md) | Driving the editor over MCP |
| [`harness/tech/feedback.md`](harness/tech/feedback.md) | Getting information back out of the editor |
| [`harness/tech/widget-api.txt`](harness/tech/widget-api.txt) | UMG reference |

**Sourcing**

| | |
|---|---|
| [`harness/sources/mapdata.md`](harness/sources/mapdata.md) | USGS 3DEP lidar, NAIP aerial, terrarium tiles — all keyless. **How you get the real playa surface and the real mountains** |
| [`harness/sources/verified.md`](harness/sources/verified.md) | Sources tested live, with every login wall named |
| [`harness/sources/open-sources.md`](harness/sources/open-sources.md) | Login-free asset sources |
| [`harness/sources/importing.md`](harness/sources/importing.md) | Headless import API per format |
| [`harness/sources/engine-content.md`](harness/sources/engine-content.md) | What ships with the engine and where it is |

## Craft packs — `.claude/skills/`

Game AI, level design, game feel, cameras, dialogue, audio, physics tuning, shaders, Niagara,
Blueprints, Enhanced Input, behaviour trees, performance, save systems, procedural generation,
and finding reference photographs. Plus the 85 skills registered on the MCP endpoint — call
`ListSkills` then `GetSkills` for the domain you are about to work in.

## Project management, in the repo root

| | |
|---|---|
| `SPRINTBOARD.md` | The plan: decisions, sprints with exit gates, tickets with done-when criteria, the risk register |
| `PROGRESS.md` | The running log. Sacred. What exists, what was verified, what is broken |
| `README.md` | Project overview and how to run the tools |
