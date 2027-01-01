// Takes the picture that is shown when somebody shares the site, and the pictures that app installers show.
// Start "pnpm dev" first. Set PAGE to its address if it is not the usual one.
import { mkdirSync, readFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';

const address = process.env.PAGE ?? 'http://localhost:5173/';
const metal =
  process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [];
const browser = await chromium.launch({ args: ['--mute-audio', ...metal] });
mkdirSync('public/screens', { recursive: true });

async function game(options) {
  const page = await browser.newPage(options);
  await page.goto(address);
  await page.fill('#nick', 'Coral');
  await page.click('text=Go aboard');
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      settings: { ...s.settings, quality: 'high', narration: false, captions: false },
      profiles: s.profiles.map((p) => ({
        ...p,
        points: 900,
        scanned: ['clownfish', 'octopus', 'green-turtle', 'manta-ray'],
      })),
      panel: null,
    })),
  );
  return page;
}
const reef = (page) =>
  page.evaluate(async () => {
    const g = window.__deepwonder;
    g.useGame.setState((s) => ({
      plan: { ...s.plan, site: 'reef', way: 'scuba', time: 'day', weather: 'calm', extra: null },
    }));
    g.startDive();
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    while (!(g.session.dive?.seconds > 1)) await wait(100);
    const d = g.session.dive;
    const { seabed } = await import('/src/sim/terrain.ts');
    // Beside a thicket of coral, with some animals placed where the camera can see them.
    const eye = { x: -35, z: 65, yaw: 3.42 };
    eye.y = seabed(d.site.terrain, eye.x, eye.z) + 2;
    const cast = [
      ['green-turtle', 4.2, -0.3, 0.55],
      ['manta-ray', 13, -0.52, 2.6],
      ['clownfish', 2.1, -0.42, -0.5],
      ['clownfish', 2.4, -0.27, -0.62],
      ['clownfish', 1.9, -0.13, -0.38],
      ['blue-tang', 3, -0.62, 0.1],
      ['blue-tang', 3.3, -0.5, -0.12],
    ];
    const hold = () => {
      Object.assign(d.body.pos, { x: eye.x, y: eye.y, z: eye.z });
      Object.assign(d.body, { yaw: eye.yaw, pitch: -0.05 });
      const used = {};
      for (const [id, far, side, up] of cast) {
        used[id] = (used[id] ?? 0) + 1;
        const a = d.agents.filter((x) => x.creature === id)[used[id] - 1];
        if (!a) continue;
        a.pos.x = eye.x - Math.sin(eye.yaw + side) * far;
        a.pos.z = eye.z - Math.cos(eye.yaw + side) * far;
        a.pos.y = eye.y + up;
      }
      requestAnimationFrame(hold);
    };
    hold();
    await wait(9000);
  });

let page = await game({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 });
await reef(page);
const icon = readFileSync('public/icon.svg').toString('base64');
await page.evaluate((icon) => {
  document.querySelectorAll('.hud, .notices').forEach((e) => (e.style.display = 'none'));
  const e = document.createElement('div');
  e.style.cssText =
    'position:fixed;inset:0;z-index:9;display:flex;align-items:center;gap:36px;padding:0 64px;color:#fff;background:linear-gradient(90deg,rgba(3,28,40,.86),rgba(3,28,40,.5) 48%,transparent 74%)';
  e.innerHTML = `<div style="max-width:600px"><img src="data:image/svg+xml;base64,${icon}" width="132" height="132" alt=""><div style="font:800 92px/1 Bricolage;letter-spacing:-.045em;margin:22px 0 16px">deepwonder</div><div style="font:600 35px/1.25 Atkinson">Explore the real ocean, and see what lives there.</div><div style="font:500 25px/1.3 Atkinson;margin-top:20px;color:#bfe9f2">A free game for ages 7 to 11</div></div>`;
  document.body.append(e);
}, icon);
await page.waitForTimeout(300);
await sharp(await page.screenshot())
  .resize(1200, 630)
  .jpeg({ quality: 88, mozjpeg: true })
  .toFile('public/share.jpg');
await page.close();

page = await game({ viewport: { width: 1280, height: 800 } });
await page.waitForTimeout(3500);
await sharp(await page.screenshot())
  .jpeg({ quality: 84, mozjpeg: true })
  .toFile('public/screens/boat.jpg');
await reef(page);
await page.addStyleTag({ content: '.notices { display: none }' });
await sharp(await page.screenshot())
  .jpeg({ quality: 84, mozjpeg: true })
  .toFile('public/screens/reef.jpg');
await page.close();

page = await game({
  viewport: { width: 390, height: 844 },
  deviceScaleFactor: 2,
  isMobile: true,
  hasTouch: true,
});
await page.evaluate(() => window.__deepwonder.useGame.setState({ panel: 'logbook' }));
await page.waitForTimeout(1500);
await sharp(await page.screenshot())
  .jpeg({ quality: 84, mozjpeg: true })
  .toFile('public/screens/phone.jpg');
await browser.close();
console.log('Pictures saved in public/');
