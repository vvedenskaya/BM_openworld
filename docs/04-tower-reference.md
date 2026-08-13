# Photographing the towers

Yes — upload them. Photos of the real sites are the single most valuable art input this
project can get, and they are cheap to take now and impossible to take in January. But it
is worth being precise about what happens to them, because the honest pipeline is not the
one people usually expect.

## What photos can and cannot do

**They do not become towers by themselves.** Photogrammetry — reconstructing 3D geometry
from many overlapping photos — fails on almost every property a comms tower has: thin
lattice members seen against a bright featureless sky, highly repetitive structure that
confuses feature matching, galvanised metal and dish faces that are specular rather than
matte, guy wires that are a few pixels wide, and a subject you cannot orbit at close range
from all sides. Point a photogrammetry app at a scaffold tower and you get an expensive
cloud of noise.

**They are how the tower gets built correctly anyway.** Four separate jobs, all of them
load-bearing:

1. **Part identification.** A tower is an assembly of standard commercial products —
   a scaffold or Rohn 25G mast, dishes of specific diameters, sector antennas, radios,
   mounts, enclosures. A photo clear enough to read a model number turns "some kind of
   dish" into a specific object with published dimensions that can be modelled to spec.
   This is worth more than any amount of geometry capture.
2. **Assembly reference.** How it is actually guyed, how it is ballasted on ground that
   cannot be dug, where the cable enters, what is zip-tied where, which side is sun-faded,
   how much dust sits in the horizontal members. This is the entire difference between a
   generic tower and *your* tower, and none of it can be guessed.
3. **Texture and material source.** Dust accumulation, paint wear, labels, cable jacket
   colour, the specific grey of a weathered dish. These can be sampled directly.
4. **Auditing.** The project's reference discipline is to put a render next to a
   photograph and look at both. Without the photograph there is no audit, only opinion.

**Photogrammetry does work — on the other things at the site.** Containers, generators,
trailers, ballast blocks, equipment cabinets, road cases, cable spools, pallets. These are
chunky, matte, opaque, and you can walk all the way around them. Those scans are excellent
and easy, and they are most of what makes a site look inhabited rather than staged.
Epic's **RealityScan** is free on a phone and exports straight into the Unreal ecosystem;
**Meshroom** is free on the desktop.

So the pipeline is: photograph everything, scan the chunky things, identify the parts,
model the tower from identified parts, and use the photos to judge whether the result is
right.

## The shooting list

Per tower site, in rough priority order. Twenty minutes per site gets all of it.

**Silhouette first.** Four shots from roughly 20–30 m out, one from each side, camera held
at about chest height rather than tilted up. Silhouette is what reads at distance in a
flat city, and a level camera gives geometry that is not keystoned into uselessness.

**The base.** How it meets the ground: ballast, outriggers, stakes, the plate, whatever is
holding it down. On flat open ground the base is a large part of why a structure looks
real, and it is the part reference photos almost always omit.

**Every antenna, twice.** Once straight on to the face, once from the side showing the
mount bracket, the tilt, and where the cable enters the back. Do this for each dish and
each sector separately, even when they look identical.

**Anything with writing on it.** Model numbers, labels, serials, asset tags, warning
stickers. Get close enough to read them. This is the part that turns modelling from
guesswork into specification.

**Cable runs.** How bundles are dressed down the mast, where they enter the enclosure,
how they cross the ground, how they are protected.

**Context.** One wide shot showing the site in its surroundings — the ground around it,
the vehicle tracks, what is next to it, the container or trailer it serves.

**Scale.** At least one frame with a person or something of known size in it. Failing
that, note the mast height, which we need for the link model regardless.

**Light.** If you can, the same tower in flat midday light and again at golden hour. If
it is lit at night, a night shot too. Midday for material, golden hour for form, night
for what it contributes to the city after dark.

**For anything you want scanned in 3D** — container, generator, cabinet — walk a complete
circle at two heights, 40–60 photos with heavy overlap between consecutive frames, in even
light. Overcast or shade is better than hard sun, because moving shadows bake into the
result as if they were paint.

## Practical notes

Shoot at the highest quality the camera offers and turn off portrait mode, aggressive HDR,
and any beautification — these fabricate detail and blur edges, which is exactly wrong for
reference. Leave GPS/location tagging on if you are comfortable with it; it saves
correlating photos to sites by hand later.

**Shoot in the warehouse, not only on the playa.** Any gear you handle before deployment
is far easier to photograph well: controlled light, no dust, and you can orbit a dish on a
bench and get a genuinely usable 3D scan of it. A single clean scan of one dish model
serves every instance of that dish in the city. Pre-deployment staging is the best
photogrammetry opportunity this project will get, and it comes before the hard part of the
job rather than during it.

## Where to put them

```
reference/network/<site_id>/          matching the site_id in data/network/sites.csv
reference/network/_gear/<model>/      per equipment model, for parts shared across sites
```

Any filename is fine; a note of what it is beats a tidy naming scheme. Drop them in the
chat and they will be filed. `reference/` is gitignored for weight, so the photos stay
local — which also means nothing operational leaves the machine before you choose to
publish.

## What to tell me when you send them

Site id or name, roughly where it is (playa address or GPS), the mast height if you know
it, and anything that is not obvious from the picture. If you do not know the mast height,
say so — an estimate flagged as an estimate is useful and a confident wrong number is not.
