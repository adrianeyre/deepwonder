// Takes the underwater backdrops of the "How it works" page from the game itself, with nothing drawn over them.
// Start "pnpm dev" first. Set PAGE to its address if it is not the usual one.
import { mkdirSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';

const address = process.env.PAGE ?? 'http://localhost:5173/';
const metal =
  process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [];
const browser = await chromium.launch({ args: ['--mute-audio', ...metal] });
mkdirSync('public/tour', { recursive: true });

/** Each place to stand on the reef. The animals are sent away, because the page adds its own. */
const VIEWS = {
  reef: { x: -35, z: 65, up: 2, yaw: 3.42, pitch: -0.05 },
  edge: { x: -35, z: 65, up: 2.6, yaw: 2.5, pitch: 0.02 },
};
for (const [name, view] of Object.entries(VIEWS)) {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  await page.goto(address);
  await page.fill('#nick', 'Coral');
  await page.click('text=Go aboard');
  const picture = await page.evaluate(async (eye) => {
    const g = window.__deepwonder;
    g.useGame.setState((s) => ({
      settings: { ...s.settings, quality: 'high', narration: false, captions: false },
      panel: null,
      plan: { ...s.plan, site: 'reef', way: 'snorkel', time: 'day', weather: 'calm', extra: null },
    }));
    g.startDive();
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    while (!(g.session.dive?.seconds > 1)) await wait(100);
    const d = g.session.dive;
    const { seabed } = await import('/src/sim/terrain.ts');
    const y = seabed(d.site.terrain, eye.x, eye.z) + eye.up;
    const hold = () => {
      Object.assign(d.body.pos, { x: eye.x, y, z: eye.z });
      Object.assign(d.body, { yaw: eye.yaw, pitch: eye.pitch });
      for (const a of d.agents) a.pos.x = eye.x + 500;
      requestAnimationFrame(hold);
    };
    hold();
    await wait(9000);
    // The same picture that a Player's camera takes, which leaves out the diver's own hands.
    return g.session.capture();
  }, view);
  await sharp(Buffer.from(picture.split(',')[1], 'base64'))
    .webp({ quality: 80 })
    .toFile(`public/tour/${name}.webp`);
  await page.close();
}
await browser.close();
console.log('Backdrops saved in public/tour');
