# Releases made by semantic-release

Every merge to main that changes something for Players becomes a release. [semantic-release](https://semantic-release.gitbook.io/) reads the commit messages, picks the version and writes the notes. CI then updates `package.json` and `CHANGELOG.md`, tags the commit and makes the GitHub release. The footer shows the version, and pressing it opens the changelog.

| Commit starts with | Version |
|---|---|
| `fix:` | 1.0.0 to 1.0.1 |
| `feat:` | 1.0.0 to 1.1.0 |
| `feat!:`, or `BREAKING CHANGE:` in the message | 1.0.0 to 2.0.0 |
| `docs:`, `chore:`, `test:`, `ci:` | No release |

The first version is 1.0.0, as the owner decided.

## The order on main

1. **Plan** works out the version, with no right to write.
2. **Build** puts the version and notes into the site, so the site that is tested is the one that is published.
3. **Release** commits, tags and makes the GitHub release, only after every test has passed.
4. **Deploy** runs last, when it is turned on.

## Considered options

- **Let semantic-release write to the repository itself**: less code, but hundreds of packages from npm would run beside a token that can change the repository.
- **Release before the tests**: simpler, but a broken version could be tagged.
- **Choose versions by hand**: rejected because it is easy to forget, and the footer would then be wrong.

## Consequences

- Commit messages matter. When a pull request is squashed, its title is the message that counts.
- Nobody edits the version or `CHANGELOG.md` by hand.
- The release commit says `[skip ci]`, so it does not start another run.
- If something else is merged while the tests run, that newer run makes the release for both.
- If main becomes a protected branch, GitHub Actions must be allowed to push to it.
- Planning adds a short step before the build on main only. Pull requests are as fast as before.
- Nothing is released while the repository is private. Once it is public, nothing is released until `hold` is set to `false` in `content/release.json`, because version 1.0.0 waits for the new models (#332, #337). The checks that need people do not hold it back. They are listed in [the release guide](../guides/before-release.md).
