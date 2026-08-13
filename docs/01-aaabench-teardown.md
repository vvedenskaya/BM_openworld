# aaabench, taken apart

Source: <https://github.com/ukanwat/aaabench> (MIT). Vendored at `vendor/aaabench/`.

## What it actually is

It is **not** a game, a template, or an engine. There is no game code in it. It is a
*long-horizon agent benchmark*: a rig that puts a coding agent in front of a live Unreal
Engine editor, hands it a very demanding brief, and keeps it alive for days without a human.
The repo is 11 commits and about 40 files. The README says "harness only, no results" and
means it — the only run output in the tree is four screenshots.

The interesting claim behind it: building a city is hard to fake. You cannot pattern-match
your way to a place that survives a stranger looking at it, so the artifact doubles as a
measurement of real-world understanding, causal reasoning, long-horizon execution,
self-verification and taste.

For us, the benchmark framing is beside the point. What we want is that it is a **working,
battle-tested rig for pointing an agent at Unreal and walking away** — and every trap the
author hit is written down in the comments.

## The four layers

### 1. The demand — `PROMPT.md`

1,429 lines. This is the entire product spec, handed to the agent as one prompt. It is worth
reading in full because it is the best-written brief of its kind I have seen, and roughly
half of it is directly reusable by us.

What's in it, grouped:

- **Scope targets.** Island ringed by ocean, irregular coastline, 5–6 visually distinct
  districts, a skyline, streaming from line one, breadth-first blockout then a quality
  gradient outward from a hero district.
- **Process discipline.** Write `MAP_PLAN.md` before building anything. `PROGRESS.md` is
  sacred and its known-problems list may only shrink when a problem is actually fixed.
  Design lives in `design/**` with one writer per file and everything reachable from an index.
- **A theory of realism.** The strongest section. Cities are "the residue of systems
  interacting" — deep water decides the port, the rail follows the port, industry follows the
  rail, money builds uphill and upwind. Hold one question everywhere: *why is this here?* If
  the answer is "it looked good there", it will read as decoration.
- **The tells.** A checklist of what a stranger clocks in three seconds: visible texture
  tiling, things not touching the ground, curves made of too few segments, uniformity of any
  kind, seams where two systems meet, light with no weather in it, empty shadows.
- **Asset policy.** Do not hand-roll anything anyone ships as an asset — vehicles above all.
  Import broadly, reject without sentiment, keep a `ASSETS.md` log. Bad content is worse than
  absent content.
- **Reference discipline.** Never guess what something looks like. Four keyless image APIs
  (Openverse, Wikimedia search, Wikimedia geosearch, KartaView) with the exact curl calls, and
  the instruction to name the gap in words between your screenshot and the photograph.
- **Game content floor.** 8+ missions, 3-act betrayal arc, 10–15 named characters, radio with
  a DJ and reactive news, a wanted system, an entry screen, a map, a HUD.
- **Verification.** Validate generator output as data before building; when a check fails fix
  the rule, not the instance. Run critic subagents with fresh eyes.

### 2. The control surface — how the agent touches Unreal

Epic's built-in MCP server, plus **VibeUE** (MIT, not vendored — you clone and compile it
yourself) which registers 31 toolsets and 85 skills into Epic's single endpoint. There is no
second server. The agent gets actor spawning, materials, Blueprint graph authoring, Niagara,
UMG, landscape, animation, MetaSounds, Play-In-Editor, viewport capture and profiling.

The load-bearing tool is `execute_python_code`, which runs a whole batch script against the
full `unreal.*` API in one round trip, plus `discover_python_class` / `discover_python_function`
so the agent can look an API up instead of hallucinating one.

`tools/ue_qa.py` is the sensor: capture the viewport, decode base64 to `/tmp/ue_qa/<name>.png`,
then the agent *reads the PNG* — which is how a text model gets eyes.

### 3. The survival machinery — `bin/`

This is the part you cannot easily rebuild, because it is entirely made of scar tissue.
`bin/run-agent.sh` is 331 lines and most of them are comments explaining an outage.

| Script | Job |
|---|---|
| `run-agent.sh` | boot editor → poll MCP → hand over the prompt → resume on clean stop → relaunch on crash |
| `supervise.sh` | keep exactly one runner alive forever, exponential backoff, honours a pause file |
| `health.sh` | is it *working* or merely *running* — process trees, MCP bridge, port owner, commit age |
| `restart-agent.sh` | the only safe manual restart (pause → stop → verify dead → relaunch → unpause) |
| `setup-capabilities.sh` | enables plugins, renderer features, Python libs. Idempotent |

The lessons encoded there, all of which will bite us identically:

- MCP liveness is `curl` returning **405** on a GET, because that is what an MCP endpoint
  correctly returns for a GET. Anything else on the port is a squatter.
- A crashed editor sits in `StaticShutdownAfterError`, **ignores SIGTERM**, and keeps holding
  the MCP port. You must escalate to SIGKILL and then *verify* nothing survived.
- `CrashReportClient` inherits the port and silently blocks the next editor from binding.
- `open -a UnrealEditor.app project.uproject` passes UE a **relative** path and it looks
  inside the engine folder. Always exec the binary in the bundle with an absolute path.
- Two editors fight over the project lock and the port; the second usually crashes.
- `pgrep -f` also matches the shell running your health check, manufacturing phantom duplicates.
- Long document-writing produces **zero** MCP calls for many minutes. A watchdog that
  fingerprints tool activity will kill a session that is thinking.
- A modal dialog freezes the game thread and kills the MCP transport. Hence `-unattended`, and
  hence the rule to never re-create an existing asset (it pops the overwrite modal).
- Boot wait had to grow to 20 minutes as the level grew to 366 MB; the "editor died" fallback
  fires on a healthy slow boot and once reverted a `.uproject` from 50 plugins to 5.

### 4. The knowledge base — `docs/` and `.claude/skills/`

`docs/` is a handbook the agent may consult: production phases and exit gates, the
blockout→dress→light→polish pipeline, real-world dimensions, systems with real parameter
values, detail-density maths, subagent lane contracts, a world inventory mined from
OpenStreetMap's taxonomy, sourcing lists with every login wall named, and the engine's version
traps. `.claude/skills/` adds 21 craft packs (game AI, level design, game feel, shaders,
Niagara, Blueprints, cameras, dialogue, audio, save systems, performance, reference images).

`docs/sources/mapdata.md` matters to us specifically: Overpass, NAIP aerial via Microsoft
Planetary Computer's anonymous token, USGS 3DEP lidar, and terrarium elevation tiles — all
keyless. That is how we get the real Black Rock Desert playa surface.

### 5. The operating rule — `HARNESS-RULES.md`

> Provide conditions, resources and the demand — never diagnosis, never the fix, never an answer.

You may restart a dead session, relaunch a crashed editor, unblock a port and back the work up.
You may not tell it what is wrong with its build, hand it a working API call, or edit its files.
Whether the model *notices* its own mistakes is the thing being measured, so every hint is a
result you can no longer claim. It also asks you to keep and publish a contamination log.

**This rule is optional for us and it is the single biggest decision in the project.** See
"the fork in the road" below.

## What we keep, what we replace

| Layer | Verdict |
|---|---|
| `bin/**` survival machinery | **Keep almost verbatim.** Retarget `UE_ROOT`, the project path and the MCP port. This is pure profit. |
| `tools/ue_qa.py` | **Keep.** The eyes work regardless of subject. |
| `docs/**` and `.claude/skills/**` | **Keep**, and add a `docs/brc/` shelf of our own. |
| `project/` skeleton + `.mcp.json` | **Keep**, rename to our project. |
| Reference-image discipline, the tells, the asset bar, validate-the-generator, `PROGRESS.md` is sacred | **Keep — this is the good stuff and it is subject-independent.** |
| `PROMPT.md` scope section | **Replace wholesale.** See below. |
| `PROMPT.md` required-content section | **Replace wholesale.** No crime arc, no wanted system, no economy. |

## Why the brief cannot be bolted onto Burning Man

Read the two side by side and almost every *specific* demand in `PROMPT.md` is not merely
inapplicable to Black Rock City — it is the exact opposite of true:

| `PROMPT.md` demands | Black Rock City is |
|---|---|
| An island ringed by ocean, irregular coastline | A dead-flat alkali lakebed at ~1,190 m, no standing water, no vegetation |
| Roads that answer to terrain, curve around hills | A pure radial-polar grid surveyed onto flat ground with GPS and a chain |
| "Draw the coastline first and let the street grid bend to it" | Nothing bends. The city is a compass rose. It is *designed*, on paper, every year |
| A recognisable skyline, a tall cluster | The Man on his base, and the Temple. Almost nothing else clears three storeys |
| Traffic that behaves like traffic | 5 mph speed limit, no private cars in the city, bicycles and mutant vehicles |
| A wanted/heat system, police response | Rangers, who are unarmed volunteers whose job is de-escalation |
| Money with sources and sinks | A decommodified gift economy. Only ice and coffee are sold, at Center Camp |
| Shops open or shut, storefronts, brands | No vending, no advertising, no sponsorship — actively prohibited |
| A 3-act crime story with two betrayals | A week-long civic ritual that ends by burning the protagonist |
| "Every district derivable from geology, water, trade, money, law" | Derivable from **placement policy, sound ordinance, dust, and a clock face** |

So the causal-reasoning core of the brief survives — *why is this here?* is still the right
question — but every answer changes. The forces that shaped BRC are wind direction, dust,
generator noise, sound-camp placement rules, ADA and emergency access lanes, the arc that
keeps the Man visible from everywhere, and the fact that the entire thing is struck and
swept to bare dirt every September.

And one structural gift: **aaabench's agent has to invent its city and is graded on whether
the invention holds together. Ours is real, and the API is the answer key.** Every camp, its
name, its description and its address are ground truth. That is a materially different and,
I think, better project — the failure mode "you made that up" becomes measurable.

## The fork in the road

Decide this before Sprint 0, because it changes how you work every single day.

**A. Run it as a benchmark.** Honour `HARNESS-RULES.md`. Never diagnose, never hand over an
API call, keep a contamination log. You get a defensible, publishable result about what an
agent does with a real, verifiable city — arguably a stronger benchmark than the original,
because there is a ground truth to score against. You also get a worse game, more slowly.

**B. Build the game.** Keep the rig, drop the rule, act like a normal technical director:
look at the build, say what is wrong, fix things yourself, hand the agent working API calls.
Much faster, much better result, no publishable claim about the model.

**C. Both, sequenced.** Run a clean unassisted stretch first with the log kept honestly, bank
that as the measurement, then take the gloves off and finish the game. Costs a little
discipline early and preserves both outcomes.

The sprintboard is written for **C**, because it is only cheap before you have started
helping and impossible to recover afterwards.
