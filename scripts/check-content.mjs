// Fails the build when content is incomplete. A person still has to check that each Fact is true.
import { createServer } from 'vite';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { basename, join } from 'node:path';
import { isDeepStrictEqual } from 'node:util';
import sharp from 'sharp';
import { oldSizes } from './cast-sizes.mjs';
import { showsCreature, upTo, waiting } from './release-content.mjs';

const release = process.argv.includes('--release');
const errors = [];
const warnings = [];
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const list = (d) =>
  existsSync(d)
    ? readdirSync(d)
        .filter((f) => f.endsWith('.json'))
        .map((f) => join(d, f))
    : [];

const vite = await createServer({
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'error',
  optimizeDeps: { noDiscovery: true },
});
const schema = await vite.ssrLoadModule('/src/content/schema.ts');
const { walkText } = await vite.ssrLoadModule('/src/content/text.ts');
const { textKey } = await vite.ssrLoadModule('/src/content/key.ts');

const sources = Object.assign({}, ...list('content/sources').map(read));
const check = (type, value, file) => {
  const r = type.safeParse(value);
  if (!r.success) for (const i of r.error.issues) errors.push(`${file}: ${i.path.join('.')} ${i.message}`);
  return r.success ? r.data : null;
};
for (const [id, s] of Object.entries(sources)) check(schema.Source, s, `content/sources ${id}`);

const creatures = new Map();
const sites = new Map();
for (const f of list('content/sites')) {
  const s = check(schema.Site, read(f), f);
  if (!s) continue;
  sites.set(s.id, s);
  if (s.reconstruction && !s.ago) errors.push(`${f}: a reconstruction has to say when it is set, in "ago"`);
}
/** What the schema cannot see: whether a page agrees with its Dive Site and with its own behaviour. */
const checkPage = (c, f) => {
  if (!f.endsWith(`${c.id}.json`)) errors.push(`${f}: the file name must match the id "${c.id}"`);
  const home = sites.get(c.site);
  if (!home) errors.push(`${f}: unknown Dive Site "${c.site}"`);
  // A sea from the past only holds animals that really shared it.
  if (home?.ago && !(c.lived && c.lived.ago[0] >= home.ago && c.lived.ago[1] <= home.ago))
    errors.push(`${f}: "lived" has to include ${home.ago} million years ago, like the rest of ${c.site}`);
  for (const q of c.quiz)
    if (q.answer >= q.options.length) errors.push(`${f}: question ${q.id} has no option ${q.answer}`);
  // A change with the time of day or the season is a claim about nature, so it needs its own source.
  const b = c.behaviour;
  if (!!(b.when || b.night) !== !!c.night) errors.push(`${f}: "night" has to explain "when" or "night"`);
  if (!!b.seasons !== !!c.season) errors.push(`${f}: "season" has to explain "seasons"`);
  const shown = new Set([
    ...(c.behaviour.special ?? []),
    ...(c.behaviour.night?.special ?? []),
    // Only these hide without being told to. The rest need "hide" in "special".
    ...(c.behaviour.style === 'anemone' || c.behaviour.night?.asleep === 'hide' ? ['hide'] : []),
    'swim',
    'school',
    'surface',
    'flee',
    'crawl',
    'patrol',
    'hold',
    'rest',
    'hunt',
    'haulout',
    'leap',
  ]);
  for (const x of c.facts)
    if (x.behaviour && !shown.has(x.behaviour))
      errors.push(`${f}: Fact ${x.id} needs the behaviour "${x.behaviour}", which it never shows`);
};
for (const f of list('content/creatures')) {
  const c = check(schema.Creature, read(f), f);
  if (!c) continue;
  creatures.set(c.id, c);
  checkPage(c, f);
}
for (const c of creatures.values())
  for (const k of ['hunts', 'feedsOn'])
    if (c.behaviour[k] && !creatures.has(c.behaviour[k]))
      errors.push(`${c.id}: ${k} names the unknown Creature "${c.behaviour[k]}"`);
// Supporting Life. An animal or thing has to be shown to live at its Dive Site, and to look like the real one.
const life = new Map();
for (const f of list('content/life'))
  for (const v of read(f)) {
    const l = check(schema.Life, v, `${f} ${v.id}`);
    if (!l) continue;
    if (life.has(l.id)) errors.push(`${f}: "${l.id}" is there twice`);
    // A Creature that came later is Supporting Life until its page has been checked, so both have to describe the same animal.
    const page = creatures.get(l.id);
    if (page)
      for (const [what, a, b] of [
        ...['name', 'species', 'site', 'group', 'behaviour'].map((k) => [k, page[k], l[k]]),
        ...['metres', 'measure'].map((k) => [`size.${k}`, page.size[k], l.size[k]]),
        ['lived', page.lived?.ago, l.lived?.ago],
      ])
        if (!isDeepStrictEqual(a, b))
          errors.push(`${f} ${l.id}: its "${what}" is not the same as in content/creatures/${l.id}.json`);
    life.set(l.id, l);
    const home = sites.get(l.site);
    const aboard = l.kind === 'thing' && l.place === 'boat';
    if (!home && !(aboard && l.site === 'boat')) errors.push(`${f} ${l.id}: unknown Dive Site "${l.site}"`);
    if (aboard && !l.deck) errors.push(`${f} ${l.id}: "deck" has to say where it is on the Boat`);
    if (l.kind === 'thing' && l.at && l.at.length !== l.count)
      errors.push(`${f} ${l.id}: "at" has to give a place for each of its ${l.count}`);
    if (new Set(l.references.map((r) => r.url)).size < 2)
      errors.push(`${f} ${l.id}: needs two different references`);
    const model = l.kind === 'thing' ? (l.model ?? l.id) : (l.look.model ?? l.id);
    if (!existsSync(`public/models/${model}.lod0.glb`))
      errors.push(`${f} ${l.id}: there is no model ${model}`);
    if (l.kind === 'thing') continue;
    if (home?.ago && !(l.lived && l.lived.ago[0] >= home.ago && l.lived.ago[1] <= home.ago))
      errors.push(
        `${f} ${l.id}: "lived" has to include ${home.ago} million years ago, like the rest of ${l.site}`,
      );
    const b = l.behaviour;
    if (!!(b.when || b.seasons || b.night) !== !!l.when)
      errors.push(`${f} ${l.id}: "when" has to give the source for its time of day or season, and only then`);
    if (
      ['mammal', 'reptile', 'bird'].includes(l.group) &&
      !b.breath &&
      !b.air &&
      !b.wades &&
      b.style !== 'float'
    )
      errors.push(`${f} ${l.id}: it breathes air, so it needs "breath"`);
  }
for (const l of life.values())
  for (const w of l.with ?? [])
    if (!life.has(w) && !creatures.has(w)) errors.push(`${l.id}: "with" names the unknown animal "${w}"`);
// Pages that no person has checked yet. The game leaves them out, and shows the animal as Supporting Life if it has a
// model. They have to be as complete as any other page, so that only the check is missing.
const drafts = new Map();
for (const f of list('content/drafts')) {
  const c = check(schema.Creature, read(f), f);
  if (!c) continue;
  drafts.set(c.id, c);
  checkPage(c, f);
  if (creatures.has(c.id)) errors.push(`${f}: "${c.id}" is a Creature already`);
  const l = life.get(c.id);
  if (l && (l.site !== c.site || l.name !== c.name))
    errors.push(`${f}: its name or Dive Site is not the one in content/life`);
  for (const k of ['hunts', 'feedsOn'])
    if (c.behaviour[k] && !creatures.has(c.behaviour[k]))
      errors.push(`${f}: ${k} names the unknown Creature "${c.behaviour[k]}"`);
}
for (const a of [...creatures.values(), ...life.values()]) {
  const to = a.behaviour?.clings?.to;
  if (to && !life.has(to) && !creatures.has(to))
    errors.push(`${a.id}: clings names the unknown animal "${to}"`);
}
const missions = list('content/missions').flatMap(read);
for (const m of missions) {
  const r = check(schema.Mission, m, `missions.json ${m.id}`);
  if (!r) continue;
  if (!sites.has(r.site)) errors.push(`missions.json ${m.id}: unknown Dive Site ${r.site}`);
  for (const g of r.goals)
    if (g.creature && !creatures.has(g.creature))
      errors.push(`missions.json ${m.id}: unknown Creature ${g.creature}`);
  for (const a of r.after)
    if (!missions.some((x) => x.id === a)) errors.push(`missions.json ${m.id}: unknown Mission ${a}`);
}

// Every "source" in any content file has to exist, and every Fact-like object needs one.
const texts = [];
const visit = (node, file, path) => {
  if (Array.isArray(node)) return node.forEach((n, i) => visit(n, file, `${path}.${i}`));
  if (!node || typeof node !== 'object') return;
  if (typeof node.source === 'string' && !sources[node.source])
    errors.push(`${file}: ${path} uses the unknown source "${node.source}"`);
  if (node.fact === true && !node.source) errors.push(`${file}: ${path} is a Fact with no source`);
  if ('easy' in node !== 'full' in node && (typeof node.easy === 'string' || typeof node.full === 'string'))
    errors.push(`${file}: ${path} needs both reading levels`);
  if (typeof node.quizCreature === 'string' && !creatures.has(node.quizCreature))
    errors.push(`${file}: ${path} asks about the unknown Creature "${node.quizCreature}"`);
  for (const [k, v] of Object.entries(node)) visit(v, file, `${path}.${k}`);
};
const files = [
  'content/creatures',
  'content/sites',
  'content/activities',
  'content/activity-lists',
  'content/missions',
  'content/life',
]
  .flatMap(list)
  .concat(['content/words.json', 'content/captain.json', 'content/sounds.json'].filter(existsSync));
for (const f of files) {
  const data = read(f);
  visit(data, f, '');
  for (const t of walkText(data)) texts.push({ file: f, text: t });
}
// Nobody hears these yet, so they need no narration.
for (const f of list('content/drafts')) visit(read(f), f, '');

// Narration must match its text: a recording is named after the words it speaks.
const { asSpoken, spokenPacks } = await vite.ssrLoadModule('/src/content/spoken.ts');
const packs = spokenPacks({
  creatures: list('content/creatures').map(read),
  sites: list('content/sites').map(read),
  missions,
  captain: read('content/captain.json'),
  describe: read('content/describe.json'),
  lists: list('content/activity-lists').map(read),
  activities: Object.fromEntries(list('content/activities').map((f) => [basename(f, '.json'), read(f)])),
  words: read('content/words.json'),
  sounds: read('content/sounds.json'),
  ui: read('content/ui.json'),
});
let silent = 0;
for (const [pack, lines] of Object.entries(packs)) {
  const index = existsSync(`public/audio/en/${pack}.json`) ? read(`public/audio/en/${pack}.json`) : {};
  silent += lines.filter((l) => !index[textKey(l)]).length;
}
if (silent)
  (process.env.ALLOW_MISSING_AUDIO ? warnings : errors).push(
    `${silent} pieces of text have no matching narration. Run "pnpm narrate".`,
  );
// A recording is named after its words, so it also has to be made with the latest pronunciation hints.
const hints = read('content/pronunciation.json');
const recordedWith = read('tools/narration/recorded-with.json');
const mispronounced = new Set(
  Object.values(packs)
    .flat()
    .filter((l) => asSpoken(l, hints) !== asSpoken(l, recordedWith)),
).size;
if (mispronounced)
  (process.env.ALLOW_MISSING_AUDIO ? warnings : errors).push(
    `${mispronounced} recordings were made with older hints in pronunciation.json. Run "pnpm narrate".`,
  );

// Every activity in a list has its page, and every page is in a list.
const lists = list('content/activity-lists').flatMap(read);
const pages = existsSync('src/activities')
  ? readdirSync('src/activities').filter((f) => /^F\d+\.tsx$/.test(f))
  : [];
for (const a of lists)
  if (!pages.includes(`${a.id}.tsx`)) errors.push(`activity ${a.id} has no src/activities/${a.id}.tsx`);
for (const f of pages)
  if (!lists.some((a) => `${a.id}.tsx` === f)) errors.push(`src/activities/${f} is in no activity list`);

// Assets: a source, an author and a licence that allows redistribution.
const assets = read('content/assets.json');
const listed = new Set();
for (const a of assets) if (check(schema.Asset, a, `assets.json ${a.file}`)) listed.add(a.file);
// Models and textures: only CC0, CC BY or made for this project.
for (const a of assets)
  if (/^(models|textures|awards)\//.test(a.file) && !/^(CC0|CC BY [\d.]+|project-made)$/.test(a.licence))
    errors.push(`${a.file}: ${a.licence} is not a licence that models and textures may have`);
/** The size of every picture inside a model file, in pixels. */
async function picturesIn(file) {
  const b = readFileSync(file);
  const length = b.readUInt32LE(12);
  const json = JSON.parse(b.subarray(20, 20 + length).toString());
  const data = b.subarray(28 + length);
  return Promise.all(
    (json.images ?? []).map(async (i) => {
      const v = json.bufferViews[i.bufferView];
      const from = v.byteOffset ?? 0;
      const m = await sharp(data.subarray(from, from + v.byteLength)).metadata();
      return Math.max(m.width, m.height);
    }),
  );
}
// Every model has High, Medium and Low, and the picture of a Creature's skin on High is 2K.
for (const a of assets.filter((x) => x.file.startsWith('models/'))) {
  const level = (i) => join('public', a.file.replace('.glb', `.lod${i}.glb`));
  const missing = [0, 1, 2].filter((i) => !existsSync(level(i)));
  if (missing.length) {
    errors.push(`${a.file}: detail level ${missing.join(' and ')} is missing. Run pnpm models`);
    continue;
  }
  const id = basename(a.file, '.glb');
  if (!creatures.has(id) && life.get(id)?.kind !== 'animal') continue;
  const sizes = await picturesIn(level(0));
  if (Math.max(0, ...sizes) < 2048) errors.push(`${a.file}: its largest texture on High is under 2K`);
}
// ADR 0018: the font licence is for fonts, and Apache 2.0 is for the symbol pictures.
for (const a of assets) {
  if (a.licence === 'OFL' && !a.file.startsWith('fonts/')) errors.push(`${a.file}: OFL is only for fonts`);
  if (a.licence === 'Apache-2.0' && !/^(symbols|audio)\//.test(a.file))
    errors.push(`${a.file}: Apache 2.0 is only for symbols and the voice`);
}
const walk = (d) =>
  existsSync(d)
    ? readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]))
    : [];
for (const f of [
  ...walk('public/models'),
  ...walk('public/avatar'),
  ...walk('public/awards'),
  ...walk('public/textures'),
  ...walk('public/sounds'),
  ...walk('public/fonts'),
  ...walk('public/symbols'),
  ...walk('src/activities').filter((f) => /\.(jpe?g|png|webp|svg|mp3|glb)$/.test(f)),
]) {
  const rel = f.replace(/^public\//, '');
  const base = rel.replace(/\.lod\d\.(glb|webp)$/, '.$1');
  if (!listed.has(rel) && !listed.has(base)) errors.push(`${rel} has no entry in content/assets.json`);
}

if (drafts.size) warnings.push(`${drafts.size} pages in content/drafts wait for a person to check them.`);
// Checks by a person. These are reported in every build and required for a release.
const reviews = read('content/reviews.json');
if (process.argv.includes('--hashes'))
  for (const c of creatures.values())
    console.log(c.id, createHash('sha256').update(JSON.stringify(c)).digest('hex').slice(0, 12));
// Only what Players can see has to be checked before it is released.
const visible = [...creatures.values()].filter((c) => showsCreature(c, sites.get(c.site)));
const unchecked = visible.filter((c) => {
  const r = reviews[c.id];
  const hash = createHash('sha256').update(JSON.stringify(c)).digest('hex').slice(0, 12);
  return !r || r.hash !== hash;
});
if (unchecked.length)
  (release ? errors : warnings).push(
    `${unchecked.length} of the ${visible.length} Creatures that Players can see have not been checked by a person in their current form.`,
  );

const held = waiting();
if (held.length)
  warnings.push(
    `${held.length} Creatures are Supporting Life until a person has checked their pages: ${held.join(', ')}.`,
  );

// Water safety advice is read again beside its sources before each release. The page shows the same date.
const DAYS = 30;
const safety = read('content/activities/F185.json');
const said = new Date(`${safety.checkedOn}T00:00:00Z`);
const words = said.toLocaleDateString('en-GB', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});
for (const level of ['easy', 'full'])
  if (!safety.checked[level].includes(words))
    errors.push(`F185.json: "checked" has to say ${words}, like "checkedOn"`);
const age = Math.floor((Date.now() - said.getTime()) / 86_400_000);
if (upTo(read('content/release.json').features.F185) && !(age <= DAYS))
  (release ? errors : warnings).push(
    `the water safety advice was last checked ${age} days ago. Read it beside its sources, then change "checkedOn" and "checked" in F185.json.`,
  );

await vite.close();
if (oldSizes().length)
  errors.push(`content/cast-sizes.json is old for ${oldSizes().join(', ')}. Run "pnpm cast-sizes"`);
for (const w of warnings) console.log(`note: ${w}`);
for (const e of errors.slice(0, 60)) console.error(`error: ${e}`);
if (errors.length) {
  console.error(`${errors.length} content problems.`);
  process.exit(1);
}
console.log(
  `Content is complete: ${creatures.size} Creatures, ${life.size} kinds of Supporting Life, ${sites.size} Dive Sites, ${missions.length} Missions, ${texts.length} pieces of text, ${Object.keys(sources).length} sources, ${assets.length} assets.`,
);
process.exit(0);
