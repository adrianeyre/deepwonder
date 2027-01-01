// Measures frame rates along the same route in every Dive Site. Run it on a reference device, with other apps closed:
//   pnpm build:app && pnpm perf                    all Dive Sites, High
//   pnpm perf --quality medium --sites reef,deep   some of them
//   pnpm perf --season winter --sites antarctic    a season, such as the winter ice
//   pnpm perf --minutes 30 --sites reef            a long Dive, to look for slowing down or growing memory
//   pnpm perf --activities F73,F118,F159         activities with a 3D scene, instead of Dive Sites
//   pnpm perf --activities boat,locker,locker-sub  the Avatar on the Boat, its editor, and the editor's Submarine page
// This measures what Players get.
// To test an iPad, open the site there with "#perf" in the address and read the numbers from the screen.
import { chromium } from '@playwright/test';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { cpus } from 'node:os';
import { preview } from 'vite';
import { showsSite } from './release-content.mjs';

const arg = (n, other) => {
  const i = process.argv.indexOf(`--${n}`);
  return i > 0 ? process.argv[i + 1] : other;
};
const quality = arg('quality', 'high');
const season = arg('season', 'summer');
const minutes = Number(arg('minutes', 0));
const all = readdirSync('content/sites').map((f) => JSON.parse(readFileSync(`content/sites/${f}`, 'utf8')));
const activities = arg('activities', '').split(',').filter(Boolean);
const names = activities.length
  ? activities
  : arg(
      'sites',
      all
        .filter(showsSite)
        .map((s) => s.id)
        .join(','),
    ).split(',');

const server = await preview({ preview: { port: 0 }, logLevel: 'error' });
const url = server.resolvedUrls.local[0];
const browser = await chromium.launch({
  // Sound is off, and the real graphics card is used.
  args: [
    '--mute-audio',
    '--enable-gpu',
    '--ignore-gpu-blocklist',
    '--disable-frame-rate-limit',
    '--disable-gpu-vsync',
    ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []),
  ],
});
const rows = [];
let card = '';
for (const id of names) {
  const site = all.find((s) => s.id === id);
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.goto(url);
  await page.locator('#nick').fill('Test');
  await page.locator('form .btn.main').click();
  await page.evaluate(
    ({ id, way, quality, season, activity }) => {
      const g = window.__deepwonder;
      g.useGame.setState((s) => ({
        settings: { ...s.settings, quality, airLimit: false, narration: false },
        profiles: s.profiles.map((p) => ({ ...p, points: 20000 })),
        ...(activity
          ? id === 'boat'
            ? { panel: null }
            : id.startsWith('locker')
              ? { panel: 'locker' }
              : { panel: 'activity', panelArg: id }
          : { plan: { ...s.plan, site: id, way, season, extra: null } }),
      }));
      if (!activity) g.startDive();
    },
    { id, way: site?.ways[0], quality, season, activity: !site },
  );
  if (site)
    await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 2, null, {
      timeout: 120_000,
    });
  else {
    await page
      .locator(id === 'boat' ? 'canvas' : 'dialog[open] canvas')
      .first()
      .waitFor({ timeout: 120_000 });
    if (id === 'locker-sub')
      await page.locator('dialog[open]').getByRole('button', { name: 'Submarine', exact: true }).click();
    await page.waitForTimeout(3000);
  }
  card ||= await page.evaluate(() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    const e = gl.getExtension('WEBGL_debug_renderer_info');
    return gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
  });
  const measure = (seconds) =>
    page.evaluate(
      (seconds) =>
        new Promise((done) => {
          const d = window.__deepwonder.session.dive;
          // The guided autopilot visits the same animals in the same order each time.
          if (d) d.autopilot = true;
          const times = [];
          let last = performance.now();
          const start = last;
          const frame = (now) => {
            times.push(now - last);
            last = now;
            if (now - start < seconds * 1000) return requestAnimationFrame(frame);
            times.sort((a, b) => a - b);
            const mean = times.reduce((a, b) => a + b, 0) / times.length;
            done({
              fps: 1000 / mean,
              low: 1000 / times[Math.floor(times.length * 0.99)],
              memory: (performance.memory?.usedJSHeapSize ?? 0) / 1e6,
            });
          };
          requestAnimationFrame(frame);
        }),
      seconds,
    );
  await page.waitForTimeout(1500);
  // The game needs up to 18 seconds to settle on a level, and the target is for the level that it picks.
  if (quality === 'auto') await page.waitForTimeout(18_000);
  if (minutes) {
    for (let m = 0; m < minutes; m++) {
      const r = await measure(60);
      rows.push({ site: `${id}, minute ${m + 1}`, ...r });
      console.log(`${id} minute ${m + 1}: ${r.fps.toFixed(0)} fps, ${r.memory.toFixed(0)} MB`);
    }
  } else {
    const r = await measure(15);
    // The Boat does not say which level it is drawn at.
    const level = await page.evaluate(
      (where) => document.querySelector(where)?.getAttribute('data-level') ?? null,
      site ? '[data-level]' : 'dialog[open] [data-level]',
    );
    rows.push({ site: site?.name ?? id, level, ...r });
    console.log(
      `${site?.name ?? id}: ${r.fps.toFixed(0)} fps, slowest 1% ${r.low.toFixed(0)} fps${level ? `, drawn at ${level}` : ''}`,
    );
  }
  await page.close();
}
await browser.close();
await new Promise((r) => server.httpServer.close(r));
mkdirSync('bench-results', { recursive: true });
const file = `bench-results/${quality}${season === 'summer' ? '' : `-${season}`}${minutes ? '-long' : ''}${activities.length ? '-activities' : ''}.json`;
const before = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : null;
const out = { when: new Date().toISOString(), card, cpu: cpus()[0].model, quality, size: '1440 x 900', rows };
writeFileSync(file, JSON.stringify(out, null, 2));
console.log(`\n${card}\n${out.cpu}, ${quality}, 1440 x 900`);

// Compare with the last results from the same computer, so that a slower change is noticed.
if (before?.card === card && before.cpu === out.cpu) {
  console.log(`\nCompared with ${before.when.slice(0, 10)}:`);
  for (const r of rows) {
    const old = before.rows.find((x) => x.site === r.site);
    if (!old) continue;
    const change = Math.round((r.fps / old.fps - 1) * 100);
    console.log(`${r.site}: ${change > 0 ? '+' : ''}${change}%${change <= -10 ? '  SLOWER' : ''}`);
  }
}
