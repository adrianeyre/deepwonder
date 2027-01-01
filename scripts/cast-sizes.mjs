// How much a Dive has to download for each animal of a Dive Site that has a budget for its Cast (ADR 0025): its model
// and its narration, in MB. Run it after a model or a page there changes. "pnpm check:content" says when it is old.
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const FILE = 'content/cast-sizes.json';
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const all = (d) => readdirSync(d).flatMap((f) => read(`${d}/${f}`));

export function castSizes() {
  const sites = new Set(all('content/sites').flatMap((s) => (s.castMB ? [s.id] : [])));
  const animals = [...all('content/creatures'), ...all('content/life').filter((l) => l.kind === 'animal')];
  const size = (id) =>
    [
      ...[0, 1, 2].map((l) => `public/models/${id}.lod${l}.glb`),
      ...['json', 'mp3s'].map((x) => `public/audio/en/animal-${id}.${x}`),
    ]
      .filter((f) => existsSync(f))
      .reduce((n, f) => n + statSync(f).size, 0);
  const ids = [...new Set(animals.filter((a) => sites.has(a.site)).map((a) => a.id))].sort((a, b) =>
    a.localeCompare(b),
  );
  return Object.fromEntries(ids.map((id) => [id, Math.ceil(size(id) / 1e4) / 100]));
}
/** The animals whose size has changed since the file was written. */
export const oldSizes = () => {
  const now = castSizes();
  const was = existsSync(FILE) ? read(FILE) : {};
  return [...new Set([...Object.keys(now), ...Object.keys(was)])].filter((id) => now[id] !== was[id]);
};
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const now = castSizes();
  writeFileSync(FILE, `${JSON.stringify(now, null, 2)}\n`);
  console.log(`${FILE}: ${Object.keys(now).length} animals`);
}
