# The documents

Everything about deepwonder is here. The [README](../README.md) of the project has a short introduction.

## Playing

- [How to play](guides/playing.md)
- [Controls and settings](reference/controls-and-settings.md)
- [Screenshots](guides/screenshots.md)
- [Policies](reference/policies.md): privacy, safety and the rest

## What is in the game

`pnpm make-docs` writes these pages from the files of the game, so they say what the game says.

| Page | What is in it |
|---|---|
| [Dive Sites](reference/dive-sites.md) | All 19 places to dive |
| [3D models](models/README.md) | A page for every Creature, plant and thing, with pictures, Facts, sources and licence |
| [Missions](reference/missions.md) | What the Captain asks for |
| [Activities](reference/activities.md) | Encounters, puzzles, experiments, stories and things to make |
| [Progress and rewards](reference/progress.md) | Ranks, Badges, Upgrades and Avatar Items |
| [Words, hand signals and litter](reference/logbook.md) | What the Logbook keeps beside the Creatures |
| [Credits](reference/credits.md) | Who made the models, sounds, pictures and fonts, and their licences |

## What it is meant to be

- [Product requirements document](product-requirements-document/deepwonder-prd.md): what the game is, and every feature in it
- [Feature list](guides/feature-list.md): where each feature is in the code
- [Glossary](../GLOSSARY.md): what each term means

## Working on it

- [Running and changing the game](guides/development.md): how to start, and every command
- [How it is built](guides/architecture.md): the parts, and where they are
- [Testing](guides/testing.md)
- [Releases](guides/releases.md)
- Adding [a model](guides/adding-a-model.md), [a Creature's content](guides/adding-creature-content.md) or [an activity](guides/adding-an-activity.md)
- The "How it works" page: [what each moving picture shows](../src/tour/REHEARSAL.md), and [the kit that draws them](../src/stageshow/README.md)

## Before the first release

- [What only a person can do](guides/before-release.md)
- [Trying the game with children](guides/play-test.md)
- [Checking it with VoiceOver](guides/accessibility-review.md)
- [Finding somebody to check the Facts](guides/finding-reviewers.md)

## Research

| Page | What it is about |
|---|---|
| [The 500 new models](research/new-models.md) | The plan for version 1.0, and how far it is |
| [The trial of new models](research/model-trial.md) | Ten models made in a new way, beside the old ones |
| [Which models to make again](research/remakes.md) | A look at the first 117 |
| [Models for the Creatures](research/models.md) | Where the first models come from, and how good they are |
| [The new Creatures](research/new-creatures.md) | The animals that were added, and how they were chosen |
| [50 more Creatures](research/more-creatures.md) | The ones that wait for a person to check them |
| [Supporting Life](research/supporting-life.md) | The plants, animals and things that fill each place |
| [Supporting Life: models and sources](research/supporting-life-models.md) | The list of all of them |
| [The Avatar's models](research/avatars.md) | How the parts fit together |
| [Facts to look at first](research/fact-check.md) | The statements that are least certain |
| [The quality benchmark](research/quality-benchmark.md) | The pictures that show how good everything should look |
| [Making room for the new models](research/download-size.md) | How downloads stay small |
| [Voices for the Captain](research/voices.md) | The voices that were tried |
| [Symbols for early readers](research/symbols.md) | Where the small pictures beside words come from |

## Decisions

Architectural decision records (ADRs) are about what is hard to reverse, and why it was decided.

| Number | Decision |
|---|---|
| 0001 | [Static site with no backend](architectural-decision-record/0001-static-site-with-no-backend.md) |
| 0002 | [React Three Fiber for the 3D world](architectural-decision-record/0002-react-three-fiber-for-the-3d-world.md) |
| 0003 | [Separate Dive Sites based on real regions](architectural-decision-record/0003-separate-real-world-dive-sites.md) |
| 0004 | [First person, with a horizon that stays level](architectural-decision-record/0004-first-person-with-a-level-horizon.md) |
| 0005 | [Scuba and the Submarine have different jobs](architectural-decision-record/0005-scuba-and-submarine-have-different-jobs.md) |
| 0006 | [Accurate Creatures in a slightly stylised world](architectural-decision-record/0006-accurate-creatures-in-a-stylised-world.md) |
| 0007 | [Rewards without nudges](architectural-decision-record/0007-rewards-without-nudges.md) |
| 0008 | [Wildlife is watched, never taken](architectural-decision-record/0008-wildlife-is-watched-never-taken.md) |
| 0009 | [MIT code, and only redistributable assets](architectural-decision-record/0009-open-code-and-redistributable-assets.md) |
| 0010 | [Progress stays in the browser](architectural-decision-record/0010-progress-stays-in-the-browser.md) |
| 0011 | [Facts are content files with recorded sources](architectural-decision-record/0011-facts-are-sourced-content-files.md) |
| 0012 | [Narration is generated before release](architectural-decision-record/0012-narration-is-generated-before-release.md) |
| 0013 | [Laptops and tablets from day one](architectural-decision-record/0013-laptops-and-tablets-from-day-one.md) |
| 0014 | [A second GitHub Pages site for the last Dive Sites](architectural-decision-record/0014-second-pages-site-for-later-dive-sites.md) |
| 0015 | [Realistic, high-resolution 3D models throughout](architectural-decision-record/0015-realistic-high-resolution-models-throughout.md) |
| 0016 | [The latest toolchain, with pnpm and Oxlint](architectural-decision-record/0016-latest-toolchain-with-pnpm-and-oxlint.md) |
| 0017 | [Parallel CI, aiming for five minutes](architectural-decision-record/0017-parallel-ci-under-five-minutes.md) |
| 0018 | [Accept a few more permissive licences for assets](architectural-decision-record/0018-other-permissive-asset-licences.md) |
| 0019 | [One GitHub Pages site for every Dive Site](architectural-decision-record/0019-one-pages-site-for-every-dive-site.md) |
| 0020 | [Ordinary web pages for search engines](architectural-decision-record/0020-ordinary-web-pages-for-search-engines.md) |
| 0021 | [Releases made by semantic-release](architectural-decision-record/0021-releases-made-by-semantic-release.md) |
| 0022 | [Camera views on a Dive](architectural-decision-record/0022-camera-views-on-a-dive.md) |
| 0023 | [Avatars are built from swappable parts on one skeleton](architectural-decision-record/0023-avatars-from-swappable-parts.md) |
| 0024 | [Joints for animals with limbs](architectural-decision-record/0024-joints-for-animals-with-limbs.md) |
| 0025 | [A changing Cast on each Dive](architectural-decision-record/0025-a-changing-cast-on-each-dive.md) |
| 0026 | [Moving pictures on one page](architectural-decision-record/0026-moving-pictures-on-one-page.md) |
