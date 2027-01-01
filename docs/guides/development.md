# Running and changing the game

[The documents](../README.md) › Running and changing the game

## Start

You need [Node](https://nodejs.org/) 26.15.1 or later and [pnpm](https://pnpm.io/) 12.31 or later. The repository has large models and recordings, so the first download takes a while.

```sh
pnpm install
pnpm dev
```

Then open the address it prints. `SHOW_UNCHECKED=1 pnpm dev` also opens the Creatures that wait for somebody to check their Facts.

## Every command

### Each day

| Command | What it does |
|---|---|
| `pnpm dev` | Runs the game while you change it |
| `pnpm verify` | Checks types, lint, format, unit tests and content, all at once. Run it before every pull request |
| `pnpm format` | Puts the code in the agreed format |
| `pnpm build` | Checks the content and types, and makes the site in `dist` |
| `pnpm build:app` | Makes the site only |
| `pnpm preview` | Opens the built site |
| `pnpm test:e2e` | Tests the built site in real browsers |

[Testing](testing.md) has the rest of the tests, and the frame rate and size checks.

### Content

| Command | What it does |
|---|---|
| `pnpm check:content` | Fails when content is incomplete or has no source |
| `pnpm facts` | Makes one page of every statement and source, for the person who checks the Facts. With `--drafts`, the pages that are not in the game yet |
| `pnpm promote <id>` | Takes a page of `content/drafts` into `content/creatures`, where it waits for a person to check it |
| `pnpm narrate` | Records new or changed lines of narration |
| `pnpm languages` | Turns the translations in `tools/languages` into the files that the game loads |
| `pnpm cast-sizes` | Measures what each animal adds to a Dive's download |

### Models and pictures

| Command | What it does |
|---|---|
| `pnpm models` | Prepares 3D models. It needs [Blender](https://www.blender.org/) |
| `pnpm avatar` | The same for the parts of the Avatar |
| `pnpm awards` | The same for the Badges and Upgrades |
| `pnpm thumbs` | Takes the small pictures of the Creatures that the game shows |
| `pnpm textures` | Downloads and converts the textures of sand and rock |
| `pnpm map` | Draws the world map |
| `pnpm icons` | Draws the icon at every size |
| `pnpm share` | Takes the pictures for shared links and app installers |
| `pnpm tour` | Takes the scenes for the "How it works" page |
| `pnpm review` | Opens the owner's private page for approving looks and sound |

### These documents

| Command | What it does |
|---|---|
| `pnpm make-docs` | Takes pictures of new models, then writes every page in `docs/models` and `docs/reference` again |
| `pnpm docs:screens` | Takes [the screenshots](screenshots.md) again |

Run `pnpm make-docs` after you add or change a model, a Creature, a Mission or an activity. It takes pictures only of models that have none. After you change how a model looks, name it: `node scripts/model-pictures.mjs walrus`.

## Before you open a pull request

1. Run `pnpm verify`.
2. Use the words of the [glossary](../../GLOSSARY.md), in the game and in the code.
3. Start the commit message with the right word, because [it decides the next version](releases.md).

[How it is built](architecture.md) says where everything is. There are guides for adding [a model](adding-a-model.md), [a Creature](adding-creature-content.md) and [an activity](adding-an-activity.md).
