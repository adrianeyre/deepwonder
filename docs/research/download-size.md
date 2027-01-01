# Making room for the new models

For #335. Measured on 31 December 2026, in millions of bytes, before any of the 500 new models. `pnpm check:size` prints the same parts for every build.

| Part | Size |
|---|---|
| Models, all three versions of 186 | 107 to 112 MB |
| Avatar | 26 MB |
| Narration in English, 949 minutes | 285 MB |
| Badges and Upgrades, the game itself, and all else | about 70 MB |
| Whole site | 490 MB |
| Our limit | 950 MB |
| GitHub's limit | 1 GB |

`content/coming.json` holds the budget for each new model and what the voices of the new Creatures may add. `pnpm check:size` adds them to the site as it is now, and warns when the result does not fit. The budget is 0.93 MB for each model, which [the trial](model-trial.md) set.

## Ways to save space

The first one is done. The others are not. The savings on narration come from 40 random recordings, encoded again and compared by size.

| What | Saves | What it costs |
|---|---|---|
| Record narration as MP3 at 32 kbit/s, not 40 | 17%, about 50 MB | The owner has to listen first. Made from the first recordings, not from the packs, or it loses quality twice |
| The same at 24 kbit/s | 38%, about 108 MB | A dull sound, with fewer high notes. The owner has to listen first |
| Opus at 24 kbit/s | 44%, about 124 MB | Better sound than MP3 at this size. Every browser that we support has to play it, which is not tested |
| Keep each recording once. Some lines are in more than one pack | 8 MB | A pack needs another one to be loaded |
| Fewer of the longest texts read aloud in activities, which are 171 MB of the narration | Depends on the choice | Children who cannot read well lose them, so this comes last |
| Pictures on High models at 1K, not 2K | Up to 38 MB of the 50 MB that they take | Breaks the rule of 2K on High |

If room is short, start with Opus or 32 kbit/s, because either makes room for more than 65 models. **The owner chose 32 kbit/s on 1 January 2027.** Everything is recorded at that quality now.

## The size of the repository

The history in `.git` is 537 MB, and nothing that was ever committed leaves it.

| In the history | Size |
|---|---|
| Narration | 338 MB |
| Models | 128 MB |
| Badges and Upgrades | 46 MB |
| Avatar | 17 MB |

- A model takes 0.6 MB on average, so **each time that one is made again adds about 0.6 MB for good**. 500 new models add about 300 MB, and more for each time they are changed.
- Narration costs the most. Recording it all in another voice adds about 285 MB each time.
- So: finish a model with `--no-record` and commit it once. Do not commit tries.
- GitHub recommends that a repository stays below 1 GB, and strongly recommends below 5 GB.

Everything stays on one GitHub Pages site, as [ADR 0019](../architectural-decision-record/0019-one-pages-site-for-every-dive-site.md) says.
