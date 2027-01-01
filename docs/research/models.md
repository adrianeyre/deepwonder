# Models for the Creatures

This records where every Creature's model comes from, as task #25 asks. It is built from `content/assets.json` and from the model files, so it describes what is in the game. The Supporting Life, which cannot be Scanned, has [its own list](supporting-life-models.md).

## Result

- All 117 Creatures have a usable model. 96 were made for this project in Blender, and 21 come from free sources.
- Only CC0, CC BY and project-made models were used. A model without a clear licence was left out.
- Nothing needs to be bought. The budget for models is £0, and no paid work was ordered. If that ever changes, the terms must allow redistribution in writing.
- No Creature had to be swapped because of a missing model. The white marlin replaced the sailfish, which had been considered for open blue water.
- The game moves most Creatures in the way that their species swims, walks or crawls, using the shape of the body. Those made again with limbs, such as the walrus, the otters, the crabs and the turtles, have joints, as [ADR 0024](../architectural-decision-record/0024-joints-for-animals-with-limbs.md) decided for [the Supporting Life](supporting-life-models.md). Neither needs animation files.

## Where the source is weaker

Every Creature now has textures of 2K on High, but 17 of them started smaller, because that is the largest that their free source offers: African penguin, Antarctic krill, Baikal seal, Bottlenose dolphin, Clownfish, Elasmosaur, Emperor penguin, Galápagos penguin, Giant isopod, Humpback anglerfish, Humpback whale, Mosasaur, Narwhal, Orca, Sardine, Yellow seahorse, Yellowfin tuna. `pnpm models` enlarges these smoothly and adds fine grain, so skin does not look blurred at Scan distance. That does not add real detail, so these are still the first to replace if better sources appear.

## Made again beside photographs

Seven of the first 24 did not look real beside photographs of their species, so they were made again in Blender. The owner still has to approve them with `pnpm review`.

- **Giant clam**: the free scan was of an empty shell. The new one has deep folds that fit together, a crust of algae, and a brown mantle with its two openings. On 1 January 2027 the mantle was made again: it is thick and wavy, swells up over both lips and hides them, and has shining blue-green spots.
- **Adélie penguin**: the free model had a smooth, toy-like body, orange feet and a loose tail. The new one has feathers, pink feet, a brush of a tail and flippers with white edges.
- **Weddell seal**: it has a small, blunt head on a heavy body, and streaked blotches instead of round spots.
- **Blacktip reef shark**: the free model was very plain. The new one has black tips with a white edge on every fin, five gill slits and the pale band along its side.
- **Day octopus**: the free scan was of another species, the common octopus. The new one has a raised head, eight arms with two rows of suckers, and golden eyes with a dark bar. The game raises its skin into bumps and changes its colour when it hides.
- **Steephead parrotfish**: the free model did not have the shape of this species. The new one has the steep forehead, blue-green scales with fine edges and a beak.
- **Vampire squid**: the first one shone like plastic and had pale ribs like an umbrella. The new one has dull, dark skin with colour cells, thick arms, a web that hangs in folds between them, fins like ears, and eyes set in a lid of skin.

The other 27 models on the agreed list in [remakes.md](remakes.md) were sculpted beside photographs in January 2027 for #334. The owner has not approved them yet. Three of them also changed in the game:

- **Portuguese man o' war**: its float now rides at the surface, as its page says, and its tentacles hang below. Before, it could drift up to a metre down.
- **Upside-down jellyfish**: the edge of its bell lifts and sinks to push water over its arms.
- **Whale shark and basking shark**: the mouth is closed, and opens to feed.

The hadal sea cucumber was modelled on sea pigs, its near relatives, because there are few pictures of its own species.

Both penguins are modelled as they stand. The game straightens the neck when they swim.

## Changed to match living animals

- The free dumbo octopus was a flapjack octopus, which is a different animal with very small fins. It was replaced with a *Grimpoteuthis* made for this project, modelled on photographs that NOAA took off Puerto Rico in 2015.
- The giant isopod is a scan of a preserved animal, which had turned brown. It was given the pale lilac of a living one.

## Changed to match the fossils

- The free mosasaur and elasmosaur were modelled in a bent pose. Both were straightened, so that they bend only as they swim. The elasmosaur's neck was made longer, because about 7 of its 10.3 metres were neck.
- Archelon is built from a green turtle. It was painted with leathery skin and no scales on its shell.
- The mosasaur was darkened, because its page says that scientists think it was dark. The colours of the other three are guesses. The game labels the whole sea as a reconstruction.

## The first 24 Creatures

| Creature | Model | Author | Licence | Triangles on High | Texture on High | Rating |
|---|---|---|---|---|---|---|
| Blacktip reef shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Clownfish | [Clownfish](https://sketchfab.com/3d-models/ba24a46bfa464cd2b59f5f6fcb718ad5) | Bindestrek | CC BY 4.0 | 10,010 | 2048, enlarged from 1024 | Ready |
| Day octopus | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Giant clam | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Green turtle | [Green Turtle](https://sketchfab.com/3d-models/6ec6be4b91564ffe9005f27ad911bbdf) | Bohdan Lvov | CC BY 4.0 | 26,000 | 2048 | Ready |
| Reef manta ray | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Steephead parrotfish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Yellow seahorse | [Seahorse](https://sketchfab.com/3d-models/2651aa6a55944f34abdd12f29dcf99a2) | Rigsters | CC BY 4.0 | 25,998 | 2048, enlarged from 1024 | Ready |
| Adélie penguin | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Antarctic krill | [Game asset - Planktomania - Krill](https://sketchfab.com/3d-models/f8a4d1ba05bc46ccaf32ed6cd7e40ce9) | yannoch | CC BY 4.0 | 19,840 | 2048, enlarged from 1024 | Ready |
| Blackfin icefish | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Emperor penguin | [Пингвин императорский | Emperor penguin](https://sketchfab.com/3d-models/c698d3e3f4564103a7bbf1ce4b9fdf3e) | darwinmuseum.ru | CC BY 4.0 | 26,000 | 2048, enlarged from 1024 | Ready |
| Humpback whale | [Game-ready Humpback Whale](https://sketchfab.com/3d-models/da07e3ff73914ff28d2b8cf9da794036) | Allie2k | CC BY 4.0 | 25,999 | 2048, enlarged from 1024 | Ready |
| Leopard seal | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Orca | [Killer Whale](https://sketchfab.com/3d-models/63b680d7e58f463a9868ed7bf163094a) | Abner Wu | CC BY 4.0 | 18,432 | 2048, enlarged from 1024 | Ready |
| Weddell seal | Made in Blender for this project | deepwonder | Project-made | 25,656 | 2048 | Ready |
| Dumbo octopus | Made in Blender for this project | deepwonder | Project-made | 25,705 | 2048 | Ready |
| Giant isopod | [Giant Isopod](https://sketchfab.com/3d-models/46469c568b3743ec8fb4bb711949d49a) | RISD Nature Lab | CC BY 4.0 | 25,996 | 2048, enlarged from 1024 | Ready |
| Giant squid | [Squid](https://sketchfab.com/3d-models/2e211c13614b433ab6191a814364dacd) | Morphin | CC BY 4.0 | 25,999 | 2048 | Ready |
| Gulper eel | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Humpback anglerfish | [Anglerfish 3D](https://sketchfab.com/3d-models/f39c6c7bf3454a50877ca0f2c7f07cb9) | Vipin Bhonde | CC BY 4.0 | 17,796 | 2048, enlarged from 1024 | Ready |
| Sperm whale | [Sperm Whale](https://sketchfab.com/3d-models/68ae06c65d65410f87b0c50347c7898d) | Christian Gentry | CC BY 4.0 | 25,999 | 2048 | Ready |
| Spotted lanternfish | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Vampire squid | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |

## Later Creatures

| Creature | Model | Author | Licence | Triangles on High | Texture on High | Rating |
|---|---|---|---|---|---|---|
| Amazon river dolphin | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Amazonian manatee | Made in Blender for this project | deepwonder | Project-made | 25,022 | 2048 | Ready |
| Giant otter | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Red-bellied piranha | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Silver arowana | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Tambaqui | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Beluga | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Bowhead whale | Made in Blender for this project | deepwonder | Project-made | 24,090 | 2048 | Ready |
| Narwhal | [Narwhal or narwhale (Monodon monoceros)](https://sketchfab.com/3d-models/38c3d6a171f14186a1c482c7030fb178) | Cosmic_dust | CC BY 4.0 | 25,998 | 2048, enlarged from 1024 | Ready |
| Polar cod | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Ringed seal | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Walrus | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Baikal giant amphipod | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Baikal seal | [Seal/Baikal/Непра](https://sketchfab.com/3d-models/fb79ae1e6021481f819f34ebc2dcaecd) | fedalina | CC BY 4.0 | 26,000 | 2048, enlarged from 512 | Ready |
| Baikal sturgeon | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Baikal yellowfin sculpin | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Golomyanka | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Omul | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Blue shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Blue whale | Made in Blender for this project | deepwonder | Project-made | 25,440 | 2048 | Ready |
| Ocean sunfish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Portuguese man o' war | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| White marlin | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Yellowfin tuna | [Tuna Fish](https://sketchfab.com/3d-models/c5fad940863f47f784d792ca95e16b42) | GoldenZtuff | CC BY 4.0 | 25,997 | 2048, enlarged from 1024 | Ready |
| Blind swamp eel | Made in Blender for this project | deepwonder | Project-made | 18,318 | 2048 | Ready |
| Mayan cichlid | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Mexican blind brotula | Made in Blender for this project | deepwonder | Project-made | 23,718 | 2048 | Ready |
| Remipede | Made in Blender for this project | deepwonder | Project-made | 25,794 | 2048 | Ready |
| Yucatán cave shrimp | Made in Blender for this project | deepwonder | Project-made | 23,600 | 2048 | Ready |
| Yucatán tetra | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Ammonite | Made in Blender for this project | deepwonder | Project-made | 21,254 | 2048 | Ready |
| Archelon | [Green Turtle](https://sketchfab.com/3d-models/6ec6be4b91564ffe9005f27ad911bbdf) | Bohdan Lvov | CC BY 4.0 | 26,000 | 2048 | Ready |
| Elasmosaur | [Plesiosaure](https://sketchfab.com/3d-models/2f59d503e0754c9d9e157a90ed415c38) | leo kerjean | CC BY 4.0 | 25,993 | 2048, enlarged from 1024 | Ready |
| Mosasaur | [мозазавр mosasaur](https://sketchfab.com/3d-models/f161272aebe34682bb0ff09ce7b76cc9) | victory_mirosya | CC BY 4.0 | 12,576 | 2048, enlarged from 1024 | Ready |
| Galápagos penguin | [Black-footed Penguin](https://sketchfab.com/3d-models/b10454cd501d4d7187842f471de153b7) | Innovation Studio | CC BY 4.0 | 26,000 | 2048, enlarged from 1024 | Ready |
| Galápagos sea lion | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| King angelfish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Marine iguana | Made in Blender for this project | deepwonder | Project-made | 25,905 | 2048 | Ready |
| Red-lipped batfish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Scalloped hammerhead | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| California sea lion | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| California sheephead | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Garibaldi | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Leopard shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Purple sea urchin | Made in Blender for this project | deepwonder | Project-made | 12,030 | 2048 | Ready |
| Sea otter | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Grey snapper | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Lemon shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Queen conch | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Southern stingray | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Upside-down jellyfish | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| West Indian manatee | Made in Blender for this project | deepwonder | Project-made | 25,022 | 2048 | Ready |
| Hadal amphipod | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Hadal prawn | Made in Blender for this project | deepwonder | Project-made | 24,535 | 2048 | Ready |
| Hadal sea cucumber | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Mariana snailfish | Made in Blender for this project | deepwonder | Project-made | 24,642 | 2048 | Ready |
| Bottlenose dolphin | [Bottlenose Dolphin](https://sketchfab.com/3d-models/4bb04fa58d6846938e07bb38507e3f3a) | popcornbag | CC BY 4.0 | 23,892 | 2048, enlarged from 1024 | Ready |
| Beadlet anemone | Made in Blender for this project | deepwonder | Project-made | 14,336 | 2048 | Ready |
| Common hermit crab | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Common prawn | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Common starfish | Made in Blender for this project | deepwonder | Project-made | 18,400 | 2048 | Ready |
| Shanny | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Shore crab | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| African penguin | [Black-footed Penguin](https://sketchfab.com/3d-models/b10454cd501d4d7187842f471de153b7) | Innovation Studio | CC BY 4.0 | 26,000 | 2048, enlarged from 1024 | Ready |
| Bryde's whale | Made in Blender for this project | deepwonder | Project-made | 25,440 | 2048 | Ready |
| Cape gannet | Made in Blender for this project | deepwonder | Project-made | 24,102 | 2048 | Ready |
| Common dolphin | Made in Blender for this project | deepwonder | Project-made | 25,452 | 2048 | Ready |
| Copper shark | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Sardine | [Sardine Swim](https://sketchfab.com/3d-models/1c006b4427184eaba81d95d55ccf343b) | Drake | CC BY 4.0 | 12,792 | 2048, enlarged from 1024 | Ready |
| European eel | Made in Blender for this project | deepwonder | Project-made | 24,630 | 2048 | Ready |
| Loggerhead turtle | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Mahi-mahi | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Sargassum fish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Sargassum pipefish | Made in Blender for this project | deepwonder | Project-made | 22,750 | 2048 | Ready |
| Sargassum swimming crab | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Atlantic puffin | Made in Blender for this project | deepwonder | Project-made | 25,827 | 2048 | Ready |
| Basking shark | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Brown crab | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Cuckoo wrasse | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Grey seal | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Lion's mane jellyfish | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Bigeye trevally | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Marbled ray | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Prickly shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Silky shark | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Wahoo | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Whale shark | Made in Blender for this project | deepwonder | Project-made | 25,999 | 2048 | Ready |
| Atlantic vent crab | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Blind vent shrimp | Made in Blender for this project | deepwonder | Project-made | 23,228 | 2048 | Ready |
| Emerald vent snail | Made in Blender for this project | deepwonder | Project-made | 26,000 | 2048 | Ready |
| Vent anemone | Made in Blender for this project | deepwonder | Project-made | 13,544 | 2048 | Ready |
| Vent eelpout | Made in Blender for this project | deepwonder | Project-made | 24,642 | 2048 | Ready |
| Vent mussel | Made in Blender for this project | deepwonder | Project-made | 6,276 | 2048 | Ready |

## Partners without a page

These animals live beside a Creature and cannot be Scanned, so they are not counted in the 117. The shrimp goby was made in Blender for this project. The anemone on a hermit crab's shell borrows the shape of the beadlet anemone, in a paler colour.
