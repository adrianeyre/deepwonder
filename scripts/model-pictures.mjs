// Pictures of every 3D model in the game, for the pages in docs/models.
//   node scripts/model-pictures.mjs               makes those that are missing
//   node scripts/model-pictures.mjs --all         makes every one again
//   node scripts/model-pictures.mjs walrus boat   makes only these, such as after a model has changed
// Each model gets one large picture, and a strip with its side, front, top and the version seen from far away.
import { existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const OUT = 'docs/models/pictures';
const args = process.argv.slice(2);
const named = args.filter((a) => !a.startsWith('--'));
const all = args.includes('--all');
const list = ['models', 'avatar', 'awards'].flatMap((folder) =>
  readdirSync(`public/${folder}`)
    .filter((f) => f.endsWith('.lod0.glb'))
    .map((f) => ({ folder, id: f.replace('.lod0.glb', '') })),
);
// A part of the Avatar can have the name of an animal one day, so each folder has its own.
const place = ({ folder, id }) => `${OUT}/${folder === 'models' ? '' : `${folder}/`}${id}`;
const pictured = (m) => existsSync(`${place(m)}.webp`) && existsSync(`${place(m)}-views.webp`);
const todo = list.filter((m) => (named.length ? named.includes(m.id) : all || !pictured(m)));
if (!todo.length) {
  console.log('Every model has its pictures');
  process.exit(0);
}
for (const f of ['', '/avatar', '/awards']) mkdirSync(OUT + f, { recursive: true });

const cacheDir = `.cache/vite-pictures-${process.pid}`;
const server = await createServer({
  server: { port: 0, hmr: false, watch: null },
  cacheDir,
  logLevel: 'error',
});
await server.listen();
const browser = await chromium.launch({
  args: [
    '--mute-audio',
    ...(process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : []),
  ],
});
/** Pale water, so that dark and pale models both stand out on a light page and on a dark one. */
const water = (w, h) =>
  Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9edf2"/><stop offset="1" stop-color="#8fb7c3"/></linearGradient></defs><rect width="100%" height="100%" fill="url(#g)"/></svg>`,
  );
const png = (url) => Buffer.from(url.split(',')[1], 'base64');

async function work() {
  // A new page now and then gives back the memory of the models before it.
  let page;
  for (let n = 0, m = todo.shift(); m; n++, m = todo.shift()) {
    if (n % 40 === 0) {
      await page?.close();
      page = await browser.newPage();
      page.setDefaultTimeout(300_000);
      await page.goto(`${server.resolvedUrls.local[0]}tools/thumbs/index.html`);
      await page.waitForFunction(() => 'piece' in window);
    }
    const draw = (view, detail = 0, scale = 1) =>
      m.folder === 'models'
        ? page.evaluate(([id, v, d, s]) => window.draw(id, v, d, s), [m.id, view, detail, scale])
        : page.evaluate(
            ([f, v, s]) => window.piece(f, v, s),
            [`${m.folder}/${m.id}.lod${detail}.glb`, view, scale],
          );
    // Awards have only two versions, and the back of a Badge says more than its top.
    const views = {
      models: [['side'], ['front'], ['above'], ['three-quarter', 2]],
      avatar: [['side'], ['front'], ['back'], ['three-quarter', 2]],
      awards: [['side'], ['front'], ['back'], ['three-quarter', 1]],
    }[m.folder];
    await sharp(water(1120, 840))
      .composite([{ input: png(await draw('three-quarter', 0, 2)) }])
      .webp({ quality: 82 })
      .toFile(`${place(m)}.webp`);
    const strip = [];
    for (const [i, [view, detail]] of views.entries())
      strip.push({
        input: await sharp(png(await draw(view, detail)))
          .resize(320, 240)
          .toBuffer(),
        left: i * 320,
        top: 0,
      });
    await sharp(water(1280, 240))
      .composite(strip)
      .webp({ quality: 80 })
      .toFile(`${place(m)}-views.webp`);
  }
}
const count = todo.length;
await Promise.all([work(), work(), work()]);
await browser.close();
await server.close();
rmSync(cacheDir, { recursive: true, force: true });
console.log(`${count} models photographed`);
process.exit(0);
