// Writes dist/sw.js, which keeps the game and visited Dive Sites on the device. Run it after "vite build".
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DIST } from './release-content.mjs';

const dist = DIST;
const walk = (d) =>
  existsSync(d)
    ? readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]))
    : [];
const all = walk(dist).map((f) => relative(dist, f).replaceAll('\\', '/'));
/** Everything needed to open the game, use the Logbook and play the activities without a connection. */
const aboard = readdirSync('content/life')
  .flatMap((f) => JSON.parse(readFileSync(`content/life/${f}`, 'utf8')))
  .filter((l) => l.place === 'boat')
  .map((l) => `models/${l.model ?? l.id}.lod1.glb`);
const isGame = (f) =>
  aboard.includes(f) ||
  f === 'index.html' ||
  f === 'manifest.webmanifest' ||
  f === 'icon.svg' ||
  f === 'favicon.ico' ||
  f === 'icons/icon-192.png' ||
  /^(assets|fonts|symbols|textures|thumbs)\//.test(f) ||
  /^models\/(boat|gull|submarine)\./.test(f) ||
  // Pictures of the Badges and Upgrades, and the light version of their models.
  /^awards\/[^.]+\.(webp|lod1\.glb)$/.test(f) ||
  // The lightest version of every part of the Avatar, so that any choice works without a connection.
  // Narration is not here. The page asks for the voice of the chosen language, so that no other is downloaded.
  /^avatar\/([^.]+|.*\.lod2)\.(webp|glb)$/.test(f);
const game = all.filter(isGame).sort();
const hash = createHash('sha256');
for (const f of game) hash.update(f).update(readFileSync(join(dist, f)));
// Dive Sites are kept when the game changes, unless their own files have changed.
const files = Object.fromEntries(
  all
    .filter((f) => /^(models|avatar|sounds|audio)\//.test(f))
    .map((f) => [
      f,
      createHash('sha256')
        .update(readFileSync(join(dist, f)))
        .digest('hex')
        .slice(0, 10),
    ]),
);
hash.update(JSON.stringify(files));
const version = hash.digest('hex').slice(0, 12);
const worker = readFileSync(fileURLToPath(new URL('./sw-template.js', import.meta.url)), 'utf8')
  .replace("'__VERSION__'", JSON.stringify(version))
  .replace("['__GAME__']", JSON.stringify(game))
  .replace("{ __FILES__: '' }", JSON.stringify(files));
writeFileSync(join(dist, 'sw.js'), worker);
const size = game.reduce((n, f) => n + statSync(join(dist, f)).size, 0);
console.log(`sw.js ${version}: keeps ${game.length} files, ${(size / 1e6).toFixed(1)} MB, for offline play`);
