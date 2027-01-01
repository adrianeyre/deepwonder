import type { Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { board, dive, expect, open, test } from './game';

type State = ReturnType<Window['__deepwonder']['useGame']['getState']>;
const state = <T>(page: Page, get: (s: State) => T) =>
  page.evaluate(`(${get.toString()})(window.__deepwonder.useGame.getState())`) as Promise<T>;
const settings = (page: Page, s: Partial<State['settings']>) =>
  page.evaluate(
    (s) => window.__deepwonder.useGame.setState((g) => ({ settings: { ...g.settings, ...s } })),
    s,
  );

/**
 * Waits for the marker to arrive at a button. It watches from inside the page, and only counts the moment of
 * arrival, so that a busy computer still has the marker's whole stay to press in.
 */
async function marked(page: Page, name: string | RegExp, exact = false) {
  const buttons = page.getByRole('button', { name, exact });
  await expect(buttons.first()).toBeVisible({ timeout: 60_000 });
  const handles = await buttons.elementHandles();
  await page.evaluate(async (list) => {
    const there = () => {
      const m = document.querySelector('.switch-box')?.getBoundingClientRect();
      return list.some((e) => {
        const r = (e as HTMLElement).getBoundingClientRect();
        return !!m && Math.abs(m.left + 5 - r.left) < 2 && Math.abs(m.top + 5 - r.top) < 2;
      });
    };
    const until = performance.now() + 60_000;
    let before = true;
    for (;;) {
      const now = there();
      if (now && !before) return;
      before = now;
      if (performance.now() > until) throw new Error('The marker never arrived');
      await new Promise((r) => requestAnimationFrame(r));
    }
  }, handles);
}

test('the whole core loop needs only one button', async ({ page }) => {
  test.setTimeout(300_000);
  await page.goto('./');
  await settings(page, { oneSwitch: true, switchSpeed: 1, scanTime: 0.5, quality: 'low' });
  const choose = async (name: string | RegExp, exact = false) => {
    await marked(page, name, exact);
    await page.keyboard.press('Space');
  };
  await choose('Go aboard');
  await choose('Plan a Dive');
  await choose('Dive', true);
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3, null, {
    timeout: 60_000,
  });
  await choose('Autopilot');
  await expect
    .poll(() => state(page, (s) => s.profiles[0].scanned.length), { timeout: 120_000 })
    .toBeGreaterThan(0);
  await choose('Back to the Boat');
  await choose('Try a Quiz');
  const quiz = page.locator('dialog[open] .quiz');
  while (await quiz.isVisible()) {
    // Any answer will do. A wrong one gives a hint, and the marker leaves it out from then on.
    if (!(await quiz.getByRole('button', { name: 'Next' }).isVisible())) {
      const first = quiz.locator('.options button:enabled').first();
      await choose((await first.innerText()).trim(), true);
    } else await choose('Next');
    await page.waitForTimeout(300);
  }
  await choose('Done');
  expect(await state(page, (s) => s.profiles[0].quizzes)).toBe(1);
  await choose('Logbook');
  await expect(page.getByRole('heading', { name: 'Logbook' })).toBeVisible();
});

test('the switch can be a tap, a chosen key or a button of an adaptive controller', async ({ page }) => {
  // The marker goes past every button of the Boat, 1.5 seconds on each, three times.
  test.setTimeout(300_000);
  await gamepad(page);
  await board(page, { oneSwitch: true, switchSpeed: 1.5, switchKey: 'F8' });
  const book = page.getByRole('heading', { name: 'Logbook' });
  for (const use of [
    () => page.keyboard.press('F8'),
    // A tap in an empty place, not on the button itself.
    () => page.mouse.click(500, 300),
    async () => {
      await hold(page, 5);
      await release(page, 5);
    },
  ]) {
    await marked(page, 'Logbook');
    await use();
    await expect(book).toBeVisible();
    await open(page, '');
    await expect(book).toHaveCount(0);
  }
});

test('one switch reaches every button of every page', async ({ page }) => {
  test.setTimeout(420_000);
  await board(page, {}, 3000);
  await settings(page, { oneSwitch: true, switchSpeed: 0.03 });
  for (const p of 'settings grownups credits sources map plan missions logbook size awards locker photos activities'.split(
    ' ',
  )) {
    await open(page, p);
    await expect(page.locator('dialog[open] h2').first()).toBeVisible();
    const missed = await page.evaluate(async () => {
      const d = document.querySelector('dialog[open]')!;
      const want = new Set(
        [...d.querySelectorAll<HTMLElement>('button:enabled, a[href], summary, input[type=range]')].filter(
          (e) => e.checkVisibility(),
        ),
      );
      // The page of sources has more than 1,000 links, and a slow frame can skip one until the next time round.
      const until = performance.now() + 240_000;
      while (want.size && performance.now() < until) {
        await new Promise((r) => requestAnimationFrame(r));
        const m = document.querySelector('.switch-box')?.getBoundingClientRect();
        if (!m) continue;
        for (const e of want) {
          // The buttons of the voice go away when it stops.
          if (!e.isConnected) want.delete(e);
          const r = e.getBoundingClientRect();
          if (Math.abs(m.left + 5 - r.left) < 2 && Math.abs(m.top + 5 - r.top) < 2) want.delete(e);
        }
      }
      return [...want].map((e) => e.textContent!.slice(0, 40));
    });
    expect.soft(missed, p).toEqual([]);
  }
});

/** A pretend gamepad with the standard layout. Browsers have no way to plug in a real one. */
async function gamepad(page: Page, id = 'Xbox Wireless Controller (Vendor: 045e)') {
  await page.addInitScript((id) => {
    const pad = {
      id,
      index: 0,
      connected: true,
      mapping: 'standard',
      timestamp: 0,
      axes: [0, 0, 0, 0],
      buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })),
    };
    Object.assign(window, { __pad: pad });
    navigator.getGamepads = () => (pad.connected ? [pad as unknown as Gamepad] : []);
  }, id);
}
interface Pad {
  connected: boolean;
  axes: number[];
  buttons: { pressed: boolean; value: number }[];
}
const setButton = (page: Page, i: number, on: boolean) =>
  page.evaluate(
    async ([i, on]) => {
      const b = (window as unknown as { __pad: Pad }).__pad.buttons[i as number];
      b.pressed = on as boolean;
      b.value = on ? 1 : 0;
      // Long enough for the game to look at it.
      for (let n = 0; n < 4; n++) await new Promise((r) => requestAnimationFrame(r));
    },
    [i, on] as const,
  );
const hold = (page: Page, i: number) => setButton(page, i, true);
const release = (page: Page, i: number) => setButton(page, i, false);
const tapPad = async (page: Page, i: number) => {
  await hold(page, i);
  await release(page, i);
};
const [A, B, RB, MENU, DOWN] = [0, 1, 5, 9, 13];

test('a gamepad goes through the menus and a Dive', async ({ page }) => {
  await gamepad(page);
  await page.goto('./');
  await settings(page, { quality: 'low' });
  const move = async (name: string | RegExp, exact = false) => {
    const to = page.getByRole('button', { name, exact }).first();
    for (let i = 0; i < 60 && !(await to.evaluate((b) => b === document.activeElement)); i++)
      await tapPad(page, DOWN);
    await expect(to).toBeFocused();
    await tapPad(page, A);
  };
  await expect(page.getByText('A chooses, B goes back')).toBeVisible();
  await move('Go aboard');
  await move('Plan a Dive');
  await move('Dive', true);
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3, null, {
    timeout: 60_000,
  });

  // The left stick swims.
  const at = () => page.evaluate(() => ({ ...window.__deepwonder.session.dive!.body.pos }));
  const from = await at();
  await page.evaluate(() => ((window as unknown as { __pad: Pad }).__pad.axes[1] = -1));
  await expect
    .poll(async () => Math.hypot((await at()).x - from.x, (await at()).z - from.z), { timeout: 30_000 })
    .toBeGreaterThan(1);
  await page.evaluate(() => ((window as unknown as { __pad: Pad }).__pad.axes[1] = 0));

  // B closes the settings. That same press must not also end the Dive.
  await tapPad(page, MENU);
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible();
  await hold(page, B);
  await expect(page.locator('dialog[open]')).toHaveCount(0);
  await page.waitForTimeout(300);
  await release(page, B);
  expect(await page.evaluate(() => window.__deepwonder.session.dive!.returning)).toBe(false);

  // Hand signals open a menu, which the arrow buttons and A can use.
  await tapPad(page, RB);
  await expect(page.locator('.signal-menu button').first()).toBeFocused();
  await tapPad(page, A);
  await expect(page.locator('.signal-menu')).toHaveCount(0);
  await expect.poll(() => state(page, (s) => s.profiles[0].signals.length)).toBe(1);

  await tapPad(page, B);
  await expect.poll(() => state(page, (s) => s.screen), { timeout: 60_000 }).toBe('boat');
});

test('gamepad buttons can be changed, and the prompts follow the gamepad', async ({ page }) => {
  await gamepad(page, 'DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)');
  await board(page);
  await open(page, 'settings');
  await page.getByText('Change gamepad buttons').click();
  await expect(page.getByRole('button', { name: 'Sonar: □' })).toBeVisible();
  await page.getByRole('button', { name: 'Sonar: □' }).click();
  // Nobody can press the next button in the same instant.
  await page.waitForTimeout(200);
  // Circle also means "back". While the page waits for a button, it must not close the page.
  await tapPad(page, B);
  await expect(page.getByRole('button', { name: 'Sonar: ○' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Back to the Boat: □' })).toBeVisible();
  // Options always opens the settings, so no action can take it.
  await page.getByRole('button', { name: 'Sonar: ○' }).click();
  await page.waitForTimeout(200);
  await tapPad(page, MENU);
  expect((await state(page, (s) => s.settings.pad)).sonar).toBe(1);
  await open(page, '');
  await dive(page, { site: 'reef', way: 'scuba' });
  await expect(page.locator('.tools button', { hasText: 'Sonar' }).locator('kbd')).toHaveText('○');
  await tapPad(page, B);
  await expect(page.locator('.sonar')).toBeVisible();

  // Unplugged: the Dive waits, says why, and shows keys again.
  await page.evaluate(() => {
    (window as unknown as { __pad: Pad }).__pad.connected = false;
    window.dispatchEvent(new Event('gamepaddisconnected'));
  });
  await expect(page.getByText('The gamepad was unplugged').first()).toBeVisible();
  expect(await page.evaluate(() => window.__deepwonder.session.paused)).toBe(true);
  await open(page, '');
  await expect(page.locator('.tools button', { hasText: 'Sonar' }).locator('kbd')).toHaveText('Q');
});

test('grown-ups can answer their question without a keyboard', async ({ page }) => {
  await board(page, { oneSwitch: false });
  await open(page, 'grownups');
  await expect(page.getByRole('group', { name: 'Numbers' })).toHaveCount(0);
  await settings(page, { oneSwitch: true, switchSpeed: 1 });
  const [a, b] = (await page.locator('label[for=gate]').innerText()).match(/\d+/g)!.map(Number);
  for (const n of String(a * b)) {
    await marked(page, n, true);
    await page.keyboard.press('Space');
    await page.waitForTimeout(260);
  }
  await expect(page.locator('#gate')).toHaveValue(String(a * b));
});

test('the practice pool opens from the first screen, and shows how each way of playing works', async ({
  page,
}) => {
  await page.goto('./');
  await settings(page, { quality: 'low' });
  await page.getByRole('button', { name: 'Practice pool' }).click();
  const pool = page.getByRole('region', { name: 'Practice pool' });
  await expect(pool).toBeVisible({ timeout: 60_000 });
  for (const [name, says] of [
    ['Keyboard', 'W, A, S and D swim'],
    ['Mouse', 'Click a place'],
    ['Touch', 'Move the left circle'],
    ['Tap to swim', 'Tap a place'],
    ['Gamepad', 'The left stick swims'],
    ['One switch', 'one press chooses'],
  ]) {
    await pool.getByRole('button', { name }).click();
    await expect(pool).toContainText(says);
  }
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3);
  // The camera works, even with no Player to keep the picture for.
  await page.keyboard.press('p');
  await expect(page.locator('.photo-note')).toBeVisible();
  await pool.getByRole('button', { name: 'Submarine' }).click();
  await expect(page.getByRole('button', { name: 'Launch robot' })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'Back to the Boat' }).click();
  await expect(page.getByLabel('What shall we call you?')).toBeVisible({ timeout: 60_000 });
});

test('nothing in the practice pool changes any progress', async ({ page }) => {
  await board(page, { scanTime: 0.5 });
  // A Mission at the reef must not follow the Player into the pool.
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, mission: 'reef-first-dive' })),
    })),
  );
  const photos = () =>
    page.evaluate(
      () =>
        new Promise<number>((done) => {
          const r = indexedDB.open('deepwonder');
          r.onerror = () => done(0);
          r.onsuccess = () => {
            const names = [...r.result.objectStoreNames];
            if (!names.length) return done(0);
            const q = r.result.transaction(names).objectStore(names[0]).count();
            q.onsuccess = () => {
              r.result.close();
              done(q.result);
            };
          };
        }),
    );
  const before = await state(page, (s) => JSON.stringify(s.profiles));
  await page.getByRole('button', { name: 'Practice pool' }).click();
  await expect(page.getByRole('region', { name: 'Practice pool' })).toBeVisible({ timeout: 60_000 });
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3);
  await expect(page.locator('.hud-goals')).toHaveCount(0);
  await page.keyboard.press('p');
  await expect(page.locator('.photo-note')).toBeVisible();
  await page.keyboard.press('q');
  await page.keyboard.press('g');
  await page.locator('.signal-menu button').first().click();
  await page.keyboard.press('o');
  await expect
    .poll(() => page.evaluate(() => window.__deepwonder.session.dive!.scannedNow.length), { timeout: 80_000 })
    .toBeGreaterThan(0);
  await page.getByRole('button', { name: 'Back to the Boat' }).click();
  await expect.poll(() => state(page, (s) => s.screen), { timeout: 60_000 }).toBe('boat');
  expect(await state(page, (s) => JSON.stringify(s.profiles))).toBe(before);
  expect(await photos()).toBe(0);
});

test.describe('the sound of quiet mode', () => {
  // The site allows no scripts but its own, and this test adds one that listens.
  test.use({ bypassCSP: true });
  test('quiet mode is much softer, and nothing in it starts suddenly', async ({ page }) => {
    test.slow();
    // Listens to everything that would come out of the speakers. This runs beside the sound itself, because anything that
    // runs in the page misses pieces on a busy computer, and a missing piece looks like a sudden start.
    await page.addInitScript(() => {
      const ear = URL.createObjectURL(
        new Blob(
          [
            `registerProcessor('ear', class extends AudioWorkletProcessor {
            peak = 0;
            parts = 0;
            process([input]) {
              for (const v of input[0] ?? []) this.peak = Math.max(this.peak, Math.abs(v));
              if (++this.parts === 4) {
                this.port.postMessage(this.peak);
                this.peak = this.parts = 0;
              }
              return true;
            }
          });`,
          ],
          { type: 'text/javascript' },
        ),
      );
      const heard: number[] = [];
      Object.assign(window, { __heard: heard, __playing: 0, __fades: [] });
      // oxlint-disable-next-line typescript/unbound-method -- It is called with its node below.
      const start = AudioBufferSourceNode.prototype.start as (...a: unknown[]) => void;
      AudioBufferSourceNode.prototype.start = function (this: AudioBufferSourceNode, ...a: unknown[]) {
        const count = window as unknown as { __playing: number };
        // The sea goes round for ever. Recordings end.
        if (!this.loop) {
          count.__playing++;
          this.addEventListener('ended', () => count.__playing--);
        }
        start.apply(this, a);
      };
      // How long each sound takes to fade in from nothing.
      const silent = new WeakMap<AudioParam, number>();
      // oxlint-disable-next-line typescript/unbound-method -- They are called with their value below.
      const { setValueAtTime, linearRampToValueAtTime } = AudioParam.prototype;
      AudioParam.prototype.setValueAtTime = function (value, at) {
        if (value === 0) silent.set(this, at);
        return setValueAtTime.call(this, value, at);
      };
      AudioParam.prototype.linearRampToValueAtTime = function (value, at) {
        const from = silent.get(this);
        if (from !== undefined && value > 0)
          (window as unknown as { __fades: number[] }).__fades.push(at - from);
        silent.delete(this);
        return linearRampToValueAtTime.call(this, value, at);
      };
      // oxlint-disable-next-line typescript/unbound-method -- It is called with its node below.
      const connect = AudioNode.prototype.connect as (...a: unknown[]) => unknown;
      AudioNode.prototype.connect = function (this: AudioNode, ...a: unknown[]) {
        const { context } = this;
        if (a[0] instanceof AudioDestinationNode && context instanceof AudioContext)
          void context.audioWorklet.addModule(ear).then(() => {
            const node = new AudioWorkletNode(context, 'ear');
            node.port.onmessage = (e: MessageEvent<number>) => heard.push(e.data);
            connect.call(this, node);
            connect.call(node, a[0]);
          });
        return connect.apply(this, a);
      } as typeof AudioNode.prototype.connect;
    });
    await board(page, { music: 0, narration: false });
    /** Forgets what was heard and waits for more. On a busy computer, sound falls behind the clock on the wall. */
    const hear = async (seconds: number) => {
      await page.evaluate(() => ((window as unknown as { __heard: unknown[] }).__heard.length = 0));
      await page.waitForFunction(
        (pieces) => (window as unknown as { __heard: unknown[] }).__heard.length >= pieces,
        seconds * 90,
        { timeout: 60_000 },
      );
    };
    const listen = async () => {
      // A recording that is still playing would hide how the next one starts.
      await page.waitForFunction(() => !(window as unknown as { __playing: number }).__playing, null, {
        timeout: 90_000,
      });
      // Changes of volume are gradual, so the last one has to finish too.
      await hear(1.5);
      // The button for one Creature's own recording, and then the sounds of the menus.
      await page
        .getByRole('button', { name: /^Hear it/ })
        .first()
        .click();
      await hear(2.5);
      return page.evaluate(() => {
        const w = window as unknown as { __heard: number[]; __fades: number[] };
        return { peak: Math.max(...w.__heard), fastest: Math.min(...w.__fades.splice(0)) };
      });
    };
    await page.evaluate(() =>
      window.__deepwonder.useGame.setState((s) => ({
        profiles: s.profiles.map((p) => ({ ...p, scanned: ['bottlenose-dolphin', 'humpback-whale'] })),
      })),
    );
    await open(page, 'creature', 'humpback-whale');
    // The first time, the recording has to be fetched, which may take longer than this listens.
    await listen();
    const loud = await listen();
    await settings(page, { quiet: true });
    const quiet = await listen();
    expect(loud.peak).toBeGreaterThan(0.02);
    // Still there, so nothing is lost, but far softer.
    expect(quiet.peak).toBeGreaterThan(0.004);
    expect(quiet.peak).toBeLessThan(loud.peak * 0.6);
    expect(loud.fastest).toBeLessThan(0.1);
    expect(quiet.fastest).toBeGreaterThan(0.149);
  });
});

test('quiet mode starts on the first screen and works with Calm Mode and narration', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('switch', { name: 'Quiet mode' }).click();
  await page.getByRole('switch', { name: 'Calm Mode' }).click();
  await page.getByLabel('What shall we call you?').fill('Coral');
  await page.getByRole('button', { name: 'Go aboard' }).click();
  // The Captain still speaks, with a caption.
  await expect(page.locator('.captions')).toContainText('Captain');
  const s = await state(page, (g) => g.settings);
  expect([s.quiet, s.calm, s.narration, s.captions]).toEqual([true, true, true, true]);
});

test('pictures stand beside the key words all through the core loop', async ({ page }) => {
  await page.goto('./');
  const pictures = (where: string) => page.locator(`${where} img.symbol`);
  await expect(pictures('body')).toHaveCount(0);
  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByRole('switch', { name: 'Symbols beside words' }).click();
  await open(page, '');
  await expect(pictures('.title form')).toHaveCount(1);
  await board(page, { symbols: true, scanTime: 0.5 });
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({
        ...p,
        scanned: ['clownfish', 'octopus'],
        mission: 'reef-first-dive',
      })),
    })),
  );
  await expect(pictures('.goals')).toHaveCount(2);
  await expect(pictures('.deck')).toHaveCount(7);
  await open(page, 'missions');
  await expect(pictures('.missions').first()).toBeVisible();
  await open(page, 'plan', 'reef');
  await expect(pictures('.ways').first()).toBeVisible();
  expect(await pictures('.ways').count()).toBeGreaterThanOrEqual(2);
  await open(page, 'creature', 'clownfish');
  expect(await pictures('.creature dl').count()).toBeGreaterThanOrEqual(3);
  await open(page, 'quiz');
  await expect(pictures('.quiz').first()).toBeVisible();
  await open(page, 'awards');
  // The picture beside a word stays small, and does not take the size of a Badge.
  const state = await pictures('.badges .state').first().boundingBox();
  expect(state!.width).toBeLessThan(50);
  await open(page, '');
  await dive(page, { site: 'reef', way: 'scuba' });
  await expect(pictures('.gauges')).toHaveCount(2);
  await expect(pictures('.hud-goals')).toHaveCount(2);
  // The gauges are taller with pictures, and the goals still start below them.
  const [gauges, goals] = await Promise.all(
    ['.gauges', '.hud-goals'].map((s) => page.locator(s).boundingBox()),
  );
  expect(goals!.y).toBeGreaterThanOrEqual(gauges!.y + gauges!.height);
  for (const b of await page.locator('.tools button').all())
    await expect(b.locator('img.symbol')).toHaveCount(1);
  // Every picture is really there.
  const broken = await page.evaluate(
    () =>
      [...document.querySelectorAll<HTMLImageElement>('img.symbol')].filter(
        (i) => i.complete && !i.naturalWidth,
      ).length,
  );
  expect(broken).toBe(0);
});

test('a new language keeps all progress, and only its own voice is downloaded', async ({ page }) => {
  const asked: string[] = [];
  // No language but English is finished, so a stand-in answers for the French voice.
  await page.route('**/audio/fr/**', (r) =>
    r.fulfill(r.request().url().endsWith('.json') ? { json: {} } : { body: 'x' }),
  );
  await board(page, {}, 40);
  await page.waitForTimeout(500);
  const before = await state(page, (s) => JSON.stringify(s.profiles));
  page.on('request', (r) => {
    const f = /audio\/(\w\w)\//.exec(r.url());
    if (f) asked.push(f[1]);
  });
  await settings(page, { language: 'fr' });
  await expect.poll(() => asked.length).toBeGreaterThan(0);
  await dive(page, { site: 'reef', way: 'scuba' });
  // Also in the middle of a Dive, and back again.
  const at = await page.evaluate(() => window.__deepwonder.session.dive!.seconds);
  expect([...new Set(asked)]).toEqual(['fr']);
  asked.length = 0;
  await settings(page, { language: 'en' });
  await expect.poll(() => asked.length).toBeGreaterThan(0);
  expect([...new Set(asked)]).toEqual(['en']);
  expect(await page.evaluate(() => window.__deepwonder.session.dive!.seconds)).toBeGreaterThanOrEqual(at);
  const scanned = JSON.parse(before) as { points: number }[];
  expect(await state(page, (s) => s.profiles[0].points)).toBe(scanned[0].points);
});

test('the voice kept for offline play is only the chosen one', async ({ page }) => {
  await board(page);
  const kept = () =>
    page.evaluate(async () => {
      const files: string[] = [];
      for (const n of await caches.keys())
        for (const r of await (await caches.open(n)).keys()) if (r.url.includes('/audio/')) files.push(r.url);
      return files.map((f) => f.replace(/.*\/audio\//, '')).sort();
    });
  await expect.poll(async () => (await kept()).length, { timeout: 60_000 }).toBe(6);
  expect((await kept()).every((f) => f.startsWith('en/'))).toBe(true);
});

test('on a phone, the Logbook and games have large words and buttons', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await board(page, { motion: 'reduce' }, 300);
  await expect(page.getByText('Dives and Encounters need a bigger screen')).toBeVisible();
  const small = () =>
    page.evaluate(() => {
      const root = document.querySelector('dialog[open]') ?? document.body;
      const out: string[] = [];
      for (const e of root.querySelectorAll<HTMLElement>('button, summary, input, a.btn')) {
        const r = e.getBoundingClientRect();
        // The footer's links are for Grown-ups, and glossary words sit inside sentences.
        if (!r.width || e.closest('.site-footer, .visually-hidden') || e.matches('.word')) continue;
        if (r.height < 43.5 || r.width < 43.5)
          out.push(
            `${Math.round(r.width)}×${Math.round(r.height)} ${e.className} ${e.textContent!.slice(0, 30)}`,
          );
      }
      for (const e of root.querySelectorAll<HTMLElement>('p, li, span, small, b, button')) {
        const text = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent!.trim());
        if (!text || !e.getClientRects().length || e.closest('.visually-hidden, .site-footer, svg')) continue;
        const px = parseFloat(getComputedStyle(e).fontSize);
        if (px < 14) out.push(`${px}px ${e.textContent!.slice(0, 30)}`);
      }
      return out;
    });
  expect.soft(await small(), 'boat').toEqual([]);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, scanned: ['clownfish', 'octopus', 'green-turtle'] })),
    })),
  );
  const pages = [['logbook'], ['creature', 'octopus'], ['quiz'], ['size'], ['activities']];
  // One game of each kind: sorting, guessing, a puzzle, drawing and a story.
  for (const f of ['F83', 'F153', 'F155', 'F69', 'F82', 'F84']) pages.push(['activity', f]);
  for (const [p, arg] of pages) {
    await open(page, p, arg);
    await expect(page.locator('dialog[open] h2').first()).toBeVisible();
    await page.waitForTimeout(400);
    expect.soft(await small(), `${p} ${arg ?? ''}`).toEqual([]);
    expect
      .soft(await page.evaluate(() => document.documentElement.scrollWidth), `${p} is too wide`)
      .toBeLessThanOrEqual(360);
  }
});

test('progress from another device opens on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto('./');
  const backup = {
    app: 'deepwonder',
    v: 1,
    profile: { id: 'x', name: 'Marlin', created: 1, scanned: ['clownfish'], points: 12 },
  };
  await expect(page.getByRole('button', { name: /backup/i })).toBeVisible();
  await page
    .locator('input[type=file]')
    .first()
    .setInputFiles({
      name: 'marlin.json',
      mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify(backup)),
    });
  await page.getByRole('button', { name: 'Marlin' }).click();
  await page.locator('.phone-note').getByRole('button', { name: 'Logbook' }).click();
  await expect(page.getByRole('button', { name: 'Clownfish' })).toBeVisible();
});

test('a Dive Site opens in a headset, and leaving it returns to the same place', async ({ page }) => {
  // A pretend Quest 3, from the emulator that its maker publishes for testing.
  await page.addInitScript({
    content: `${readFileSync('node_modules/iwer/build/iwer.min.js', 'utf8')}
      window.__headset = new IWER.XRDevice(IWER.metaQuest3);
      window.__headset.installRuntime({ forceInstall: true });`,
  });
  await board(page);
  await open(page, 'activity', 'F195');
  const box = page.locator('dialog[open]');
  // The advice comes before the button.
  for (const maker of ['Meta', 'PlayStation', 'Apple']) await expect(box).toContainText(maker);
  await box.getByRole('button', { name: 'Move forwards' }).click();
  await box.getByRole('switch', { name: 'Hop forwards' }).click();
  await box.getByRole('button', { name: '2 metres' }).click();
  await box.getByRole('switch', { name: 'Turn with the stick' }).click();
  // While the pretend headset is on, it moves the picture out of the page to a place of its own.
  const where = () => page.locator('[data-spot]').getAttribute('data-spot');
  const start = await where();
  await box.getByRole('button', { name: 'Start in the headset' }).click();
  interface Headset {
    activeSession?: { end: () => Promise<void> };
    controllers: Record<
      'left' | 'right',
      {
        updateButtonValue: (b: string, v: number) => void;
        updateAxes: (a: string, x: number, y: number) => void;
      }
    >;
  }
  const headset = <T>(f: (h: Headset) => T) =>
    page.evaluate(`(${f.toString()})(window.__headset)`) as Promise<T>;
  await expect.poll(() => headset((h) => !!h.activeSession)).toBe(true);
  await page.waitForTimeout(500);
  // The trigger hops 2 metres, and the stick turns by one step.
  await headset((h) => h.controllers.right.updateButtonValue('trigger', 1));
  await page.waitForTimeout(200);
  await headset((h) => h.controllers.right.updateButtonValue('trigger', 0));
  await expect.poll(where).not.toBe(start);
  const hopped = (await where())!.split(' ').map(Number);
  const began = start!.split(' ').map(Number);
  expect(Math.hypot(hopped[0] - began[0], hopped[1] - began[1])).toBeCloseTo(2, 1);
  await page.waitForTimeout(500);
  await headset((h) => h.controllers.right.updateAxes('thumbstick', 1, 0));
  await expect
    .poll(async () => Number((await where())!.split(' ')[2]))
    .toBeCloseTo(began[2] - Math.PI / 6, 2);
  await headset((h) => h.controllers.right.updateAxes('thumbstick', 0, 0));
  const last = await where();
  await headset((h) => void h.activeSession!.end());
  await expect(box.getByText('you are still in the same place')).toBeVisible();
  expect(await where()).toBe(last);
  // The comfort settings are remembered.
  await open(page, '');
  await open(page, 'activity', 'F195');
  await expect(box.getByRole('switch', { name: 'Hop forwards' })).toHaveAttribute('aria-checked', 'true');
});
