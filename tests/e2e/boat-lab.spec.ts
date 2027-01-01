import type { Page } from '@playwright/test';
import F32 from '../../content/activities/F32.json' with { type: 'json' };
import F33 from '../../content/activities/F33.json' with { type: 'json' };
import F35 from '../../content/activities/F35.json' with { type: 'json' };
import F36 from '../../content/activities/F36.json' with { type: 'json' };
import F80 from '../../content/activities/F80.json' with { type: 'json' };
import F82 from '../../content/activities/F82.json' with { type: 'json' };
import type { Profile } from '../../src/game/save';
import { waiting } from '../../scripts/release-content.mjs';
import { board, expect, open, test } from './game';

/** The Captain's questions in this build. One about a Creature that nobody has checked yet waits with it. */
const asked = F80.all.filter((q) => !('creature' in q) || !waiting().includes(q.creature!));

/** Release 1.1, Boat Lab. Each test plays one activity as its acceptance criteria describe. */
const start = async (page: Page, id: string, profile: Partial<Profile> = {}) => {
  await board(page, { narration: false, motion: 'reduce' });
  await page.evaluate(
    (more) =>
      window.__deepwonder.useGame.setState((s) => ({ profiles: s.profiles.map((p) => ({ ...p, ...more })) })),
    profile,
  );
  await open(page, 'activity', id);
  return page.locator('dialog[open]');
};
const profile = (page: Page) => page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0]);
const finished = (page: Page, id: string) =>
  expect.poll(async () => (await profile(page)).activities).toContain(id);
/** Presses a button with the keyboard only. */
const key = async (page: Page, name: string | RegExp, exact = true) => {
  const b = page.locator('dialog[open]').getByRole('button', { name, exact }).first();
  await b.focus();
  await page.keyboard.press('Enter');
};
/** Keeps the page that would be printed, and leaves out the browser's own window. */
const catchPrint = (page: Page) =>
  page.evaluate(() => {
    window.print = () => {
      const sheet = document.querySelector('.print-root')!.cloneNode(true) as HTMLElement;
      setTimeout(() => {
        document.querySelector('.print-root')?.remove();
        document.body.classList.add('printing');
        document.body.append(sheet);
      }, 400);
    };
  });
const pages = (pdf: Buffer) => pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length;

test('F32: a food web is linked by keyboard, a wrong link gives a hint, and removing one shows the change', async ({
  page,
}) => {
  const box = await start(page, 'F32');
  const web = F32.webs[0];
  const name = (id: string) =>
    ({ 'sea-otter': 'Sea otter', 'california-sheephead': 'California sheephead' })[id] ??
    { 'leopard-shark': 'Leopard shark', 'purple-sea-urchin': 'Purple sea urchin' }[id] ??
    (F32.names as Record<string, { full: string }>)[id].full;
  await key(page, 'Leopard shark');
  await key(page, 'Kelp');
  await expect(box.getByText(F32.wrong.full)).toBeVisible();
  for (const l of web.links) {
    await key(page, name(l.eater));
    await key(page, name(l.food));
    await expect(box.getByText(l.why.full)).toBeVisible();
  }
  await expect(box.getByText(F32.done.full)).toBeVisible();
  await key(page, 'Remove: Sea otter');
  await expect(box.getByText(web.gone['sea-otter']!.why.full)).toBeVisible();
  await expect(box.getByRole('button', { name: 'Remove: Kelp, may decrease' })).toBeVisible();
  await finished(page, 'F32');
});

test('F33: every Creature can be sorted, with a clue for a wrong group and a reason for the right one', async ({
  page,
}) => {
  const box = await start(page, 'F33');
  const bins = Object.fromEntries(F33.bins.map((b) => [b.id, b.name.full]));
  for (const [i, x] of F33.items[0].entries()) {
    const put = (bin: string) =>
      box.locator('.bins').getByRole('button', { name: new RegExp(`${bins[bin].replace(/[()]/g, '.')}$`) });
    if (i === 0) {
      await put('bird').click();
      await expect(box.getByText(x.hint.full)).toBeVisible();
    }
    await put(x.bin).click();
    await expect(box.locator('.note.good').first()).toContainText(x.why.full);
  }
  await finished(page, 'F33');
});

test('F34: the Player predicts first, then compares a balloon, a cup and red light at several depths', async ({
  page,
}) => {
  const box = await start(page, 'F34');
  await expect(box.locator('canvas')).toHaveCount(0);
  await box.getByRole('button', { name: 'It shrinks to half its volume' }).click();
  const row = (m: string) => box.getByRole('row').filter({ has: page.getByRole('rowheader', { name: m }) });
  for (const m of ['10 m', '30 m', '1,200 m'])
    await box.getByRole('button', { name: m, exact: true }).click();
  await expect(row('10 m').first()).toContainText('50%');
  await expect(row('30 m')).toContainText('25%');
  // Nautilus Live says that a cup has shrunk to about half its size here.
  await expect(row('1,200 m')).toContainText('50%');
  await finished(page, 'F34');
  await box.getByRole('button', { name: 'Red and other colours' }).click();
  await expect(box.locator('canvas')).toHaveCount(0);
  await box.getByRole('button', { name: 'Dark, almost black' }).click();
  const red = async () =>
    Number(/left: ([\d.]+) per/.exec((await box.locator('canvas').getAttribute('aria-label'))!)![1]);
  const seen = [await red()];
  for (const m of ['5 m', '10 m', '30 m']) {
    await box.getByRole('button', { name: m, exact: true }).click();
    seen.push(await red());
  }
  expect(seen[0]).toBe(100);
  expect(seen[1]).toBeLessThan(25);
  expect(seen[2]).toBeLessThan(5);
  expect(seen[3]).toBeLessThan(1);
});

test('F35: a sound shows its pattern before it is played, and can be played again and again', async ({
  page,
}) => {
  const box = await start(page, 'F35');
  const colours = () =>
    box
      .locator('.call canvas')
      .evaluate(
        (c: HTMLCanvasElement) =>
          new Set(new Uint32Array(c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.buffer))
            .size,
      );
  await expect.poll(colours).toBeGreaterThan(20);
  const play = box.getByRole('button', { name: F35.play.full });
  for (let i = 0; i < 4; i++) await play.click();
  await expect(play).toBeEnabled();
  // Any answer leads on: a wrong one gives a hint and leaves the others.
  for (let i = 0; i < 4 && !(await box.getByRole('button', { name: 'Next' }).isVisible()); i++)
    await box.locator('.b-cards button:enabled').first().click();
  await expect(box.locator('.note.good')).toBeVisible();
});

test('F36: every explorer opens, and every statement has a source', async ({ page }) => {
  const box = await start(page, 'F36');
  for (const p of F36.people) {
    await box.locator('.c-cards').getByRole('button', { name: p.name.full }).click();
    for (const f of p.facts) await expect(box.getByText(f.text.full)).toBeVisible();
    await expect(box.locator('article a.source')).toHaveCount(p.facts.length);
  }
});

test('F37: a word opens by keyboard, tells a screen reader, and is kept in the Logbook', async ({ page }) => {
  const box = await start(page, 'F37');
  const word = box.locator('button.word').first();
  await word.focus();
  await page.keyboard.press('Enter');
  await expect(word).toHaveAttribute('aria-expanded', 'true');
  const meaning = box.locator('[aria-live=polite] .meaning');
  await expect(meaning).toBeVisible();
  const text = (await meaning.locator('b').textContent())!;
  await expect(meaning.locator('i')).toHaveText(/\(.+\)/);
  await page.evaluate(() => window.__deepwonder.useGame.setState({ panel: 'logbook', panelArg: null }));
  await box.getByRole('button', { name: 'Words' }).click();
  await expect(box.locator('dt b', { hasText: text })).toBeVisible();
});

test('F38: a Grown-up passes a simple check, then sees topics and ideas with no scores', async ({ page }) => {
  const box = await start(page, 'F38', {
    scanned: ['adelie-penguin', 'orca', 'octopus'],
    visited: ['reef', 'antarctic'],
    activities: ['F33', 'F81'],
    points: 1234,
  });
  await expect(box.getByText('Topics explored')).toHaveCount(0);
  await box.locator('#gate').fill('1');
  await box.getByRole('button', { name: 'Continue' }).click();
  await expect(box.getByText('That is not the answer. Please try again.')).toBeVisible();
  const [, a, b] = /(\d+) times (\d+)/.exec((await box.locator('label[for=gate]').textContent())!)!;
  await box.locator('#gate').fill(String(Number(a) * Number(b)));
  await page.keyboard.press('Enter');
  const sheet = box.locator('.sheet');
  await expect(sheet).toContainText('Puzzles about sea life');
  await expect(sheet).toContainText('Adélie penguin lives');
  await expect(sheet).toContainText('How do you think the day octopus finds its food?');
  await expect(sheet).toContainText('Tropical reef: if we could visit this place together');
  await expect(sheet).not.toContainText(/1,?234|score|%|Coral/);
  await catchPrint(page);
  await box.getByRole('button', { name: 'Print' }).click();
  await expect(page.locator('body > .print-root')).toContainText('Ideas for conversation');
});

for (const format of ['A4', 'Letter'] as const)
  for (const what of ['Certificate', 'Colouring sheet'])
    test(`F46: a ${what.toLowerCase()} fits one page of ${format}`, async ({ page }) => {
      const box = await start(page, 'F46');
      await box.getByRole('button', { name: what, exact: true }).click();
      if (what === 'Certificate') {
        // The nickname is left off until the Player asks for it.
        await expect(box.locator('.sheet')).not.toContainText('Coral');
        await box.getByText('Print my nickname').click();
        await expect(box.locator('.sheet')).toContainText('Coral');
      } else await expect(box.getByAltText(/^Line drawing of/)).toBeVisible();
      await catchPrint(page);
      await box.getByRole('button', { name: 'Print', exact: true }).click();
      await expect(page.locator('body > .print-root')).toHaveCount(1);
      await page.waitForTimeout(600);
      expect(pages(await page.pdf({ format }))).toBe(1);
    });

test('F80: questions about Creatures that the Player has met come first, and nothing can be typed', async ({
  page,
}) => {
  const box = await start(page, 'F80', { scanned: ['sea-otter', 'walrus'] });
  const met = box.locator('section').first();
  await expect(met.locator('details[open]')).toHaveCount(2);
  await expect(met.locator('.c-asks button[aria-pressed]')).toHaveText([
    /What does a walrus do with its tusks/,
    /How does a sea otter keep warm/,
  ]);
  await expect(box.locator('.c-asks button[aria-pressed]')).toHaveCount(asked.length);
  await expect(box.locator('input, textarea')).toHaveCount(0);
  const q = F80.all.find((x) => x.id === 'fur')!;
  await box.getByRole('button', { name: q.ask.full, exact: true }).click();
  await expect(box.locator('.c-answer')).toContainText(q.text.full);
  await expect(box.locator('.c-answer a.source')).toBeVisible();
  await finished(page, 'F80');
});

test('F80: a question can be heard before it is chosen, and later Creatures wait in closed sections', async ({
  page,
}) => {
  const box = await start(page, 'F80');
  const blue = F80.all.find((x) => x.id === 'blue')!;
  const hear = box.getByRole('button', { name: `Read aloud: ${blue.ask.full}` });
  // The button is beside its question, which also shows that the page has loaded its own styles.
  const [question, speaker] = await Promise.all([
    box.getByRole('button', { name: blue.ask.full, exact: true }).boundingBox(),
    hear.boundingBox(),
  ]);
  expect(speaker!.x).toBeGreaterThanOrEqual(question!.x + question!.width);
  await hear.click();
  await expect(page.locator('.captions')).toContainText(blue.ask.full);
  await expect(box.locator('.c-asks button[aria-pressed="true"]')).toHaveCount(0);

  const later = box.locator('section').last();
  await expect(later.locator('details')).toHaveCount(19);
  await expect(later.locator('details[open]')).toHaveCount(0);
  const arctic = later.locator('details').filter({ hasText: 'walrus' });
  await arctic.locator('summary').focus();
  await page.keyboard.press('Enter');
  const q = F80.all.find((x) => x.id === 'walrus')!;
  await key(page, q.ask.full);
  await expect(box.locator('.c-answer')).toContainText(q.text.full);
  await expect(arctic).toHaveAttribute('open', '');
});

test('F81: a design is tried in every Zone, explained and kept, and a full shelf loses nothing', async ({
  page,
}) => {
  const box = await start(page, 'F81');
  await box.getByLabel(/^Its name/).fill('Blinky');
  await box.getByRole('button', { name: 'Deep red' }).click();
  for (const z of ['Sunlight Zone', 'Twilight Zone', 'Midnight Zone', 'Abyssal seabed']) {
    await box.getByRole('button', { name: new RegExp(z) }).click();
    await expect(box.getByText('These parts made it harder')).toBeVisible();
    await expect(box.getByText('Every design suits somewhere.')).toBeVisible();
  }
  await finished(page, 'F81');
  const keep = box.getByRole('button', { name: 'Keep this design' });
  for (let i = 0; i < 12; i++) await keep.click();
  await expect(keep).toBeDisabled();
  await page.reload();
  const kept = (await profile(page)).made.F81 as { list: { name: string }[] };
  expect(kept.list.map((x) => x.name)).toEqual(Array(12).fill('Blinky'));
});

test('F82: a line that runs off the page is kept, and labels are placed by keyboard', async ({ page }) => {
  const box = await start(page, 'F82');
  const pad = box.locator('canvas.drawing');
  await pad.scrollIntoViewIfNeeded();
  const r = (await pad.boundingBox())!;
  const y = Math.min(r.y + r.height / 2, 600);
  await page.mouse.move(r.x + r.width - 60, y);
  await page.mouse.down();
  await page.mouse.move(r.x + r.width + 150, y, { steps: 8 });
  await page.mouse.up();
  type Made = Record<string, { lines: number[][]; labels: Record<string, unknown> }>;
  const sketch = async () => ((await profile(page)).made.F82 as Made).clownfish;
  await expect.poll(async () => (await sketch()).lines.length).toBe(1);
  expect(Math.max(...(await sketch()).lines[0])).toBeLessThanOrEqual(720);
  await box.getByRole('button', { name: 'Label', exact: true }).click();
  const area = box.getByRole('application');
  await area.focus();
  let [px, py] = (await pad.getAttribute('aria-label'))!
    .match(/(\d+)%/g)!
    .map((v, i) => parseInt(v) * (i ? 5.4 : 7.2));
  for (const part of F82.subjects[0].parts) {
    const [tx, ty] = [part.at[0] * 720, part.at[1] * 540];
    for (; Math.abs(tx - px) > 6; px += Math.sign(tx - px) * 8)
      await page.keyboard.press(tx > px ? 'ArrowRight' : 'ArrowLeft');
    for (; Math.abs(ty - py) > 6; py += Math.sign(ty - py) * 8)
      await page.keyboard.press(ty > py ? 'ArrowDown' : 'ArrowUp');
    await page.keyboard.press('Enter');
    await expect(box.getByText(`${part.name.full}: that is the right place.`)).toBeVisible();
  }
  await finished(page, 'F82');
  await page.reload();
  expect(Object.keys((await sketch()).labels)).toHaveLength(F82.subjects[0].parts.length);
  expect((await sketch()).lines).toHaveLength(1);
});

test('F82: either claw of a crab is the right place for its label', async ({ page }) => {
  const box = await start(page, 'F82');
  await box.getByRole('button', { name: 'Shore crab' }).click();
  await box.getByRole('button', { name: 'Label', exact: true }).click();
  const pad = box.locator('canvas.drawing');
  const claw = F82.subjects.find((s) => s.id === 'shore-crab')!.parts[0];
  for (const [x, y] of [claw.at, ...claw.also!]) {
    const r = (await pad.boundingBox())!;
    await pad.click({ position: { x: x * r.width, y: y * r.height } });
    await box.getByRole('button', { name: /^Claw, or pincer/ }).click();
    await box.getByRole('button', { name: 'Put the label here' }).click();
    await expect(box.getByText('Claw, or pincer: that is the right place.')).toBeVisible();
    await page.evaluate(() =>
      window.__deepwonder.useGame.setState((s) => ({
        profiles: s.profiles.map((p) => ({ ...p, made: {} })),
      })),
    );
  }
});

test('F82: a sketch saved by version 1.0 with a line past the edge still opens', async ({ page }) => {
  const old = { lines: [[0, 4, 700, 200, 860, 210]], labels: {}, notes: 'Orange and white' };
  const box = await start(page, 'F82', { made: { F82: { clownfish: old } } });
  await expect(box.getByLabel(/^My notes/)).toHaveValue('Orange and white');
  await expect(box.getByRole('button', { name: 'Undo' })).toBeEnabled();
});

test('F82: a finger draws, and a palm that touches the page does not', async ({ browser, baseURL }) => {
  const context = await browser.newContext({
    hasTouch: true,
    viewport: { width: 1024, height: 700 },
    baseURL,
  });
  const page = await context.newPage();
  const box = await start(page, 'F82');
  const pad = box.locator('canvas.drawing');
  await pad.scrollIntoViewIfNeeded();
  const r = (await pad.boundingBox())!;
  const [x, y] = [r.x + 80, Math.max(r.y, 0) + 80];
  const touch = await context.newCDPSession(page);
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', points: number[][]) =>
    touch.send('Input.dispatchTouchEvent', {
      type,
      touchPoints: points.map(([px, py], id) => ({ x: px, y: py, id })),
    });
  const palm = [x + 200, y + 150];
  await send('touchStart', [[x, y]]);
  await send('touchStart', [[x, y], palm]);
  for (let i = 1; i <= 10; i++)
    await send('touchMove', [
      [x + i * 6, y],
      [palm[0] + i, palm[1]],
    ]);
  await send('touchEnd', []);
  const lines = async () =>
    ((await profile(page)).made.F82 as Record<string, { lines: number[][] }> | undefined)?.clownfish.lines;
  await expect.poll(async () => (await lines())?.length).toBe(1);
  const ys = (await lines())![0].slice(2).filter((_, i) => i % 2);
  expect(Math.max(...ys) - Math.min(...ys)).toBeLessThan(5);
  await context.close();
});

test('F83: only Scanned Creatures are used, and the features that mattered are explained', async ({
  page,
}) => {
  const scanned = ['orca', 'clownfish', 'octopus', 'emperor-penguin', 'green-turtle'];
  const box = await start(page, 'F83', { scanned: scanned.slice(0, 3) });
  await expect(box.getByText('Scan at least four Creatures first')).toBeVisible();
  await page.evaluate(
    (s) =>
      window.__deepwonder.useGame.setState((g) => ({
        profiles: g.profiles.map((p) => ({ ...p, scanned: s })),
      })),
    scanned,
  );
  await expect(box.locator('.b-cards button')).toHaveCount(5);
  for (const q of [
    'Is it a mammal?',
    'Does it have feathers?',
    'Is it a reptile?',
    'Does it have a backbone?',
  ])
    await box.getByRole('button', { name: q }).click();
  // Four questions leave one Creature. Each of them either rules some out or says that it did not help.
  await expect(box.locator('.b-cards button')).toHaveCount(1);
  await box.locator('.b-cards button').click();
  await expect(box.getByText('The features that mattered')).toBeVisible();
  await expect(box.locator('.note.good li')).toHaveCount(4);
  await finished(page, 'F83');
});
