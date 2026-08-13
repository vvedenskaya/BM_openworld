# The network layer

Source: the BRC Network Team 2026 morning training deck, plus the team's own operational
vocabulary. This document is the design for turning that into a playable layer, not a
summary of the deck.

The short version of why this layer is worth building: **Black Rock City is a city where
the infrastructure is visible.** In the default world the network is buried in conduit and
hidden in risers. Here it is scaffold towers, dishes you can see aimed at each other
across two kilometres of flat ground, and orange cable run along the floor of a container.
The thing every other game has to invent a fiction for — a visible, comprehensible,
city-scale technical system — already exists, in public, at human scale.

## What the network actually is

Four tiers. This is the team's own model and everything below follows from it.

| Tier | What it is | Blast radius if it drops |
| --- | --- | --- |
| **Core** | The only places traffic can gateway to the public internet. Aggregate ISP handoffs and cross-city links; host DNS, DHCP, app servers. | Enormous |
| **Primary tower** | Colocated with a core. Hosts primary backhaul out to points of use and to secondary towers. | Large, but per-radio rather than total |
| **Secondary tower** | Fed by one or more primaries. Re-sends to points of use too distant to reach a primary directly. | Everything it serves |
| **Point of use** | Where the users are. Backhaul station radio, a switch, one or more wifi APs. | That one location |

2026: three cores — **NOC**, **BIZ**, and a smaller one at **ESD MRS** dedicated to BRC 911
and the Bearcom voice radio system. Named secondary towers include **Tower 3, Tower 9,
Airport, Box, and HEAT**. Roughly 200 structures, 300+ pieces of hand-installed equipment,
10,000 end-user devices.

The single most important correction to an outsider's mental model: **towers do not emit
participant wifi.** Access points live at points of use. A tower is a distribution node.

## Design idea 1: the tree is the quest generator

Because the topology is a tree with real customers hanging off the leaves, the stakes of
any fault are *computed*, not authored. `tools/network.py --fail TWR-9` already answers
"what goes dark", and the answer comes back as a list of real places rather than a number.

This is worth dwelling on. In most games the designer decides that a quest is urgent and
then writes dialogue asserting urgency. Here, urgency is a property of the graph. A link
dropping at 3:00 in the morning is a minor annoyance or a genuine emergency depending
entirely on what is downstream of it, and the game knows which without anyone deciding.

The deck grades severity in exactly these terms — core outages have a "large blast
radius", a secondary tower affects "only those points of use it serves". Use their words
verbatim in the UI. It is the correct vocabulary and it is already load-bearing.

The criticality ladder in `sites.csv` is likewise not invented: fire, medical, ICU,
pharmacy, ESD, air traffic control are life-safety; box office, traffic ops, perimeter
radar, gate are event-critical; DPW, fuel, utilities, DMV, HEAT are operations;
participant wifi, BMIR, webcast are participant-facing.

## Design idea 2: the permit is the campaign

> "We are BRC's lifeline, with many of our services required by the event's permit with
> the BLM in order for this event to occur."

That is the frame for the whole role, and it is true rather than dramatised. Not "the city
will be sad if the network breaks" but "the city is not legally permitted to happen." No
invented antagonist required. The failure state of the campaign is the event not being
allowed to run.

## Design idea 3: two layers that behave oppositely

Backhaul and LTE are not two flavours of the same thing, and the game should make the
difference legible by making them feel different.

|  | Backhaul | Private LTE |
| --- | --- | --- |
| Topology | Point to point, aimed | Wide area, sectored |
| Serves | A structure | A device |
| Mobility | Fixed. "Points of use do not get up and move around." | Built for movement |
| Bandwidth | Near-fiber | ~80/20 Mbps shared per cell |
| Limit | Line of sight, Fresnel, mast height | 128 users per cell, hard |
| Fails when | Geometry is wrong, or a dish is knocked | The cell is full, or you are indoors |

New for 2026: 6 cells on 5 towers, Band 48, under 300 SIMs issued (~200 staff, <100 on
generators and battery telemetry), users throttled to ~5/2 Mbps so nobody can starve a
cell. Coverage in most outdoor locations including outside the trash fence.

The player should learn *why* both exist by hitting the limits of each, not by being told.
Ride out to the perimeter and wifi is long gone but LTE holds. Try to move a file and
discover why it is throttled. Both technologies exist because the other one cannot do that
job, and that is a lesson play can teach better than text.

## Design idea 4: the 128th user

`max_users = 128, and the 129th is automatically told to go find another cell` is the most
game-legible number in the entire deck. It is a hard, small, visible integer attached to a
physical place.

It also changes across the week on its own. Build week: cells are empty. As the city
fills, the cell nearest whatever is happening saturates. During burn night, everyone
converges on the same place, and the cell covering it is full while cells at 3:00 sit
idle. The load pattern *is* the shape of the week, and it comes free from where people are
rather than from a scripted difficulty curve.

Show cell occupancy as an occupancy count in the network view. Watching a number climb
toward 128 while you are driving toward the place causing it is a better tension mechanic
than a health bar.

## Design idea 5: walking into a container

Private LTE does not penetrate metal containers. This is not a defect — it is why
containers make excellent points of use, since they have power and do not move — and
devices inside one hand off to wifi, which frees up the cell outside.

So: walk into a shipping container and your connection visibly switches from LTE to wifi,
speeds go *up*, and the cell you just left gets a slot back. One doorway, and the player
has internalised the entire architectural argument. This should be modelled literally,
because it is literally true.

## Design idea 6: the generator telemetry loop

Under 100 of the SIMs go to generators and battery telemetry — the power team's 2025
experiment, merged in for 2026. That closes a causal loop that would look contrived if it
were invented:

A generator runs low on fuel. It reports this over private LTE. Nobody responds in time.
The generator dies. The point of use it powers goes dark — and that point of use might be
the one a clinic depends on. Meanwhile, the generator's own ability to tell you it was
dying depended on a network that its own failure now degrades.

Fuel delivery is a mobile team, and mobile teams are exactly who private LTE exists to
serve. The whole loop is real. Build it as it is.

## Design idea 7: the X-ray view

A togglable view that renders the invisible: link beams between sites, Fresnel cylinders
around each beam, LTE sector coverage on the ground, tier colour on every node, and
downstream count on every tower. Green where it closes, red where it does not.

This is the "live visualisation of internet infrastructure" the project set out to build,
and it is also a genuinely useful operational tool. Held to the same standard, it is
something the team could actually look at during the event — which is a much higher bar
than "looks cool", and the right bar.

## Design idea 8: signal flow as the tutorial

The deck's pedagogy is that networks are "a finite number of concepts stacked over and
over" — complex only because they are large, like a skyscraper or a tree. Its central
exercise is following signal flow.

So make the tutorial exactly that: follow one packet from a laptop in a container at 7:30,
through the AP, the switch, the station radio, the shot to Tower 9, the shot from Tower 9
to the NOC primary, into the core, out through the ISP handoff, down the road to Gerlach.
The player physically travels the path. At the end they understand the architecture,
because they have walked it. Nothing about this needs to be simplified for a game — the
real explanation is already the good one.

## Design idea 9: towers are landmarks

On ground this flat, with a fence you cannot see across, the tallest built things are
navigational. Tower 3, Tower 9, Airport Tower, Box Tower and HEAT tower are real named
landmarks that real staff really navigate by. They should be visible from a long way off,
silhouetted, and they should be how the player orients when the dust comes in and the
Man disappears.

## Design idea 10: the job has three phases, and so does the week

- **Build.** Place points of use, raise masts, aim dishes. The Fresnel model in
  `tools/network.py` decides whether your link closes — so a badly sited POU is a mistake
  you make and then have to fix, with real geometry as the judge.
- **Event.** Respond to faults. Blast radius sets the priority queue. Dust, heat, fuel,
  a shade structure in a dish, a vehicle clipping a guy wire.
- **Strike.** Remove 300 pieces of equipment. Leave no trace applies to infrastructure
  too, and an ending that is entirely about careful removal is unusual and correct.

## Data model

Three hand-edited CSVs in `data/network/`, loaded and validated by `tools/network.py`.

- `sites.csv` — one row per physical location. `tier` and `uplink` build the tree;
  `criticality` and `customers` give the blast radius its meaning. Position by playa
  address, lat/lon, or polar — whichever you have.
- `links.csv` — one row per radio link. Azimuths are computed from site positions rather
  than entered, which is more accurate than reading a compass on a mast.
- `lte_cells.csv` — the six cells. Sector aim has to be recorded rather than computed,
  because a cell aims at an area rather than at a peer.

```
python3 tools/network.py                     # validate, report, list single points of failure
python3 tools/network.py --fail TWR-9        # blast radius of one site
python3 tools/network.py --json build/network.json
```

The tool refuses a CSV row with the wrong column count rather than silently shifting every
value one field to the left, because that parses cleanly and then lies.

### Why the propagation model can be honest here

BRC is the rare deployment where textbook propagation is not an approximation. The playa
is flat to centimetres over kilometres, there is no vegetation, nothing is above three
storeys, and the air is dry.

```
first Fresnel radius   F1 = 8.657 * sqrt(d_km / f_GHz)      metres
earth bulge (k=4/3)    h  = d1*d2 / (2 * k * R_earth)       metres
```

Over a 5 km path the earth bulge is only ~0.4 m while F1 at 5 GHz is ~8.7 m — so mast
height decides everything, which is exactly what is true on site. A game that models this
correctly is not simplifying reality; it is reproducing it.

## Live mode: UISP

The team monitors with UISP, which means the same graph can be driven by real telemetry
instead of CSV state — device up/down, signal level, throughput, uptime. The CSV is the
authored topology; UISP is the live overlay on it. Deferred until the topology is real;
see `SPRINTBOARD.md` SN-7.

## What is still needed

Real site data. The templates carry `EXAMPLE-` rows and the tool warns while they are
present. See `docs/04-tower-reference.md` for what to photograph, since the visual side
needs reference more than it needs geometry.
