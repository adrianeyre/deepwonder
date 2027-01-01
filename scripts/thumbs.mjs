// Pictures of every Creature, made from the game's own models. "pnpm thumbs" makes them all, or name the ones to make.
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const named = process.argv.slice(2);
const ids = named.length
  ? named
  : readdirSync('content/creatures').map(
      (f) => JSON.parse(readFileSync(`content/creatures/${f}`, 'utf8')).id,
    );
// Any free port, and its own cache, so that it can run beside another one.
const server = await createServer({
  server: { port: 0, hmr: false, watch: null },
  cacheDir: `.cache/vite-thumbs-${process.pid}`,
  logLevel: 'error',
});
await server.listen();
const browser = await chromium.launch({
  args: ['--mute-audio', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage();
await page.goto(`${server.resolvedUrls.local[0]}tools/thumbs/index.html`);
await page.waitForFunction(() => 'draw' in window);
mkdirSync('public/thumbs', { recursive: true });
for (const id of ids) {
  const url = await page.evaluate((x) => window.draw(x), id);
  writeFileSync(
    `public/thumbs/${id}.webp`,
    await sharp(Buffer.from(url.split(',')[1], 'base64'))
      .resize(480)
      .webp({ quality: 82 })
      .toBuffer(),
  );
}
await browser.close();
await server.close();
rmSync(`.cache/vite-thumbs-${process.pid}`, { recursive: true, force: true });
console.log(`${ids.length} pictures`);
