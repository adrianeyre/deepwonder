// Takes the screenshots for the README and docs/guides/screenshots.md, from the real game:
//   node scripts/docs-screens.mjs              all of them
//   node scripts/docs-screens.mjs boat reef    only these
import { mkdirSync, rmSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const OUT = 'docs/images';
const named = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
const cacheDir = `.cache/vite-screens-${process.pid}`;
const server = await createServer({
  server: { port: 0, hmr: false, watch: null },
  cacheDir,
  logLevel: 'error',
});
await server.listen();
const address = server.resolvedUrls.local[0];
const browser = await chromium.launch({
  args: [
    '--mute-audio',
    ...(process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : []),
  ],
});
const LAPTOP = { viewport: { width: 1280, height: 800 } };
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };

/** A Player called Coral, who has already found a few things. */
async function aboard(options = LAPTOP) {
  const page = await browser.newPage(options);
  page.setDefaultTimeout(180_000);
  await page.goto(address);
  await page.fill('#nick', 'Coral');
  await page.click('text=Go aboard');
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      settings: { ...s.settings, quality: 'high', narration: false, captions: false, airLimit: false },
      profiles: s.profiles.map((p) => ({
        ...p,
        points: 30,
        scanned: ['clownfish', 'octopus', 'green-turtle', 'manta-ray', 'giant-clam', 'seahorse', 'orca'],
        seen: ['green-turtle:breath', 'octopus:colour'],
        badges: ['first-scan', 'both-ways', 'first-quiz', 'first-clean-up', 'signaller'],
        fresh: [],
      })),
      notices: [],
      panel: null,
    })),
  );
  return page;
}
const save = async (page, name) => {
  await page.addStyleTag({ content: '.notices { display: none }' });
  await sharp(await page.screenshot())
    .webp({ quality: 86 })
    .toFile(`${OUT}/${name}.webp`);
  await page.close();
  console.log(name);
};
const panel =
  (name, arg = null, options) =>
  async () => {
    const page = await aboard(options);
    await page.evaluate(
      ([p, a]) => window.__deepwonder.useGame.setState({ panel: p, panelArg: a }),
      [name, arg],
    );
    await page.waitForTimeout(6000);
    return page;
  };
/**
 * A Dive with some of its animals in front of the camera, where they might have to be waited for otherwise. Each of them
 * is [Creature, how far away, how far to the side in radians, how far up in metres, which way it faces from the camera].
 */
const dive = (site, way, mission, cast, eye) => async () => {
  const page = await aboard();
  await page.evaluate(
    async ([site, way, mission, cast, eye]) => {
      const g = window.__deepwonder;
      const wait = (ms) => new Promise((r) => setTimeout(r, ms));
      const kinds = [...new Set(cast.map(([id]) => id))];
      // Each Dive has other animals, so dive again until all of these are there. A Mission brings the ones it asks for.
      for (let i = 0; i < 120; i++) {
        g.useGame.setState((s) => ({
          profiles: s.profiles.map((p) => ({ ...p, dives: i, mission })),
          plan: { ...s.plan, site, way, time: 'day', weather: 'calm', extra: null },
        }));
        g.startDive();
        if (kinds.every((id) => g.session.dive?.agents.some((x) => x.creature === id))) break;
      }
      const d = g.session.dive;
      const gone = kinds.filter((id) => !d.agents.some((x) => x.creature === id));
      if (gone.length) throw new Error(`Not on this Dive: ${gone.join(', ')}`);
      while (!(d.seconds > 1)) await wait(100);
      const { seabed } = await import('/src/sim/terrain.ts');
      const at = { x: d.body.pos.x, z: d.body.pos.z, yaw: d.body.yaw, up: 2, pitch: -0.05, ...eye };
      if (at.among) {
        // Looks for the view with the most coral in it, and nothing right in front.
        const all = d.env.pastures[at.among];
        let best = -1;
        for (const c of all.filter((_, i) => i % 3 === 0))
          for (let k = 0; k < 12; k++) {
            const yaw = (k * Math.PI) / 6;
            const [x, z] = [c.x + Math.sin(yaw) * 6, c.z + Math.cos(yaw) * 6];
            const floor = seabed(d.site.terrain, x, z);
            if (floor > -4 || floor < -12) continue;
            // Level ground in front, or the picture is only of a slope.
            const ahead = [6, 12, 18].map((m) =>
              seabed(d.site.terrain, x - Math.sin(yaw) * m, z - Math.cos(yaw) * m),
            );
            if (ahead.some((f) => Math.abs(f - floor) > 1)) continue;
            if (d.env.solids.some((o) => Math.hypot(o.pos.x - x, o.pos.z - z) < o.radius + 16)) continue;
            let n = 0;
            for (const o of all) {
              const [dx, dz] = [o.x - x, o.z - z];
              const far = Math.hypot(dx, dz);
              if (far < 3) n -= 20;
              else if (far < 18 && (-dx * Math.sin(yaw) - dz * Math.cos(yaw)) / far > 0.82) n++;
            }
            if (n > best) [best, at.x, at.z, at.yaw] = [n, x, z, yaw];
          }
      }
      const y = at.y ?? seabed(d.site.terrain, at.x, at.z) + at.up;
      const hold = () => {
        if (g.session.dive !== d) return;
        Object.assign(d.body.pos, { x: at.x, y, z: at.z });
        Object.assign(d.body, { yaw: at.yaw, pitch: at.pitch });
        const used = {};
        for (const [id, far, side, up, turn] of cast) {
          used[id] = (used[id] ?? 0) + 1;
          const a = d.agents.filter((x) => x.creature === id)[used[id] - 1];
          if (!a) continue;
          a.pos.x = at.x - Math.sin(at.yaw + side) * far;
          a.pos.z = at.z - Math.cos(at.yaw + side) * far;
          a.pos.y = y + up;
          if (turn !== undefined) a.yaw = at.yaw + turn;
        }
        requestAnimationFrame(hold);
      };
      hold();
      await wait(9000);
    },
    [site, way, mission, cast, eye],
  );
  return page;
};

const SHOTS = {
  title: async () => {
    const page = await browser.newPage(LAPTOP);
    await page.goto(address);
    await page.waitForTimeout(5000);
    return page;
  },
  boat: async () => {
    const page = await aboard();
    await page.waitForTimeout(6000);
    return page;
  },
  map: panel('map'),
  plan: panel('plan'),
  reef: dive(
    'reef',
    'scuba',
    'reef-shell-friends',
    [
      ['green-turtle', 4, -0.28, 0.5, 1.2],
      ['manta-ray', 11, 0.3, 2.6, 1.5],
      ['clownfish', 2, 0.25, -0.5],
      ['clownfish', 2.3, 0.12, -0.62],
      ['clownfish', 1.9, 0.05, -0.38],
    ],
    { among: 'coral', up: 1.8 },
  ),
  kelp: dive('kelp', 'scuba', 'kelp-up-for-air', [
    ['california-sea-lion', 4.5, 0.3, 0.6, 1.3],
    ['garibaldi', 1.8, -0.2, -0.1, 1.7],
    ['garibaldi', 2.6, -0.45, 0.3, 1.2],
    ['california-sheephead', 3.2, 0, -0.5, -1.4],
  ]),
  antarctic: dive('antarctic', 'scuba', 'antarctic-penguins', [
    ['emperor-penguin', 2.6, 0.28, 0.2, 1.1],
    ['emperor-penguin', 4.2, -0.05, 0.9, 1.3],
    ['adelie-penguin', 3, -0.4, 0.3, 1.5],
  ]),
  mangrove: dive('mangrove', 'scuba', 'mangrove-seagrass', [
    ['west-indian-manatee', 4, -0.2, 0.2, -1.2],
    ['grey-snapper', 2.2, 0.45, -0.3, -1.5],
    ['grey-snapper', 2.6, 0.3, 0.1, -1.5],
  ]),
  deep: dive('deep', 'submarine', 'deep-giant-squid', [['giant-squid', 6, 0.1, 0.2, 1.2]], { y: -200 }),
  cretaceous: dive('cretaceous', 'submarine', 'cretaceous-not-dinosaurs', [
    ['elasmosaur', 8, 0.3, 0.6, 1.2],
    ['mosasaur', 12, -0.3, -0.5, -1.2],
  ]),
  logbook: panel('logbook'),
  creature: panel('creature', 'green-turtle'),
  awards: panel('awards'),
  locker: panel('locker'),
  activities: panel('activities'),
  settings: panel('settings'),
  phone: panel('logbook', null, PHONE),
};
const failed = [];
for (const [name, take] of Object.entries(SHOTS)) {
  if (named.length && !named.includes(name)) continue;
  // The first visit can reload the page while the packages are being prepared, so each can try again.
  try {
    await save(await take().catch(take), name);
  } catch (e) {
    failed.push(name);
    console.error(`${name}: ${e.message.slice(0, 400)}`);
  }
}
await browser.close();
await server.close();
rmSync(cacheDir, { recursive: true, force: true });
process.exit(failed.length ? 1 : 0);
