# The trial of new models

This records the trial that #333 asks for. **It is finished.** All 10 animals are made, and the owner approved the last of them on 1 January 2027, so batches 1 to 4 can start.

## Where each one stands

| Animal | Where it lives in the game | Approved by the owner |
|---|---|---|
| Great white shark | Kelp forest | Yes, 1 January 2027 |
| Polar bear | Arctic sea ice | Yes, 1 January 2027, and again after it changed. A gap in one leg is closed, the pads of its paws show, and its coat is slightly whiter |
| Red lionfish | Tropical reef | Yes, 1 January 2027 |
| Hawksbill turtle | Tropical reef | Yes, 1 January 2027 |
| Giant Pacific octopus | Kelp forest | Yes, 1 January 2027 |
| European lobster | Scottish coast | Yes, 1 January 2027 |
| Blue-footed booby | Galápagos | Yes, 1 January 2027 |
| Harbour seal | Kelp forest | Yes, 1 January 2027 |
| Sloane's viperfish | Deep ocean | Yes, 1 January 2027 |
| Compass jellyfish | Scottish coast | Yes, 1 January 2027 |

To look at them, run `pnpm review` and find them under Supporting Life for their Dive Site. Each is shown beside the photographs that it was modelled from.

## Today's standard against a higher one

Each was built twice from the same sculpture. Only the closest version differs. Medium and Low are the same. Each picture is part of a large drawing, so it shows more detail than a Player sees on most screens.

| | Today's: 26,000 triangles, 2K | Higher: 100,000 triangles, 4K |
|---|---|---|
| Great white shark | ![Great white shark close up, today's standard](model-trial/great-white-shark-head-today.webp) | ![Great white shark close up, higher standard](model-trial/great-white-shark-head-high.webp) |
| Polar bear | ![Polar bear close up, today's standard](model-trial/polar-bear-head-today.webp) | ![Polar bear close up, higher standard](model-trial/polar-bear-head-high.webp) |
| Red lionfish | ![Red lionfish close up, today's standard](model-trial/red-lionfish-head-today.webp) | ![Red lionfish close up, higher standard](model-trial/red-lionfish-head-high.webp) |
| Hawksbill turtle | ![Hawksbill turtle close up, today's standard](model-trial/hawksbill-turtle-head-today.webp) | ![Hawksbill turtle close up, higher standard](model-trial/hawksbill-turtle-head-high.webp) |
| Giant Pacific octopus | ![Giant Pacific octopus close up, today's standard](model-trial/giant-pacific-octopus-head-today.webp) | ![Giant Pacific octopus close up, higher standard](model-trial/giant-pacific-octopus-head-high.webp) |
| European lobster | ![European lobster close up, today's standard](model-trial/european-lobster-head-today.webp) | ![European lobster close up, higher standard](model-trial/european-lobster-head-high.webp) |
| Blue-footed booby | ![Blue-footed booby close up, today's standard](model-trial/blue-footed-booby-head-today.webp) | ![Blue-footed booby close up, higher standard](model-trial/blue-footed-booby-head-high.webp) |
| Harbour seal | ![Harbour seal close up, today's standard](model-trial/harbour-seal-head-today.webp) | ![Harbour seal close up, higher standard](model-trial/harbour-seal-head-high.webp) |
| Sloane's viperfish | ![Sloane's viperfish close up, today's standard](model-trial/sloanes-viperfish-head-today.webp) | ![Sloane's viperfish close up, higher standard](model-trial/sloanes-viperfish-head-high.webp) |
| Compass jellyfish | ![Compass jellyfish close up, today's standard](model-trial/compass-jellyfish-head-today.webp) | ![Compass jellyfish close up, higher standard](model-trial/compass-jellyfish-head-high.webp) |

The whole of each animal is in the `model-trial` folder too. The largest differences are in thin parts: the lionfish's spines and the octopus's web.

| | Today's size | Higher size | Today's time to draw 12 | Higher time to draw 12 |
|---|---|---|---|---|
| Great white shark | 0.85 MB | 2.16 MB | 0.32 ms | 0.70 ms |
| Polar bear | 0.98 MB | 2.56 MB | 0.28 ms | 0.74 ms |
| Red lionfish | 1.23 MB | 2.44 MB | 0.34 ms | 0.58 ms |
| Hawksbill turtle | 0.82 MB | 2.20 MB | 0.28 ms | 0.68 ms |
| Giant Pacific octopus | 1.70 MB | 3.77 MB | 0.36 ms | 0.80 ms |
| European lobster | 1.49 MB | 2.88 MB | 0.34 ms | 0.56 ms |
| Blue-footed booby | 1.00 MB | 2.20 MB | 0.24 ms | 0.64 ms |
| Harbour seal | 0.73 MB | 1.86 MB | 0.28 ms | 0.62 ms |
| Sloane's viperfish | 0.79 MB | 1.74 MB | 0.26 ms | 0.50 ms |
| Compass jellyfish | 0.70 MB | 1.71 MB | 0.44 ms | 0.90 ms |
| **Average** | **1.03 MB** | **2.35 MB** | **0.31 ms** | **0.67 ms** |

At these averages, 500 models would be 0.51 GB at today's standard and 1.18 GB at the higher one. The whole site may be 0.95 GB.

The drawing times are the middle of 109 turns on one Mac that was busy with other work, with the two versions drawn in turn. They compare the versions with each other. They are not frame rates of the game. In the game, with the shark, the bear and the full Casts of #336, before the other eight and the models of #344 to #353 were added, this Mac (Apple M5 Max, 1440 by 900, High) drew the kelp forest at 194 frames a second, the reef at 294 and the Arctic at 310. The slowest hundredth of frames were at 85, 147 and 145. It is much faster than a typical laptop. **Frame rates on the two reference devices of [section 13](../product-requirements-document/deepwonder-prd.md#13-non-functional-requirements) are not measured**, because nobody here has the laptop or the iPad. The device tests are in [before-release.md](../guides/before-release.md).

## The standard and the budget

The owner approved this on 1 January 2027:

- **Today's standard**: 26,000 triangles and 2K for High, 6,500 and 1K for Medium, 1,150 and 256 pixels for Low. The higher one looks almost the same, even with the head filling the screen.
- **0.93 MB on average** for each new model. It was 0.72 MB at first, and the owner agreed to 0.93 MB later the same day, because that is what the new models really come to. They fit in 950 MB with narration at 32 kbit/s. `pnpm check:size` works this out from `content/coming.json`.
- **Up to 1.2 MB for one animal with fur or feathers**, because fine hair does not compress well. The 10 animals here average 1.03 MB, so the fish, corals and objects have to stay under 0.93 MB.

## Free scans that were looked for

CC0, CC BY and public domain models were looked for before anything was made, on Sketchfab, in the Smithsonian's collection and in the Objaverse index.

| Animal | Result |
|---|---|
| Great white shark | Several say that they are CC BY. None could be used: the uploader could not be shown to be the author, or the shape was wrong |
| Polar bear | None with a licence that could be trusted |
| Giant Pacific octopus | One that can be trusted, by ffish.asia. It is a dead animal with its arms in a bunch, so it could not crawl or swim. Not used |
| Hawksbill turtle | One that can be trusted, by Auckland Museum. It is a dried specimen with its flippers folded in. Not used |
| Red lionfish | One that can be trusted, by ffish.asia, but of another species, the luna lionfish. Not used |
| European lobster | Only one claw, by the RISD Nature Lab. Not used |
| Blue-footed booby, harbour seal, Sloane's viperfish, compass jellyfish | None with a licence that could be trusted |

A licence on a sharing site is only what the uploader says. A model that looks as if it came from a commercial game is refused, whatever its page says.

## What was learnt

- Sculpting in clay, with details baked into the textures, gives far better heads and skin than building from tubes. [The guide](../guides/adding-a-model.md#a-sculpted-animal) explains it.
- Separate locks of hair looked like splinters close up. Fur that is part of the sculpture looks better and saved a quarter of the size.
- The side view hides mistakes in a face. The bear's nose, eyes and mouth were right only after its front was compared with a photograph taken from the front.
- Claws, ears and teeth need their share of the triangles set aside, or they collapse into spikes.
- Limbs with joints hold together while swimming, standing and at every distance. The bear paddles with its front paws and trails its back legs.
- Medium and Low need their own look beside the photographs. Most of the mistakes that were found late were there, on the front or underneath.
- Thin parts suffer most when a model is made lighter. Frills and threads are now built for each version, and stripes on a spine are read again from the sculpture. Setting the two standards side by side is what showed the smeared stripes.
