# Adding a model

`pnpm models` turns one source model into three detail levels (High, Medium and Low), compresses them and records the licence. It needs [Blender](https://www.blender.org/) 4 or later on the command line.

## From a free source

1. Check the licence on the page of the original author, not on a copy. Only CC0, CC BY and public domain are accepted. "Free download" is not a licence.
2. Add an entry to `tools/models/sources.json` with the title, author, licence, page, download address and SHA-256 of the file. The build stops if the file changes later.
3. Add an entry to `tools/models/scans.json`. `src` names the source, and `head` says which way the animal faces in the source file.
4. If the animal was modelled in a bent pose, add `unbend` to straighten it. The mosasaur and elasmosaur are examples.
5. If its colours do not match the species, add `recolour`. The anglerfish and the krill are examples.
6. If the flippers are too short, add `flippers` with where they leave the body, how much longer to make them and how far to sweep them back. The humpback is an example.
7. If the version for far away falls apart, add `low` with more triangles and a smaller error. The giant squid is an example.
8. Run `pnpm models <name>`.

## Made for this project

1. Add the shape to `tools/models/species.py` (animals) or `scenery.py` (everything else). Copy an animal with a similar body.
2. Work from photographs of the real species. Check its proportions, colours, markings and size against at least two references.
3. Run `pnpm models <name>`.

To give a scan of a faded museum animal its living colour, add `dye` to its entry in `scans.json`.

Some scans, such as corals, stay heavy on Medium and Low because the normal tool cannot join their loose parts. Add `less`, with the number of triangles for Medium and for Low, and Blender makes those two instead. Look at the result with `node scripts/look.mjs`. If thin parts turn into spikes, ask for more triangles.

## Supporting Life

The new animals, corals, plants and landmarks of [the 500 models](../research/new-models.md) are Supporting Life until they get a page of their own. They need no code in `src`.

1. Put the shape in the file of its batch in `tools/models/life`, in the table `S`. `UNIT` says which side of the model is 1 long: `y` (nose to tail, the usual one), `x` (width), `z` (height) or `max`.
2. Put the entry in the file with the same name in `content/life`. `src/content/schema.ts` explains every field, under `LifeAnimal` and `LifeThing`. It needs a source that shows that it lives there, and at least two references that the model was compared with, each with what was checked.
3. Put new sources in `content/sources`.
4. Run `pnpm models <name> --no-record`, then `node scripts/look.mjs <name>`. This makes one sheet of pictures in `.cache/looks`: from five sides, moving through one beat, at rest, and on Medium and Low. Compare it with photographs, and repeat until it matches.
5. Run `node scripts/look-dive.mjs <site>`, which swims up to everything there in the game and takes a picture of each. `--only`, `--time` and `--season` choose what to see. Something may be hidden behind a rock or a plant, so look again before you change it.
6. When the batch is finished, run `pnpm models --skip-blender <names>` without `--no-record`, which writes the credits, and `node scripts/life-list.mjs`, which writes [the list](../research/supporting-life-models.md). For an animal of the tropical reef, run `pnpm cast-sizes` too.

A diver could swim through a large thing, so give it `solid`: its radius and height as parts of its size, and `length` or `across` when it is long. A clear animal gets `clear` in its `look`. Above 0.4 it is drawn like glass, faint in the middle and bright at the edges, with dark organs inside.

An animal here can never be Scanned: it is in `dive.life` and not in `dive.agents`. To make it a Creature later, write its page in `content/creatures` and keep its entry here. [It becomes a Creature once a person has checked the page](adding-creature-content.md#creatures-that-wait-for-that-check).

Shapes that several batches share are in the same folder. `bodies.py` has sharks, bony fish, whales, flying birds and turtles, each drawn from an outline and a function that paints what is special about the species. `parts.py` has boxes, turned pieces, hulls, planks, rails, ropes and sails for things that people make, with paint for wood, metal and wear.

### Where a thing stands

A thing usually stands by chance, inside its depth band. These fields in its entry change that:

| Field | What it does |
|---|---|
| `at` | The exact place of each one: across, along and how far it is turned. Use it for landmarks, so that a Player finds them |
| `up: "surface"` with `rides` | It floats. `rides` is how far its middle is above the water, in metres. Below 0 it hangs under the surface |
| `up: "ceiling"` | It hangs from the roof of a cave |
| `place: "vents"` | Beside the chimneys of a vent field |
| `place: "holes"` | At each breathing hole in the ice |
| `place: "far"` | On the horizon, outside the Dive Site, such as an oil platform |
| `place: "boat"`, with the site `boat` and `deck` | On the deck of the Boat. The middle version of these is part of the first download |
| `solid` | Nobody swims through it. `length` fills it from front to back, for a wreck, and `across` from side to side |
| `period` | When it was made or used, for a find from history |

One model can stand at several Dive Sites: write one entry for each, and name the shared model in `model`.

### Litter

A new kind of litter needs a model called `litter-<kind>` and an entry under `litter` in `content/captain.json`, with its name, a sourced Fact, its size, and `never` for Dive Sites where nobody lives close enough to have dropped it. Each Dive Site goes on in the list where the one before it stopped, so that together they have every kind. Then run `pnpm narrate`.

### A body with limbs

`tools/models/body.py` fuses lofts, tubes and balls into one skin, so that no limb shows a gap or a fold. The bearded seal in `tools/models/life/arctic.py` is an example.

- `loft(path, wide, high)` is a solid piece along a path. `ball(c, r)` is a solid lump.
- `hard` is a `lib.Model` for what is thin or hard: eyes, claws, teeth, feathers, whiskers and thin fins.
- `build(name, paint, voxel, relief)` makes High, Medium and Low. `paint(p, n)` gives the colour of points of the skin from their place and the way they face. `relief` gives the fine height, such as scales or wrinkles. Details smaller than `voxel` disappear from the skin, so put them in `relief` or `hard`.
- `near(p, tag)` tells `paint` which points belong to a piece, such as a flipper.

### A sculpted animal

`tools/models/sculpt.py` shapes an animal in clay and bakes its fine detail into the textures. Use it for large animals that are seen close up. The 10 animals in `tools/models/sculpted.py` are examples, and [the trial](../research/model-trial.md) shows them.

- `Clay(low, high, step)` is the block. `ball` and `limb` add to it and round off where they meet, and `cut=True` takes away. `blade` makes a fin.
- `sheet` adds a flipper, a wing or the web of a foot that grows out of the body without a seam. `rope` adds a long arm that bends, such as an octopus's.
- `push(ob, f)` moves the skin by `f(p, n, o)`, for muscle, folds and fur.
- `orb` and `cone` make eyes, teeth and claws. Their number is 5 or more, which keeps them apart from the skin.
- `tube` makes a thread, such as a feeler or a tentacle. `join` puts these separate pieces with the body. They are painted straight from the light version, because a ray could find the fin beside them.
- `scales` lays scales, plates or cells over the skin for `paint`.
- `finish(name, high, paint, ...)` bakes all three versions. `paint(k)` gives colour, height and roughness for each point. `rig` gives the joints.
- `detail(p)` is near 1 where triangles must be kept, such as the face, ears and claws. Without it they collapse on High.
- `thin` names parts that only High has, such as whiskers.
- `light(triangles)` makes each light version itself. Frills and threads need it, because thinning crumples them. The compass jellyfish is an example. Give each of its pieces its own place in the texture.
- Look at the front, the underside, Medium and Low beside the photographs, not only the side on High. Most mistakes in the trial were there.
- `STANDARD=high` bakes 100,000 triangles and 4K, which only the trial uses. `pnpm models` still limits what it publishes to today's standard.

### Joints

`joint(name, pivot, axis, parent)` adds a joint, and `move=[(t0, t1, joint)]` on a piece says from where along the piece it takes over. A joint swings by `amp` round `bias` while the animal moves, and turns to `rest` when it hauls out, rests or hides. For a stance and a swing, give `keys`: the angle at 8 to 16 even moments of one beat. Hard parts move with the skin under them, unless `moves(...)` says otherwise.

The joints travel inside the model file, and the game turns them in the shader, on every level of detail. `motion` in the entry then bends the whole body. `heave`, `sweep`, `eel`, `ripple` and `squid` move only the body, so they go together with joints. `pulse` is for a jellyfish with its bell at the top of a tall model.

## Light organs and special poses

- Paint the organs with `organs` in `species.py`, which also makes them shine. In `src/world/looks.ts`, `lights` says where the light in the water round them is, so that a tiny light can still be found in the dark.
- `pose` in `looks.ts` is what an animal does with its shape, such as the gulper eel opening its jaws. `make.py` prints how far it moved and scaled each model, which gives the numbers for a hinge.

## A part for the Avatar

`pnpm avatar` builds these from `tools/avatar`, and `pnpm avatar <name>` builds one. Clothes are in `parts.py`, and their colours and surfaces are named there too. Check a new part on every body, sitting and swimming, on High and on Low. [The findings](../research/avatars.md) give the size budget.

## A Badge or an Upgrade

`pnpm awards` models all of them in Blender from `tools/awards`, takes their pictures and bakes their surfaces, and `pnpm awards badge-first-scan` makes one. Badges are in `badges.py` and Upgrades in `upgrades.py`. While you work on a shape, `pnpm awards --quick <name>` takes only a small picture, in `.cache/awards/pictures`.

- The kind of Badge sets its frame: a gold porthole for discovery, a steel hexagon for learning, and a gold ring with kelp for conservation.
- Each one has a picture for lists, a full model of up to 90,000 triangles with 2K textures, and a light model for slow devices and offline play.
- The page makes them grey and faint until they are earned, so there is no second set of files.
- An animal from the game can be used with `model('clownfish', ...)`. Its author is then credited with the Badge.

## Then

- Set the size in metres in the Creature's file. The game scales the model from it.
- Run `node scripts/thumbs.mjs <name>` to make the Logbook picture.
- Look at the model beside photographs, from Scan distance on High and from normal distance on Low.
- Run `pnpm make-docs`, which makes its page in [the model pages](../models/README.md). If the model is not in `content`, such as a coral or a rock, give it a name and a description in `tools/docs/models.json`. After you change a model that already has pictures, run `node scripts/model-pictures.mjs <name>` first.
- Run `pnpm check:content`. It fails if a file has no source, author or licence, if one of the three detail levels is missing, or if a Creature has less than 2K on High.
- Compare it with [the quality benchmark](../research/quality-benchmark.md).

An animal that lives in a swarm can have `crowd` in `src/world/looks.ts`. It draws that many small pictures round each model, which costs far less than more models.

High keeps textures of 2K and up to 26,000 triangles. A free source with smaller textures is enlarged to 2K, which stops it from looking blurred but adds no real detail. Say so in [the model list](../research/models.md).

A coral or plant with many branches is built with `Grown` in `lib.py`. It joins every branch into one skin and makes its own version for each distance. `pnpm models` stops when a model is in none of its scripts, because nobody could then say where it came from.

 Plants, rocks and litter appear in large numbers, so they are lighter.
