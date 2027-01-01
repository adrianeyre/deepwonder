// Takes pictures of the Avatar trial set (#286) in the editor: every part, standing, waving and sitting, on High and on Low.
//   pnpm build:app && pnpm avatar:trial               saves them in docs/research/avatar
//   pnpm avatar:trial --out /tmp/new                  saves them somewhere else, to compare with the approved ones
import { mkdirSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';

const { preview } = await import('vite');

const at = process.argv.indexOf('--out');
const out = at > 0 ? process.argv[at + 1] : 'docs/research/avatar';
const ALL = ['Standing', 'Waving', 'Sitting'];
const suit = (id, main, accent) => ({ suit: { id, main, accent, pattern: 'plain' } });
/** Each row has six pictures. One body and one face are used for all of them. */
const looks = [
  { wear: 'Body and hair', look: { hair: 'short' }, poses: ALL },
  { wear: 'Body and hair', look: { hair: 'long' }, poses: ALL },
  { wear: 'Dive gear', look: suit('full', 'black', 'teal'), poses: ALL },
  { wear: 'Dive gear', look: suit('shorty', 'navy', 'orange'), poses: ALL },
  { wear: 'Dive gear', look: { ...suit('shorty', 'navy', 'orange'), leg: 'blade' }, poses: ALL },
  // The same files as the first picture, with only the colours changed.
  { wear: 'Body and hair', look: { chair: 'active' }, poses: ['Sitting', 'Waving'] },
  { wear: 'Body and hair', look: { skin: 's6', hairColour: 'ginger' }, poses: ['Standing'] },
];
const [W, H, COLUMNS] = [320, 400, 6];

const server = await preview({ preview: { port: 0 }, logLevel: 'error' });
const metal =
  process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [];
const browser = await chromium.launch({ args: ['--mute-audio', ...metal] });
mkdirSync(out, { recursive: true });
for (const quality of ['high', 'low']) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(server.resolvedUrls.local[0]);
  await page.locator('#nick').fill('Test');
  await page.locator('form .btn.main').click();
  const start = await page.evaluate((quality) => {
    const g = window.__deepwonder.useGame;
    g.setState((s) => ({
      settings: { ...s.settings, quality, narration: false, captions: false, motion: 'reduce' },
      profiles: s.profiles.map((p) => ({ ...p, fresh: [] })),
      panel: 'locker',
    }));
    return g.getState().profiles[0].gear.look;
  }, quality);
  await page.addStyleTag({ content: '.model { border-radius: 0 !important }' });
  const box = page.locator('dialog[open]');
  const cells = [];
  for (const { wear, look, poses } of looks) {
    await box.getByRole('button', { name: wear, exact: true }).click();
    await page.evaluate(
      (look) =>
        window.__deepwonder.useGame.setState((s) => ({
          profiles: s.profiles.map((p) => ({ ...p, gear: { ...p.gear, look } })),
        })),
      { ...start, ...look },
    );
    for (const pose of poses) {
      await box.getByRole('button', { name: pose, exact: true }).click();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(1200);
      const picture = await box.locator('.model').first().screenshot();
      cells.push(await sharp(picture).resize(W, H, { fit: 'cover' }).toBuffer());
    }
  }
  await sharp({
    create: {
      width: W * COLUMNS,
      height: H * Math.ceil(cells.length / COLUMNS),
      channels: 3,
      background: '#fff',
    },
  })
    .composite(
      cells.map((input, i) => ({ input, left: (i % COLUMNS) * W, top: Math.floor(i / COLUMNS) * H })),
    )
    .webp({ quality: 82 })
    .toFile(`${out}/trial-${quality}.webp`);
  console.log(`trial-${quality}.webp`);
  await page.close();
}
await browser.close();
await new Promise((r) => server.httpServer.close(r));
