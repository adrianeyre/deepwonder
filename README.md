# Deep Wonder

[![CI](../../actions/workflows/ci.yml/badge.svg?branch=main)](../../actions/workflows/ci.yml?query=branch%3Amain)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)
[![Node](https://img.shields.io/badge/node-%3E%3D26.15-339933?logo=node.js&logoColor=white)](package.json)
[![pnpm](https://img.shields.io/badge/pnpm-%3E%3D12.31-F69220?logo=pnpm&logoColor=white)](package.json)
[![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)](tsconfig.json)
[![React](https://img.shields.io/badge/React-19-087EA4?logo=react&logoColor=white)](https://react.dev/)
[![three.js](https://img.shields.io/badge/three.js-0.188-000000?logo=three.js&logoColor=white)](https://threejs.org/)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-FE5196?logo=conventionalcommits&logoColor=white)](https://www.conventionalcommits.org)
[![semantic-release](https://img.shields.io/badge/semantic--release-conventionalcommits-e10079?logo=semantic-release)](docs/guides/releases.md)

An educational underwater adventure for children aged 7 to 11. Start on a boat, choose scuba, a submarine or a snorkel, and discover the animals that live and swim in the sea.

[![A Scuba Dive on the tropical reef, with a turtle and a manta ray](docs/images/reef.webp)](docs/guides/screenshots.md)

- **[19 places to dive](docs/reference/dive-sites.md)**, from rock pools to the Mariana Trench, and a sea of 80 million years ago
- **[218 animals to find](docs/models/README.md)**, each with Facts and their sources. [49 more](docs/research/more-creatures.md) open when a person has checked their Facts
- **[147 activities](docs/reference/activities.md)** and [64 Missions](docs/reference/missions.md)
- **[842 3D models](docs/models/README.md)**, each with pictures and everything the game knows about it
- **Free**, with no accounts, adverts or tracking. Places that have been visited work offline
- **For everyone**: easier reading, narration, captions, play with one switch and [much more](docs/reference/controls-and-settings.md#settings)

**Status: version 1.0.0, not online yet.** Children have not tried it yet, and no expert has checked its Facts. [Before release](docs/guides/before-release.md) lists what is left.

## Screenshots

| | |
|:---:|:---:|
| ![The Boat](docs/images/boat.webp)<br>The Boat, where every Dive starts | ![The world map](docs/images/map.webp)<br>The world map |
| ![Penguins under the Antarctic ice](docs/images/antarctic.webp)<br>Antarctic Peninsula | ![The kelp forest](docs/images/kelp.webp)<br>Kelp forest |
| ![A giant squid in the lights of the Submarine](docs/images/deep.webp)<br>Deep ocean, 2,006 metres down | ![A marine reptile in the Cretaceous sea](docs/images/cretaceous.webp)<br>Late Cretaceous sea |
| ![The page of the green turtle](docs/images/creature.webp)<br>A page of the Logbook | ![Badges and Upgrades](docs/images/awards.webp)<br>Badges and Upgrades |

[All the screenshots](docs/guides/screenshots.md)

## Run it

You need [Node](https://nodejs.org/) 26.15.1 or later and [pnpm](https://pnpm.io/) 12.31 or later.

```sh
pnpm install
pnpm dev
```

Then open the address it prints. [Running and changing the game](docs/guides/development.md) has every command.

## Documents

[All the documents](docs/README.md) are in the `docs` folder. These are the main ones:

| To | Read |
|---|---|
| Play | [How to play](docs/guides/playing.md) · [Controls and settings](docs/reference/controls-and-settings.md) · [Policies](docs/reference/policies.md) |
| See what is in the game | [Dive Sites](docs/reference/dive-sites.md) · [3D models](docs/models/README.md) · [Missions](docs/reference/missions.md) · [Activities](docs/reference/activities.md) · [Progress and rewards](docs/reference/progress.md) · [Words, hand signals and litter](docs/reference/logbook.md) |
| Work on it | [Commands](docs/guides/development.md) · [How it is built](docs/guides/architecture.md) · [Testing](docs/guides/testing.md) · [Releases](docs/guides/releases.md) |
| Add something | [A model](docs/guides/adding-a-model.md) · [A Creature](docs/guides/adding-creature-content.md) · [An activity](docs/guides/adding-an-activity.md) |
| Get ready for release | [What is left](docs/guides/before-release.md) · [Play test](docs/guides/play-test.md) · [Accessibility review](docs/guides/accessibility-review.md) · [Checking the Facts](docs/guides/finding-reviewers.md) |
| Know why | [Product requirements](docs/product-requirements-document/deepwonder-prd.md) · [Feature list](docs/guides/feature-list.md) · [Decisions](docs/README.md#decisions) · [Research](docs/README.md#research) · [Glossary](GLOSSARY.md) |

## Licence

The code is under the [MIT licence](LICENSE). `src/stageshow` is a copy of part of [Stageshow](https://github.com/benjitaylor/skills), under [its own MIT licence](src/stageshow/LICENSE). Models, sounds, fonts and pictures have their own licences, which are listed in [the credits](docs/reference/credits.md).
