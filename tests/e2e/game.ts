import { test as base, expect, type Page } from '@playwright/test';
import type { useGame as Store } from '../../src/game/store';
import type { session as Session } from '../../src/game/session';

interface Inside {
  useGame: typeof Store;
  session: typeof Session;
  startCourse: (activity: string, course: string) => void;
  startDive: () => void;
  recordScan: (creature: string, way: 'scuba' | 'submarine') => void;
}
declare global {
  interface Window {
    __deepwonder: Inside;
    __following?: boolean;
  }
}
type Settings = Partial<ReturnType<typeof Store.getState>['settings']>;
type Plan = Partial<ReturnType<typeof Store.getState>['plan']>;

/** Messages that browsers print about themselves, not about the game. */
const HARMLESS =
  /WebGL-|GPU stall|GL Driver Message|swiftshader|software WebGL|AudioContext|THREE\.Clock|WEBGL_debug_renderer_info|Ignoring unsupported entryTypes|was preloaded|InvalidStateError: Navigated away from page/i;

/**
 * A machine in CI has no graphics card, and needs a second or more to draw each picture of the sea. These tests are about
 * what happens and not about how it looks, so there the page draws only now and then, while the game runs at full speed.
 * Anything drawn outside the game's own loop, such as a photo, is always drawn.
 */
function drawSeldom(every: number) {
  const next = window.requestAnimationFrame.bind(window);
  let [inside, paint, last, frame] = [false, true, -Infinity, -1];
  window.requestAnimationFrame = (step) =>
    next((t) => {
      if (t !== frame) {
        frame = t;
        paint = performance.now() - last > every;
        if (paint) last = performance.now();
      }
      inside = true;
      try {
        step(t);
      } finally {
        inside = false;
      }
    });
  const gl = WebGL2RenderingContext.prototype as unknown as Record<string, (...a: unknown[]) => void>;
  for (const name of [
    'clear',
    'drawArrays',
    'drawElements',
    'drawArraysInstanced',
    'drawElementsInstanced',
  ]) {
    const draw = gl[name];
    gl[name] = function (...a) {
      if (paint || !inside) draw.apply(this, a);
    };
  }
  Object.defineProperty(window, 'devicePixelRatio', { get: () => 0.25 });
}

/** Gives the page its full number of pixels, for a test about how sharp a picture is. Call it before the page opens. */
export const allPixels = (page: Page) =>
  page.addInitScript(() => Object.defineProperty(window, 'devicePixelRatio', { get: () => 1 }));

export const test = base.extend<{ problems: string[] }>({
  context: async ({ context }, run) => {
    if (process.env.CI) await context.addInitScript(drawSeldom, 4000);
    await run(context);
  },
  /** Every test fails on an error in the page, and on any request that leaves the site. */
  problems: [
    async ({ page, baseURL }, use) => {
      const problems: string[] = [];
      page.on('pageerror', (e) => problems.push(`error: ${e.message}`));
      page.on('console', (m) => {
        if (m.type() !== 'error' || HARMLESS.test(m.text())) return;
        // Recorded with its address by the response check below.
        if (/Failed to load resource/.test(m.text())) return;
        problems.push(`console: ${m.text()}`);
      });
      page.on('response', (r) => {
        if (r.status() >= 400) problems.push(`${r.status()}: ${r.url()}`);
      });
      page.on('request', (r) => {
        if (/^https?:/.test(r.url()) && !r.url().startsWith(baseURL!))
          problems.push(`request to another site: ${r.url()}`);
      });
      await use(problems);
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

/** Makes a new Player with a name. The simplest graphics keep the tests quick without a graphics card. */
export async function board(page: Page, settings: Settings = {}, points = 0) {
  await page.goto('./');
  await page.getByLabel('What shall we call you?').fill('Coral');
  await page.getByRole('button', { name: 'Go aboard' }).click();
  await expect(page.getByRole('button', { name: 'World map' })).toBeVisible();
  await page.evaluate(
    ({ settings, points }) =>
      window.__deepwonder.useGame.setState((s) => ({
        settings: { ...s.settings, quality: 'low', ...settings },
        profiles: s.profiles.map((p) => ({ ...p, points: p.points + points })),
      })),
    { settings, points },
  );
}
/** Chooses a Mission. Its animals are there on every Dive, and the others take turns (ADR 0025). */
export const take = (page: Page, mission: string) =>
  page.evaluate(
    (mission) =>
      window.__deepwonder.useGame.setState((s) => ({
        profiles: s.profiles.map((p) => ({ ...p, mission })),
      })),
    mission,
  );
export async function dive(page: Page, plan: Plan) {
  await page.evaluate((plan) => {
    const g = window.__deepwonder;
    g.useGame.setState((s) => ({ plan: { ...s.plan, extra: null, ...plan } }));
    g.startDive();
  }, plan);
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3, null, {
    timeout: 60_000,
  });
}
export const open = (page: Page, panel: string, arg?: string) =>
  page.evaluate(([p, a]) => window.__deepwonder.useGame.setState({ panel: p, panelArg: a ?? null }), [
    panel,
    arg,
  ] as const);
/** Reloads the page. Files that were still loading are cancelled, and WebKit and Firefox report each one as an error. */
export async function reload(page: Page, problems: string[]) {
  const before = problems.length;
  await page.reload();
  const during = problems.splice(before);
  problems.push(...during.filter((p) => !/Couldn't load texture blob:|Error in input stream/.test(p)));
}
/** Puts the diver just in front of a Creature and faces it, and stays there. */
export const follow = (page: Page, creature: string) =>
  page.evaluate((id) => {
    const d = window.__deepwonder.session.dive!;
    window.__following = true;
    const stay = () => {
      if (!window.__following || window.__deepwonder.session.dive !== d) return;
      const a = d.agents.find((x) => x.creature === id)!;
      const back = 1.5 + a.size;
      d.body.pos.x = a.pos.x;
      d.body.pos.z = a.pos.z + back;
      d.body.pos.y = a.pos.y;
      d.body.yaw = 0;
      d.body.pitch = 0;
      requestAnimationFrame(stay);
    };
    stay();
  }, creature);
export const letGo = (page: Page) => page.evaluate(() => (window.__following = false));
