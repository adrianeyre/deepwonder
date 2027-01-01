# Facts are content files with recorded sources

Every Fact, Quiz question and Creature description lives in a content file, separate from the code, with its source and both reading levels. The build fails if a source, reading level or caption is missing. For an educational game, a wrong fact is as serious as a crash.

A Creature added after version 1.0 stays Supporting Life until a person has checked its Facts. Its page is written and recorded, and the animal swims at its Dive Site, but it has no page in the game and cannot be Scanned. An entry in `content/reviews.json` opens it. So a Player never reads a Fact about a new Creature that nobody has checked, and the work can still be merged, heard and measured.

## Considered options

- **Text written directly in components**: quicker at first, but impossible to review, translate or check as a whole.
- **New Creatures open at once, with a note that nobody has checked them**: this is how the first 117 are shown in the preview. Refused for later ones, because nothing has to wait for them.
- **A long-lived branch until a person has checked them**: refused, because 50 models and pages would fall behind everything else.
- **Facts generated while playing**: endless variety, but nobody could check them before a child reads them.

## Consequences

- "Ask the Captain" offers a fixed list of questions with checked answers.
- Adding a Creature takes more work, because it needs sources and a person's review.
- Translation later means adding files, not changing code.
- The build can prove that a source is present, not that a Fact is true. A person still has to check.
