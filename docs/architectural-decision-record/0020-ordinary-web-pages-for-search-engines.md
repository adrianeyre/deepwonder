# Ordinary web pages for search engines

People should be able to find deepwonder by searching for it, or for an animal that is in it. Search engines cannot look inside a 3D game, so the build also writes an ordinary web page for every Creature and every Dive Site, from the same content files as the game.

| What | How |
|---|---|
| 139 pages | `scripts/build-pages.mjs` writes them after each build. They have no scripts, so they open quickly and anyone can read them. Only ["How it works"](0026-moving-pictures-on-one-page.md) has one, for its pictures |
| Metadata | Every page has its own title, description, address, sharing picture and [schema.org](https://schema.org/) data |
| Finding the pages | `sitemap.xml`, `robots.txt`, links between the pages and links from the first screen |
| Icons | `pnpm icons` draws one picture at every size that browsers, iPhones, iPads, Android and desktops ask for |
| Sharing picture | `pnpm share` takes it from the game itself |

## Considered options

- **Metadata on the first page only**: simplest, but there would be one page to find, and nothing on it about any animal.
- **A framework that renders on the server or at build time**: rejected because the game itself cannot be rendered that way, and it would replace the whole build for the sake of some simple pages.
- **A separate website**: rejected because the facts would have to be kept in two places.

## Consequences

- The address of the site is `homepage` in `package.json`. Search engines are given whole addresses, so change it there if the site moves.
- The pages show Facts to anyone, so the check by a person with marine biology knowledge matters even more.
- The pages work offline only if the browser has kept them. The game still works offline by itself.
- They add about 5 MB to the published site.
- Nothing is measured, because there are no analytics. The owner can add the site to Google Search Console and Bing Webmaster Tools, which need no code on the page.
- Good metadata helps, but no one can promise a position in search results.
