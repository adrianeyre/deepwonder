// One sheet of pictures for each Dive Site, showing its Supporting Life in the game: every animal and thing that is
// there at that time and season, each seen close by in its real water, light and place.
//   node scripts/look-dive.mjs kelp arctic
//   node scripts/look-dive.mjs --time night --season summer --only sea-angel,arctic-tern arctic
// The sheets are saved in .cache/looks. They are not published.
import { mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { createServer } from 'vite';

const { values: want, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    time: { type: 'string', default: 'day' },
    season: { type: 'string', default: 'summer' },
    only: { type: 'string', default: '' },
    quality: { type: 'string', default: 'high' },
  },
});
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const life = readdirSync('content/life').flatMap((f) => read(`content/life/${f}`));
const only = want.only.split(',').filter(Boolean);
const server = await createServer({
  server: { port: 0, hmr: false, watch: null },
  cacheDir: `.cache/vite-look-dive-${process.pid}`,
  logLevel: 'error',
});
await server.listen();
const browser = await chromium.launch({
  args: ['--mute-audio', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
});
mkdirSync('.cache/looks', { recursive: true });
const W = 480;
const H = 320;
const ACROSS = 5;

async function open(site, turn = 0) {
  const page = await browser.newPage({ viewport: { width: 960, height: 640 } });
  page.on('console', (m) => m.type() === 'error' && console.error(m.text().slice(0, 400)));
  page.on('pageerror', (e) => console.error(String(e).slice(0, 400)));
  await page.addInitScript(() => performance.setResourceTimingBufferSize(9999));
  await page.goto(server.resolvedUrls.local[0], { timeout: 180_000 });
  await page.fill('#nick', 'Coral', { timeout: 180_000 });
  await page.click('text=Go aboard', { timeout: 180_000 });
  await page.evaluate(
    async ({ site, way, want, turn }) => {
      const g = window.__deepwonder;
      g.useGame.setState((s) => ({
        settings: {
          ...s.settings,
          quality: want.quality,
          narration: false,
          captions: false,
          airLimit: false,
          view: 'first',
        },
        profiles: s.profiles.map((x) => ({ ...x, points: 20000, dives: turn, mission: null })),
        panel: null,
        plan: { ...s.plan, site, way, time: want.time, season: want.season, weather: 'calm', extra: null },
      }));
      g.startDive();
      const fiber = performance
        .getEntriesByType('resource')
        .find((e) => /react-three_fiber\.js/.test(e.name));
      window.tools = {
        ...(await import('/src/sim/terrain.ts')),
        roots: (await import(fiber.name))._roots,
      };
    },
    { site: site.id, way: site.ways[0], want, turn },
  );
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 2, null, {
    timeout: 180_000,
  });
  await page.addStyleTag({
    content: '#root *:not(:has(canvas)):not(canvas) { visibility: hidden !important }',
  });
  return page;
}

for (const id of positionals) {
  const site = read(`content/sites/${id}.json`);
  const here = life.filter((l) => l.site === id && (!only.length || only.includes(l.id)));
  let page = await open(site).catch((e) => (console.error(String(e).slice(0, 200)), open(site)));
  // A Dive shows only some of the animals, so this finds the Dives on which each one is there.
  const turns = await page.evaluate(
    async ({ site, time, season, ids }) => {
      const { chooseCast } = await import('/src/game/cast.ts');
      const turns = {};
      for (let turn = 0; turn < 90 && ids.some((x) => !(x in turns)); turn++)
        for (const l of chooseCast(site, { time, season }, { turn, scanned: [], rareSights: turn % 3 === 2 })
          .life)
          turns[l.id] ??= turn;
      return turns;
    },
    { site: id, time: want.time, season: want.season, ids: here.map((l) => l.id) },
  );
  here.sort((a, b) => (turns[a.id] ?? 0) - (turns[b.id] ?? 0));
  let turn = 0;
  const parts = [];
  const absent = [];
  for (const l of here) {
    // Coming up for a bird or a floating plant can end the Dive, as it does for a Player.
    if (!(await page.evaluate(() => !!window.__deepwonder.session.dive))) {
      await page.close();
      page = await open(site, turn).catch(() => open(site, turn));
    }
    if (l.kind === 'animal' && (turns[l.id] ?? turn) !== turn) {
      turn = turns[l.id];
      await page.close();
      page = await open(site, turn).catch(() => open(site, turn));
    }
    const found = await page.evaluate((l) => {
      const { dive } = window.__deepwonder.session;
      const { seabed, roots } = window.tools;
      const scene = [...roots.values()].at(-1).store.getState().scene;
      const hands = scene.getObjectByName('own-body');
      if (hands) hands.visible = false;
      const agent = dive.life.find((a) => a.creature === l.id);
      let one = agent;
      let size = agent?.size ?? 0;
      if (!agent) {
        const places = scene.getObjectByName(l.id)?.userData.places ?? [];
        // The middle of the ones that are there, so that it is not at the edge of the site.
        const p = [...places].sort((a, b) => a.p.length() - b.p.length())[Math.floor(places.length / 3)];
        if (p) {
          size = p.s;
          one = {
            pos: { x: p.p.x, y: p.p.y + (l.up === 'surface' ? 0 : Math.min(2.5, size * 0.4)), z: p.p.z },
          };
        }
      }
      if (!one) return false;
      cancelAnimationFrame(window.following);
      let turn = 0.9;
      // The Submarine keeps clear of every animal, so its pilot zooms in.
      window.__deepwonder.session.controls.zoom = dive.isSub() && size < 2 ? 4 : 1;
      const follow = () => {
        if (window.__deepwonder.session.dive !== dive) return;
        // Never so far back that the water hides it.
        const far = Math.min(
          Math.max(dive.isSub() ? 4.3 + size / 2 : 0.42, size * (l.kind === 'thing' ? 1.9 : 1.45)),
          Math.max(2, dive.site.water.visibility * 0.7),
        );
        const t = (agent?.yaw ?? 0) + turn;
        const x = one.pos.x + Math.sin(t) * far;
        const z = one.pos.z + Math.cos(t) * far;
        const low = seabed(dive.site.terrain, x, z) + 0.75;
        const y = Math.max(low, one.pos.y + far * 0.28);
        window.eye = dive.body.pos.y;
        Object.assign(dive.body.pos, { x, y: one.pos.y > 0 ? y : Math.min(-0.8, y), z });
        // The Dive keeps a diver clear of the seabed, so it aims from where they really are.
        const eye = window.eye ?? y;
        dive.body.yaw = Math.atan2(x - one.pos.x, z - one.pos.z);
        dive.body.pitch = Math.atan2(one.pos.y - eye, far);
        for (const k of ['x', 'y', 'z']) if (dive.body.vel) dive.body.vel[k] = 0;
        dive.air = 1;
        window.following = requestAnimationFrame(follow);
      };
      follow();
      return true;
    }, l);
    if (!found) {
      absent.push(l.id);
      continue;
    }
    await page.waitForTimeout(1600);
    const label = Buffer.from(
      `<svg width="${W}" height="22"><rect width="100%" height="100%" fill="#000a"/><text x="6" y="16" font-size="14" fill="#fff" font-family="sans-serif">${l.id}</text></svg>`,
    );
    parts.push(
      await sharp(await page.screenshot())
        .resize(W, H)
        .composite([{ input: label, left: 0, top: 0 }])
        .toBuffer(),
    );
  }
  await page.close();
  const name = `.cache/looks/dive-${id}-${want.time}-${want.season}${only.length ? '-only' : ''}.webp`;
  if (parts.length)
    await sharp({
      create: {
        width: W * ACROSS,
        height: H * Math.ceil(parts.length / ACROSS),
        channels: 3,
        background: '#223',
      },
    })
      .composite(
        parts.map((input, i) => ({ input, left: (i % ACROSS) * W, top: Math.floor(i / ACROSS) * H })),
      )
      .webp({ quality: 85 })
      .toFile(name);
  console.log(`${name}: ${parts.length} shown${absent.length ? `. Not there: ${absent.join(', ')}` : ''}`);
}
await browser.close();
await server.close();
process.exit(0);
