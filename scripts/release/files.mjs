// Puts a planned release into package.json and CHANGELOG.md. The build does this so that the footer shows
// the new version, and publish.mjs does it again for the commit. Uses only what is built into Node.
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const PLAIN = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
export const parts = (version) => PLAIN.exec(version)?.slice(1).map(Number);

/** The plan comes from a job that ran other people's code, so nothing in it is trusted. */
export function check(version = '', notes = '') {
  if (!parts(version)) throw new Error(`Not a plain version: ${JSON.stringify(version.slice(0, 40))}`);
  if (notes.length > 125_000 || notes.includes('\0'))
    throw new Error('The release notes are not plain text.');
  return { version, notes: notes.trim() };
}
export function withVersion(text, version) {
  const now = `"version": ${JSON.stringify(JSON.parse(text).version)}`;
  const next = text.replace(now, `"version": ${JSON.stringify(version)}`);
  if (JSON.parse(next).version !== version) throw new Error('The version in package.json was not changed.');
  return next;
}
/** Puts the notes on top. Notes that were written by hand for the same version make way for them. */
export function withNotes(changelog, notes, version) {
  const older = changelog
    .split(/^(?=## )/m)
    .filter((part) => /^## \[?([\d.]+)/.exec(part)?.[1] !== version)
    .join('')
    .trim();
  return `${notes}\n${older && `\n${older}\n`}`;
}

export function writeFiles({ version, notes }) {
  writeFileSync('package.json', withVersion(readFileSync('package.json', 'utf8'), version));
  writeFileSync('CHANGELOG.md', withNotes(readFileSync('CHANGELOG.md', 'utf8'), notes, version));
}

if (import.meta.url === pathToFileURL(process.argv[1]).href)
  writeFiles(check(process.env.RELEASE_VERSION, process.env.RELEASE_NOTES));
