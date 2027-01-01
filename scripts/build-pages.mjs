// Writes an ordinary web page for every Creature and Dive Site, a sitemap and robots.txt into dist.
// Search engines cannot look inside a 3D game, and these pages can also be read without starting it.
// It also writes "How it works", the only page with a script. All its words are here, so it can be read without one.
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import sharp from 'sharp';
import { SITE, VERSION } from './address.mjs';
import { DIST, PREVIEW, ROBOTS, showsCreature, showsSite } from './release-content.mjs';

const dist = DIST;
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const folder = (d) =>
  readdirSync(d)
    .filter((f) => f.endsWith('.json'))
    .map((f) => read(join(d, f)));
const ui = read('content/ui.json');
const sources = Object.assign({}, ...folder('content/sources'));
const sites = folder('content/sites')
  .filter(showsSite)
  .sort((a, b) => a.name.localeCompare(b.name));
const siteOf = (id) => sites.find((s) => s.id === id);
const creatures = folder('content/creatures')
  .filter((c) => siteOf(c.site) && showsCreature(c, siteOf(c.site)))
  .sort((a, b) => a.name.localeCompare(b.name));

const esc = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
/** Text for grown-up readers, who are the people that search. */
const full = (t) => (typeof t === 'string' ? t : t.full);
/** Whole sentences, up to the length that search results show. */
function short(text, most = 158) {
  if (text.length <= most) return text;
  let out = '';
  for (const s of text.split(/(?<=[.!?]) /)) {
    if (`${out} ${s}`.trim().length > most) break;
    out = `${out} ${s}`.trim();
  }
  return out || `${text.slice(0, text.lastIndexOf(' ', most - 1))}…`;
}

const TOPICS = {
  changelog: `Version: ${VERSION}`,
  privacy: 'Privacy Policy',
  terms: 'Terms and Conditions',
  cookies: 'Cookie Policy',
  accessibility: 'Accessibility',
};
const list = [];
/** `sea` is what floats in the water at the top, and `water` the Dive Site that gives its colour. */
function page({ path, title, description, image = 'share.jpg', alt, crumbs, sea, body, data, water, tour }) {
  const up = '../'.repeat(path.split('/').length - 1);
  const url = SITE + path;
  list.push({ url, image: SITE + image });
  const trail = [['deepwonder', ''], ...crumbs];
  const graph = [
    {
      '@type': 'BreadcrumbList',
      itemListElement: trail.map(([name, p], i) => ({
        '@type': 'ListItem',
        position: i + 1,
        name,
        item: SITE + p,
      })),
    },
    ...data.map((d) => ({
      url,
      inLanguage: 'en-GB',
      isPartOf: { '@type': 'WebSite', '@id': `${SITE}#website`, name: 'deepwonder', url: SITE },
      ...d,
    })),
  ];
  const html = `<!doctype html>
<html lang="en-GB" prefix="og: https://ogp.me/ns#">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${url}">
<meta name="robots" content="${ROBOTS}">
<meta name="author" content="Adrian Eyre">
<meta name="theme-color" content="#062a38">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; ${tour ? "script-src 'self'; style-src 'self' 'unsafe-inline'" : "style-src 'self'"}; img-src 'self'; font-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="icon" href="${up}favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="${up}icon.svg" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="${up}apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="${up}manifest.webmanifest">
<link rel="stylesheet" href="${up}pages.css">
<link rel="stylesheet" href="${up}water.css">
${(tour ?? []).map((f) => (f.endsWith('.css') ? `<link rel="stylesheet" href="${up}${f}">` : `<script type="module" src="${up}${f}"></script>`)).join('\n')}
<meta property="og:type" content="article">
<meta property="og:site_name" content="deepwonder">
<meta property="og:locale" content="en_GB">
<meta property="og:url" content="${url}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:image" content="${SITE}${image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${esc(alt)}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@graph': graph }).replaceAll('<', '\\u003c')}</script>
</head>
<body class="${tour ? 'deepening' : water ? `water-${water}` : ''}">
<a class="skip" href="#main">Skip to the main content</a>
<header class="surface"><div class="top wrap">
<a class="brand" href="${up}"><img src="${up}icon.svg" alt="" width="40" height="40">deepwonder</a>
<nav aria-label="Main">${[
    ['how-it-works/', 'How it works'],
    ['creatures/', 'Creatures'],
    ['dive-sites/', 'Dive Sites'],
  ]
    .map(
      ([p, name]) =>
        `<a href="${up}${p}"${path === p ? ' aria-current="page"' : path.startsWith(p) ? ' aria-current="true"' : ''}>${name}</a>`,
    )
    .join('')}</nav>
</div></header>
<main id="main" tabindex="-1">
<div class="sea"><div class="${tour ? 'tour-opening' : 'opening'} wrap">
${
  tour
    ? ''
    : `<nav aria-label="Where you are"><ol class="trail">${trail
        .map(([name, p], i) =>
          i === trail.length - 1
            ? `<li><span aria-current="page">${esc(name)}</span></li>`
            : `<li><a href="${up}${p}">${esc(name)}</a></li>`,
        )
        .join('')}</ol></nav>`
}
${sea(up)}
</div></div>
${body(up)}
</main>
<footer class="foot"><nav class="wrap" aria-label="About deepwonder"><ul>
<li><a href="https://github.com/adrianeyre/deepwonder" target="_blank" rel="noopener noreferrer">Website design<span class="hidden">, opens in a new tab</span></a></li>
${Object.entries(TOPICS)
  .map(
    ([id, name]) =>
      `<li><a href="${up}#open=${id}">${esc(name)}${id === 'changelog' ? '<span class="hidden">, what has changed</span>' : ''}</a></li>`,
  )
  .join('\n')}
</ul></nav></footer>
</body>
</html>
`;
  const file = join(dist, path, 'index.html');
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, html);
}

const picture = (c, up, big) =>
  `<img src="${up}thumbs/${c.id}.webp" alt="${big ? esc(`${c.name}. ${full(c.look)}`) : ''}" width="480" height="360"${big ? ' fetchpriority="high"' : ' loading="lazy" decoding="async"'}>`;
const cards = (all, up) =>
  `<ul class="cards">${all
    .map(
      (c) =>
        `<li class="water-${c.site}"><a href="${up}creatures/${c.id}/"><span class="water">${picture(c, up)}</span><span class="name">${esc(c.name)}</span></a></li>`,
    )
    .join('')}</ul>`;
const livesAt = (s) => creatures.filter((c) => c.site === s.id);
/** The largest animals fill a wide picture best. */
const siteCard = (s, up) => {
  const here = livesAt(s);
  const big = [...here].sort((a, b) => b.size.metres - a.size.metres).slice(0, 3);
  return `<li class="water-${s.id}"><a href="${up}dive-sites/${s.id}/">${big.map((c) => picture(c, up)).join('')}<span class="name">${esc(s.name)}</span><small>${esc(s.place)}. ${here.length} Creatures</small></a></li>`;
};
/** Such as "8 cm long" or "14.5 m long". */
const measured = ({ metres, measure }) =>
  `${metres < 1 ? `${Math.round(metres * 100)} cm` : `${metres} m`} ${measure}`;
const cite = (ids) =>
  `<ul>${[...new Set(ids)]
    .filter((id) => sources[id])
    .map(
      (id) =>
        `<li><a href="${esc(sources[id].url)}" target="_blank" rel="noopener noreferrer">${esc(sources[id].title)}<span class="hidden"> (opens in a new tab)</span></a>, ${esc(sources[id].publisher)}</li>`,
    )
    .join('')}</ul>`;
const learning = { typicalAgeRange: '7-11', isAccessibleForFree: true, learningResourceType: 'Fact page' };

for (const c of creatures) {
  const site = siteOf(c.site);
  const facts = c.facts.map((f) => full(f.text));
  const description = short(`${full(c.look)} ${facts.join(' ')}`);
  page({
    path: `creatures/${c.id}/`,
    title: `${c.name}: facts for children | deepwonder`,
    description,
    image: `share/${c.id}.jpg`,
    alt: `${c.name}. ${full(c.look)}`,
    crumbs: [
      ['Creatures', 'creatures/'],
      [c.name, `creatures/${c.id}/`],
    ],
    data: [
      {
        '@type': ['WebPage', 'LearningResource'],
        name: `${c.name}: facts for children`,
        description,
        ...learning,
        primaryImageOfPage: {
          '@type': 'ImageObject',
          url: `${SITE}share/${c.id}.jpg`,
          width: 1200,
          height: 630,
        },
        about: { '@type': 'Taxon', name: c.species, alternateName: c.name },
        citation: [...new Set(c.facts.map((f) => f.source))]
          .filter((s) => sources[s])
          .map((s) => sources[s].url),
      },
    ],
    water: c.site,
    sea: (up) => `<div class="meet"><div>
<h1>${esc(c.name)}</h1>
<p class="science"><i lang="la">${esc(c.species)}</i>, ${esc(c.group)}</p>
<p class="lead">${esc(full(c.look))}</p>
${site.reconstruction ? `<p>${esc(ui.reconstruction)}</p>` : ''}
<p><a class="play" href="${up}#class=${c.site}.${c.id}">Find it in the game</a></p>
</div><figure class="animal">${picture(c, up, true)}<figcaption>${esc(measured(c.size))}</figcaption></figure></div>`,
    body: (up) => `<section class="wrap"><h2>Facts about the ${esc(c.name)}</h2>
<ul class="facts">${facts.map((f) => `<li>${esc(f)}</li>`).join('')}</ul></section>
<section class="wrap"><h2>At a glance</h2>
<dl class="about">
<div><dt>Size</dt><dd>${esc(full(c.size.text))}</dd></div>
<div><dt>Food</dt><dd>${esc(full(c.diet.text))}</dd></div>
<div><dt>Where it lives</dt><dd>${esc(full(c.range.text))}</dd></div>
${c.night ? `<div><dt>At night</dt><dd>${esc(full(c.night.text))}</dd></div>` : ''}
${c.season ? `<div><dt>Through the year</dt><dd>${esc(full(c.season.text))}</dd></div>` : ''}
<div><dt>${esc(ui[`status-${c.status.code}`])}</dt><dd>${esc(full(c.status.text))}</dd></div>
<div><dt>Where to meet it in the game</dt><dd><a href="${up}dive-sites/${site.id}/">${esc(site.name)}</a>, ${esc(site.place)}</dd></div>
</dl></section>
<section class="wrap"><h2>More Creatures from the same place</h2>
${cards(
  livesAt(site)
    .filter((x) => x !== c)
    .slice(0, 8),
  up,
)}</section>
<section class="wrap sources"><h2>Sources</h2>
${cite([...c.facts.map((f) => f.source), c.size.source, c.diet.source, c.range.source, ...(c.night ? [c.night.source] : []), ...(c.season ? [c.season.source] : []), c.status.source])}</section>`,
  });
}

for (const s of sites) {
  const here = creatures.filter((c) => c.site === s.id);
  const about = full(s.about);
  const description = short(
    `${about} Meet ${here.length} Creatures at ${s.place} in deepwonder, a free game for ages 7 to 11.`,
  );
  page({
    path: `dive-sites/${s.id}/`,
    title: `${s.name}, ${s.place} | deepwonder`,
    description,
    image: `share/${here[0].id}.jpg`,
    alt: `${here[0].name}. ${full(here[0].look)}`,
    crumbs: [
      ['Dive Sites', 'dive-sites/'],
      [s.name, `dive-sites/${s.id}/`],
    ],
    data: [
      {
        '@type': ['WebPage', 'LearningResource'],
        name: s.name,
        description,
        ...learning,
        ...(s.reconstruction
          ? {}
          : {
              about: {
                '@type': 'Place',
                name: s.place,
                geo: { '@type': 'GeoCoordinates', longitude: s.position[0], latitude: s.position[1] },
              },
            }),
      },
    ],
    water: s.id,
    sea: (up) => `<h1>${esc(s.name)}</h1>
<p class="science">${esc(s.place)}</p>
<p class="lead">${esc(about)}</p>
<p><a class="play" href="${up}#class=${s.id}.free">Dive here in the game</a></p>`,
    body: (up) => `<section class="wrap">
${(s.notes ?? []).map((n) => `<p>${esc(full(n.text))}</p>`).join('\n')}
${s.reconstruction ? `<p>${esc(ui.reconstruction)}</p>` : ''}
<p>Explore it by ${esc(new Intl.ListFormat('en-GB', { type: 'disjunction' }).format(s.ways.map((w) => ui[`way-${w}`])))}.</p>
</section>
${s.facts ? `<section class="wrap"><h2>${esc(ui.factsHere)}</h2>\n<ul class="facts">${s.facts.map((f) => `<li>${esc(full(f.text))}</li>`).join('')}</ul></section>` : ''}
<section class="wrap"><h2>Creatures that live here</h2>
${cards(here, up)}</section>
<section class="wrap sources"><h2>${s.notes || s.facts ? 'Sources' : 'Source'}</h2>
${cite([s.source, ...[...(s.notes ?? []), ...(s.facts ?? [])].map((x) => x.source)])}</section>`,
  });
}

const items = (kind, all) => ({
  '@type': 'ItemList',
  numberOfItems: all.length,
  itemListElement: all.map((x, i) => ({
    '@type': 'ListItem',
    position: i + 1,
    name: x.name,
    url: `${SITE}${kind}/${x.id}/`,
  })),
});
page({
  path: 'creatures/',
  title: `${creatures.length} sea creatures, with facts for children | deepwonder`,
  description: `Meet ${creatures.length} real sea creatures, from clownfish to giant squid. Each has a picture, simple facts for ages 7 to 11 and the sources they came from.`,
  alt: 'A green turtle swims over purple coral, beside the name deepwonder',
  crumbs: [['Creatures', 'creatures/']],
  data: [{ '@type': 'CollectionPage', name: 'Creatures', mainEntity: items('creatures', creatures) }],
  sea: () => `<h1>Creatures</h1>
<p class="lead">You can meet all ${creatures.length} of these in the game. Every fact has a source that you can check.</p>`,
  body: (up) =>
    sites
      .map((s) => `<section class="wrap"><h2>${esc(s.name)}</h2>\n${cards(livesAt(s), up)}</section>`)
      .join('\n'),
});
page({
  path: 'dive-sites/',
  title: `${sites.length} places to explore in the ocean | deepwonder`,
  description: `Explore ${sites.length} places under water, from a tropical reef to the deepest place on Earth, in a free ocean game for children aged 7 to 11.`,
  alt: 'A green turtle swims over purple coral, beside the name deepwonder',
  crumbs: [['Dive Sites', 'dive-sites/']],
  data: [{ '@type': 'CollectionPage', name: 'Dive Sites', mainEntity: items('dive-sites', sites) }],
  sea: () => `<h1>Dive Sites</h1>
<p class="lead">Each one is based on a real place. Choose one to see what lives there.</p>`,
  body: (up) =>
    `<section class="wrap"><ul class="places">${sites.map((s) => siteCard(s, up)).join('')}</ul></section>`,
});

/** Where src/tour adds a moving picture. The words say what it shows, for anybody who cannot see it. */
const demo = (id, shows) =>
  `<p class="hidden">Moving picture: ${esc(shows)}</p><div data-demo="${id}" aria-hidden="true" inert></div>`;
const tile = ({ id, slim, title, text, shows }) =>
  `<article class="tile${slim ? ' slim' : ''}">${demo(id, shows)}<h2>${esc(title)}</h2><p>${esc(text)}</p></article>`;
page({
  path: 'how-it-works/',
  title: 'How deepwonder works: dive, Scan and find out | deepwonder',
  description:
    'See how the game works: choose a real place, dive by Scuba or Submarine, Scan the animals you meet and read facts that you can check. Free, for ages 7 to 11.',
  alt: 'A green turtle swims over purple coral, beside the name deepwonder',
  crumbs: [['How it works', 'how-it-works/']],
  data: [{ '@type': 'WebPage', name: 'How deepwonder works' }],
  tour: readdirSync(join(dist, 'assets'))
    .filter((f) => /^tour-.*\.(js|css)$/.test(f))
    .map((f) => `assets/${f}`),
  sea: (up) => `<h1>Dive in and look around</h1>
<p class="lead">Find a sea creature, keep it in view, and it joins your Logbook.</p>
<p><a class="play" href="${up}">Play the game</a></p>
<div class="tour-scan">${demo('scan', 'on a tropical reef, the diver turns to face a green turtle. A ring fills while the turtle stays in view. The turtle then appears in the Logbook, which goes from 2 to 3 of 9 found.')}</div>`,
  body: () => `<section class="wrap"><div id="tour-motion"></div><div class="tiles">
${[
  {
    id: 'map',
    title: 'Start with a real place',
    text: 'Pick a Dive Site on the world map. Go by Scuba to get close, or take the Submarine to go deep.',
    shows: 'the Tropical reef is chosen on a world map, then Scuba, and the dive begins.',
  },
  {
    id: 'depth',
    slim: true,
    title: 'Go down into the dark',
    text: 'Improve the Submarine and go as deep as 4,000 metres. The light fades and different animals appear.',
    shows:
      'the depth goes from 40 to 600 to 3,200 metres, past a sperm whale, an anglerfish and a dumbo octopus.',
  },
  {
    id: 'calm',
    slim: true,
    title: 'Make it calmer',
    text: 'Calm Mode hides hunting, brightens dark water and keeps large animals further away.',
    shows: 'Calm Mode is switched on. The dark water becomes bright and a shark moves far away.',
  },
  {
    id: 'reading',
    title: 'Read it your way',
    text: 'Every fact comes in easier words and in full, and can be read aloud. Each one names its source.',
    shows: 'the facts about the clownfish change from full reading to easier reading.',
  },
]
  .map(tile)
  .join('\n')}
</div></section>
<section class="wrap grown"><h2>For grown-ups</h2><dl>
<div><dt>It is free</dt><dd>There are no adverts and nothing to buy.</dd></div>
<div><dt>Nothing to sign up for</dt><dd>There are no accounts and no tracking. Progress stays on your own device.</dd></div>
<div><dt>Nothing to install</dt><dd>It runs in the browser on laptops and tablets. A place you have visited also works offline.</dd></div>
<div><dt>No pressure to keep playing</dt><dd>There are no streaks, daily rewards or countdowns. When air runs low, the diver simply returns to the Boat.</dd></div>
${PREVIEW ? '<div><dt>This is a preview</dt><dd>We are still testing the game with children, and its facts are waiting for an expert to check them.</dd></div>' : ''}
</dl></section>`,
});

// Each place has the colour of its own water, here and in the game.
writeFileSync(
  join(dist, 'water.css'),
  sites.map((s) => `.water-${s.id}{--water:${s.water.colour}}`).join('\n'),
);

// The picture that a chat or social network shows when somebody shares a Creature.
mkdirSync(join(dist, 'share'), { recursive: true });
const water = Buffer.from(
  '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><defs><radialGradient id="a" cx=".5" cy=".1" r="1"><stop offset="0" stop-color="#5cc7dd"/><stop offset=".5" stop-color="#1580a3"/><stop offset="1" stop-color="#063a52"/></radialGradient></defs><rect width="1200" height="630" fill="url(#a)"/></svg>',
);
const back = await sharp(water).png().toBuffer();
const badge = await sharp('public/icons/icon-192.png').resize(104).toBuffer();
const todo = [...creatures];
const work = async () => {
  for (let c = todo.pop(); c; c = todo.pop()) {
    const input = await sharp(`public/thumbs/${c.id}.webp`)
      .resize(1000, 570, { fit: 'inside', kernel: 'lanczos3' })
      .toBuffer();
    await sharp(back)
      .composite([{ input }, { input: badge, left: 1064, top: 494 }])
      .jpeg({ quality: 82, mozjpeg: true })
      .toFile(join(dist, 'share', `${c.id}.jpg`));
  }
};
await Promise.all(Array.from({ length: 8 }, work));

const entry = ({ url, image }) =>
  `<url><loc>${url}</loc><image:image><image:loc>${image}</image:loc></image:image></url>`;
writeFileSync(
  join(dist, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n${[{ url: SITE, image: `${SITE}share.jpg` }, ...list].map(entry).join('\n')}\n</urlset>\n`,
);
writeFileSync(join(dist, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}sitemap.xml\n`);
// GitHub Pages shows this for an address that does not exist. It can appear at any depth, so links start at the root.
writeFileSync(
  join(dist, '404.html'),
  `<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found | deepwonder</title><meta name="robots" content="noindex"><link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/pages.css"></head>
<body class="sea"><main class="wrap lost"><h1>Nothing lives here</h1><p class="lead">This page does not exist. It may have moved.</p><p><a class="play" href="/">Go to the game</a></p><p><a href="/creatures/">See all the Creatures</a></p></main></body></html>
`,
);
console.log(`${list.length} pages, a sitemap and ${creatures.length} sharing pictures for ${SITE}`);
