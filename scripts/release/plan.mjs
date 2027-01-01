// Works out the next release. semantic-release reads the commits since the last one, in a dry run.
// Without any earlier release, it plans 1.0.0, which is also the version that package.json starts with.
// This runs packages from npm, so its job has no right to write anything. publish.mjs does the writing.
import { execFileSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { appendFileSync, readFileSync } from 'node:fs';
import semanticRelease from 'semantic-release';

const cwd = process.cwd();
const git = (...args) => execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
// The owner lifts this once the new models are finished (#332). Until then, a public repository runs CI and releases nothing.
if (JSON.parse(readFileSync('content/release.json', 'utf8')).hold) {
  console.log('Releases are on hold. See "hold" in content/release.json.');
  process.exit(0);
}
const options = JSON.parse(readFileSync('.releaserc.json', 'utf8'));

// semantic-release checks that it could push. Pointing it at this folder means that it needs no token.
const redirect = `url.${cwd}`;
// The address that was checked out, because package.json may name a repository that is still to be renamed.
const repositoryUrl = git('remote', 'get-url', 'origin');
git('config', '--local', `${redirect}.insteadOf`, repositoryUrl);
let result;
try {
  result = await semanticRelease({ ...options, repositoryUrl, dryRun: true }, { cwd, env: process.env });
} finally {
  git('config', '--local', '--remove-section', redirect);
}
if (!result) console.log('Nothing to release.');
else {
  const { version, notes = '' } = result.nextRelease;
  console.log(`Planned version ${version}.`);
  const end = `notes_${randomUUID()}`;
  if (process.env.GITHUB_OUTPUT)
    appendFileSync(process.env.GITHUB_OUTPUT, `version=${version}\nnotes<<${end}\n${notes}\n${end}\n`);
}
