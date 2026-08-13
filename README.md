# Playa

An open-world game of **Black Rock City 2026 — *Axis Mundi***, built by an agent driving
Unreal Engine 5 live over MCP, with the Burning Man Public API as ground truth.

The rig is a fork of [ukanwat/aaabench](https://github.com/ukanwat/aaabench) (MIT), a
long-horizon benchmark harness that hands a coding agent a real editor and a fierce brief and
then goes away. We keep its machinery and its standards; we replace its subject.

## Why this is not just aaabench with a different city

aaabench asks an agent to *invent* a coastal crime city and grades whether the invention holds
together causally. Almost every specific demand in its brief is the opposite of true for Black
Rock City — there is no ocean, no terrain, no skyline, no traffic, no police, no money and no
shops. What survives is the method, which is the valuable half.

And the subject swap buys something the original structurally cannot have: **an answer key.**
Every camp, every art piece, every event in Black Rock City is published as data. The world can
be scored against reality instead of merely admired, and eleven years of archive make that a
measurement rather than an opinion.

The other bet: the API's `event` endpoint carries **thousands of real, timed, located,
human-written activities**. That is a hand-authored quest log at a density no game has ever
shipped, arriving for free with the voice intact — and it means this world does not need
invented missions, only a clock and a map and a reason to choose.

## Where things are

```
SPRINTBOARD.md                the plan — start here
PROGRESS.md                   the running log: what exists, what is verified, what is broken
docs/01-aaabench-teardown.md  what the harness is, part by part, and what we keep
docs/02-brc-data.md           the API, the city geometry, the numbers
docs/harness/                 the upstream handbook: workflow, engine capabilities, sourcing

bin/                          the survival machinery, retargeted (run, supervise, health, restart)
tools/brc_geo.py              playa address -> local metric frame. 100% parse, 1.07 m median
tools/bm_fetch.py             API client, cache-first
tools/plot_city.py            top-down proof render
tools/ue_qa.py                the eyes: viewport capture and decode
Playa/                        the Unreal project skeleton

data/archive/                 real 2024 camp, art and event data
vendor/aaabench/              upstream harness, unmodified reference (MIT)
vendor/brc/layout*.json       the entire street plan of Black Rock City, 5 KB (iBurn, MIT)
```

## Running it

```bash
python3 -m venv .venv && ./.venv/bin/pip install matplotlib numpy shapely
export MPLCONFIGDIR=/tmp/mpl                      # or matplotlib rebuilds its font cache each run

./.venv/bin/python tools/test_brc_geo.py          # validate the geocoder against iBurn's coords
./.venv/bin/python tools/plot_city.py --year 2024 # -> build/city-2024.png

cp keys.env.example keys.env                      # add BMORG_API_KEY
python3 tools/bm_fetch.py --year 2026

./bin/run-agent.sh                                # needs UE installed; see SPRINTBOARD Sprint 0
```

## The scale we are building

Computed from the survey, not estimated:

| | |
|---|---|
| Trash fence pentagon | 15.4 km² |
| Dense city, the 240° arc from Esplanade to K | 5.2 km² |
| Camping depth | 992 m |
| World extent | ~5.1 km across |

Vice City density on a Just Cause footprint — and unlike most large maps, the empty part is
the point, because deep playa is where the art is.

## Before you write any code

Three things in `docs/02-brc-data.md` are hard constraints rather than advice:

- **Camp locations are embargoed until Aug 23, 2026; art locations until Aug 30.** Today is
  inside that window. Build the embargo switch first and develop against re-geocoded
  previous-year positions.
- **The API carries PII** — real people's emails and hometowns. Whitelist fields at ingest.
- **Ask Burning Man Project.** The terms contemplate apps for participants, not games.
  `innovate@burningman.org`.

## Credits

Harness: [aaabench](https://github.com/ukanwat/aaabench) by Utkarsh Kanwat, MIT.
City geometry and geocoder: [BlackRockCityPlanner](https://github.com/iBurnApp/BlackRockCityPlanner)
and iBurn-Data by Chris Ballinger and David Brodsky, MIT.
Data: Burning Man Public API, under its
[Terms of Service](https://innovate.burningman.org/terms-of-service-for-burning-man-apis-and-datasets/).
