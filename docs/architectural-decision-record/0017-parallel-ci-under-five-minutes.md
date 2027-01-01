# Parallel CI, aiming for five minutes

CI should take under five minutes on a pull request and about five after a merge to main, because slow checks get ignored. Every check is its own job and all of them start at once. Only the browser tests wait, and only for the build.

| Order | Jobs |
|---|---|
| First, on main only | Plan the release |
| At once | Type check, lint, format, unit tests in three parts, content check, package audit, build and size |
| After the build | Browser tests: Chromium in six parts, tablet, Firefox and WebKit |
| Last | One "CI passed" check, then the release and the deploy on main |

## Considered options

- **One job that runs every step in turn**: simplest and uses the fewest runner minutes, but the time is the sum of every step.
- **Build separately in each browser job**: no waiting, but the same work is done seven times, and the site that is deployed is not the one that was tested.
- **Skip the tests on main because the pull request passed**: faster, but two pull requests can pass separately and break together.

## Consequences

- The total time is the build plus the slowest browser job. If a browser job grows, add another part to the matrix.
- Splitting repeats the setup, so it uses more runner minutes than one job would. A shared package cache and the Playwright image keep the setup short.
- The site is built once. The files that were tested are the files that are deployed.
- Branch protection needs only "CI passed", so the matrix can change without changing the settings.
- A newer push cancels the older run of the same pull request. Runs on main take turns, because each one can make a release. A run that has started is never cancelled, but one that is still waiting is replaced by a newer one.
- Every job has a time limit, so a stuck job is stopped.
- Firefox needs a screen to draw 3D, so its tests run with a virtual one (`Xvfb`).
- Only free GitHub Actions minutes are used. Private repositories have a monthly limit, and public ones do not.
- CI machines have no graphics card. Frame rates are measured on the reference devices with `pnpm perf`, not in CI.
- Deploying is off until the repository variable `DEPLOY_PAGES` is `true`, because Pages needs the public repository and web address first. While `preview` is `true` in `content/release.json`, every page asks search engines to stay away.
- Five minutes is a target. It has to be confirmed from real runs.
- The machines have no graphics card, so drawing the sea there takes a second or more for each picture. In CI, the page draws only every four seconds while the game runs at full speed (`drawSeldom` in `tests/e2e/game.ts`). The tests check what happens, not how it looks. Run them on a real computer to draw every picture.
