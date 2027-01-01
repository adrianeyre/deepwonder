# One GitHub Pages site for every Dive Site

ADR 0014 proposed a second Pages site because 19 Dive Sites of up to 60 MB each could pass the 1 GB limit. They are now built, and they are far smaller than that. All 19 stay on the main site, and `deepwonder-assets` is not needed.

| Measured on 31 December 2026 | Size |
|---|---|
| Largest Dive Site, with narration | 29 MB |
| First 12 Dive Sites together, counting shared files each time | 204 MB |
| All 19 Dive Sites together, counting shared files each time | 315 MB |
| The whole published site | 383 MB |
| Our own limit then | 800 MB |
| [GitHub's limit for a published site](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | 1 GB, with a soft limit of 100 GB of traffic a month |

## With the 500 new models

On 31 December 2026 the owner added 500 models to version 1.0 and confirmed that everything stays on this one site. Another file host, such as Cloudflare, was suggested and refused. The site is expected to grow from 500 MB to about 895 MB, as [the list of new models](../research/new-models.md) shows.

## With 50 more Creatures

On 1 January 2027 the 50 Creatures of [#377](../research/more-creatures.md) were added, and our own limit was raised from 800 MB to 950 MB.

| Measured on 1 January 2027 | Before | With all 50 |
|---|---|---|
| Models | 409.2 MB | 438.7 MB |
| Narration | 294.9 MB | 347.4 MB |
| Everything else | 17.5 MB | 18.3 MB |
| The whole published site | 721.6 MB | 804.5 MB |
| Largest Dive Site, with narration | | 51.0 MB |
| When #338 and #340 to #343 are done too | | about 952 MB |

All 50 fit now. They would not quite fit once everything else that is planned has been added.

**Narration is now at 32 kbit/s, not 40.** The owner chose it on 1 January 2027 (#378), and everything was recorded again. Its files are 20% smaller, and none of the Creatures is left out. 24 would have saved twice as much, but that much space is not needed.

## Considered options

- **Accept ADR 0014**: rejected because it adds a second repository, a second address and harder offline play to solve a problem that we do not have.
- **Drop the seven Dive Sites in release 2.5**: not needed.

## Consequences

- ADR 0014 is superseded.
- There is one address, so offline play has only one place to store files from. The test across two addresses in task #285 no longer applies.
- `pnpm check:size` reports every Dive Site and the whole site on each pull request, and fails above 60 MB and 950 MB. It also shows models, narration and the rest apart, and warns when the models that are still to come would not fit. [Making room for the new models](../research/download-size.md) lists the ways to save space.
- Narration in Welsh, French and Spanish would each add about as much as English does now, which is about 278 MB. If all three are recorded, measure again before publishing them.
- With the new models there is no room for narration in another language. The largest saving would come from narration, so that is where to look first.
- The traffic limit matters too. At 100 GB a month, a popular game could pass it, and the owner would then have to decide what to do.
