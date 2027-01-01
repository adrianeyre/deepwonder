# deepwonder: Product Requirements Document

| | |
|---|---|
| **Version** | 1.0 |
| **Date** | 31 December 2026 |
| **Owner** | Adrian Eyre |
| **Repository** | [github.com/adrianeyre/deepwonder](https://github.com/adrianeyre/deepwonder) |
| **Web address** | `deepwonder.adrianeyre.co.uk` |
| **Related documents** | [Glossary](../../GLOSSARY.md), [architectural decision records](../architectural-decision-record/) |

Capitalised terms such as Dive Site, Creature and Scan have the exact meanings given in the glossary.

## Contents

1. [Vision](#1-vision)
2. [Goals and scope](#2-goals-and-scope)
3. [Players](#3-players)
4. [Core loop](#4-core-loop)
5. [Dive Sites and Creatures](#5-dive-sites-and-creatures)
6. [Ways of Exploring](#6-ways-of-exploring)
7. [Progress and rewards](#7-progress-and-rewards)
8. [Learning](#8-learning)
9. [Features](#9-features)
10. [Releases](#10-releases)
11. [Visual quality and assets](#11-visual-quality-and-assets)
12. [Technical approach](#12-technical-approach)
13. [Non-functional requirements](#13-non-functional-requirements)
14. [Success measures](#14-success-measures)
15. [Risks](#15-risks)
16. [Assumptions and open items](#16-assumptions-and-open-items)

## 1. Vision

deepwonder is a 3D underwater adventure that runs in the browser. A child starts on a Boat, chooses Scuba or the Submarine, and explores real parts of the ocean. They learn about fish, whales, penguins, seals and more by finding them and watching how they behave.

The game treats the sea as fascinating, not frightening, and wildlife as something to watch, not to catch.

## 2. Goals and scope

### Goals

- Children learn true things about real animals by exploring.
- Every 3D model is realistic and high resolution, and the game still runs on an ordinary laptop or tablet.
- Scuba and the Submarine are both worth choosing.
- It is safe for a child to use alone: no accounts, adverts, purchases, chat or tracking.
- All 200 features in section 9 are delivered, together in release 1.0. F99 waits for fluent signers, and F194 for fluent speakers.

### Out of scope

- Accounts, cloud saves, analytics, online leaderboards and online multiplayer, permanently. See [ADR 0001](../architectural-decision-record/0001-static-site-with-no-backend.md).
- Purchases, random rewards, streaks and expiring rewards, permanently. See [ADR 0007](../architectural-decision-record/0007-rewards-without-nudges.md).
- For version 1.0: languages other than English, and British Sign Language.

## 3. Players

| Player | Need |
|---|---|
| **Ages 7 to 11** (main audience) | Freedom to explore, clear goals and facts worth repeating |
| **Ages 5 to 6**, with a Grown-up | Narration, simple controls and the easier reading level |
| **Grown-ups** | Confidence that the game is safe and accurate, and something to talk about afterwards |

## 4. Core loop

1. Take a Mission from the Captain, or choose to explore freely.
2. Pick a Dive Site and a Way of Exploring.
3. Dive, and find, watch and Scan Creatures.
4. Return to the Boat, fill in the Logbook and try a short Quiz.
5. Earn an Upgrade, Badge or Rank.
6. Reach somewhere new.

Free exploration is always available. A Dive never ends in failure.

## 5. Dive Sites and Creatures

Each Dive Site is based on one real region, so animals that never meet in the wild do not meet in the game. See [ADR 0003](../architectural-decision-record/0003-separate-real-world-dive-sites.md).

### 5.1 Version 1.0: the first three Dive Sites

Version 1.0 now opens all 19 Dive Sites, with the 117 Creatures in sections 5.1 and 5.2 and 500 new models. Of those, 300 are animals, and 100 of them became Creatures when the owner approved their Facts on 1 January 2027. With the 50 of #377, that makes 267 Creatures. See [the list of new models](../research/new-models.md) and epic #332. These three Dive Sites came first:

| Dive Site | Ways of Exploring | Creatures |
|---|---|---|
| **Tropical reef** (Great Barrier Reef) | Scuba, Submarine, Snorkel | Clownfish, green turtle, manta ray, blacktip reef shark, octopus, parrotfish, seahorse, giant clam |
| **Antarctic Peninsula** | Scuba, Submarine | Emperor penguin, Adélie penguin, Weddell seal, leopard seal, orca, humpback whale, krill, icefish |
| **Deep ocean** (western Atlantic) | Submarine | Sperm whale, giant squid, anglerfish, vampire squid, lanternfish, gulper eel, dumbo octopus, giant isopod |

At the deep ocean, the Captain explains why a Scuba diver cannot go there.

### 5.2 The other Dive Sites

The Release column is the one that each was first planned for. All of them are now in 1.0.

| Dive Site | Release | Ways of Exploring | Creatures |
|---|---|---|---|
| **Kelp forest** (California) | 1.0 | Scuba, Submarine, Snorkel | Six: sea otter, garibaldi, purple sea urchin, California sheephead, leopard shark, California sea lion |
| **Rock pools** (British shore) | 1.0 | Snorkel | Six: shanny, common hermit crab, common prawn, beadlet anemone, shore crab, common starfish |
| **Hydrothermal vents** (Mid-Atlantic Ridge) | 1.0 | Submarine | Six: emerald vent snail, vent anemone, Atlantic vent crab, vent mussel, vent eelpout, blind vent shrimp |
| **Late Cretaceous sea** (North America, about 80 million years ago) | 1.0 | Submarine | Four: mosasaur, elasmosaur, Archelon, ammonite |
| **Mangrove and seagrass nursery** | 1.0 | Scuba, Snorkel | Six: southern stingray, grey snapper, upside-down jellyfish, West Indian manatee, lemon shark, queen conch |
| **Sardine run** (South Africa) | 1.0 | Scuba, Submarine | Six: common dolphin, African penguin, Bryde's whale, copper shark, sardine, cape gannet |
| **Arctic sea ice** | 1.0 | Scuba, Submarine | Six: beluga, narwhal, polar cod, ringed seal, bowhead whale, walrus |
| **Galápagos** | 1.0 | Scuba, Submarine, Snorkel | Six: Galápagos penguin, king angelfish, Galápagos sea lion, red-lipped batfish, marine iguana, scalloped hammerhead |
| **Mariana Trench** | 1.0 | Expedition only | Four: hadal prawn, hadal amphipod, Mariana snailfish, hadal sea cucumber |
| **Flooded Amazon forest** | 1.0 | Snorkel | Six: tambaqui, red-bellied piranha, Amazon river dolphin, silver arowana, Amazonian manatee, giant otter |
| **Lake Baikal** | 1.0 | Scuba, Submarine | Six: Baikal seal, golomyanka, Baikal sturgeon, omul, Baikal giant amphipod, Baikal yellowfin sculpin |
| **Scottish coast** | 1.0 | Scuba, Snorkel | Six: Atlantic puffin, grey seal, cuckoo wrasse, brown crab, lion's mane jellyfish, basking shark |
| **Open blue water** | 1.0 | Scuba, Submarine | Six: blue whale, white marlin, blue shark, ocean sunfish, Portuguese man o' war, yellowfin tuna |
| **Sargasso Sea** | 1.0 | Scuba, Snorkel | Six: Sargassum swimming crab, Sargassum fish, mahi-mahi, Sargassum pipefish, loggerhead turtle, European eel |
| **Seamount** | 1.0 | Submarine | Six: wahoo, prickly shark, bigeye trevally, silky shark, whale shark, marbled ray |
| **Mexican cenote** | 1.0 | Scuba | Six: blind swamp eel, Yucatán tetra, Mayan cichlid, Mexican blind brotula, Yucatán cave shrimp, remipede |

The tropical reef also has the bottlenose dolphin. That makes 117 Creatures, before the new ones in #332 and [the 50 of #377](../research/more-creatures.md). Those 50 swim at 17 Dive Sites already, and each becomes a Creature when a person has checked its Facts. The chain catshark was the first, and the owner approved the 100 of #339 on 1 January 2027, so there are 218 now. Animals that appear only in an Encounter are not counted, because they cannot be Scanned.

The Dive School courses use the same places: the tropical reef, and the Antarctic ice for the ice dive.

The white marlin takes the place of a sailfish in open blue water.

The Mariana Trench is almost 11,000 m deep. It is a one-off Expedition in a special vessel, linked to the 1960 dive by Jacques Piccard and Don Walsh, so the Submarine keeps its three Depth Ratings.

Each Dive shows a changing Cast of a Dive Site's animals, as [ADR 0025](../architectural-decision-record/0025-a-changing-cast-on-each-dive.md) explains. All 19 Dive Sites fit on the main site, as [ADR 0019](../architectural-decision-record/0019-one-pages-site-for-every-dive-site.md) explains.

### 5.3 How Creatures behave

- Creatures school, feed, hide, rest and surface in ways that match their species.
- Sea ice is solid. The Player goes around it or up through open water, and a green light shows the way to the surface whenever there is ice overhead.
- Air-breathing Creatures return to the surface.
- A species that does not live at any Dive Site appears in an Encounter set where it really lives.
- Hunting is shown honestly, quickly and without blood. Calm Mode hides it.
- Partners live side by side: cleaner wrasse with a parrotfish, clownfish with an anemone, and a goby at the door of a shrimp's burrow. The partner that has no page of its own cannot be Scanned.
- Creatures never attack the Player. The Player never touches, rides, feeds or keeps them. See [ADR 0008](../architectural-decision-record/0008-wildlife-is-watched-never-taken.md).

## 6. Ways of Exploring

| | Scuba | Submarine | Snorkel |
|---|---|---|---|
| **Depth** | 30 m | 200 m, 1,000 m or 4,000 m | Surface |
| **Time** | About 10 minutes of air | No limit | No limit |
| **Best for** | Close-ups, photos, clean-ups, small spaces | Deep Zones, large animals, sonar | Gentle first visits |
| **Cannot** | Go deep | Get close or enter gaps | Go under for long |

See [ADR 0005](../architectural-decision-record/0005-scuba-and-submarine-have-different-jobs.md).

- **View:** first person, through a dive mask or a glass dome. Players can also see from behind, the side, the front or above at any time. "Play as an animal" has its own third-person view. The horizon always stays level. See [ADR 0004](../architectural-decision-record/0004-first-person-with-a-level-horizon.md) and [ADR 0022](../architectural-decision-record/0022-camera-views-on-a-dive.md).
- **Controls:** the view stays upright and levels itself. Laptops use a keyboard and mouse. Tablets use a thumb stick and drag-to-look. "Swim to where I tap" is available on both. It goes only as close as is allowed: a tap below 30 m on Scuba stops above the limit and does not end the Dive.
- **Air:** friendly warnings lead to a Gentle Return with everything kept. A setting turns the air limit off.
- **Descents:** any descent takes under a minute, while the depth gauge shows true depth.

## 7. Progress and rewards

- The tropical reef and the Antarctic Peninsula are open from the start.
- Missions and Scans earn Upgrades. The Submarine starts with a Depth Rating of 200 m.
- The 1,000 m Upgrade opens the deep ocean. The 4,000 m Upgrade opens its midnight Zone, and later the hydrothermal vents.
- Quizzes give a bonus and never block progress.
- Everything is earned and permanent. Nothing is bought, random or lost.

### 7.1 The Avatar and the Submarine's looks

Each Player has an Avatar, which is seen on the Boat and on Dives. In first person, its hands, sleeves and fins are seen. Everything about how a child looks is free from the start: body, face, skin, hair, head coverings, glasses, hearing aids, a cochlear implant, prosthetics and wheelchairs. Aids can be worn together. All colours and patterns are free too.

Avatar Items, paint and cabins are earned. They are only for looks, and are kept for good, even if this table changes. Nothing is bought, random or timed. No Quiz is needed for any of them, and all can be earned in Calm Mode and with the autopilot. Progress made before an item existed counts towards it. New items are announced on the Boat, never during a Dive.

The owner approved the table below on 31 December 2026.

| Kind | Item | How it is earned |
|---|---|---|
| Wetsuit | Short wetsuit | Scan 3 Creatures |
| Wetsuit | Thick wetsuit | Finish a Mission |
| Wetsuit | Sleeveless wetsuit | See 6 Behaviours |
| Wetsuit | Hooded wetsuit | Reach the Rank “Diver” |
| Wetsuit | Dry suit | Earn the Badge “Polar guide” |
| Mask | One-window mask | Scan 6 Creatures |
| Mask | Frameless mask | See 4 Behaviours |
| Mask | Wide-view mask | Finish 3 Missions |
| Mask | Full-face mask | Reach the Rank “Submarine pilot” |
| Fins | Split fins | Scan 8 Creatures |
| Fins | Travel fins | Earn the Badge “Two ways down” |
| Fins | Vented fins | See 8 Behaviours |
| Fins | Long fins | Reach the Rank “Buddy leader” |
| Gloves | Fingerless gloves | Scan 4 Creatures |
| Gloves | Thin gloves | Earn the Badge “Helping hand” |
| Gloves | Three-finger mitts | Finish 4 Missions |
| Tank | Tank with a small spare | Reach the Rank “Snorkeller” |
| Tank | Two tanks | Finish 6 Missions |
| Torch | Stick torch | Scan 12 Creatures |
| Torch | Canister torch | Earn the Badge “Deep guide” |
| Hat | Beanie | Scan 5 Creatures |
| Hat | Sun hat | See 2 Behaviours |
| Hat | Bucket hat | Earn the Badge “Reef guide” |
| Hat | Sou’wester | Finish 5 Missions |
| Hat | Captain’s hat | Reach the Rank “Marine scientist” |
| Jacket | Fleece | Scan 10 Creatures |
| Jacket | Hoodie | See 5 Behaviours |
| Jacket | Raincoat | Finish 2 Missions |
| Jacket | Deck jacket | Earn the Badge “First sighting” |
| Jacket | Padded jacket | Reach the Rank “Buddy leader” |
| Submarine paint | White paint | Scan 2 Creatures |
| Submarine paint | Red paint | Finish a Mission |
| Submarine paint | Teal paint | See 5 Behaviours |
| Submarine paint | Purple paint | Reach the Rank “Buddy leader” |
| Submarine cabin | Brass and wood cabin | Finish 2 Missions |
| Submarine cabin | Modern white cabin | Reach the Rank “Diver” |

The first item of each kind is free: a full wetsuit, a two-window mask, paddle fins, five-finger gloves, one tank, a handle torch, a cap, a windproof jacket, yellow paint and a steel cabin.

## 8. Learning

### 8.1 Curriculum

Learning maps loosely to UK Key Stage 2 science. It supports the curriculum but does not claim to cover it.

| Topic | Where it appears |
|---|---|
| Classification | Scans, Logbook, sorting game, "Guess who?" |
| Habitats and food chains | Dive Sites, food web puzzle, symbiosis |
| Life cycles | Turtle, penguin and clownfish chapters |
| Adaptation | Behaviours, senses views, "Design a creature" |
| Light and forces | Lab experiments, ballast puzzle |
| Changing environments | Coral restoration, human impact, reef survey |

### 8.2 Rules for content

- Every Fact has a recorded source and is checked by a person before release. See [ADR 0011](../architectural-decision-record/0011-facts-are-sourced-content-files.md).
- All text has two reading levels, and all of it can be read aloud.
- Reconstructions and interpretations, such as prehistoric animals and shark senses, are labelled as such.
- Real people are described from sources, with no invented quotes or voices.

### 8.3 Scans and Quizzes

- Keeping a Creature in view for about three seconds opens its Logbook page. Behaviours add more Facts.
- A Quiz has three to five questions, only about Creatures already Scanned.
- A wrong answer gives a hint and another try. No score is lost.

## 9. Features

**Release** says 1.0 for everything in the game, because [there are no separate releases](#10-releases) at this stage. The [feature list](../guides/feature-list.md) shows where each one is in the code. 198 of the 200 are finished. F99 is removed until fluent signers are found, as [section 9.11](#911-playing-together-and-access) says. F194 is removed until fluent speakers are found, as [section 9.21](#921-comfort-and-access) says.

The list is now closed. New ideas wait until children have tried the stage 1 prototype, because their reactions will teach more than another list.

### 9.1 Exploring

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F1 | Boat | Every Dive starts and ends here. The Player chooses a Way of Exploring, a Mission and activities | 1.0 |
| F2 | Scuba | Dive to 30 m with about 10 minutes of air, warnings and a Gentle Return | 1.0 |
| F3 | Submarine | Pilot a vessel with lights and a glass dome, within its Depth Rating | 1.0 |
| F4 | Depth gauge | Always shows true depth and names the current Zone | 1.0 |
| F5 | World map | Sail between Dive Sites on a map of the real world | 1.0 |
| F6 | Sonar | A ping points towards nearby Creatures, by sound and by sight | 1.0 |
| F7 | Underwater scooter | Covers distance quickly on Scuba Dives, but its noise scares shy Creatures. The diver holds it in every view | 1.0 |
| F8 | Small robot | Launches from the Submarine only, to explore gaps it cannot enter | 1.0 |
| F9 | Shipwrecks | Invented wrecks shown as artificial reefs full of life, with no human remains | 1.0 |
| F10 | Caves and kelp mazes | A Californian kelp forest, plus sea caves that always show a lit way out | 1.0 |
| F11 | Hydrothermal vents | A Submarine-only Dive Site that needs the 4,000 m Depth Rating | 1.0 |
| F12 | Day and night | The Player chooses the time of day on the Boat. Different Creatures appear, and some rest or behave differently. The Boat says what is different, with a source. It never depends on the device clock | 1.0 |
| F13 | Weather and seasons | The Player chooses calm, windy or stormy weather, which changes light, waves and sound, and a season, which changes which Creatures appear. They never prevent a Dive | 1.0 |
| F14 | Rock pools | A British shore for Snorkel only, as the gentlest place to begin | 1.0 |

### 9.2 Creatures

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F15 | Realistic behaviour | Creatures school, hunt, hide and rest as their species does | 1.0 |
| F16 | Scan | Identify a Creature by keeping it in view | 1.0 |
| F17 | Air-breathers | Penguins, seals, whales and turtles surface to breathe | 1.0 |
| F18 | Size comparison | Show any Scanned Creature beside a diver or a bus | 1.0 |
| F19 | Swim-alongs | Glide beside a manta ray or humpback whale at a respectful distance | 1.0 |
| F20 | Shark senses | See smell trails and faint electric fields as colour, labelled as an interpretation | 1.0 |
| F21 | Echolocation | As a bottlenose dolphin, clicks briefly reveal shapes, with visual cues as well as sound | 1.0 |
| F22 | Play as an animal | Swim as an emperor penguin or Weddell seal in third person, catching food and surfacing for air. Low air guides the animal up and never harms it | 1.0 |
| F23 | Bioluminescence | Lights-off Dives and light signals to decode. Basic glow is part of the deep ocean in 1.0 | 1.0 |
| F24 | Camouflage | Spot hidden Creatures, with hints that build up | 1.0 |
| F25 | Life cycles | Playable chapters for the green turtle, emperor penguin and clownfish. They say plainly that few hatchlings survive, without showing deaths | 1.0 |
| F26 | Migration | A chart journey with three or four playable stops, following a humpback whale from the Antarctic Peninsula to the waters off Central America | 1.0 |
| F27 | Prehistoric Dive | One Late Cretaceous sea, labelled as a reconstruction, which explains that marine reptiles were not dinosaurs | 1.0 |

### 9.3 Learning

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F28 | Logbook | Facts, diet, range and conservation status for every Scanned Creature | 1.0 |
| F29 | Narration | All text can be read aloud, with captions. The voice can be paused, repeated and stopped even with captions off | 1.0 |
| F30 | Quizzes | Built from what the Player has Scanned, as section 8.3 describes | 1.0 |
| F31 | Reading levels | Two levels for all text, changeable at any time | 1.0 |
| F32 | Food web puzzle | Link Creatures from one Dive Site, then remove one to see what changes | 1.0 |
| F33 | Sorting game | Sort Creatures into animal groups with no timer, explaining every answer | 1.0 |
| F34 | Lab experiments | Send a balloon and a foam cup down, and watch red fade with depth | 1.0 |
| F35 | Sound matching | Match real, openly licensed recordings to Creatures, each with a visual pattern. A Creature with no usable recording is left out | 1.0 |
| F36 | Real explorers | Short, sourced biographies, including Sylvia Earle, Marie Tharp, Jacques Piccard and Don Walsh | 1.0 |
| F37 | Word glossary | Tap a highlighted word for its meaning and pronunciation, and collect it in the Logbook | 1.0 |
| F38 | Grown-up summary | Topics explored and conversation ideas, behind a simple check. No scores or comparisons, and nothing leaves the device | 1.0 |

### 9.4 Game and rewards

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F39 | Missions | The Captain sets goals that lead to new Creatures and places | 1.0 |
| F40 | Camera | Take photos, meet photo goals and keep pictures in the Logbook | 1.0 |
| F41 | Badges and Ranks | Permanent awards for discovery and learning | 1.0 |
| F42 | Submarine Upgrades | Raise the Depth Rating and improve the lights and sonar | 1.0 |
| F43 | Customisation | Create an Avatar with a free choice of appearance, and earn Avatar Items and Submarine paint and cabins. See section 7.1 | 1.0 |
| F44 | Treasure hunts | Solve clues with a compass and a paper chart marked in squares, then photograph finds for a museum. Nothing is taken | 1.0 |
| F45 | Hologram aquarium | Arrange Scanned Creatures by habitat and compare them at true size | 1.0 |
| F46 | Certificates and colouring | Print from the browser, using only a nickname kept on the device | 1.0 |

### 9.5 Conservation

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F47 | Litter clean-ups | Collect litter on Scuba Dives and see the place recover | 1.0 |
| F48 | Coral restoration | Coral grows between Dives with the real number of years shown, and the game explains that restoration alone cannot fix warming seas | 1.0 |
| F49 | Rescue missions | Assist a trained rescue team. The team does all the handling. Calm Mode has a gentler version. Each ends with the real advice to keep back and call the experts | 1.0 |
| F50 | Human impact | Before-and-after views of bleaching, plastic and overfishing. Each ends with a real recovery story and something a child can do | 1.0 |

### 9.6 Diving skills

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F51 | Hand signals | Learn real diver signals and use them with the Buddy | 1.0 |
| F52 | Buddy | A scripted companion on every Scuba Dive who points things out using signals and captions | 1.0 |
| F53 | Kit check | A quick game of checking equipment, which can be skipped after the first time | 1.0 |
| F54 | Buoyancy challenge | Hover through hoops without touching the coral | 1.0 |
| F55 | Safety stop | A pause on the way up, with things to spot. The air limit always leaves time for it | 1.0 |
| F56 | Compass course | Follow bearings between underwater markers | 1.0 |
| F57 | Drift dive | Ride a current along the reef wall, with a pick-up at the end | 1.0 |
| F58 | Ice dive | Enter through a hole in Antarctic ice on a guide line that always leads back | 1.0 |

### 9.7 Submarine and Boat

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F59 | Robotic arm | Collect small water and sediment samples for the lab, never Creatures | 1.0 |
| F60 | Repair puzzles | Fix the Submarine on the Boat with simple circuits and gears | 1.0 |
| F61 | Ballast puzzle | Balance weight and air to float, sink or hover | 1.0 |
| F62 | Seabed mapping | Sweep with sonar to build up a 3D map | 1.0 |
| F63 | Sailing | Optionally steer the Boat using wind, tides and charts. Travelling by map remains available | 1.0 |
| F64 | Crew | A biologist, engineer and cook explain their jobs with captions. The Captain stays the only voice | 1.0 |
| F65 | Boat gull | A rescued gull that cannot be released, and that reacts to discoveries | 1.0 |
| F66 | Research station | Visit an underwater base on the reef, stay for a day and a night, and learn how people live there | 1.0 |

### 9.8 Creature encounters

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F67 | Cleaning stations | Watch small fish clean manta rays and turtles | 1.0 |
| F68 | Whale fall | Revisit a whale skeleton in the deep ocean as new life moves in, with the time passed shown | 1.0 |
| F69 | Symbiosis pairs | Find partners that help each other, such as clownfish and anemones | 1.0 |
| F70 | Whale identification | Recognise individual humpback whales by the pattern on their tails | 1.0 |
| F71 | Penguin colony | Walk near a colony at a safe distance and find a chick by its call, with a visual cue | 1.0 |
| F72 | Octopus puzzle | Watch an octopus open a jar, then solve a similar puzzle | 1.0 |
| F73 | Baitball | Watch dolphins, birds and sharks feed together. Calm Mode offers another encounter | 1.0 |
| F74 | Coral spawning | A night Dive on the reef as the corals release their eggs | 1.0 |
| F75 | Plankton microscope | Explore a single drop of seawater | 1.0 |
| F76 | Sardine run | Swim beside the great shoal off South Africa | 1.0 |
| F77 | Creature athletics | Compare real speeds, dives and jumps, with sources | 1.0 |
| F78 | Tag tracking | Follow a turtle or seal on a map, using openly licensed tracks supplied with the game, not live data | 1.0 |
| F79 | Creature nursery | A mangrove and seagrass Dive Site where young animals shelter | 1.0 |

### 9.9 Learning and creativity

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F80 | Ask the Captain | Choose from common questions and hear checked answers. There is no free typing and no generated answers | 1.0 |
| F81 | Design a creature | Choose body parts and see how they cope in each Zone | 1.0 |
| F82 | Field sketchbook | Trace and label a Creature's body parts | 1.0 |
| F83 | Guess who? | Find the mystery Creature by asking about its features | 1.0 |
| F84 | Nature documentary | Join clips from Dives with captions the Player writes. Clips stay on the device | 1.0 |
| F85 | Sea music | Compose with whale song and reef sounds. Every sound is a real recording. Up to eight pieces are saved with the Profile | 1.0 |
| F86 | X-ray view | See the skeleton and organs of selected Creatures | 1.0 |
| F87 | Myth or fact | Sea monsters and the real animals behind them | 1.0 |
| F88 | Ocean careers | Short activities as a vet, engineer or ranger | 1.0 |
| F89 | Maths missions | Use depth, distance and counting surveys, at two difficulty levels | 1.0 |
| F90 | Ocean scale model | Scroll through the full depth of the ocean beside familiar landmarks | 1.0 |

### 9.10 Citizen science and action

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F91 | Reef survey | Count species as scientists do, and compare results over time. Results stay on the device | 1.0 |
| F92 | Trace the litter | Follow litter back from the sea to its source on land | 1.0 |
| F93 | Marine reserve | Design a protected area with the people who fish there, and watch fish numbers respond over 20 years. A square can be open, closed, or kept for small boats | 1.0 |
| F94 | Sustainable fishing | Choose nets and methods that avoid bycatch | 1.0 |
| F95 | Pledge cards | Print something to do at home. The game never checks up on it | 1.0 |

### 9.11 Playing together and access

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F96 | Pass-and-play | Two children share one device: one steers, the other spots and Scans | 1.0 |
| F97 | Classroom mode | A teacher makes a link that opens a chosen Dive Site and topic. The link holds no information about children. It opens its Dive Site for the whole class without changing anyone's Depth Rating | 1.0 |
| F98 | Bedtime mode | A slow, narrated drift in soft light that comes to a natural end | 1.0 |
| F99 | British Sign Language | Videos for key Facts, made with fluent signers | Removed |
| F100 | Seasonal events | Return every year and can also be replayed at any time | 1.0 |

**F99 is removed from the roadmap.** The owner decided this on 31 December 2026 (#182, #282). Signed videos have to be made by people who are fluent in British Sign Language, and nobody has been found, asked or paid yet. Generated signing, or signing by someone who is not fluent, would be worse than none for the children who rely on it, so the game has neither. It can come back as a new issue when all of these are true:

- Fluent signers, including Deaf people, have been asked how it should be done and which Facts matter most.
- Each signer has agreed in writing to be filmed, and to the licence and to how long the videos will be used.
- The owner has approved the cost.
- The videos can be paused, slowed and enlarged, and have captions.
- They fit within the hosted size in N5. The site is now about 500 MB, and about 895 MB with [the 500 new models](../research/new-models.md).

### 9.12 New places

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F101 | Arctic sea ice | Dive among narwhals, belugas and walruses, under drifting pack ice that looks different from the Antarctic. The Captain explains why there are no penguins | 1.0 |
| F102 | Galápagos | See marine iguanas swim, and a penguin that lives in the tropics | 1.0 |
| F103 | Flooded Amazon forest | Snorkel between the trees with river dolphins | 1.0 |
| F104 | Lake Baikal | Meet the only seal species that lives solely in fresh water | 1.0 |
| F105 | Scottish coast | See basking sharks and grey seals in cool, green water | 1.0 |
| F106 | Open blue water | Wait in empty sea until something appears. Reference points stop Players feeling lost | 1.0 |
| F107 | Sargasso Sea | Explore the life sheltering in floating seaweed | 1.0 |
| F108 | Seamount | Visit an underwater mountain that attracts passing giants | 1.0 |
| F109 | Mariana Trench | A one-off Expedition to the deepest known point, with its own vessel, which is shaped like *Trieste*, the one that took the first people there in 1960. The Submarine's Depth Ratings do not change | 1.0 |
| F110 | Mexican cenote | See the shimmer where fresh and salt water meet, with a lit way out always in view | 1.0 |

### 9.13 Creature spotlights

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F111 | Pufferfish artist | An Encounter in Japan, watching a pufferfish make its sand circle | 1.0 |
| F112 | Pistol shrimp | Watch its bubble snap in slow motion | 1.0 |
| F113 | Hermit crab house swap | Predict which crab will take which shell, then watch them swap | 1.0 |
| F114 | Archerfish | Work out the angle of the water jet | 1.0 |
| F115 | Cuttlefish light show | Decode changing skin patterns, with no flashing | 1.0 |
| F116 | Mantis shrimp | Watch its punch in slow motion | 1.0 |
| F117 | Garden eels | Approach slowly enough that they stay out of their burrows | 1.0 |
| F118 | Jellyfish bloom | Drift safely through in the Submarine | 1.0 |
| F119 | Flying fish | Follow a glide from below and above the water | 1.0 |
| F120 | Remora hitchhiker | See the sea from the side of a shark | 1.0 |

### 9.14 How bodies work

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F121 | Blubber test | Compare heat loss with and without blubber | 1.0 |
| F122 | Gills and lungs | Follow oxygen through each | 1.0 |
| F123 | Swim bladder | Adjust the gas to hover like a fish | 1.0 |
| F124 | Shark skin | Test rough and smooth shapes in flowing water | 1.0 |
| F125 | Countershading | View the same animal from above and below | 1.0 |
| F126 | Whale heartbeat | Hear and see it slow down during a dive | 1.0 |
| F127 | Teeth and beaks | Match mouths to meals | 1.0 |
| F128 | Filter feeding | Strain krill through baleen | 1.0 |
| F129 | Fish ear bones | Count growth rings to estimate age | 1.0 |
| F130 | Eyes of the deep | Compare how different eyes gather light | 1.0 |

### 9.15 How the ocean works

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F131 | Wave tank | Change wind and depth to shape waves | 1.0 |
| F132 | Tides and the Moon | Move the Moon and watch the shore | 1.0 |
| F133 | Message in a bottle | Predict where currents will carry it. The bottle is a tracked science float, not litter | 1.0 |
| F134 | Salt and floating | Compare the Dead Sea with a lake | 1.0 |
| F135 | Moving plates | Watch new seabed form | 1.0 |
| F136 | Build an island | Grow one from an underwater volcano, with the years shown | 1.0 |
| F137 | Marine snow | Follow a speck from the surface to the seabed | 1.0 |
| F138 | Acid test | See how changing seawater affects shells | 1.0 |
| F139 | Water cycle | Follow one drop from sea to cloud and back | 1.0 |
| F140 | Sound underwater | Compare how sound travels in air and in the sea | 1.0 |

### 9.16 Explorer's tools

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F141 | Drone survey | Count whales from the air, high enough not to disturb them | 1.0 |
| F142 | Hydrophone post | Listen and work out who is nearby, with a visual sound pattern | 1.0 |
| F143 | Time-lapse camera | Leave it on the reef, then watch a day pass | 1.0 |
| F144 | Baited camera | Watch footage from a camera set by scientists, who explain why they use bait. The Player does not feed animals | 1.0 |
| F145 | Plankton net | Compare day and night samples, which are counted and returned | 1.0 |
| F146 | Dive planner | Optionally choose depth, time and route beforehand | 1.0 |
| F147 | Map pins | Mark favourite places | 1.0 |
| F148 | Dive replay | Retrace the route of a Dive on a 3D map | 1.0 |
| F149 | Periscope | Look above the waves from the Submarine | 1.0 |
| F150 | Signal flags and Morse | Send set messages between boats in the game, with no flashing light required | 1.0 |

### 9.17 Puzzles and mini-games

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F151 | Animal tracks | Identify trails in the sand | 1.0 |
| F152 | Whose egg? | Match egg cases to parents | 1.0 |
| F153 | Shadow match | Identify Creatures by silhouette | 1.0 |
| F154 | Zoomed in | Guess the Creature from its skin or scales | 1.0 |
| F155 | Odd one out | Choose one and hear the reason | 1.0 |
| F156 | Photo jigsaws | Made from the Player's own photos | 1.0 |
| F157 | Word puzzles | Word searches and crosswords using collected words | 1.0 |
| F158 | Code the robot | Plan its route with simple blocks | 1.0 |
| F159 | Shoal steering | As one fish in a shoal, guide the group using the real rules of schooling | 1.0 |
| F160 | Call memory | Match pairs of real Creature calls, with visual patterns | 1.0 |

### 9.18 Stories and mysteries

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F161 | Ocean detective | Investigate why a reef has fallen silent | 1.0 |
| F162 | Lost diary | Follow a fictional explorer's notes between Dive Sites | 1.0 |
| F163 | Unknown species | Gather evidence and name an invented species, clearly labelled as invented | 1.0 |
| F164 | Lighthouse keeper | Guide boats through a foggy night | 1.0 |
| F165 | Research voyage | A longer story across several Dive Sites | 1.0 |
| F166 | Sea legends | Stories from different cultures, sourced and told respectfully | 1.0 |
| F167 | A day in the life | Follow one Creature, hour by hour | 1.0 |
| F168 | History of diving | From diving bells to modern Scuba | 1.0 |
| F169 | Sunken harbour | Explore an invented ancient harbour, clearly labelled as invented | 1.0 |
| F170 | Choose-your-path stories | Compare different endings. None is a failure | 1.0 |

### 9.19 Making things

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F171 | Museum curator | Arrange photos and write exhibit labels | 1.0 |
| F172 | Submarine designer | Design a vessel and test it in the water | 1.0 |
| F173 | Postcards | Print one from each Dive Site | 1.0 |
| F174 | Photo editor | Restore the colours lost at depth | 1.0 |
| F175 | Comic maker | Build a comic from the Player's own photos | 1.0 |
| F176 | Paper models | Print and fold Creatures | 1.0 |
| F177 | Reef builder | A sandbox that needs a balanced ecosystem | 1.0 |
| F178 | Station designer | Plan a research station, including its air and power | 1.0 |
| F179 | Sing with whales | Turn a voice into a sound pattern. Off until a Grown-up allows the microphone. Sound is never stored or sent | 1.0 |
| F180 | Quiz maker | Write a quiz for a friend on the same device | 1.0 |

### 9.20 Real life and family

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F181 | Beach checklist | Print a spotting list with a seashore code | 1.0 |
| F182 | Kitchen science | Safe experiments to do at home with a Grown-up | 1.0 |
| F183 | Aquarium trip sheets | Print things to spot | 1.0 |
| F184 | Ocean-friendly shopping | A sourced family guide that names no brands | 1.0 |
| F185 | Water safety | Flags, currents and when to get help, based on advice from recognised safety organisations | 1.0 |
| F186 | Family challenge | Solve a Mission together | 1.0 |
| F187 | Lesson plans | Printable plans for teachers, matched to section 8.1 | 1.0 |
| F188 | Bedtime stories | One for each Creature | 1.0 |
| F189 | Ocean calendar | What animals are doing this month. Nothing expires | 1.0 |
| F190 | Craft guides | Origami and simple makes | 1.0 |

### 9.21 Comfort and access

| ID | Feature | Requirement | Release |
|---|---|---|---|
| F191 | Audio description | Describes the scene and nearby Creatures for blind and partially sighted Players | 1.0 |
| F192 | Single-switch controls | Play the core loop with one button: a key, a tap or any button of an adaptive controller. The marker's speed can be changed, and it reaches every menu | 1.0 |
| F193 | Gamepad | Play on a Dive and use every menu with a gamepad. Buttons can be changed, prompts match the gamepad, and unplugging it pauses the Dive | 1.0 |
| F194 | More languages | Welsh, French and Spanish first, with text, captions and narration checked by fluent speakers | Removed |
| F195 | VR viewing | Look around a Dive Site in a headset. The makers' age advice comes first, moving is off until it is chosen, and leaving returns to the same place | 1.0 |
| F196 | Guided autopilot | The Submarine drives while the Player looks and Scans | 1.0 |
| F197 | Symbol support | Symbols beside key text all through the core loop, for children who do not read yet. They can be turned on or off | 1.0 |
| F198 | Quiet mode | Softer sounds that never start suddenly. It can be turned on from the first screen, and the voice stays clear | 1.0 |
| F199 | Phone version | A simpler version with the Logbook and mini-games | 1.0 |
| F200 | Practice pool | Learn the controls with no goals or limits, with a short guide for each way of playing. Nothing done there changes any progress | 1.0 |

**F194 is removed from the roadmap.** The owner decided this on 31 December 2026 (#276, #283), because no fluent speaker has been found for Welsh, French or Spanish. A wrong word would mislead the children who rely on it, so the game does not offer these languages. The parts that do not need a speaker are ready, so it can come back as a new issue:

- The buttons and the Captain's words have drafts in all three languages, in `tools/languages`.
- The language can be changed at any time without losing progress, and only the chosen language's narration is downloaded.
- The tool that records narration works in all three languages. The [voices](../research/voices.md#welsh-french-and-spanish) have been compared.

A language can come back when all of these are true:

- A named, fluent speaker has agreed to check it, and has checked its text, captions and narration.
- The Facts, Quizzes and activities are translated too. Only the buttons and the Captain's words are drafted so far.
- The licence of its voice has been confirmed.
- Its narration fits within the hosted size in N5. English narration is about 278 MB. The 500 new models take the room that another full language would have had, so space has to be found before any is recorded.

**F195 is back, in release 1.0.** The owner removed it on 31 December 2026 (#277), and put it back later the same day. It has been tried only in an emulator, because nobody working on the game has a headset. An emulator cannot show whether the picture is smooth enough for a child's comfort. Somebody with a real headset should check that a Dive Site holds at least 72 frames a second, and that hopping and turning feel comfortable.

## 10. Releases

**Everything is in release 1.0.** The owner decided on 31 December 2026 that there are no separate releases at this stage. All 198 features, 19 Dive Sites and every Creature come out together, with the 500 new models in #332.

The features were built in these themed groups. The groups no longer say when something comes out. Issues and pull requests from before that date still use the old numbers, 1.0 to 2.5.

| Group | Features | Count |
|---|---|---|
| **First Dive** | F1–F6, F15–F18, F28–F31, F39–F42, F47, F51, F52, F191, F196 | 23 |
| **Boat Lab** | F32–F38, F46, F80–F83 | 12 |
| **Changing Seas** | F12, F13, F24, F25, F48–F50, F68, F91, F92 | 10 |
| **Hidden Places** | F7–F10, F14, F43–F45, F59, F96, F98 | 11 |
| **Creature Senses** | F19–F23, F26, F67, F69, F70 | 9 |
| **Deep Time** | F11, F27 | 2 |
| **Dive School** | F53–F58, F60–F65 | 12 |
| **Great Gatherings** | F66, F71–F79 | 10 |
| **Ocean Studio** | F84–F90, F93–F95, F97, F100 | 12 |
| **New Horizons** | F101, F102, F109, F111, F113, F121, F126, F132, F133, F142, F161, F171, F181 | 13 |
| **Open to Everyone** | F192, F193, F195, F197–F200 | 7 |
| **Living Machines** | F112, F114–F120, F122–F125, F127–F130 | 16 |
| **Ocean Engine** | F131, F134–F141, F143–F150 | 17 |
| **Puzzles and Making** | F151–F160, F172–F180 | 19 |
| **Stories and Shore** | F162–F170, F182–F190 | 18 |
| **Wider Waters** | F103–F108, F110 | 7 |

F99 and F194 are removed, so the counts add up to 198.

`content/release.json` gives the release of every feature. One without a release is left out of the game without a word. If something has to be held back after the launch, give it a later release there.

Version 1.0 was planned in stages, each to pass before the next began. The whole game was built before any of the exit tests that need people, so they no longer wait for each other. Each stage is closed when its own exit test is met.

| Stage | Delivers | Exit test |
|---|---|---|
| **1. Prototype** | One small reef, Scuba controls, one Creature and one Scan | Children aged 7 to 11 enjoy it and can steer without help |
| **2. Quality benchmark** | The reef with four finished Creatures and the Submarine | The owner approves the look, and section 13 targets are met on both reference devices |
| **3. Core loop** | Boat, map, Missions, Logbook, Quiz, Upgrades, saving, narration, audio description and guided autopilot | A child can complete the loop without adult help |
| **4. Content** | All 19 Dive Sites, about 217 Creatures and the 500 new models | Every Creature passes the checklist in section 11 |
| **5. Release** | Accessibility, offline play, performance and the live address | Section 13 targets are met on the live site |

## 11. Visual quality and assets

Every 3D model is realistic and high resolution, including Creatures, scenery, the Boat, the Submarine and people, with realistic light, water and caustics. See [ADR 0015](../architectural-decision-record/0015-realistic-high-resolution-models-throughout.md).

| ID | Requirement |
|---|---|
| A1 | Each model is made once at high resolution, with lighter versions produced from it |
| A2 | Creatures have textures of at least 2K on High. The owner accepts 1K where a free source offers nothing larger, unless the look of that model is rejected in the review. The [model list](../research/models.md) names them. The Avatar's skin is accepted at 2K for the same reason |
| A3 | Materials are physically based and look right in sunlight, in torchlight and in the dark |
| A4 | Skin, scales, fur, feathers, coral and metal are recognisable at Scan distance |
| A5 | Tablets show the same realistic models with less detail, never a different style |
| A6 | Animation follows real reference footage. Animals with limbs have joints, as [ADR 0024](../architectural-decision-record/0024-joints-for-animals-with-limbs.md) explains |

The texture sizes are targets until the owner approves the stage 2 quality benchmark. No model has 4K textures yet. A trial of 10 animals in #333 compares 2K with 4K, and sets the standard for the 500 new models.

A Creature is finished when:

- [ ] Its shape, colours and size have been checked against references
- [ ] It moves and behaves like its species
- [ ] It looks real beside reference photographs
- [ ] It holds up at Scan distance on High and at normal distance on Low
- [ ] Changes between detail levels are not distracting
- [ ] Every Fact has a source and has been checked
- [ ] Narration has been listened to at both reading levels
- [ ] Its assets have a recorded source, author and licence

There is no budget for models, and none is needed: every Creature has a model that is free with a redistributable licence or was made for the project in Blender. See the [model list](../research/models.md), [ADR 0009](../architectural-decision-record/0009-open-code-and-redistributable-assets.md) and [ADR 0018](../architectural-decision-record/0018-other-permissive-asset-licences.md).

## 12. Technical approach

| Area | Approach | Decision |
|---|---|---|
| Hosting | GitHub Pages, static files only | [ADR 0001](../architectural-decision-record/0001-static-site-with-no-backend.md) |
| Language and UI | TypeScript (strict), React, Vite | [ADR 0002](../architectural-decision-record/0002-react-three-fiber-for-the-3d-world.md) |
| 3D | three.js with React Three Fiber | [ADR 0002](../architectural-decision-record/0002-react-three-fiber-for-the-3d-world.md) |
| Dive Sites | Separate asset packs loaded on demand | [ADR 0003](../architectural-decision-record/0003-separate-real-world-dive-sites.md) |
| Saving | In the browser, with export and import | [ADR 0010](../architectural-decision-record/0010-progress-stays-in-the-browser.md) |
| Facts and text | Files in the repository, checked when the game is built | [ADR 0011](../architectural-decision-record/0011-facts-are-sourced-content-files.md) |
| Narration | Audio files generated before release | [ADR 0012](../architectural-decision-record/0012-narration-is-generated-before-release.md) |
| Later Dive Sites | On the same GitHub Pages site as the others | [ADR 0019](../architectural-decision-record/0019-one-pages-site-for-every-dive-site.md) |
| Tools | The latest Node, pnpm, packages and GitHub Actions, with Oxlint and Prettier | [ADR 0016](../architectural-decision-record/0016-latest-toolchain-with-pnpm-and-oxlint.md) |
| Checks | Every check runs at the same time, aiming for five minutes | [ADR 0017](../architectural-decision-record/0017-parallel-ci-under-five-minutes.md) |
| Devices | Laptops and tablets, with automatic quality levels | [ADR 0013](../architectural-decision-record/0013-laptops-and-tablets-from-day-one.md) |

## 13. Non-functional requirements

| ID | Area | Target |
|---|---|---|
| N1 | Laptop frame rate | 60 fps on a typical laptop with integrated graphics |
| N2 | Tablet frame rate | 30 fps on a 2021 iPad |
| N3 | First load | Under 15 MB |
| N4 | Dive Site download | Under 60 MB each, on demand |
| N5 | Hosted size | The whole site stays under 950 MB, within the 1 GB limit of GitHub Pages. `pnpm check:size` stops above it |
| N6 | Offline | Dive Sites already visited work without a connection |
| N7 | Privacy | No personal data leaves the device. No cookies, analytics or third-party requests. The microphone is used only for F179, with permission |
| N8 | Profiles | Several on each device, with export and import |
| N9 | Menus and panels | Meet WCAG 2.2 AA |
| N10 | Controls | Keys can be remapped, and touch targets suit children |
| N11 | Seeing and hearing | Captions, cues that never rely on colour or sound alone, and readable fonts |
| N12 | Comfort | Respects the reduced-motion setting, with no flashing or forced camera movement |
| N13 | Calm Mode | Available from the first screen and at any time |
| N14 | Browsers | Current versions of Chrome, Edge, Firefox and Safari |
| N15 | Translation | All text is kept separate from code. 1.0 ships in English. The buttons and the Captain's words have draft translations in Welsh, French and Spanish. The game does not offer a language until a fluent speaker has checked it |

N1 and N2 are measured on these devices. **The owner still has to borrow or buy both**, or name something close to them.

| Device | Model |
|---|---|
| Laptop | About 2021, with Intel Iris Xe graphics. Its exact model goes here once it is available |
| Tablet | iPad (9th generation, 2021) |

A target is met at the quality level that the game picks by itself, even if that is Low. If a Dive Site misses its target on Low, reduce its detail first and its number of animals second. The target stays. `pnpm perf --quality auto` measures the laptop, and `#perf` at the end of the address shows the frame rate on an iPad.

The 3D view cannot fully meet WCAG. Narration, audio description, guided autopilot, "swim to where I tap" and accessible menus reduce that gap but do not close it.

## 14. Success measures

There are no analytics, so these are measured by watching children play and by automated tests. The [play test guide](../guides/play-test.md) says what has to pass before the launch.

- A new Player Scans their first Creature within three minutes, without adult help.
- After 20 minutes, a child can explain two true things they did not know before.
- In play tests, children choose both Scuba and the Submarine.
- Every child steers without help, and nobody stops because they feel sick.
- Every section 13 target is met on the reference devices.
- Every published Fact has a source.

## 15. Risks

| Risk | Mitigation |
|---|---|
| All 200 features were built before any child tried the game | Hold the play tests in [before-release.md](../guides/before-release.md) before the first release, and be ready to change or remove what does not work |
| The site runs out of space when narration in more languages is added | Track the total in every build, and measure again before each language. The 500 new models take the room that one more language would have had. See F194 in section 9.21 |
| Some models look less real than others | Compare each with photographs in the owner's review, and replace the weakest first |
| 500 new models are too many to make well, or do not look professional | Make 10 first, and start no others until the owner approves them. See #333 |
| Version 1.0 is much later, so children try the game much later | Hold the play tests with what is already built. They do not need the new models |
| Realistic, high-resolution models do not fit the download or frame rate targets | Prove one finished reef in stage 2 before making more. If it fails, choose between fewer Creatures, more hosting and less detail |
| The site outgrows GitHub Pages: 100 GB of traffic a month is about 1,000 players downloading 100 MB each | Load on demand, keep files for offline use, and ask the owner before any move away from GitHub Pages |
| Tablets cannot run the water effects | Test on a real iPad from stage 1, with automatic quality levels |
| Swimming in 3D makes children feel lost or sick | A level horizon, comfort settings and early play tests |
| Facts are wrong or go out of date | Recorded sources, a person's check and a review before each release |
| Browser storage is cleared and progress is lost | Remind Grown-ups to export a backup |
| Children copy what they see near wild animals | Keep-your-distance rules throughout, and real safety advice in rescue missions |
| The name is already in use | Trademark search before launch |

## 16. Assumptions and open items

### Assumptions to confirm

These were not discussed directly. They were chosen to fit the decisions already made.

| Item | Assumption |
|---|---|
| Themed groups | The features were grouped by theme to build them. The groups are not separate releases |
| Features adjusted to fit earlier decisions | F113, F133, F144 and F145 were reworded so that Players never handle, feed or keep animals, or drop litter |

### Decided while building

| Item | Decision |
|---|---|
| Models | All made or free. No budget is needed. See the [model list](../research/models.md) |
| Hosting | One Pages site for everything. See [ADR 0019](../architectural-decision-record/0019-one-pages-site-for-every-dive-site.md) |
| Symbols (F197) | Noto Emoji images. See the [comparison](../research/symbols.md) |
| Voice | Kokoro, a British male voice, `bm_fable`. See the [comparison](../research/voices.md) |
| Age advice for headsets (F195) | The game repeats what [Meta](https://www.meta.com/quest/parent-info/), [Sony](https://www.playstation.com/en-gb/support/hardware/ps-vr2-safety/) and [Apple](https://support.apple.com/guide/apple-vision-pro/important-safety-information-c0c84db82a44/visionos) say, and gives none of its own |
| Names of later Creatures | In section 5.2 |
| Baitball (F73) | Uses the animals of the sardine run, as a scene that can be watched from the Boat. In Calm Mode, the fish swim with a loggerhead turtle and nothing hunts |
| Coral spawning (F74) | A Scuba Dive on the reef on a spring night, and the same event as a scene. The dates are those of the Great Barrier Reef |
| The sardine shoal (F76) | There in winter, which the game suggests first. It is absent in the other seasons, as in the real sea |

### Decided for the launch

The owner decided these on 31 December 2026.

| Item | Decision |
|---|---|
| First public release | Release 1.0, with everything in it, once the 500 new models are finished. See #332. There are no separate releases at this stage |
| New models | 300 animals and 200 other things, all in 1.0. The owner approves 10 trial animals first, then the look of each batch |
| Where files are hosted | GitHub Pages only |
| Before those checks are done | `preview` in `content/release.json` marks the site as a preview and keeps it out of search results. The owner sets it to `false` to approve the game |
| Name | Keep "deepwonder", without a trademark search, because the game is free and will not be sold. Trademarks can apply to free games too, and a new address would leave Players' saved progress behind. A web search on 31 December 2026 found [Deep Wonder](https://apps.apple.com/us/app/deep-wonder/id1602108830), a free education app about the deep sea, and [Wonders of the Deep](https://store.steampowered.com/app/3745970/Wonders_of_the_Deep/), a free diving game |
| Voice | A British man: Kokoro `bm_fable`, at the same speed as before. It replaces `bf_emma`, so all the narration is recorded again |
| Play tests | One session covers both the prototype (#36) and the core loop (#64), because the whole game exists |
| A device that misses its frame rate | Reduce the detail of that quality level first. Creatures are cut only if the owner agrees |
| Who can hold up the end of the preview | The person who checks the Facts. If nobody is found by 28 January 2027, the owner checks the Creatures beside their sources, and the game says that no expert has reviewed them. A new Creature that nobody has checked appears as Supporting Life |
| Other reviewers | Nothing waits for them. The parts for a teacher and a symbols specialist have a note that nobody has reviewed them |
| Audio description | A blind or partially sighted tester is still wanted, but version 1.0 does not wait for one |
| Checks on real devices | All in [the device tests](../guides/before-release.md#the-device-tests), and done before the preview ends. Tasks with nothing else left are closed, and nothing is recorded as measured until it has been |
| Money | None. Anything with a cost needs a new decision |

### Open items

Each of these needs a person. [before-release.md](../guides/before-release.md) says what to do for each.

| Item | Needed by |
|---|---|
| Borrow the reference laptop and iPad. The owner has neither, so none of [the device tests](../guides/before-release.md#the-device-tests) has been done. After 28 February 2027 the nearest devices are measured in their place | The end of the preview |
| Try the game with children | Stages 1 and 3 |
| Approve the look on both reference devices | Stage 2 |
| Listen to the narration, above all the names of Creatures | Stage 3 |
| Decide who checks the Facts, ideally someone with marine biology knowledge | Stage 4 |
| Make the repository public and set up the web address | Stage 5 |
| Ask a specialist to review the symbols (F197). If nobody is found, the game says so | The launch |
