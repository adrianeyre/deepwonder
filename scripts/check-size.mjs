// Fails the build when the game is too large. The limits come from section 13 of the product document.
import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
  appendFileSync,
} from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { gzipSync } from 'node:zlib';
import { createServer } from 'vite';
import { DIST } from './release-content.mjs';

const LIMITS = { first: 15, site: 60, total: 950 };
/** Models that are still to come in version 1.0, and the most that one may add with all three versions, in MB. */
const COMING = JSON.parse(readFileSync('content/coming.json', 'utf8'));
const arg = (n) => {
  const i = process.argv.indexOf(n);
  return i > 0 ? process.argv[i + 1] : null;
};
const dist = DIST;
const walk = (d) =>
  existsSync(d)
    ? readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]))
    : [];
const files = new Map(walk(dist).map((f) => [relative(dist, f).replaceAll('\\', '/'), f]));
if (!files.size) throw new Error('There is no build. Run "pnpm build:app" first.');
/** GitHub Pages only hands out files, so nothing in the build may need a server to run it. */
const STATIC =
  /\.(html|css|js|json|webmanifest|xml|txt|glb|webp|jpg|png|svg|ico|mp3|mp3s|woff2)$|^(CNAME|\.nojekyll)$/;
const odd = [...files.keys()].filter((f) => !STATIC.test(f));
if (odd.length)
  throw new Error(`These are not static files that the site is known to use: ${odd.join(', ')}`);
/** Text is sent compressed. Everything else is already compressed. */
const sent = (f) => {
  const p = files.get(f);
  if (!p) return 0;
  return /\.(js|css|html|json|svg|webmanifest)$/.test(f)
    ? gzipSync(readFileSync(p)).length
    : statSync(p).size;
};
const sum = (list) => [...new Set(list)].reduce((n, f) => n + sent(f), 0) / 1e6;

const vite = await createServer({
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'error',
  optimizeDeps: { noDiscovery: true },
});
const { SITES } = await vite.ssrLoadModule('/src/content/index.ts');
const { BOAT, thingsAt } = await vite.ssrLoadModule('/src/content/life.ts');
const { Dive } = await vite.ssrLoadModule('/src/game/dive.ts');
const { modelsFor } = await vite.ssrLoadModule('/src/world/DiveScene.tsx');
const { look } = await vite.ssrLoadModule('/src/world/looks.ts');
const { filesFor } = await vite.ssrLoadModule('/src/world/avatar/outfit.ts');
const { AvatarLook } = await vite.ssrLoadModule('/src/game/avatar.ts');
const { diveFiles } = await vite.ssrLoadModule('/src/game/offline.ts');
const options = {
  scanned: [],
  rating: 12000,
  sonar: 0,
  calm: false,
  airLimit: false,
  scanTime: 1,
  litterDone: 0,
  density: 1,
  safetyStop: true,
  // Every kind, so that the largest Cast can be worked out.
  cast: { size: Infinity },
};
const html = readFileSync(join(dist, 'index.html'), 'utf8');
const code = [...files.keys()].filter((f) => f.startsWith('assets/'));
// The first screen: the page, all code that it can load, fonts, textures, the Boat and the Captain's narration.
const first = sum([
  'index.html',
  ...code.filter(
    (f) => html.includes(f) || /\/(BoatScene|DiveScene|Place|models|three|react|Creature)/.test(f),
  ),
  ...[...files.keys()].filter((f) => /^(fonts|textures)\//.test(f)),
  ...['boat', 'submarine', 'buddy'].map((m) => `models/${m}.lod0.glb`),
  ...thingsAt(BOAT).map((l) => `models/${l.model ?? l.id}.lod1.glb`),
  ...filesFor(AvatarLook.parse({}), [0]),
  'audio/en/core.json',
  'audio/en/core.mp3s',
]);
const sizes = {
  first,
  total: [...files.values()].reduce((n, f) => n + statSync(f).size, 0) / 1e6,
  sites: {},
  parts: {},
};
const PARTS = { Models: /^(models|avatar|awards)\//, Narration: /^audio\// };
const raw = (list) => list.reduce((n, [, f]) => n + statSync(f).size, 0) / 1e6;
for (const [name, is] of Object.entries(PARTS))
  sizes.parts[name] = raw([...files].filter(([f]) => is.test(f)));
sizes.parts['Everything else'] = sizes.total - sizes.parts.Models - sizes.parts.Narration;
// What the whole site will be once every planned model is in.
const made = [...files.keys()].filter((f) => /^models\/.*\.lod0\.glb$/.test(f)).length;
const left = Math.max(0, COMING.planned - (made - COMING.before));
sizes.full = sizes.total + left * COMING.each + (left ? COMING.voices : 0);
const missing = [];
for (const s of SITES) {
  const used = new Set();
  const kinds = new Map();
  for (const way of s.ways)
    for (const time of ['day', 'night'])
      for (const season of ['summer', 'winter']) {
        const d = new Dive({ site: s.id, way, time, weather: 'calm', season, extra: null }, options);
        for (const f of diveFiles(s.id, [...d.creatures.keys()], modelsFor(d), 'en')) used.add(f);
        for (const id of [...d.creatures.keys(), ...d.life.map((a) => a.creature)]) {
          kinds.set(id, look(id).model ?? id);
          // A page that waits for its check is recorded already. Its narration counts now, or the Dive Site would
          // grow past its limit on the day that the page opens.
          for (const x of ['json', 'mp3s'])
            if (files.has(`audio/en/animal-${id}.${x}`)) used.add(`audio/en/animal-${id}.${x}`);
        }
      }
  // A Dive only loads its Cast, so the largest download is the largest kinds that one Cast can hold, or the budget of
  // the Dive Site when that is less (ADR 0025).
  let cast = 0;
  const each = [...kinds].map(([id, model]) =>
    [0, 1, 2]
      .map((l) => `models/${model}.lod${l}.glb`)
      .concat(['json', 'mp3s'].map((x) => `audio/en/animal-${id}.${x}`)),
  );
  const own = new Set(each.flat());
  if (s.cast) {
    const largest = each.map(sum).sort((a, b) => b - a);
    cast = Math.min(
      largest.slice(0, s.cast).reduce((a, b) => a + b, 0),
      s.castMB ?? Infinity,
    );
  }
  for (const f of used)
    if (/^(models|thumbs|audio)\//.test(f) && !files.has(f)) missing.push(`${s.id}: ${f}`);
  sizes.sites[s.id] = s.cast ? sum([...used].filter((f) => !own.has(f))) + cast : sum(used);
}
await vite.close();

const old =
  arg('--compare') && existsSync(arg('--compare'))
    ? JSON.parse(readFileSync(arg('--compare'), 'utf8'))
    : null;
const rows = [
  ['First load', sizes.first, LIMITS.first, old?.first],
  ...SITES.map((s) => [s.name, sizes.sites[s.id], LIMITS.site, old?.sites?.[s.id]]),
  ['Whole site', sizes.total, LIMITS.total, old?.total],
];
const mb = (n) => `${n.toFixed(1)} MB`;
const change = (now, was) =>
  was === undefined ? 'new' : `${now - was >= 0 ? '+' : ''}${(now - was).toFixed(1)} MB`;
const table = [
  '| Part | Size | Limit | Change |',
  '|---|---|---|---|',
  ...rows.map(
    ([n, v, max, was]) =>
      `| ${n} | ${mb(v)}${v > max ? ' **too large**' : ''} | ${max} MB | ${change(v, was)} |`,
  ),
].join('\n');
console.log(table);
const parts = [
  '| Whole site, by kind | Size | Change |',
  '|---|---|---|',
  ...Object.entries(sizes.parts).map(([n, v]) => `| ${n} | ${mb(v)} | ${change(v, old?.parts?.[n])} |`),
].join('\n');
const fits = sizes.full <= LIMITS.total;
const forecast = `${left} models are still to come. At ${COMING.each} MB each, with ${COMING.voices} MB of new narration, the whole site will be ${mb(sizes.full)}${fits ? ', which fits.' : `. **That does not fit in ${LIMITS.total} MB.**`}`;
console.log(`\n${parts}\n\n${fits ? '' : 'warning: '}${forecast}`);
if (!fits && process.env.GITHUB_ACTIONS) console.log(`::warning title=Download size::${forecast}`);
if (arg('--summary'))
  appendFileSync(arg('--summary'), `## Download sizes\n\n${table}\n\n${parts}\n\n${forecast}\n`);
if (arg('--write')) {
  mkdirSync(dirname(arg('--write')), { recursive: true });
  writeFileSync(arg('--write'), JSON.stringify(sizes, null, 2));
}
for (const m of missing) console.error(`missing file: ${m}`);
if (missing.length || rows.some(([, v, max]) => v > max)) process.exit(1);
