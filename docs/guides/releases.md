# Releases

[The documents](../README.md) › Releases

Nothing is released while the repository is private. Once it is public, and `hold` is `false` in `content/release.json`, every merge to main can make a release by itself.

## The commit message decides the version

| Commit starts with | What happens |
|---|---|
| `fix:` | A small correction: 1.0.0 becomes 1.0.1 |
| `feat:` | Something new: 1.0.0 becomes 1.1.0 |
| `feat!:`, or `BREAKING CHANGE:` in the message | 1.0.0 becomes 2.0.0 |
| `docs:`, `test:`, `ci:` or `chore:` | No release, because Players will notice nothing |

When a pull request is squashed, its title is the message that counts. Never edit the version or `CHANGELOG.md` by hand.

## What happens on main

`.github/workflows/ci.yml` does all of it: it works out the version, builds the site, tests that build, makes the release, and then publishes the site if the repository variable `DEPLOY_PAGES` is `"true"`. [ADR 0021](../architectural-decision-record/0021-releases-made-by-semantic-release.md) explains the order, and [ADR 0017](../architectural-decision-record/0017-parallel-ci-under-five-minutes.md) how the checks are shared out.

[Before release](before-release.md) lists what only a person can do before the first one.
