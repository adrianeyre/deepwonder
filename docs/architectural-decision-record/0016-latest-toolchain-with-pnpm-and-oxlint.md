# The latest toolchain, with pnpm and Oxlint

The project uses the latest stable release of Node, pnpm, every npm package and every GitHub Action. Starting current is cheap, and catching up later is not. The first versions are Node 26.15.1 (LTS), pnpm 12.31.0, TypeScript 7.1, React 19.3, Vite 8.4, three.js 0.188 and Vitest 5.1.

TypeScript 7 forced one choice. `typescript-eslint` supports TypeScript only below 6.1, so ESLint was replaced with Oxlint, whose type-aware engine is built for TypeScript 7.1.

## Considered options

- **Keep ESLint and hold TypeScript at 5.9**: more plugins, but the project would start two major versions behind and wait on another project to move.
- **npm**: comes with Node, but installs are slower, and it lets code import packages that were never declared.
- **Version ranges with automatic updates**: less work, but a build could change without a commit.

## Consequences

- Node is named in `.node-version` and pnpm in `package.json`, so laptops and CI use the same versions.
- "Latest" means latest stable. Alpha, beta and release candidate versions are not used.
- `pnpm-lock.yaml` is committed, and CI refuses to install anything that differs from it.
- GitHub Actions are pinned to a commit, with the version in a comment, because a tag can be moved.
- The Playwright version appears in `package.json` and as the CI image tag. Both must change together.
- Oxlint has fewer rules than ESLint. The rule that keeps React and three.js out of `src/sim` is still enforced.
- The narration tool has its own package in `tools/narration`, so its large voice library is never installed in CI.
