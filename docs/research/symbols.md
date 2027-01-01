# Symbols for early readers

Symbol support (F197) shows a picture beside key text for children who do not read yet. This compares the sets that were considered, as task #284 asks. Licences were read from each project's own pages on 31 December 2026.

| Set | Made for | Licence | Fits ADR 0009? | Covers the core loop? |
|---|---|---|---|---|
| [Noto Emoji images](https://github.com/googlefonts/noto-emoji) | General use | Apache 2.0 | Yes, after [ADR 0018](../architectural-decision-record/0018-other-permissive-asset-licences.md) | Yes |
| [Mulberry Symbols](https://mulberrysymbols.org/) | Communication aids for adults | CC BY-SA | No, because share-alike terms are not in ADR 0009 | Not tested, because of the licence |
| [ARASAAC](https://arasaac.org/) | Communication aids | CC BY-NC-SA | No, because it forbids commercial use | Not tested, because of the licence |
| [OpenMoji](https://openmoji.org/) | General use | CC BY-SA 4.0 | No, for the same reason as Mulberry | Yes. It draws the same standard list of pictures |

**Choice: Noto Emoji images.** They are the only set of the four whose licence fits. The pictures are all from release v2.042 or are identical in it. The project changed its licence file to the Open Font License in July 2024, although its README still says Apache 2.0 for the images, so newer releases are not used. They are full colour, large and simple, and many children already know them from phones.

The weakness is that they were not designed as communication symbols. A specialist in communication aids should review them before release 2.0. If they are not clear enough, the choice is between asking a symbol project for permission and changing ADR 0009 to accept share-alike pictures.

## Words that have a symbol

They cover the whole core loop: the Boat, planning, a Dive, Scanning, the Logbook and a Quiz.

| Where | Words |
|---|---|
| Boat and planning | Dive, Boat, Mission, free exploration, Scuba, Snorkel, Submarine, day, night, the weather, the four seasons, low and high tide |
| On a Dive | Air, depth, the Captain, Scan, photo, light, hand signals, Sonar, camera view, filming, autopilot, finish |
| Missions | Each kind of goal |
| Logbook | Creature, Facts, size, food, where it lives, what it does at night and in this season, its status, and each kind of page |
| Quiz | Question, choose, hint, right, next, skip, done |
| Awards | Rank, Upgrades, Badges, earned, not earned yet |

Noto has no submarine, so that one picture was drawn for the project. The picture for food is a fish.

The list is in `src/ui/kit.tsx`, and the pictures are in `public/symbols`. The unchanged Apache licence text is in `public/licences/apache-2.0.txt`.
