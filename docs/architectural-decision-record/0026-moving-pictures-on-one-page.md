# Moving pictures on one page

A Grown-up who has not played deepwonder needs to see what it is before letting a child play. The page "How it works" shows five short moving pictures of the game: a Scan, the world map, going deeper, Calm Mode and the two reading levels. They are drawn in the browser from the game's own animals, map, Facts and scenes, with the parts of the [Stageshow](https://github.com/benjitaylor/skills) kit that they need. The kit is copied into `src/stageshow` under its MIT licence.

## Considered options

- **Videos of the game**: rejected because they are large, blur on sharp screens, and must be filmed again whenever the game changes.
- **Still pictures only**: simplest, but a Scan is about keeping an animal in view, which a still cannot show.
- **The kit as a package**: it is not published as one. A copy also adds nothing to install.

## Consequences

- It is the only ordinary page with a script, so its security policy allows the site's own scripts and inline styles. Every other page keeps the stricter one from [ADR 0020](0020-ordinary-web-pages-for-search-engines.md).
- `scripts/build-pages.mjs` writes all the words, so the page can be read and found without the script.
- The pictures can be stopped with a button. With reduced motion they never start, and show the end of each story.
- Screen readers get a sentence about each picture and skip the picture itself.
- The pictures copy the look of the game by hand. When a screen changes a lot, change its picture in `src/tour` too. `pnpm tour` takes the two reef scenes again.
