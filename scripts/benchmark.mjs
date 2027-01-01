// Takes the pictures of the quality benchmark: the same places on the reef, on High and on Low, and its four Creatures.
//   pnpm build:app && pnpm benchmark            saves them in docs/research/benchmark
//   pnpm benchmark --out /tmp/new               saves them somewhere else, to compare with the approved ones
import { chromium } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import sharp from 'sharp';
import { preview } from 'vite';

const at = process.argv.indexOf('--out');
const out = at > 0 ? process.argv[at + 1] : 'docs/research/benchmark';
const scenes = {
  reef: { at: [0, -4, 40], yaw: 0, pitch: -0.12 },
  seabed: { at: [-6, -5, 50], yaw: 0.3, pitch: -0.4 },
  submarine: { way: 'submarine', at: [0, -6, 52], yaw: 0, pitch: -0.18 },
  'submarine-at-night': { way: 'submarine', at: [0, -6, 52], yaw: 0, pitch: -0.18, time: 'night' },
};
/** @type {[string, Record<string, any>][]} */
const views = [];
for (const quality of ['high', 'low']) {
  for (const [name, s] of Object.entries(scenes)) views.push([`${name}-${quality}`, { ...s, quality }]);
  for (const creature of ['clownfish', 'green-turtle', 'manta-ray', 'parrotfish'])
    views.push([`${creature}-${quality}`, { creature, quality }]);
}

const server = await preview({ preview: { port: 0 }, logLevel: 'error' });
const browser = await chromium.launch({
  args: [
    '--mute-audio',
    '--enable-gpu',
    '--ignore-gpu-blocklist',
    ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []),
  ],
});
mkdirSync(out, { recursive: true });
for (const [name, s] of views) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await page.goto(server.resolvedUrls.local[0]);
  await page.locator('#nick').fill('Test');
  await page.locator('form .btn.main').click();
  await page.evaluate((s) => {
    const g = window.__deepwonder;
    g.useGame.setState((x) => ({
      settings: { ...x.settings, quality: s.quality, airLimit: false, narration: false },
      plan: {
        ...x.plan,
        site: 'reef',
        way: s.way ?? 'scuba',
        time: s.time ?? 'day',
        weather: 'calm',
        season: 'summer',
        extra: null,
      },
    }));
    g.startDive();
  }, s);
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 1.5, null, {
    timeout: 120_000,
  });
  await page.addStyleTag({ content: '#root > * :not(canvas):not(:has(canvas)) { opacity: 0 !important }' });
  await page.evaluate((s) => {
    const d = window.__deepwonder.session.dive;
    if (s.time === 'night') d.lights = true;
    if (d.buddy) d.buddy.pos.y = -500;
    const a = s.creature && d.agents.find((x) => x.creature === s.creature);
    if (a) a.spec = { ...a.spec, shy: 0 };
    const hold = () => {
      if (window.__deepwonder.session.dive !== d) return;
      const b = d.body;
      if (s.at) {
        Object.assign(b.pos, { x: s.at[0], y: s.at[1], z: s.at[2] });
        b.yaw = s.yaw;
        b.pitch = s.pitch;
      } else {
        // Beside the Creature, a little in front, and close enough to Scan it.
        a.doing = 'feed';
        a.timer = 5;
        const away = 0.3 + a.size * a.scale * 1.1;
        const side = a.yaw + 2.1;
        b.pos.x = a.pos.x + Math.sin(side) * away;
        b.pos.z = a.pos.z + Math.cos(side) * away;
        b.pos.y = a.pos.y + away * 0.3;
        b.yaw = side;
        b.pitch = -0.25;
      }
      b.vel.x = b.vel.y = b.vel.z = 0;
      requestAnimationFrame(hold);
    };
    hold();
  }, s);
  await page.waitForTimeout(s.creature ? 7000 : 4000);
  await sharp(await page.screenshot())
    .webp({ quality: 80 })
    .toFile(`${out}/${name}.webp`);
  console.log(name);
  await page.close();
}
await browser.close();
await new Promise((r) => server.httpServer.close(r));
