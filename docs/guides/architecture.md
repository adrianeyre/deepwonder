# How it is built

[The documents](../README.md) › How it is built

deepwonder is a static site. There is no server, database or account: the browser downloads the files and does everything else. [ADR 0001](../architectural-decision-record/0001-static-site-with-no-backend.md) says why.

## What it is made with

| Part | Made with |
|---|---|
| Code | [TypeScript](https://www.typescriptlang.org/), [React](https://react.dev/) and [Zustand](https://zustand.docs.pmnd.rs/) for what the game remembers |
| 3D view | [three.js](https://threejs.org/) through [React Three Fiber](https://r3f.docs.pmnd.rs/) ([ADR 0002](../architectural-decision-record/0002-react-three-fiber-for-the-3d-world.md)) |
| Content | JSON files, checked with [Zod](https://zod.dev/) ([ADR 0011](../architectural-decision-record/0011-facts-are-sourced-content-files.md)) |
| Build | [Vite](https://vite.dev/) and [pnpm](https://pnpm.io/) ([ADR 0016](../architectural-decision-record/0016-latest-toolchain-with-pnpm-and-oxlint.md)) |
| Checks | [Vitest](https://vitest.dev/), [Playwright](https://playwright.dev/), [Oxlint](https://oxc.rs/) and [Prettier](https://prettier.io/) |
| Models | [Blender](https://www.blender.org/) scripts, compressed with [glTF Transform](https://gltf-transform.dev/) |

## Where things are

| Folder | What is in it |
|---|---|
| `content` | Every word, Fact, source, Mission and Dive Site, separate from the code |
| `src/content` | Loads the content and says what shape it must have |
| `src/sim` | How the sea and its animals behave, with no graphics |
| `src/game` | The rules: Dives, progress, saving and offline play |
| `src/world` | The 3D view |
| `src/ui` | Pages and menus |
| `src/activities` | One file for each activity, named after its number in [the feature list](feature-list.md) |
| `src/audio` | Sound and speech |
| `src/tour` and `src/stageshow` | The moving pictures on the "How it works" page, and the kit that draws them |
| `public` | Models, textures, recordings and narration |
| `scripts` | What the `pnpm` commands run |
| `tools` | How the models, narration, translations and these documents are made |
| `tests` | Unit tests and browser tests |
| `docs` | These documents |

## How the parts work together

1. **Content first.** The game, the ordinary web pages for search engines and [the reference pages](../README.md#what-is-in-the-game) are all made from the same files in `content`. `pnpm check:content` stops a build that has a Fact without a source.
2. **The sea runs without graphics.** `src/sim` and `src/game` work out where everything is, so tests can swim a whole Dive in a moment. `src/world` only draws the result.
3. **Every model has several versions.** The game picks one by distance and by how fast the device is. [The model pages](../models/README.md) show them all.
4. **Each Dive has its own Cast.** At the places with the most animals, only some of them are there on one Dive, which keeps downloads small ([ADR 0025](../architectural-decision-record/0025-a-changing-cast-on-each-dive.md)).
5. **Progress stays in the browser** ([ADR 0010](../architectural-decision-record/0010-progress-stays-in-the-browser.md)). A service worker keeps the game and the Dive Sites that have been visited, for playing offline.
6. **One site holds it all**, on GitHub Pages ([ADR 0019](../architectural-decision-record/0019-one-pages-site-for-every-dive-site.md)). `pnpm check:size` keeps it within the limits.

`content/release.json` says what Players see. A page that no person has checked stays out of the game until somebody does.
