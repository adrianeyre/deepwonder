// Commits the new version and changelog, tags them and makes the GitHub release. This is the only script
// with a token that can write, so its job installs nothing and it uses only what is built into Node.
import { execFileSync } from 'node:child_process';
import { appendFileSync } from 'node:fs';
import { check, parts, writeFiles } from './files.mjs';

const { RELEASE_VERSION, RELEASE_NOTES, GITHUB_TOKEN, GITHUB_REPOSITORY } = process.env;
const server = process.env.GITHUB_SERVER_URL ?? 'https://github.com';
const api = process.env.GITHUB_API_URL ?? 'https://api.github.com';
if (!GITHUB_TOKEN || !GITHUB_REPOSITORY) throw new Error('GITHUB_TOKEN and GITHUB_REPOSITORY are needed.');

const bot = ['github-actions[bot]', '41898282+github-actions[bot]@users.noreply.github.com'];
const git = (...args) =>
  execFileSync('git', args, {
    encoding: 'utf8',
    env: {
      ...process.env,
      GIT_AUTHOR_NAME: bot[0],
      GIT_AUTHOR_EMAIL: bot[1],
      GIT_COMMITTER_NAME: bot[0],
      GIT_COMMITTER_EMAIL: bot[1],
      // The token travels in the environment, never on a command line.
      GIT_CONFIG_COUNT: '1',
      GIT_CONFIG_KEY_0: `http.${server}/.extraheader`,
      GIT_CONFIG_VALUE_0: `AUTHORIZATION: basic ${Buffer.from(`x-access-token:${GITHUB_TOKEN}`).toString('base64')}`,
    },
  }).trim();

const release = check(RELEASE_VERSION, RELEASE_NOTES);
const tag = `v${release.version}`;
const above = (a, b) => (a[0] - b[0] || a[1] - b[1] || a[2] - b[2]) > 0;
for (const old of git('tag', '--list', 'v*').split('\n')) {
  const was = parts(old.slice(1));
  if (was && !above(parts(release.version), was)) throw new Error(`${tag} is not above ${old}.`);
}

git('fetch', '--quiet', 'origin', 'main');
if (git('rev-parse', 'FETCH_HEAD') !== git('rev-parse', 'HEAD')) {
  // Something else was merged during the tests. Its own run releases both changes.
  console.log('main has moved on, so the newer run will make this release.');
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, 'newer=true\n');
} else {
  writeFiles(release);
  git('add', 'package.json', 'CHANGELOG.md');
  git(
    'commit',
    '--no-verify',
    '--quiet',
    '-m',
    `chore(release): ${release.version} [skip ci]\n\n${release.notes}`,
  );
  git('tag', tag);
  // Both arrive or neither does. Nothing is ever forced.
  git('push', '--atomic', 'origin', 'HEAD:refs/heads/main', `refs/tags/${tag}`);
  const answer = await fetch(`${api}/repos/${GITHUB_REPOSITORY}/releases`, {
    method: 'POST',
    headers: {
      accept: 'application/vnd.github+json',
      authorization: `Bearer ${GITHUB_TOKEN}`,
      'content-type': 'application/json',
      'x-github-api-version': '2022-11-28',
    },
    body: JSON.stringify({ tag_name: tag, name: tag, body: release.notes }),
  });
  if (!answer.ok) throw new Error(`${tag} is pushed, but GitHub answered ${answer.status} for its release.`);
  console.log(`Released ${tag}.`);
}
