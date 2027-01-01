# Accept a few more permissive licences for assets

ADR 0009 accepts CC0, CC BY and project-made assets. Some useful assets carry other licences that allow the same things: use, change and redistribution, with credit. We also accept these:

- **Public domain**, for recordings and maps made by the United States government and similar bodies
- **SIL Open Font License**, for fonts only
- **Apache 2.0**, for the symbol pictures and for the voice model that speaks the narration

Share-alike and non-commercial licences are still refused. Models of animals and scenery still have to be CC0, CC BY, public domain or project-made.

## Considered options

- **Keep ADR 0009 as it was**: rejected because no set of symbols for early readers has a CC0 or CC BY licence that we could find, and because almost all open fonts use the Open Font License.
- **Accept share-alike licences too**: rejected because the pictures sit inside the game's own pages, and it is unclear how far the terms would then reach.

## Consequences

- `scripts/check-content.mjs` fails the build for any other licence, and for a font licence on something that is not a font.
- The full Apache licence text is published with the game.
- Every asset is still listed in the credits with its author, source and licence.
