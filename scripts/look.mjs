// One sheet of pictures for each model, to compare with photographs while it is being made.
//   node scripts/look.mjs bearded-seal american-crocodile
// Rows: from the side, at an angle, above, the front and below; then moving through one beat, and at rest; then,
// for a Creature, half way and all the way through its special pose; then Medium and Low. The sheets are saved in .cache/looks. Photographs can be kept in .cache/refs. Neither is published.
import { mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const ids = process.argv.slice(2);
const life = readdirSync('content/life').flatMap((f) =>
  JSON.parse(readFileSync(`content/life/${f}`, 'utf8')),
);
const creatures = new Set(readdirSync('content/creatures').map((f) => f.replace('.json', '')));
const still = new Set(life.filter((l) => l.kind === 'thing').map((l) => l.id));
const server = await createServer({
  server: { port: 0, hmr: false, watch: null },
  cacheDir: `.cache/vite-look-${process.pid}`,
  logLevel: 'error',
});
await server.listen();
const browser = await chromium.launch({
  args: ['--mute-audio', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage();
// A busy machine can need minutes for the first picture.
page.setDefaultTimeout(300_000);
page.on('console', (m) => m.type() === 'error' && console.error(m.text().slice(0, 600)));
await page.goto(`${server.resolvedUrls.local[0]}tools/thumbs/index.html`, { timeout: 180_000 });
await page.waitForFunction(() => 'draw' in window, null, { timeout: 180_000 });
mkdirSync('.cache/looks', { recursive: true });
const W = 400;
const H = 300;
for (const id of ids) {
  const shots = [
    ...['side', 'three-quarter', 'above', 'front', 'below'].map((v) => ['draw', v, 0]),
    ...(still.has(id)
      ? []
      : [
          ...[0, 1, 2, 3].map((k) => ['move', 'three-quarter', 0, (k * Math.PI) / 2, 0]),
          ['move', 'three-quarter', 0, 0, 1],
        ]),
    // What a Creature does with its shape: a clam closes, a gulper eel opens its jaws. Nothing changes in the others.
    ...(creatures.has(id) ? [0.5, 1].map((k) => ['move', 'three-quarter', 0, 0, 0, k]) : []),
    ['draw', 'side', 1],
    ['draw', 'three-quarter', 1],
    ['draw', 'side', 2],
    ['draw', 'three-quarter', 2],
  ];
  const parts = [];
  for (const [i, [how, view, detail, phase, rest, pose]] of shots.entries()) {
    const url = await page.evaluate((o) => window[o.how](o.id, o.view, o.detail, o.phase, o.rest, o.pose), {
      how,
      id,
      view,
      detail,
      phase,
      rest,
      pose,
    });
    parts.push({
      input: await sharp(Buffer.from(url.split(',')[1], 'base64'))
        .resize(W, H)
        .toBuffer(),
      left: (i % 5) * W,
      top: Math.floor(i / 5) * H,
    });
  }
  await sharp({
    create: { width: W * 5, height: H * Math.ceil(shots.length / 5), channels: 3, background: '#7f959c' },
  })
    .composite(parts)
    .webp({ quality: 85 })
    .toFile(`.cache/looks/${id}.webp`);
  console.log(`.cache/looks/${id}.webp`);
}
await browser.close();
await server.close();
process.exit(0);
