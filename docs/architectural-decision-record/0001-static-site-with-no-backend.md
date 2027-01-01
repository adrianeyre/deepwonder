# Static site with no backend

deepwonder is served as static files from GitHub Pages and will never have a server of its own. Hosting stays free, no service has to be run, and a children's game holds no data about children.

## Considered options

- **A small backend for accounts, cloud saves and leaderboards**: rejected because of its cost, and the privacy and moderation duties that come with children's data.

## Consequences

- Accounts, cloud saves, analytics, leaderboards and online multiplayer are ruled out permanently.
- Features that sound live, such as tracking tagged animals, use data supplied with the game.
- Success is measured by watching children play, because there are no analytics.
- GitHub Pages limits a site to 1 GB and has a soft limit of 100 GB of traffic a month. Every art decision has to respect this.
- GitHub Pages cannot set custom response headers, so features that need them, such as SharedArrayBuffer, are avoided.
- Pages needs a public repository or a paid GitHub plan.
