// Writes the pages of docs/models and docs/reference from the game's own content and model files, so that they say
// what the game says. Nothing in those two folders is edited by hand.
//   pnpm make-docs                 takes any missing pictures first, then writes every page
//   node scripts/model-docs.mjs    only writes the pages
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import sharp from 'sharp';
import { createServer } from 'vite';
import { waiting } from './release-content.mjs';

const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const folder = (d) =>
  readdirSync(d)
    .filter((f) => f.endsWith('.json'))
    .sort()
    .map((f) => read(`${d}/${f}`));
const MODELS = 'docs/models';
const REFERENCE = 'docs/reference';
const NOTE =
  '> This page is made by `pnpm make-docs` from the files of the game. Change those, not this page.\n\n';

const ui = read('content/ui.json');
const captain = read('content/captain.json');
const assets = new Map(read('content/assets.json').map((a) => [a.file, a]));
const sources = Object.assign({}, ...folder('content/sources'));
const sites = folder('content/sites').sort((a, b) => a.name.localeCompare(b.name));
const missions = folder('content/missions').flat();
const creatures = new Map(folder('content/creatures').map((c) => [c.id, c]));
const life = new Map(
  folder('content/life')
    .flat()
    .map((l) => [l.id, l]),
);
const activities = folder('content/activity-lists')
  .flat()
  .sort((a, b) => Number(a.id.slice(1)) - Number(b.id.slice(1)));
const reviews = read('content/reviews.json');
const sounds = read('content/sounds.json');
const shared = read('tools/docs/models.json').groups;
const waits = new Set(waiting());

// What only the code knows: Badges, Ranks, Upgrades and keys.
const vite = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
const { BADGES, RANKS, UPGRADES } = await vite.ssrLoadModule('/src/game/progress.ts');
const { DEFAULT_KEYS, DEFAULT_PAD } = await vite.ssrLoadModule('/src/game/store.ts');
const { PARTNERS, GOBY, SHRIMP } = await vite.ssrLoadModule('/src/game/partners.ts');
const { EARNED } = await vite.ssrLoadModule('/src/game/avatar.ts');
const ITEMS = Object.entries(EARNED).flatMap(([kind, l]) =>
  l.filter((i) => i.id !== 'none').map((i) => ({ kind, ...i })),
);
await vite.close();

const PLANTS = {};
for (const [, kind, model] of readFileSync('src/world/Place.tsx', 'utf8').matchAll(
  /^ {2}(\w+): \{\s*model: '([\w-]+)'/gm,
))
  PLANTS[kind] = model;

// ---- Small helpers for Markdown ----
const full = (t) => (typeof t === 'string' ? t : (t?.full ?? ''));
const cell = (s) =>
  String(s)
    .replaceAll('|', '\\|')
    .replaceAll(/\s*\n\s*/g, ' ');
const table = (head, rows) =>
  rows.length
    ? `| ${head.join(' | ')} |\n|${head.map(() => '---').join('|')}|\n${rows.map((r) => `| ${r.map(cell).join(' | ')} |`).join('\n')}\n`
    : '';
const capital = (s) => s[0].toUpperCase() + s.slice(1);
const number = (n) => Math.round(n).toLocaleString('en-GB');
const kb = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(2)} MB` : `${number(n / 1e3)} kB`);
const metres = (m) =>
  m < 0.01 ? `${+(m * 1000).toFixed(1)} mm` : m < 1 ? `${+(m * 100).toFixed(1)} cm` : `${+m.toFixed(2)} m`;
const band = ([a, b]) =>
  a < 0
    ? `From the edge of the sea down to ${number(b)} m`
    : a === b
      ? `${number(a)} m`
      : `${a < 10 ? a : number(a)} to ${number(b)} m`;
// An address with a bracket or a space in it would end the link too soon.
const address = (u) => u.replaceAll('(', '%28').replaceAll(')', '%29').replaceAll(' ', '%20');
const source = (id) => {
  const s = sources[id];
  return s ? `[${s.title}](${address(s.url)}), ${s.publisher}` : '';
};
const asText = (s) => s.replaceAll(/[[\]]/g, '\\$&');
function write(file, text) {
  mkdirSync(file.slice(0, file.lastIndexOf('/')), { recursive: true });
  writeFileSync(file, `${text.replaceAll(/\n{3,}/g, '\n\n').trim()}\n`);
}

// ---- What is inside a model file ----
async function inspect(file) {
  const b = readFileSync(file);
  const length = b.readUInt32LE(12);
  const j = JSON.parse(b.subarray(20, 20 + length).toString('utf8'));
  const body = 20 + length + 8;
  let triangles = 0;
  let points = 0;
  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  let shapes = 0;
  const whole = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 };
  for (const n of j.nodes ?? []) {
    if (n.mesh === undefined) continue;
    const scale = n.scale ?? [1, 1, 1];
    const at = n.translation ?? [0, 0, 0];
    for (const p of j.meshes[n.mesh].primitives) {
      const a = j.accessors[p.attributes.POSITION];
      points += a.count;
      triangles += (p.indices === undefined ? a.count : j.accessors[p.indices].count) / 3;
      shapes = Math.max(shapes, p.targets?.length ?? 0);
      // Turned parts would need more than this, and only Badges have them.
      const k = a.normalized ? whole[a.componentType] : 1;
      for (let i = 0; i < 3; i++)
        for (const v of [a.min[i], a.max[i]]) {
          const x = (v / k) * scale[i] + at[i];
          low[i] = Math.min(low[i], x);
          high[i] = Math.max(high[i], x);
        }
    }
  }
  const textures = [];
  for (const i of j.images ?? []) {
    const v = j.bufferViews[i.bufferView];
    const start = body + (v.byteOffset ?? 0);
    const m = await sharp(b.subarray(start, start + v.byteLength)).metadata();
    textures.push(`${m.width} × ${m.height}`);
  }
  const own = (j.nodes ?? []).map((n) => n.extras?.joints).find(Boolean);
  return {
    file,
    bytes: b.length,
    triangles,
    points,
    textures,
    materials: (j.materials ?? []).length,
    joints: own ? JSON.parse(own).length : 0,
    shapes,
    size: high.map((h, i) => h - low[i]),
  };
}
async function files(dir, id) {
  const out = [];
  for (const lod of [0, 1, 2])
    if (existsSync(`public/${dir}/${id}.lod${lod}.glb`))
      out.push(await inspect(`public/${dir}/${id}.lod${lod}.glb`));
  return out;
}
const counted = (list) => {
  const n = new Map();
  for (const x of list) n.set(x, (n.get(x) ?? 0) + 1);
  return [...n].map(([x, c]) => (c > 1 ? `${c} of ${x}` : x)).join(', ') || 'None';
};
const LEVEL = ['High', 'Medium', 'Low'];
const levels = (list, up) =>
  table(
    ['Detail', 'Triangles', 'Points', 'Textures (pixels)', 'Size', 'File'],
    list.map((f, i) => [
      LEVEL[i],
      number(f.triangles),
      number(f.points),
      counted(f.textures),
      kb(f.bytes),
      `[${f.file.split('/').pop()}](${up}${f.file})`,
    ]),
  );
// The scripts that make the models, to say which one made which.
const scripts = ['tools/models', 'tools/models/life'].flatMap((d) =>
  readdirSync(d)
    .filter((f) => f.endsWith('.py'))
    .map((f) => ({ file: `${d}/${f}`, text: readFileSync(`${d}/${f}`, 'utf8') })),
);
const madeBy = (id) => scripts.filter((s) => s.text.includes(`'${id}'`)).map((s) => s.file);
function origin(dir, id, up) {
  const a = assets.get(`${dir}/${id}.glb`);
  const own = a.licence === 'project-made';
  const by = dir === 'models' && own ? madeBy(id) : [];
  const where = a.source.startsWith('http')
    ? `[${asText(a.title)}](${address(a.source)})`
    : `[${by[0] ?? a.source}](${up}${by[0] ?? a.source})`;
  return [
    ['Made by', own ? 'deepwonder, for this project in Blender' : asText(a.author)],
    ['Licence', own ? 'Made for this project' : a.licence],
    [a.source.startsWith('http') ? 'Original' : 'Script', where],
    ...(a.changes ? [['Changes', asText(a.changes)]] : []),
  ];
}
const pictures = (up, name, id, others) =>
  `![${name}, at an angle](${up}pictures/${id}.webp)\n\n![${name}: ${others}](${up}pictures/${id}-views.webp)\n\n*${capital(others)}.*\n\n`;

// ---- Where each model is used ----
// These ids are ordinary words in the code too, so only the list in tools/docs/models.json says where they are.
const WORDS = new Set(
  'boat submarine scooter buddy station column arch hoop gull jellyfish cuttlefish anchor krill octopus'.split(
    ' ',
  ),
);
const said = new Map(
  activities.map((a) => [
    a.id,
    [`src/activities/${a.id}.tsx`, `content/activities/${a.id}.json`]
      .filter(existsSync)
      .map((f) => readFileSync(f, 'utf8'))
      .join('\n'),
  ]),
);
const activity = (id, up) => {
  const a = activities.find((x) => x.id === id);
  return `[${full(a.title)}](${up}reference/activities.md#${id.toLowerCase()})`;
};
const usedIn = (id, listed = []) =>
  activities
    .filter(
      (a) =>
        listed.includes(a.id) ||
        ((!WORDS.has(id) || creatures.has(id)) &&
          new RegExp(`(?:'|"(?!${id}":))${id}['"]`).test(said.get(a.id))),
    )
    .map((a) => a.id);
const plantedAt = (id) => sites.filter((s) => s.flora.some((f) => PLANTS[f.kind] === id));
const partnerAt = (id) =>
  id === GOBY || id === SHRIMP
    ? sites.filter((s) => s.id === 'reef')
    : sites.filter((s) => PARTNERS[s.id]?.some((p) => p.id === id));
const siteLink = (s, up) => `[${s.name}](${up}reference/dive-sites.md#${s.id})`;

// ---- One page for each animal and thing ----
const STYLE = {
  school: 'Swims in a school',
  roam: 'Roams',
  patrol: 'Patrols',
  bottom: 'Stays on the seabed',
  fixed: 'Stays in one place',
  anemone: 'Lives in an anemone',
  drift: 'Drifts',
  swarm: 'Lives in a swarm',
  fly: 'Flies above the water',
  float: 'Sits on the surface',
};
const DOING = {
  swim: 'swims',
  school: 'swims in a school',
  feed: 'feeds',
  sand: 'passes sand',
  hide: 'hides',
  rest: 'rests',
  surface: 'comes up to the surface',
  flee: 'flees',
  patrol: 'patrols',
  crawl: 'crawls',
  hold: 'holds on',
  hunt: 'hunts',
  haulout: 'hauls out',
  toboggan: 'slides on its belly',
  leap: 'leaps',
  lunge: 'lunges',
  fluke: 'lifts its tail',
  jet: 'swims by jet',
  fold: 'folds itself up',
  close: 'closes',
  glow: 'glows',
  gape: 'opens its mouth wide',
  camouflage: 'changes colour to hide',
  clean: 'is cleaned',
  glide: 'glides',
  plunge: 'plunges into the sea',
};
const doing = (d) => DOING[d] ?? d;
function behaviour(b) {
  return [
    ['How it moves', STYLE[b.style]],
    ['How many', number(b.count)],
    ['Depth', band(b.depth)],
    ...(b.air ? [['Height above the water', band(b.air)]] : []),
    ['Speed', `${b.speed} m a second`],
    ['Keeps away from a diver', b.shy ? `${b.shy} m` : 'No'],
    ...(b.breath ? [['Comes up to breathe', `About every ${b.breath} seconds in the game`]] : []),
    ...(b.special?.length ? [['Behaviours', b.special.map(doing).join(', ')]] : []),
    ...(b.when ? [['Time', `Only by ${b.when}`.replace('by night', 'at night')]] : []),
    ...(b.seasons ? [['Seasons', b.seasons.join(', ')]] : []),
    ...(b.tide ? [['Tide', `Only at ${b.tide} tide`]] : []),
    ...(b.rare ? [['Rare', 'It is not there on every Dive']] : []),
    ...(b.haulsOut ? [['Out of the water', 'It hauls out to rest']] : []),
    ...(b.hunts ? [['Hunts', named(b.hunts)]] : []),
    ...(b.clings ? [['Holds on to', named(b.clings.to)]] : []),
  ];
}
const named = (id) => (creatures.get(id) ?? life.get(id))?.name ?? id;
const lived = (l) => `${l.ago[0]} to ${l.ago[1]} million years ago (${source(l.source)})`;

function modelPart(list, id, up, scale) {
  const [w, h, l] = list[0].size;
  const most = Math.max(w, h, l);
  const part = (x) => (x / most).toFixed(2);
  return `## The 3D model

${levels(list, up)}
${table(
  ['About the model', ''],
  [
    ...origin('models', id, up),
    ['Joints', list[0].joints ? `${list[0].joints}, which the game turns as it moves` : 'None'],
    ['Materials', list[0].materials],
    [
      'Proportions',
      `${part(w)} wide, ${part(h)} high and ${part(l)} from front to back, where the longest side is 1`,
    ],
    ...(scale ? [['Size in the game', scale]] : []),
  ],
)}`;
}
const references = (l) =>
  l?.references?.length
    ? `## Compared with

The model was compared with these while it was made.

${l.references.map((r) => `- [${new URL(r.url).hostname.replace('www.', '')}](${address(r.url)}): ${r.checked}`).join('\n')}

`
    : '';

const pages = [];
async function animalPage(id) {
  const c = creatures.get(id);
  const l = life.get(id);
  const e = c ?? l;
  const open = c && !waits.has(id);
  const place = sites.find((s) => s.id === e.site);
  const list = await files('models', id);
  const up = '../../';
  const top = '../../../';
  const inside = usedIn(id);
  const wanted = missions.filter((m) => m.goals.some((g) => g.creature === id));
  const heard = sounds.filter((s) => s.creature === id);
  const kind = open
    ? 'Creature, which can be Scanned'
    : c
      ? 'Supporting Life, until a person has checked its Facts'
      : l.kind === 'animal'
        ? 'Supporting Life'
        : 'Scenery';
  const facts = [
    ['Name', e.name],
    [l?.kind === 'thing' ? 'What it is' : 'Species', l?.kind === 'thing' ? e.species : `*${e.species}*`],
    ...(c?.say ? [['How to say it', c.say]] : []),
    ['In the game', kind],
    ['Dive Site', place ? siteLink(place, up) : 'On the Boat'],
    ...(e.group ? [['Group', capital(e.group)]] : []),
    ['Size', `${metres(e.size.metres)} ${e.size.measure} (${source(e.size.source)})`],
    ...(c
      ? [
          [
            'Conservation status',
            `${ui[`status-${c.status.code}`].replace('Status: ', '')} (${c.status.code})`,
          ],
        ]
      : []),
    ...(e.lived ? [['When it lived', lived(e.lived)]] : []),
    ...(l?.period ? [['When it was made or used', l.period]] : []),
    ...(c && reviews[id]
      ? [['Facts checked', `By the ${reviews[id].role.toLowerCase()}, on ${reviews[id].date}`]]
      : c
        ? [['Facts checked', 'Not yet']]
        : []),
  ];
  const both = (t) => [full(t), typeof t === 'string' ? '' : t.easy];
  let text = `# ${e.name}

[All the models](../README.md) › [${place?.name ?? 'On the Boat'}](../${e.site}.md) › ${e.name}

${pictures('../', e.name, id, 'from the side, the front and above, and the version for far away')}
${table(['', ''], facts)}
`;
  if (c)
    text += `## What the Logbook says

${table(
  ['', 'Full reading', 'Easier reading', 'Source'],
  [
    ['**How it looks**', ...both(c.look), ''],
    ['**Where to find it**', ...both(c.hint), ''],
    ['**Size**', ...both(c.size.text), source(c.size.source)],
    ...c.facts.map((f, i) => [
      `**Fact ${i + 1}**${f.behaviour ? `<br>Seen when it: ${doing(f.behaviour)}` : ''}${f.interpretation ? '<br>An interpretation' : ''}`,
      ...both(f.text),
      source(f.source),
    ]),
    ['**Food**', ...both(c.diet.text), source(c.diet.source)],
    ['**Where it lives**', ...both(c.range.text), source(c.range.source)],
    ['**Status**', ...both(c.status.text), source(c.status.source)],
    ...(c.night ? [['**At night**', ...both(c.night.text), source(c.night.source)]] : []),
    ...(c.season ? [['**Through the year**', ...both(c.season.text), source(c.season.source)]] : []),
  ],
)}
## Quiz questions

${c.quiz.map((q) => `- **${full(q.ask)}** ${full(q.options[q.answer])}. ${full(q.why)} (${source(q.source)})`.replaceAll(/([.!?])\. /g, '$1 ')).join('\n')}

`;
  if (l?.lives)
    text += `## Why it is here\n\n${l.lives.note} (${source(l.lives.source)})\n\n${l.when ? `${l.when.note} (${source(l.when.source)})\n\n` : ''}${l.guess ? `**What nobody can know:** ${l.guess}\n\n` : ''}`;
  if (e.behaviour)
    text += `## How it behaves in the game\n\n${table(['', ''], behaviour(e.behaviour))}${
      c?.behaviour.night
        ? `\nAt night: ${[
            c.behaviour.night.asleep && (c.behaviour.night.asleep === 'rest' ? 'it rests' : 'it hides'),
            c.behaviour.night.style && STYLE[c.behaviour.night.style].toLowerCase(),
            c.behaviour.night.depth && `between ${c.behaviour.night.depth.join(' and ')} m`,
            c.behaviour.night.special?.map(doing).join(', '),
          ]
            .filter(Boolean)
            .join(', ')}.\n`
        : ''
    }\n`;
  if (l?.kind === 'thing')
    text += `## Where it stands\n\n${table(
      ['', ''],
      [
        ['How many', number(l.count)],
        ...(l.place === 'boat' ? [] : [['Depth', band(l.depth)]]),
        [
          'Grows or is made',
          l.grows[0] === l.grows[1] ? metres(l.grows[0]) : l.grows.map(metres).join(' to '),
        ],
        ...(l.on ? [['On', l.on === 'rock' ? 'Rock' : 'Sand and mud']] : []),
        ...(l.up
          ? [
              [
                'Held',
                l.up === 'surface'
                  ? l.rides < -1
                    ? 'Hangs under the surface'
                    : 'At the surface'
                  : 'From the roof of a cave',
              ],
            ]
          : []),
        ...(l.place
          ? [
              [
                'Place',
                {
                  holes: 'At each breathing hole in the ice',
                  ice: 'Below the winter ice',
                  vents: 'Beside the chimneys of the vents',
                  far: 'Far off, seen from the surface',
                  boat: 'On the deck of the Boat',
                }[l.place],
              ],
            ]
          : []),
        ['Solid', l.solid ? 'Yes, so nobody swims through it' : 'No'],
      ],
    )}\n`;
  const shares = [...life.values()].filter((x) => x.model === id).map((x) => x.name);
  text += modelPart(list, id, top, `${metres(e.size.metres)} ${e.size.measure}`);
  if (shares.length) text += `\n${shares.length} more on the Boat share this model: ${shares.join(', ')}.\n`;
  text += `\n${references(l)}`;
  if (wanted.length || inside.length || heard.length)
    text += `## Also in the game\n\n${[
      ...wanted.map(
        (m) => `- Mission: [${full(m.title)}](../../reference/missions.md#${m.id}). ${full(m.brief)}`,
      ),
      ...inside.map(
        (a) => `- Activity: ${activity(a, up)}. ${full(activities.find((x) => x.id === a).about)}`,
      ),
      ...heard.map(
        (s) =>
          `- Sound: [${full(s.name)}](${top}public/sounds/${s.file}). ${full(s.what)} (${source(s.source)})`,
      ),
    ].join('\n')}\n`;
  write(`${MODELS}/${e.site}/${id}.md`, text);
  const row = {
    id,
    name: e.name,
    note: l?.kind === 'thing' ? e.species : `*${e.species}*`,
    site: e.site,
    path: `${e.site}/${id}.md`,
    sort: open ? 'Creatures' : e.kind === 'thing' ? 'Plants, corals and things' : 'Supporting Life',
    list,
  };
  pages.push(row);
}

async function sharedPage(group, m) {
  const list = await files('models', m.id);
  const places = [...plantedAt(m.id), ...partnerAt(m.id)];
  const inside = usedIn(m.id, m.activities);
  const text = `# ${m.name}

[All the models](../README.md) › [${group}](../shared.md) › ${m.name}

${pictures('../', m.name, m.id, 'from the side, the front and above, and the version for far away')}
${m.about}

${table(
  ['', ''],
  [
    ...(m.fact ? [['What the Captain says', `${full(m.fact.text)} (${source(m.fact.source)})`]] : []),
    ...(m.fact ? [['Easier reading', m.fact.text.easy]] : []),
    ...(m.fact?.never
      ? [['Never at', m.fact.never.map((n) => sites.find((s) => s.id === n)?.name ?? n).join(', ')]]
      : []),
    ...(places.length ? [['Dive Sites', places.map((s) => siteLink(s, '../../')).join(', ')]] : []),
    ...(inside.length ? [['Activities', inside.map((a) => activity(a, '../../')).join(', ')]] : []),
  ],
)}
${modelPart(list, m.id, '../../../', m.fact && metres(m.fact.size))}`;
  write(`${MODELS}/shared/${m.id}.md`, text);
  pages.push({
    id: m.id,
    name: m.name,
    note: '',
    site: 'shared',
    path: `shared/${m.id}.md`,
    sort: group,
    list,
  });
}

// Old pages go first, so that nothing is left of a model that was renamed.
for (const f of readdirSync(MODELS))
  if (f !== 'pictures') rmSync(`${MODELS}/${f}`, { recursive: true, force: true });
const every = readdirSync('public/models')
  .filter((f) => f.endsWith('.lod0.glb'))
  .map((f) => f.replace('.lod0.glb', ''));
const litter = captain.litter.map((l) => ({
  id: `litter-${l.id}`,
  name: full(l.name),
  about: 'A piece of litter to collect on a Dive. Eight pieces at one Dive Site make it visibly recover.',
  activities: [],
  fact: l,
}));
const groups = { ...shared, Litter: litter };
const known = new Set([...creatures.keys(), ...life.keys()]);
const nameless = every.filter(
  (id) => !known.has(id) && !Object.values(groups).some((g) => g.some((m) => m.id === id)),
);
if (nameless.length)
  throw new Error(`Give these a name and a description in tools/docs/models.json: ${nameless.join(', ')}`);
for (const id of every.filter((x) => known.has(x))) await animalPage(id);
for (const [group, list] of Object.entries(groups)) for (const m of list) await sharedPage(group, m);

// ---- The galleries ----
const ACROSS = 4;
function gallery(list, up = '') {
  const rows = [];
  for (let i = 0; i < list.length; i += ACROSS) rows.push(list.slice(i, i + ACROSS));
  const line = (r) => {
    while (r.length < ACROSS) r.push('');
    return `| ${r.join(' | ')} |`;
  };
  return `${line([])}\n|${':---:|'.repeat(ACROSS)}\n${rows
    .map((r) =>
      line(
        r.map(
          (p) =>
            `[<img src="${up}pictures/${p.picture ?? p.id}.webp" width="200" alt="${p.name}"><br>${p.name}](${p.path})${p.note ? `<br>${p.note}` : ''}`,
        ),
      ),
    )
    .join('\n')}\n`;
}
const byName = (a, b) => a.name.localeCompare(b.name);
const ORDER = ['Creatures', 'Supporting Life', 'Plants, corals and things'];
const MEANS = {
  Creatures: 'These can be Scanned, and each has a page in the Logbook.',
  'Supporting Life': 'These animals live here too. They cannot be Scanned.',
  'Plants, corals and things': 'What grows, stands or lies here.',
};
const bytes = (list) => list.reduce((n, p) => n + p.list.reduce((k, f) => k + f.bytes, 0), 0);
const homes = [
  ...sites.map((s) => ({ id: s.id, name: s.name, about: `${s.place}. ${full(s.about)}`, link: true })),
  {
    id: 'boat',
    name: 'On the Boat',
    about: 'What stands, hangs or lies on the Boat, where every Dive starts.',
  },
];
for (const h of homes) {
  const here = pages.filter((p) => p.site === h.id);
  const also = h.link
    ? [
        ...new Set([
          ...sites.find((s) => s.id === h.id).flora.map((f) => PLANTS[f.kind]),
          ...(PARTNERS[h.id] ?? []).map((p) => p.id),
        ]),
      ]
        .map((id) => pages.find((p) => p.id === id))
        .filter((p) => p && p.site !== h.id)
    : [];
  write(
    `${MODELS}/${h.id}.md`,
    `# ${h.name}: 3D models

[All the models](README.md) › ${h.name}

${h.about}${h.link ? ` [More about this Dive Site](../reference/dive-sites.md#${h.id}).` : ''}

${here.length} models, ${(bytes(here) / 1e6).toFixed(1)} MB in all three levels of detail. Press one for everything about it.

${ORDER.map((o) => ({ o, l: here.filter((p) => p.sort === o).sort(byName) }))
  .filter(({ l }) => l.length)
  .map(({ o, l }) => `## ${o}\n\n${h.link ? `${MEANS[o]}\n\n` : ''}${gallery(l)}`)
  .join('\n')}
${also.length ? `## Shared with other places\n\n${gallery(also.sort(byName))}` : ''}`,
  );
}
write(
  `${MODELS}/shared.md`,
  `# Shared models

[All the models](README.md) › Shared models

Vessels, the animals of the Encounters, plants, rocks, wrecks and litter. They are used in more than one place, or only in activities.

${Object.keys(groups)
  .map((g) => `## ${g}\n\n${gallery(pages.filter((p) => p.site === 'shared' && p.sort === g).sort(byName))}`)
  .join('\n')}`,
);

// ---- The Avatar, the Badges and the Upgrades ----
const avatarPart = {
  boots: 'Boots',
  brows: 'Eyebrows',
  eyes: 'Eyes',
  lashes: 'Eyelashes',
  shoes: 'Shoes',
  trousers: 'Trousers',
  'skin-head': 'Head',
  'skin-hand-l': 'Left hand',
  'skin-hand-r': 'Right hand',
  'skin-forearm-l': 'Left forearm',
  'skin-forearm-r': 'Right forearm',
  'skin-shin-l': 'Left shin',
  'skin-shin-r': 'Right shin',
};
const AVATAR = [
  [
    'The body',
    /^(skin-|brows|eyes|lashes)/,
    'The body is always covered by clothes, so only the parts that can be seen are modelled. There are four body shapes and eight faces, all from the same models. Every one is free from the start.',
  ],
  ['Hair', /^hair-/, 'Every style takes any of the hair colours. All are free from the start.'],
  ['Head coverings', /^cover-/, 'All are free from the start.'],
  ['Glasses', /^glasses-/, 'All are free from the start, and can be worn with any other aid.'],
  ['Hearing aids and cochlear implant', /^(hearing-|cochlear)/, 'All are free from the start.'],
  ['Prosthetics', /^(arm|leg)-/, 'All are free from the start.'],
  ['Wheelchairs', /^chair-/, 'All are free from the start.'],
  ['Wetsuits', /^suit-/, ''],
  ['Masks', /^mask-/, ''],
  ['Fins', /^fins-/, ''],
  ['Gloves', /^gloves-/, ''],
  ['Tanks', /^tank-/, ''],
  ['Torches', /^torch-/, ''],
  ['Hats', /^hat-/, ''],
  ['Jackets', /^jacket-/, ''],
  [
    'Other clothes',
    /^(boots|shoes|trousers)/,
    'Worn without choosing them: boots on a Dive, and shoes and trousers on the Boat.',
  ],
];
const earn = (kind, id) => {
  const i = ITEMS.find((x) => x.kind === kind && x.id === id);
  return i ? earned(i.need) : '';
};
function earned(need) {
  if (!need) return 'Free from the start.';
  const fill = (k, values) =>
    Object.entries(values).reduce((text, [a, b]) => text.replace(`{${a}}`, b), ui[`earn-${k}`]);
  if (need.by === 'badge') return fill('badge', { badge: ui[`badge-${need.badge}`] });
  if (need.by === 'rank') return fill('rank', { rank: ui[`rank-${need.n}`] });
  return fill(need.by === 'missions' && need.n === 1 ? 'mission' : need.by, { n: need.n });
}
const parts = [];
for (const f of readdirSync('public/avatar').filter((x) => x.endsWith('.lod0.glb'))) {
  const id = f.replace('.lod0.glb', '');
  const [kind, ...rest] = id.split('-');
  const name = avatarPart[id] ?? ui[`av-${id}`];
  if (!name) throw new Error(`No name for the Avatar part ${id}`);
  parts.push({
    id,
    name,
    how: rest.length ? earn(kind, rest.join('-')) : '',
    list: await files('avatar', id),
    path: `#${id}`,
    picture: `avatar/${id}`,
  });
}
const detail = (p, dir, rows, others) =>
  `<a id="${p.id}"></a>\n\n### ${p.name}\n\n![${p.name}: ${others}](pictures/${p.picture}-views.webp)\n\n${table(['', ''], [...rows, ...origin(dir, p.id, '../../')])}\n${levels(p.list, '../../')}`;
write(
  `${MODELS}/avatar.md`,
  `# The Avatar: 3D models

[All the models](README.md) › The Avatar

The Player's Avatar is put together from ${parts.length} parts, as [ADR 0023](../architectural-decision-record/0023-avatars-from-swappable-parts.md) explains. The game gives them their colours, patterns and cloth as it draws them, so these pictures show their shapes in plain colours. [The Avatar trial](../research/avatars.md) has pictures of whole people.

Each strip shows a part from the side, the front and the back, and then its version for far away. The parts bend with the body, and carry the other body shapes and faces inside them.

${AVATAR.map(([title, match, about]) => {
  const l = parts.filter((p) => match.test(p.id)).sort(byName);
  return `## ${title}\n\n${about ? `${about}\n\n` : ''}${gallery(l)}\n${l
    .map((p) =>
      detail(
        p,
        'avatar',
        [
          ...(p.how ? [['How it is earned', p.how]] : []),
          ...(p.list[0].shapes ? [['Body shapes and faces inside', p.list[0].shapes]] : []),
        ],
        'from the side, the front and the back, and the version for far away',
      ),
    )
    .join('\n')}`;
}).join('\n')}`,
);
const lost = parts.filter((p) => !AVATAR.some(([, m]) => m.test(p.id)));
if (lost.length) throw new Error(`No group for these Avatar parts: ${lost.map((p) => p.id).join(', ')}`);

const awards = [];
for (const [i, b] of BADGES.entries())
  awards.push({
    id: `badge-${b.id}`,
    name: ui[`badge-${b.id}`],
    group: ui[`badges-${b.kind}`],
    how: ui[`badge-${b.id}-how`],
    i,
  });
for (const [i, u] of UPGRADES.entries())
  awards.push({
    id: `upgrade-${u.id}`,
    name: ui[`upgrade-${u.id}`],
    group: 'Submarine Upgrades',
    how: `Reach ${u.points} points.`,
    i,
  });
for (const a of awards) {
  a.list = await files('awards', a.id);
  a.path = `#${a.id}`;
  a.picture = `awards/${a.id}`;
}
write(
  `${MODELS}/awards.md`,
  `# Badges and Upgrades: 3D models

[All the models](README.md) › Badges and Upgrades

${BADGES.length} Badges and ${UPGRADES.length} Upgrades of the Submarine. [How they are earned](../reference/progress.md). Each strip shows a model from the side, the front and the back, and then its light version.

${[...new Set(awards.map((a) => a.group))]
  .map((g) => {
    const l = awards.filter((a) => a.group === g);
    return `## ${g}\n\n${gallery(l)}\n${l.map((a) => detail(a, 'awards', [['How it is earned', a.how]], 'from the side, the front and the back, and the light version')).join('\n')}`;
  })
  .join('\n')}`,
);

const total = pages.length + parts.length + awards.length;
const tally = (o) => pages.filter((p) => p.sort === o).length;
const all = [...pages, ...parts, ...awards];
const own = (dir, l) => l.filter((p) => assets.get(`${dir}/${p.id}.glb`).licence === 'project-made').length;
write(
  `${MODELS}/README.md`,
  `# Every 3D model in deepwonder

[The documents](../README.md) › 3D models

All ${total} models of the game, each with pictures from several sides and everything that the game knows about it: its species, size, Facts and sources, how it behaves, where it is used, its author and licence, and what is in its files.

| What | Models | Size |
|---|---:|---:|
| Creatures, which can be Scanned | ${tally('Creatures')} | ${kb(bytes(pages.filter((p) => p.sort === 'Creatures')))} |
| Supporting Life | ${tally('Supporting Life')} | ${kb(bytes(pages.filter((p) => p.sort === 'Supporting Life')))} |
| Plants, corals and things | ${tally('Plants, corals and things')} | ${kb(bytes(pages.filter((p) => p.sort === 'Plants, corals and things')))} |
| [Shared models](shared.md): vessels, Encounters, plants, rocks, wrecks and litter | ${pages.filter((p) => p.site === 'shared').length} | ${kb(bytes(pages.filter((p) => p.site === 'shared')))} |
| [The Avatar](avatar.md) | ${parts.length} | ${kb(bytes(parts))} |
| [Badges and Upgrades](awards.md) | ${awards.length} | ${kb(bytes(awards))} |
| **All of them** | **${total}** | **${kb(bytes(all))}** |

${own('models', pages) + own('avatar', parts) + own('awards', awards)} of them were made for this project alone. The others are built on free work by other people, who are named on each page and in [the credits](../reference/credits.md).

## By place

${gallery(
  homes.map((h) => {
    const here = pages.filter((p) => p.site === h.id);
    const face = here.filter((p) => p.sort === 'Creatures').sort(byName)[0] ?? here.sort(byName)[0];
    return { id: face.id, name: h.name, path: `${h.id}.md`, note: `${here.length} models` };
  }),
)}
## Everything else

${gallery([
  {
    id: 'submarine',
    name: 'Shared models',
    path: 'shared.md',
    note: `${pages.filter((p) => p.site === 'shared').length} models`,
  },
  {
    id: 'avatar',
    picture: 'avatar/suit-full',
    name: 'The Avatar',
    path: 'avatar.md',
    note: `${parts.length} models`,
  },
  {
    id: 'awards',
    picture: 'awards/badge-first-scan',
    name: 'Badges and Upgrades',
    path: 'awards.md',
    note: `${awards.length} models`,
  },
])}
## How to read a page

- **High, Medium and Low** are three versions of the same model. The game picks one by distance and by how fast the device is. Badges and Upgrades have two.
- **The pictures** are taken from the real model files, in plain light with no water. Medium is not shown.
- **The files** are [glTF binary](https://www.khronos.org/gltf/) with meshopt compression and WebP textures. Most viewers open them, such as the [three.js editor](https://threejs.org/editor/).
- **Conservation status** uses the codes of the IUCN Red List: LC is Least Concern, NT Near Threatened, VU Vulnerable, EN Endangered, CR Critically Endangered, DD Data Deficient, NE Not Evaluated and EX Extinct.

[Adding a model](../guides/adding-a-model.md) explains how they are made. [Models for the Creatures](../research/models.md) and [Supporting Life](../research/supporting-life-models.md) say how good their sources are.

## All of them, from A to Z

${pages
  .toSorted(byName)
  .map((p) => `[${p.name}](${p.path})`)
  .join(' · ')}
`,
);

// ---- The reference pages ----
rmSync(REFERENCE, { recursive: true, force: true });
const ref = (name, title, body) =>
  write(
    `${REFERENCE}/${name}.md`,
    `# ${title}\n\n[The documents](../README.md) › ${title}\n\n${NOTE}${body}`,
  );
const pageOf = (id) => pages.find((p) => p.id === id);
const modelLink = (id) => (pageOf(id) ? `[${named(id)}](../models/${pageOf(id).path})` : named(id));
const WAY = (w) => ui[`way-${w}`];

ref(
  'dive-sites',
  'Dive Sites',
  `All ${sites.length} places to dive. Each is based on one real region, or on one reconstructed sea from the past.

${table(
  ['Dive Site', 'Where', 'Ways of Exploring', 'Deepest', 'Opens with', 'Creatures'],
  sites.map((s) => [
    `[${s.name}](#${s.id})`,
    s.place,
    s.ways.map(WAY).join(', '),
    `${number(s.depthScale.at(-1)[1])} m`,
    s.needsRating ? `${number(s.needsRating)} m Depth Rating` : 'Open from the start',
    pages.filter((p) => p.site === s.id && p.sort === 'Creatures').length,
  ]),
)}
${sites
  .map((s) => {
    const here = (o) => pages.filter((p) => p.site === s.id && p.sort === o).sort(byName);
    const links = (l) => l.map((p) => `[${p.name}](../models/${p.path})`).join(', ');
    const own = missions.filter((m) => m.site === s.id);
    return `<a id="${s.id}"></a>

## ${s.name}

${full(s.about)} (${source(s.source)})

${table(
  ['', ''],
  [
    ['Where', s.place],
    [
      'On the map',
      `${Math.abs(s.position[1])}° ${s.position[1] < 0 ? 'S' : 'N'}, ${Math.abs(s.position[0])}° ${s.position[0] < 0 ? 'W' : 'E'}`,
    ],
    ['Ways of Exploring', s.ways.map(WAY).join(', ')],
    ['Opens with', s.needsRating ? `The ${number(s.needsRating)} m Depth Rating` : 'Open from the start'],
    ['True depth', `Down to ${number(s.depthScale.at(-1)[1])} m`],
    ['How far you can see', `${s.water.visibility} m`],
    ...(s.cast ? [['Kinds of animal on one Dive', `${s.cast}, chosen afresh each time`]] : []),
    ...(s.season ? [['Season chosen first', ui[s.season]]] : []),
    ...(s.reconstruction
      ? [['Reconstruction', `About ${s.ago} million years ago, worked out from fossils`]]
      : []),
    ...(s.whyNotScuba ? [['Why not Scuba', full(s.whyNotScuba)]] : []),
  ],
)}
${s.facts || s.notes ? `**About this place**\n\n${[...(s.facts ?? []), ...(s.notes ?? [])].map((f) => `- ${full(f.text)} (${source(f.source)})`).join('\n')}\n` : ''}
**[Pictures of all ${pages.filter((p) => p.site === s.id).length} models](../models/${s.id}.md)**

**Creatures:** ${links(here('Creatures'))}.

${here('Supporting Life').length ? `**Supporting Life:** ${links(here('Supporting Life'))}.\n` : ''}
${here('Plants, corals and things').length ? `**Plants, corals and things:** ${links(here('Plants, corals and things'))}.\n` : ''}
${own.length ? `**Missions:** ${own.map((m) => `[${full(m.title)}](missions.md#${m.id})`).join(', ')}.\n` : ''}`;
  })
  .join('\n')}`,
);

ref(
  'missions',
  'Missions',
  `The Captain gives ${missions.length} Missions. None of them runs out of time, and a Player can put one down and come back to it.

${sites
  .map((s) => ({ s, l: missions.filter((m) => m.site === s.id) }))
  .filter(({ l }) => l.length)
  .map(
    ({ s, l }) =>
      `## ${s.name}\n\n${l
        .map(
          (m) =>
            `<a id="${m.id}"></a>\n\n### ${full(m.title)}\n\n${full(m.brief)}\n\n${m.goals
              .map(
                (g) =>
                  `- ${full(g.text)}${g.way ? ` *(${WAY(g.way)})*` : ''}${g.creature ? ` (${modelLink(g.creature)})` : ''}`,
              )
              .join(
                '\n',
              )}\n\nReward: ${m.reward} ${m.reward === 1 ? 'point' : 'points'} towards the next Upgrade.${m.after?.length ? ` Comes after: ${m.after.map((a) => `[${full(missions.find((x) => x.id === a).title)}](#${a})`).join(', ')}.` : ''} When it is finished, the Captain says: “${full(m.done)}”\n`,
        )
        .join('\n')}`,
  )
  .join('\n')}`,
);

/** Every sourced statement in a content file, once. */
function statements(x, out = new Map()) {
  if (Array.isArray(x)) for (const v of x) statements(v, out);
  else if (x && typeof x === 'object') {
    const t = x.text ?? x.why ?? x.about ?? x.fact;
    if (typeof x.source === 'string' && sources[x.source] && t && typeof t === 'object' && t.full)
      out.set(t.full, x.source);
    for (const v of Object.values(x)) statements(v, out);
  }
  return out;
}
const kinds = [...new Set(activities.map((a) => a.group))].sort((a, b) =>
  ui[`group-${a}`].localeCompare(ui[`group-${b}`]),
);
ref(
  'activities',
  'Activities',
  `The ${activities.length} things to do beside ordinary Dives. [The feature list](../guides/feature-list.md) has the features that are not activities, such as sonar.

${table(
  ['Kind', 'How many'],
  kinds.map((k) => [`[${ui[`group-${k}`]}](#kind-${k})`, activities.filter((a) => a.group === k).length]),
)}
${kinds
  .map(
    (k) =>
      `<a id="kind-${k}"></a>\n\n## ${ui[`group-${k}`]}\n\n${activities
        .filter((a) => a.group === k)
        .map((a) => {
          const data = `content/activities/${a.id}.json`;
          const code = `src/activities/${a.id}.tsx`;
          const s = existsSync(data) ? [...statements(read(data))] : [];
          return `<a id="${a.id.toLowerCase()}"></a>\n\n### ${full(a.title)}\n\n${full(a.about)}\n\n${[
            a.id,
            existsSync(code) && `[Code](../../${code})`,
            existsSync(data) && `[Words and sources](../../${data})`,
            a.hidden && 'Opened from another page of the game',
          ]
            .filter(Boolean)
            .join(' · ')}\n${
            s.length
              ? `\n<details><summary>${s.length === 1 ? 'One sourced statement' : `${s.length} sourced statements`}</summary>\n\n${s.map(([t, id]) => `- ${t} (${source(id)})`).join('\n')}\n\n</details>\n`
              : ''
          }`;
        })
        .join('\n')}`,
  )
  .join('\n')}`,
);

ref(
  'progress',
  'Progress and rewards',
  `Everything is earned by exploring and kept for good. Nothing is bought, random or lost, as [ADR 0007](../architectural-decision-record/0007-rewards-without-nudges.md) explains.

## Ranks

A Rank counts every discovery: Creatures Scanned, Behaviours seen, Missions and activities finished, Badges earned and hand signals used.

${table(
  ['Rank', 'Discoveries'],
  RANKS.map((n, i) => [ui[`rank-${i}`], n]),
)}
## Submarine Upgrades

Points come from Missions and Quizzes, and from every fourth Creature that is Scanned.

${table(
  ['', 'Upgrade', 'Points'],
  UPGRADES.map((u) => [
    `<img src="../models/pictures/awards/upgrade-${u.id}.webp" width="120" alt="">`,
    `[${ui[`upgrade-${u.id}`]}](../models/awards.md#upgrade-${u.id})`,
    u.points,
  ]),
)}
## Badges

${table(
  ['', 'Badge', 'Kind', 'How it is earned'],
  BADGES.map((b) => [
    `<img src="../models/pictures/awards/badge-${b.id}.webp" width="120" alt="">`,
    `[${ui[`badge-${b.id}`]}](../models/awards.md#badge-${b.id})`,
    capital(b.kind),
    ui[`badge-${b.id}-how`],
  ]),
)}
## Avatar Items, paint and cabins

Everything about how a child looks is free from the start: body, face, skin, hair, head coverings, glasses, hearing aids, prosthetics and wheelchairs. These are earned, and change only how things look.

${table(
  ['Kind', 'Item', 'How it is earned'],
  ITEMS.map((i) => [
    ui[`av-${i.kind}`],
    existsSync(`public/avatar/${i.kind}-${i.id}.lod0.glb`)
      ? `[${ui[`av-${i.kind}-${i.id}`]}](../models/avatar.md#${i.kind}-${i.id})`
      : ui[`av-${i.kind}-${i.id}`],
    earned(i.need),
  ]),
)}`,
);

ref(
  'logbook',
  'Words, hand signals and litter',
  `What the Logbook keeps beside [the Creatures](../models/README.md).

## Words

${read('content/words.json').length} words are underlined in the game. Pressing one shows what it means.

${table(
  ['Word', 'Say it', 'Meaning', 'Easier reading'],
  read('content/words.json').map((w) => [`**${w.word}**`, w.say ?? '', full(w.meaning), w.meaning.easy]),
)}
## Hand signals

The Buddy talks with these, and the Player can use them too.

${table(
  ['Signal', 'Meaning', 'How to make it', 'Source'],
  captain.signals.map((s) => [`**${full(s.name)}**`, full(s.meaning), full(s.hands), source(s.source)]),
)}
## Litter

Collecting eight pieces at one Dive Site makes it visibly recover, for good.

${table(
  ['', 'Litter', 'What the Captain says', 'Source'],
  captain.litter.map((l) => [
    `<img src="../models/pictures/litter-${l.id}.webp" width="120" alt="">`,
    `[${full(l.name)}](../models/shared/litter-${l.id}.md)`,
    full(l.text),
    source(l.source),
  ]),
)}`,
);

const KEY = (c) => (c === 'Space' ? 'Space' : `\`${c.replace(/^Key/, '').replace(/^Digit/, '')}\``);
const PAD = {
  0: 'A',
  1: 'B',
  2: 'X',
  3: 'Y',
  4: 'Left bumper',
  5: 'Right bumper',
  8: 'View',
  11: 'Press the right stick',
};
const set = (k, note) => [`**${ui[k]}**`, note ? ui[note].replace(/ \{.*?\}/g, '') : ''];
ref(
  'controls-and-settings',
  'Controls and settings',
  `## Keys and buttons

These are the keys and gamepad buttons at the start. Every one of them can be changed in Settings. The names of the gamepad buttons are those of an Xbox controller.

${table(
  ['Action', 'Key', 'Gamepad'],
  Object.entries(DEFAULT_KEYS).map(([a, k]) => [
    ui[`action-${a}`],
    KEY(k),
    a in DEFAULT_PAD
      ? PAD[DEFAULT_PAD[a]]
      : ({ up: 'Right trigger', down: 'Left trigger' }[a] ?? 'Left stick'),
  ]),
)}
The arrow keys look around. Plus and minus zoom, and so do the mouse wheel, a pinch and pressing the left stick.

Shift and the backtick key (beside 1, or beside Z on some keyboards) unlock everything: every Dive Site, Mission, Upgrade, Badge, Logbook page and Locker item. The same keys lock it all again. Real progress is not changed, and a Dive that has already started keeps its Depth Rating and sonar.

## Ways to play

${table(
  ['', ''],
  ['mouse', 'touch', 'tap'].map((k) => [`**${ui[`guide-${k}`]}**`, ui[`guide-${k}-text`]]),
)}
**One switch:** ${ui['guide-switch-text']}

## Settings

${table(
  ['Setting', 'What it does'],
  [
    [
      '**Reading level**',
      `${ui.levelEasy} or ${ui.levelFull.toLowerCase()}. Every text in the game has both.`,
    ],
    ['**Narration**', 'Reads the words of the game aloud.'],
    ['**Captions**', 'Shows what is said, and important sounds, in words.'],
    ['**Caption size** and **text size**', 'Makes the words larger.'],
    set('readableFont', 'readableFontNote'),
    set('describe', 'describeNote'),
    set('symbols', 'symbolsNote'),
    set('calmMode', 'calmNote'),
    set('airLimit', 'airLimitNote'),
    set('safetyStop', 'safetyStopNote'),
    set('tapToSwim', 'tapToSwimNote'),
    ['**Time to Scan**', 'How long a Creature has to stay in view.'],
    ['**Looking speed**', 'How fast the view turns.'],
    set('view', 'viewNote'),
    [
      `**${ui.motion}**`,
      `${ui['motion-auto']}, ${ui['motion-full'].toLowerCase()} or ${ui['motion-reduce'].toLowerCase()}.`,
    ],
    [
      `**${ui.quality}**`,
      'Automatic, Low, Medium or High. Automatic picks what the device can draw smoothly.',
    ],
    set('quietMode', 'quietNote'),
    [
      '**Sound**',
      `Separate volumes for: ${['speech', 'music', 'effects'].map((v) => ui[`volume-${v}`].toLowerCase()).join(', ')}.`,
    ],
    set('oneSwitch', 'oneSwitchNote'),
    ['**Time on each button**', 'How long the marker of one-switch play waits on each button.'],
    set('changeKeys', 'changeKeysNote'),
    set('changeButtons', 'changeButtonsNote'),
  ],
)}`,
);

const policies = read('content/policies.json');
ref(
  'policies',
  'Privacy, terms, cookies and accessibility',
  `The pages that the game shows to Grown-ups, last changed on ${policies.updated}. They speak for the owner, and are not legal advice.

${[
  ['privacy', 'Privacy Policy'],
  ['terms', 'Terms and Conditions'],
  ['cookies', 'Cookie Policy'],
  ['accessibility', 'Accessibility'],
]
  .map(
    ([k, t]) =>
      `## ${t}\n\n${policies[k]
        .map(
          (p) =>
            `### ${p.heading}\n\n${[...(p.text ?? []), (p.list ?? []).map((x) => `- ${x}`).join('\n')].join('\n\n')}\n`,
        )
        .join('\n')}`,
  )
  .join('\n')}`,
);

const LICENCE = { 'project-made': 'Made for this project' };
const credit = (a) => [
  asText(a.title),
  asText(a.author),
  LICENCE[a.licence] ?? a.licence,
  a.source.startsWith('http') ? `[Original](${address(a.source)})` : `[${a.source}](../../${a.source})`,
  asText(a.changes ?? ''),
];
const list = [...assets.values()];
const borrowed = (start) => list.filter((a) => a.file.startsWith(start) && a.licence !== 'project-made');
const works = [
  ...[
    ['3D models by other people', 'models/'],
    ['Avatar', 'avatar/'],
    ['Badges and Upgrades', 'awards/'],
    ['Textures', 'textures/'],
    ['Sounds', 'sounds/'],
    ['Fonts', 'fonts/'],
    ['Symbols', 'symbols/'],
  ].map(([title, start]) => ({
    title,
    of: [...new Map(borrowed(start).map((a) => [a.title + a.source, a])).values()],
  })),
  { title: 'Voice, data and pictures', of: list.filter((a) => /^(audio|content|src)/.test(a.file)) },
];
ref(
  'credits',
  'Credits and licences',
  `The code is under the [MIT licence](../../LICENSE). These works have their own licences. \`content/assets.json\` has all ${list.length} entries, with the file that each belongs to, and [every model](../models/README.md) names its author.

${table(
  ['Licence', 'Works'],
  Object.entries(Object.groupBy(list, (a) => a.licence))
    .sort((a, b) => b[1].length - a[1].length)
    .map(([l, x]) => [LICENCE[l] ?? l, x.length]),
)}
${works
  .filter(({ of }) => of.length)
  .map(
    ({ title, of }) =>
      `## ${title}\n\n${table(['Work', 'Author', 'Licence', 'Where it is from', 'Changes'], of.map(credit))}`,
  )
  .join('\n')}
## Recordings of animals

${table(
  ['Recording', 'What is heard', 'Source'],
  sounds.map((s) => [`[${full(s.name)}](../../public/sounds/${s.file})`, full(s.what), source(s.source)]),
)}`,
);

const gone = [...pages, ...parts, ...awards].filter(
  (p) => !statSync(`${MODELS}/pictures/${p.picture ?? p.id}.webp`, { throwIfNoEntry: false }),
);
if (gone.length) throw new Error(`No picture of: ${gone.map((p) => p.id).join(', ')}. Run "pnpm make-docs".`);
console.log(
  `${total} models, on ${pages.length} pages of their own, and ${readdirSync(REFERENCE).length} reference pages`,
);
process.exit(0);
