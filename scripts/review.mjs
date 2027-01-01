// A private page where the owner approves looks and sound before the launch. It runs only on this computer.
//   pnpm review              makes the pictures the first time, then opens on http://localhost:4400
//   pnpm review --fresh      makes every picture again, after a model or a place has changed
// The answers are saved in docs/research/owner-review.json.
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer as listen } from 'node:http';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const PORT = Number(process.env.PORT ?? 4400);
const OUT = '.cache/review';
const ANSWERS = 'docs/research/owner-review.json';
const COMPARED = '.cache/narration-quality/index.json';
const FIRST = ['reef', 'antarctic', 'deep'];
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const all = (d) => readdirSync(d).map((f) => read(`${d}/${f}`));
if (process.argv.includes('--fresh')) rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

const sites = all('content/sites');
const existing = all('content/life').flat();
// The first 24 Creatures, each of which has its own issue. The dolphin joined the reef later.
const creatures = all('content/creatures').filter(
  (c) => FIRST.includes(c.site) && c.id !== 'bottlenose-dolphin' && !existing.some((l) => l.id === c.id),
);
// Supporting Life has no page and no spoken name, so only its look needs an answer.
const made = existing.filter((l) => existsSync(`public/models/${l.model ?? l.look?.model ?? l.id}.lod0.glb`));
/** Creatures that came later. Each is Supporting Life until a person has checked its page. */
const later = all('content/creatures').filter((c) => made.some((l) => l.id === c.id));
const life = made.filter((l) => !later.some((c) => c.id === l.id));
/** Real people and things to compare the Avatar with, by the name of their Wikipedia page. */
const PEOPLE = [
  { id: 'avatar-diver', name: 'Scuba diving', species: 'Scuba diving' },
  { id: 'avatar-wetsuit', name: 'Wetsuit', species: 'Wetsuit' },
  { id: 'avatar-chair', name: 'Wheelchair', species: 'Wheelchair' },
  { id: 'avatar-blade', name: 'Running blade', species: 'Flex-Foot Cheetah' },
];
const VIEWS = [
  ['close', 'three-quarter', 0, 'In the game, close up'],
  ['side', 'side', 0, 'In the game, from the side'],
  ['far', 'three-quarter', 2, 'In the game, the version seen from far away'],
];
const LIFE_VIEWS = [
  VIEWS[0],
  VIEWS[1],
  ['above', 'above', 0, 'In the game, from above'],
  ['front', 'front', 0, 'In the game, from the front'],
  VIEWS[2],
];

const vite = await createServer({ server: { port: 0, hmr: false, watch: null }, logLevel: 'error' });
await vite.listen();
const game = vite.resolvedUrls.local[0];
const { textKey } = await vite.ssrLoadModule('/src/content/key.ts');
const { walkText } = await vite.ssrLoadModule('/src/content/text.ts');

const missing = (name) => !existsSync(`${OUT}/${name}`);
const shots = (views) => (c) =>
  views.map(([name, view, detail]) => ({
    id: c.id,
    // A thing can share its model with another. An animal's own model is found by its name.
    model: c.kind === 'animal' ? c.id : (c.model ?? c.id),
    file: `${c.id}-${name}.webp`,
    view,
    detail,
  }));
const models = [...creatures.flatMap(shots(VIEWS)), ...[...later, ...life].flatMap(shots(LIFE_VIEWS))];
/** A picture is also out of date when its model has been made again since. */
const old = (m) => {
  const glb = `public/models/${m.model}.lod${m.detail}.glb`;
  return missing(m.file) || (existsSync(glb) && statSync(glb).mtimeMs > statSync(`${OUT}/${m.file}`).mtimeMs);
};
const metal =
  process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [];
if (models.some(old) || sites.some((s) => missing(`site-${s.id}.webp`))) {
  const browser = await chromium.launch({ args: ['--mute-audio', ...metal] });
  const page = await browser.newPage();
  await page.goto(`${game}tools/thumbs/index.html`);
  await page.waitForFunction(() => 'draw' in window);
  for (const m of models.filter(old)) {
    const url = await page.evaluate((x) => window.draw(x.model, x.view, x.detail), m);
    writeFileSync(
      `${OUT}/${m.file}`,
      await sharp(Buffer.from(url.split(',')[1], 'base64'))
        .webp()
        .toBuffer(),
    );
  }
  await page.close();
  const picture = async (s) => {
    const p = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await p.goto(game);
    await p.fill('#nick', 'Coral');
    await p.click('text=Go aboard');
    await p.evaluate(
      ({ site, way }) => {
        const g = window.__deepwonder;
        g.useGame.setState((s) => ({
          settings: { ...s.settings, quality: 'high', narration: false, captions: false, airLimit: false },
          profiles: s.profiles.map((x) => ({ ...x, points: 20000 })),
          panel: null,
          plan: { ...s.plan, site, way, time: 'day', weather: 'calm', extra: null },
        }));
        g.startDive();
      },
      { site: s.id, way: s.ways[0] },
    );
    await p.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 1, null, {
      timeout: 120_000,
    });
    // The guided autopilot swims to an animal, so that the picture shows more than open water.
    await p.evaluate(() => (window.__deepwonder.session.dive.autopilot = true));
    await p.waitForTimeout(9000);
    writeFileSync(
      `${OUT}/site-${s.id}.webp`,
      await sharp(await p.screenshot())
        .webp({ quality: 85 })
        .toBuffer(),
    );
    await p.close();
    console.log(`Picture of ${s.name}`);
  };
  const todo = sites.filter((x) => missing(`site-${x.id}.webp`));
  // The first visit can reload the page while the packages are being prepared, so it goes alone and can try again.
  const first = todo.shift();
  if (first) await picture(first).catch(() => picture(first));
  const work = async () => {
    for (let s = todo.shift(); s; s = todo.shift()) await picture(s);
  };
  await Promise.all([work(), work(), work(), work()]);
  await browser.close();
}
await vite.close();

// One photograph of each species, and of what the Avatar wears, from Wikipedia, to compare with. They stay in .cache and are never published.
const photos = existsSync(`${OUT}/photos.json`) ? read(`${OUT}/photos.json`) : {};
for (const c of [...creatures, ...later, ...life, ...PEOPLE].filter((x) => !photos[x.id])) {
  try {
    for (const name of [c.species, c.name].filter(Boolean)) {
      const url = `https://en.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(name.replaceAll(' ', '_'))}`;
      const r = await fetch(url, { headers: { 'user-agent': 'model-review/1.0' } });
      const d = r.ok ? await r.json() : null;
      if (!d?.thumbnail) continue;
      const image = await fetch(d.thumbnail.source, { headers: { 'user-agent': 'model-review/1.0' } });
      if (!image.ok) continue;
      const small = sharp(Buffer.from(await image.arrayBuffer())).resize(640, 480, { fit: 'inside' });
      writeFileSync(`${OUT}/${c.id}-photo.webp`, await small.webp().toBuffer());
      photos[c.id] = d.content_urls.desktop.page;
      break;
    }
  } catch {
    // Without a connection, the page links to a picture search instead.
  }
}
// The photographs that a new model was made from, where they are on iNaturalist. The others stay links.
for (const l of life)
  for (const [i, r] of l.references.entries()) {
    const seen = /inaturalist\.org\/observations\/(\d+)/.exec(r.url)?.[1];
    if (!seen || !missing(`${l.id}-ref${i}.webp`)) continue;
    try {
      const headers = { 'user-agent': 'model-review/1.0' };
      const d = await (
        await fetch(`https://api.inaturalist.org/v1/observations/${seen}`, { headers })
      ).json();
      const image = await fetch(d.results[0].photos[0].url.replace('/square.', '/medium.'), { headers });
      if (!image.ok) continue;
      const small = sharp(Buffer.from(await image.arrayBuffer())).resize(640, 480, { fit: 'inside' });
      writeFileSync(`${OUT}/${l.id}-ref${i}.webp`, await small.webp().toBuffer());
    } catch {
      // Without a connection, the page has the link.
    }
  }
writeFileSync(`${OUT}/photos.json`, JSON.stringify(photos));

const packs = {};
const pack = (name) =>
  (packs[name] ??= {
    index: read(`public/audio/en/${name}.json`),
    data: readFileSync(`public/audio/en/${name}.mp3s`),
  });
const line = (name, text) =>
  existsSync(`public/audio/en/${name}.json`) && pack(name).index[textKey(text)]
    ? `audio/${name}/${textKey(text)}`
    : null;
const look = (id, text = 'Does it look real, with the right shape and colours?') => ({
  id: `look:${id}`,
  text,
  yes: 'Approve',
  no: 'Reject',
});
const heard = (id, name, text) => ({
  id: `heard:${id}`,
  text,
  audio: line(name, text),
  yes: 'Sounds right',
  no: 'Wrong',
});
const commons = (words) => ({
  url: `https://commons.wikimedia.org/w/index.php?search=${encodeURIComponent(words)}&ns6=1`,
  label: 'More photographs to compare',
});

const activities = readdirSync('content/activity-lists')
  .flatMap((f) => read(`content/activity-lists/${f}`))
  .filter((a) => !a.hidden);
/** Activities with rescue, sting and water safety advice. All of the advice is heard, at both reading levels. */
const SAFETY = ['F49', 'F118', 'F185'];
/** Whole sentences only. Names, labels and answers to choose from are not advice. */
const advice = (id) =>
  [...new Set(walkText(read(`content/activities/${id}.json`)))].filter((t) => / .* .*[.!]$/.test(t));
const photo = (c) =>
  photos[c.id]
    ? [{ src: `pic/${c.id}-photo.webp`, label: 'Photograph from Wikipedia.', page: photos[c.id] }]
    : [];
const everyone = all('content/creatures');
const others = everyone.filter((c) => !creatures.includes(c) && !later.some((l) => l.id === c.id));
/** One recorded line for each hint about how to say a difficult name, so that every hint is heard in a sentence. */
const hinted = () => {
  const recorded = new Map();
  for (const c of everyone) for (const l of walkText(c)) recorded.set(l, `animal-${c.id}`);
  for (const s of sites) for (const l of walkText(s)) recorded.set(l, s.id);
  for (const a of readdirSync('content/activities'))
    for (const l of walkText(read(`content/activities/${a}`)))
      recorded.set(l, `act-${a.replace('.json', '')}`);
  const lines = new Map();
  for (const from of Object.keys(read('content/pronunciation.json'))) {
    const found = [...recorded].find(([l]) => l.includes(from));
    if (found) lines.set(found[0], found[1]);
  }
  return [...lines];
};
const sections = [
  {
    title: 'The first 24 Creatures',
    about: 'Compare each model with the photograph, and listen to its name.',
    items: creatures.map((c) => ({
      title: `${c.name}, ${c.species}`,
      pics: [...photo(c), ...VIEWS.map(([name, , , label]) => ({ src: `pic/${c.id}-${name}.webp`, label }))],
      link: commons(c.species),
      asks: [look(c.id), heard(`name:${c.id}`, `animal-${c.id}`, c.name)],
    })),
  },
  ...sites
    .map((s) => ({ s, here: later.filter((c) => c.site === s.id) }))
    .filter(({ here }) => here.length)
    .map(({ s, here }) => ({
      title: `Later Creatures: ${s.name}`,
      about:
        'Compare each model with the photograph, and listen to everything that is said about it. Its Facts are checked with "pnpm facts".',
      items: here.map((c) => ({
        title: `${c.name}, ${c.species}`,
        pics: [
          ...photo(c),
          ...LIFE_VIEWS.map(([name, , , label]) => ({ src: `pic/${c.id}-${name}.webp`, label })),
        ],
        link: commons(c.species),
        asks: [
          look(c.id),
          heard(`name:${c.id}`, c.site, c.name),
          ...[...new Set(walkText(c))].map((l) => heard(`line:${c.id}:${textKey(l)}`, c.site, l)),
        ],
      })),
    })),
  ...[...sites, { id: 'boat', name: 'On the Boat' }]
    .map((s) => ({ s, here: life.filter((l) => l.site === s.id) }))
    .filter(({ here }) => here.length)
    .map(({ s, here }) => ({
      title: `Supporting Life: ${s.name}`,
      about: 'Animals, plants and landmarks that cannot be Scanned. Compare each with the photograph.',
      items: here.map((l) => ({
        title: [l.name, l.species].filter(Boolean).join(', '),
        pics: [
          ...photo(l),
          ...l.references.map((r, i) => ({
            ...(!missing(`${l.id}-ref${i}.webp`) && { src: `pic/${l.id}-ref${i}.webp` }),
            label: `Modelled from: ${r.checked}.`,
            page: r.url,
          })),
          ...LIFE_VIEWS.map(([name, , , label]) => ({ src: `pic/${l.id}-${name}.webp`, label })),
        ],
        link: commons(l.species ?? l.name),
        asks: [look(l.id)],
      })),
    })),
  {
    title: 'Every other name',
    about: 'The names of the other Creatures, and a line for each word that the voice needs help with.',
    items: [
      { title: 'Creatures', asks: others.map((c) => heard(`name:${c.id}`, `animal-${c.id}`, c.name)) },
      {
        title: 'Difficult words',
        asks: hinted().map(([l, name]) => heard(`hint:${textKey(l)}`, name, l)),
      },
    ],
  },
  {
    title: 'The Dive Sites',
    about:
      'One picture of each on High. Dive at the first three in the game before you approve them, and at the dark ones, where a picture shows very little.',
    items: sites
      .sort((a, b) => FIRST.includes(b.id) - FIRST.includes(a.id))
      .map((s) => ({
        title: s.name,
        wide: true,
        pics: [{ src: `pic/site-${s.id}.webp`, label: s.place }],
        link: commons(`${s.name} underwater`),
        asks: [look(`site-${s.id}`, 'Does the place look real?')],
      })),
  },
  {
    title: 'The Avatar',
    about: 'Try the editor on the Boat too. The skin is 2K, which you have accepted.',
    items: [
      {
        title: 'The realistic Avatar',
        wide: true,
        pics: [
          ...readdirSync('docs/research/avatar').map((f) => ({
            src: `avatar/${f}`,
            label: f.replace('.webp', '').replaceAll('-', ' '),
          })),
          ...PEOPLE.filter((x) => photos[x.id]).map((x) => ({
            src: `pic/${x.id}-photo.webp`,
            label: `Photograph from Wikipedia: ${x.name}.`,
            page: photos[x.id],
          })),
        ],
        link: commons('child scuba diver'),
        asks: [look('avatar', 'Do the people look real, respectful and suited to a wide range of children?')],
      },
    ],
  },
  {
    title: 'Safety advice',
    about: 'Every line. Listen for a wrong word, a wrong number or a strange pause.',
    items: SAFETY.map((id) => ({
      title: activities.find((a) => a.id === id).title.full,
      asks: advice(id).map((t) => heard(`${id}:${textKey(t)}`, `act-${id}`, t)),
    })),
  },
  ...(existsSync(COMPARED)
    ? [
        {
          title: 'Smaller narration files',
          about:
            'Each line at 40, 32 and 24 kbit/s. The owner chose 32 on 1 January 2027, which is what the game has now. Listen on the speakers of a computer, with headphones and on a phone.',
          items: read(COMPARED).map((l) => ({
            title: l.about,
            asks: [40, 32, 24].map((k) => ({
              id: `quality:${k}:${l.id}`,
              text: `${k} kbit/s: ${l.text}`,
              audio: `quality/${l.id}-${k}.mp3`,
              yes: 'Clear enough',
              no: 'Not clear enough',
            })),
          })),
        },
      ]
    : []),
  {
    title: 'A sample from everywhere else',
    about: 'One line from each Dive Site and each activity.',
    items: [
      { title: 'Dive Sites', asks: sites.map((s) => heard(`site:${s.id}`, s.id, s.about.full)) },
      {
        title: 'Activities',
        asks: activities
          .filter((a) => !SAFETY.includes(a.id))
          .map((a) => heard(`about:${a.id}`, `act-${a.id}`, a.about.full)),
      },
    ],
  },
];
const ids = new Set(sections.flatMap((s) => s.items.flatMap((i) => i.asks.map((a) => a.id))));
const silent = sections.flatMap((s) => s.items.flatMap((i) => i.asks.filter((a) => a.audio === null)));
if (silent.length)
  console.log(`No recording. Run "pnpm narrate":\n${silent.map((a) => `  ${a.text}`).join('\n')}`);

const answers = existsSync(ANSWERS) ? read(ANSWERS) : {};
const own = [`localhost:${PORT}`, `127.0.0.1:${PORT}`];
const TYPES = { html: 'text/html; charset=utf-8', webp: 'image/webp', mp3: 'audio/mpeg' };
const file = (res, path) => {
  if (!existsSync(path)) return void res.writeHead(404).end();
  res.writeHead(200, { 'content-type': TYPES[path.split('.').at(-1)] }).end(readFileSync(path));
};
listen((req, res) => {
  // Only this page may read or save, not another site that is open in the same browser.
  if (!own.includes(req.headers.host)) return void res.writeHead(403).end();
  const [, kind = '', a = '', b = ''] = decodeURIComponent(req.url.split('?')[0]).split('/');
  const plain = /^[\w-]+(\.\w+)?$/;
  if (req.method === 'POST' && kind === 'save') {
    if (!own.some((o) => req.headers.origin === `http://${o}`)) return void res.writeHead(403).end();
    let body = '';
    req.on('data', (d) => (body += d));
    req.on('end', () => {
      try {
        const { id, answer, note } = JSON.parse(body);
        if (!ids.has(id) || !['yes', 'no', ''].includes(answer)) throw new Error('Unknown answer');
        answers[id] = {
          answer,
          ...(note && { note: String(note).slice(0, 500) }),
          on: new Date().toISOString().slice(0, 10),
        };
        writeFileSync(ANSWERS, `${JSON.stringify(answers, null, 2)}\n`);
        res.writeHead(204).end();
      } catch {
        res.writeHead(400).end();
      }
    });
    return;
  }
  if (kind === '') return file(res, 'tools/review/index.html');
  if (kind === 'data')
    return void res
      .writeHead(200, { 'content-type': 'application/json' })
      .end(JSON.stringify({ sections, answers }));
  if (!plain.test(a)) return void res.writeHead(404).end();
  if (kind === 'pic') return file(res, `${OUT}/${a}`);
  if (kind === 'avatar') return file(res, `docs/research/avatar/${a}`);
  if (kind === 'quality') return file(res, `.cache/narration-quality/${a}`);
  if (kind === 'audio' && existsSync(`public/audio/en/${a}.json`)) {
    const at = pack(a).index[b];
    if (at)
      return void res
        .writeHead(200, { 'content-type': TYPES.mp3 })
        .end(pack(a).data.subarray(at[0], at[0] + at[1]));
  }
  res.writeHead(404).end();
}).listen(PORT, '127.0.0.1', () => console.log(`${ids.size} questions at http://localhost:${PORT}`));
