# Adding a Creature's content

Each Creature is one file, `content/creatures/<id>.json`. `clownfish.json` is the example to copy. The format is defined in `src/content/schema.ts`, and `pnpm check:content` explains anything that is missing.

## Writing

- Every piece of text has two reading levels. `easy` is for ages 5 to 7: short sentences and everyday words. `full` is for ages 8 to 11.
- Use British English, metric units and plain words. Write numbers so that they sound right when read aloud.
- Say only what the source says. If a number varies between sources, use the source you cite, or a range.
- Label a reconstruction or interpretation with `"interpretation": true`.
- Never describe an animal as a villain or a monster. Describe hunting plainly and briefly.
- Never suggest touching, feeding, riding or keeping an animal.
- A `hint` helps a child to find the Creature without naming it.

## Facts

- At least three Facts, each with a `source`.
- A Fact with a `behaviour` is added when the Player sees it. The behaviour has to be one that the Creature shows: list it in `behaviour.special` if it is not one of the common ones.
- At least three Quiz questions, each answered by the Facts, with a kind `hint` and a `why`.

## Behaviour

The `behaviour` part says how the Creature lives. These settings are optional:

| Setting | What it does |
|---|---|
| `special` | Extra behaviours, such as `rest`, `feed` or `jet`. `camouflage` matches the sand, coral or seagrass beside it. `sand` lets go of a trail of sand after each meal of coral |
| `haulsOut` | Climbs out onto ice or rocks. A group goes in and out together |
| `ashore` | Also rests on dry land, so it lives on the land beside the Boat. It needs `haulsOut`. Give a number instead of `true` to say how many do, so that the others keep to the ice, as Weddell seals do at their breathing holes. Leave it out for an animal that uses only sea ice, such as the emperor penguin, or that does not come ashore at its Dive Site, such as the African penguin on the Wild Coast |
| `grazes` | Goes down to the seabed to feed |
| `eats` | With `grazes`: the plant or coral that it goes to, `seagrass` or `coral` |
| `underIce` | Shelters just below the nearest sheet of sea ice, as its `hide` behaviour |
| `feedsOn` | The Creature that it swims to when it feeds, by id. It opens its mouth only when it gets there. Calm Mode turns this off |
| `scavenges` | Walks to a large dead fish on the seabed to feed. The Dive Site then has two of them, and these animals live around them. It needs `feed` in `special` and the `bottom` style |
| `hunts` | The Creature that it hunts, by id. Calm Mode turns this off, and the Fact is then given for watching the hunter swim |
| `shelters` | Lives among the roots of mangrove trees, and moves from one tree to the next. It needs a Dive Site with mangroves |
| `buries` | Covers itself with sand when it hides, so that only its back shows. It needs `hide` in `special` |
| `holds` | Holds on to a plant with its tail, as seahorses do. The only plant so far is `seagrass`, which has to grow at the Dive Site |
| `clings` | Rides on another animal, as a sharksucker does, and now and then swims beside it. `to` names the animal, and `at` says where it holds on, as parts of that animal's length |
| `wades` | Walks along the edge of the sea at low tide, as an oystercatcher does. Its `depth` can go below 0, which is dry. It needs the `bottom` style |
| `rare` | Seen on only some Dives. Never make a rare Creature part of something that a Player needs |

## Birds and flyingfish

A bird with the `fly` style stays `air` metres above the water, and can be Scanned by somebody with their head above the surface. Keep `air` low, about 3 to 8 metres. These can be in its `special`:

| Behaviour | What it does |
|---|---|
| `glide` | Soars on stiff wings |
| `feed` | Comes down and takes food from the surface, without going in |
| `hunt` | The same, and never in Calm Mode |
| `plunge` | Drops into the sea, as deep as its `depth` allows, and comes up again. A bird with the `float` style dives from the surface |

A fish with `glide` leaves the water with its shoal, glides above the waves and drops back in.

## Night and seasons

A Creature is there at any time unless its `behaviour` says otherwise.

- `behaviour.when` is `day` or `night` for one that is only there then. `behaviour.night` is for one that stays and changes: `asleep` is `rest` in the open or `hide` out of sight, or give the `style`, `depth` or `special` that differs.
- Either one also needs a `night` note beside `behaviour`, with a `text` and a `source`.
- `behaviour.seasons` lists the seasons when it is there, at the Dive Site's own seasons. It needs a `season` note, also with a source.

The Boat and the Logbook show these notes. Leave them out when no source describes a change. `green-turtle.json` and `adelie-penguin.json` are examples.

## Animals that live at a vent

`"vent": [nearest, furthest]` in `behaviour` keeps a Creature that far from a chimney's wall, in metres. Without it, the Creature spreads over the whole Dive Site.

## Prehistoric animals

- `lived` gives the first and last time the animal lived, in millions of years ago, and the source.
- A Dive Site marked `"reconstruction": true` also needs `ago`, the time that it shows. The build fails if any Creature there did not live at that time.

## Facts about a place

A Dive Site can have `facts` of its own, with both reading levels and a source. They are listed on the page where a Dive is planned. The Captain also says a Fact on arrival if its `when` is `arrive`, or later if it is `landmark`: near the first chimney at a vent, or at the floor of the Mariana Trench.

## Sources

Sources live in `content/sources/*.json`. Prefer scientific bodies, museums and government agencies. Open the page and confirm that it supports the Fact before you cite it.

## Checking by a person

The build proves that a source is present, not that a Fact is true. After checking every line against its source, the reviewer adds an entry to `content/reviews.json`:

```json
{ "clownfish": { "by": "Name", "role": "Marine biologist", "expert": true, "date": "2027-02-01", "hash": "0123456789ab" } }
```

Leave out `expert` when the reviewer is not a marine biologist, such as the owner. The Logbook then keeps saying that no expert has reviewed the Facts.

Run `pnpm check:content --hashes` to print the current hashes. If the content changes later, the hash no longer matches and the Creature needs checking again. `pnpm check:release` fails until every Creature has been checked.

### Creatures that wait for that check

The 50 Creatures of #377 stay Supporting Life until a person has checked them. Each has its page in `content/creatures` and an entry with the same `id` in `content/life`, and the build checks that the two describe the same animal. While it waits it is in the sea but cannot be Scanned, and it has no page on the website.

- `pnpm facts --waiting` makes the sheet for the person who checks them.
- `SHOW_UNCHECKED=1 pnpm dev` opens all of them, to try them in the game. Never use it for the site that Players visit.
- An entry in `content/reviews.json` turns one into a Creature in the next build. Its narration, picture and questions are already there.

To add another Creature in this way, write both files. Badges for a whole Dive Site do not count these Creatures, so nobody loses a Badge that they have earned.

## Another language

Text is looked up through `content/languages/<code>.json`, which maps each English string's key to its translation. Adding a language adds files and changes no code.
