import type { Locator, Page } from '@playwright/test';
import F166 from '../../content/activities/F166.json' with { type: 'json' };
import F68 from '../../content/activities/F68.json' with { type: 'json' };
import F182 from '../../content/activities/F182.json' with { type: 'json' };
import F187 from '../../content/activities/F187.json' with { type: 'json' };
import F190 from '../../content/activities/F190.json' with { type: 'json' };
import { board, expect, open, test } from './game';

/** Releases 2.1, 2.3 and 2.4. Each test names the feature whose acceptance criteria it checks. */
const start = async (page: Page, id: string) => {
  await board(page, { narration: false, motion: 'reduce' });
  await open(page, 'activity', id);
  return page.locator('dialog[open]');
};
const finished = (page: Page, id: string) =>
  expect
    .poll(() => page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].activities))
    .toContain(id);
/** Presses a button with the keyboard only. */
const key = async (box: Locator, name: string | RegExp) => {
  const b = box.getByRole('button', { name, exact: typeof name === 'string' }).first();
  await b.focus();
  await b.press('Enter');
};
/** Keeps the printed sheet on the page, where it can be measured. */
const catchPrint = (page: Page) =>
  page.evaluate(() => {
    window.print = () => {
      const sheet = document.querySelector('.print-root')!.cloneNode(true) as HTMLElement;
      setTimeout(() => {
        document.querySelectorAll('.print-root').forEach((x) => x.remove());
        document.body.classList.add('printing');
        document.body.append(sheet);
      }, 400);
    };
  });
const pages = (pdf: Buffer) => pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length ?? 0;

test('F118: the Submarine drifts through the bloom, which can be paused and says what to do about a sting', async ({
  page,
}) => {
  const box = await start(page, 'F118');
  await expect(box.getByRole('img', { name: /jellyfish bloom/ })).toBeVisible();
  await key(box, 'Pause');
  await expect(box.getByRole('button', { name: 'Play', exact: true }).first()).toBeVisible();
  await expect(box.getByText(/call 999 in the UK/)).toBeVisible();
  await box.getByRole('slider').first().fill('70');
  await expect(box.getByText(/squeezes its bell/)).toBeVisible();
  await box.getByRole('slider').first().fill('100');
  await finished(page, 'F118');
});

test('F159: the shoal stays with a Player who steers by keyboard, and each rule is explained by switching it off', async ({
  page,
}) => {
  const box = await start(page, 'F159');
  const count = async () =>
    Number(/^(\d+) of/.exec(await box.getByText(/^\d+ of \d+ fish are with you$/).innerText())?.[1]);
  await expect.poll(count).toBeGreaterThan(150);
  await box.locator('.stage').focus();
  for (let i = 0; i < 4; i++) await page.keyboard.press('ArrowLeft');
  await page.waitForTimeout(4000);
  expect(await count()).toBeGreaterThan(150);
  await key(box, 'Pause');
  await key(box, 'Play');
  for (const rule of ['Stay close', 'Swim the same way', 'Do not bump'])
    await box
      .getByRole('switch', { name: rule })
      .focus()
      .then(() => page.keyboard.press('Space'));
  // Every rule that is off is explained, not only the first.
  for (const says of [/slowly comes apart/, /mill about/, /tight knot/])
    await expect(box.getByText(says)).toBeVisible();
  await finished(page, 'F159');
  await key(box, 'Start again');
  await expect.poll(count).toBeGreaterThan(100);
});

test('F68: reaching the last stage of the whale fall finishes it once', async ({ page }) => {
  await board(page, { narration: false, motion: 'reduce' });
  await page.evaluate((stage) => {
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, made: { ...p.made, F68: { stage } } })),
    }));
  }, F68.stages.length - 1);
  await open(page, 'activity', 'F68');
  await finished(page, 'F68');
  await expect(page.locator('dialog[open]').getByRole('alert')).toHaveCount(0);
});

test('F166: a story names its people and source, and is kept apart from the Fact', async ({ page }) => {
  const box = await start(page, 'F166');
  const l = F166.legends[0];
  await key(box, new RegExp(l.name.full));
  await expect(box.locator('article').getByText(l.people.full)).toBeVisible();
  await expect(box.locator('article a').first()).toBeVisible();
  await expect(box.locator('.c-page')).toContainText('A story');
  await expect(box.getByText('And in the real sea')).toHaveCount(0);
  for (let i = 1; i < l.parts.length; i++) await key(box, 'What happened next?');
  await expect(box.getByRole('heading', { name: 'And in the real sea' })).toBeVisible();
  await expect(box.locator('.c-page')).not.toContainText(l.fact.text.full);
  await finished(page, 'F166');
});

test('F185: flags, currents and the emergency number, all by keyboard', async ({ page }) => {
  const box = await start(page, 'F185');
  await expect(box.getByText(/does not replace swimming lessons or supervision/)).toBeVisible();
  for (const f of ['Red and yellow', 'Black and white', 'Red', 'Orange windsock']) await key(box, f);
  for (const f of ['Black and white', 'Red and yellow', 'Red', 'Orange windsock']) await key(box, f);
  await finished(page, 'F185');
  await key(box, 'Rip currents');
  await expect(box.getByText(/swim parallel to the shore/)).toBeVisible();
  await key(box, 'Call for help');
  await key(box, '123');
  await expect(box.getByText(/emergency number for the whole of the UK/)).toBeVisible();
  await key(box, '999 or 112');
  await key(box, 'The Coastguard');
  await expect(box.getByText('What will they need to know first?')).toBeVisible();
});

for (const people of [2, 4])
  test(`F186: ${people} people finish a Mission together, by keyboard, and everybody has a job`, async ({
    page,
  }) => {
    const box = await start(page, 'F186');
    await key(box, String(people));
    await key(box, 'Begin the Mission');
    for (let round = 0; round < 3; round++) {
      const turns = new Set<string>();
      for (let job = 0; job < 4; job++) {
        const me = box.getByRole('button', { name: /^I am Person \d$/ });
        turns.add(await me.innerText());
        await key(box, /^I am Person \d$/);
        const clue = await box.locator('.note b').first().innerText();
        const number = Number(/([\d,]+) (?:metres|°C)/.exec(clue)?.[1].replace(',', ''));
        const word = /seabed there is (\w+)|There is an? (.+) nearby/.exec(clue);
        for (const b of await box.getByRole('button', { name: /^Square [A-C]\d:/ }).all()) {
          const what = (await b.getAttribute('aria-label'))!.split(': ')[1];
          const n = Number(/^\d+/.exec(what)?.[0]);
          const fits = clue.includes('deeper')
            ? n > number
            : clue.includes('colder')
              ? n < number
              : what.toLowerCase() === (word?.[1] ?? word?.[2] ?? '').toLowerCase();
          if (!fits) continue;
          await b.focus();
          await b.press('Enter');
        }
        await key(box, 'Done');
        await expect(box.getByText(/^That is right/)).toBeVisible();
        await key(box, job < 3 ? 'Pass it on' : 'All together');
      }
      expect(turns.size).toBe(people);
      const all = box.getByRole('button', {
        name: /: Animal spotter, Depth gauge, Seabed sampler, Thermometer$/,
      });
      await expect(all).toHaveCount(1);
      await all.focus();
      await all.press('Enter');
      await key(box, round < 2 ? 'Next search' : 'Finish the Mission');
    }
    await expect(box.getByText('You did it, team!')).toBeVisible();
    await finished(page, 'F186');
  });

const SHEETS = [
  { id: 'F182', what: F182.labs.map((l) => l.name.full), most: 2 },
  { id: 'F187', what: F187.plans.map((p) => p.name.full), most: 2 },
  { id: 'F190', what: F190.crafts.map((c) => c.name.full), most: 3 },
];
for (const { id, what, most } of SHEETS)
  test(`${id}: every sheet prints on A4 and US Letter, with nothing cut off`, async ({
    page,
    browserName,
  }) => {
    test.skip(browserName !== 'chromium', 'Only Chromium makes PDFs');
    test.setTimeout(240_000);
    const box = await start(page, id);
    for (const name of what)
      await test.step(name, async () => {
        await box.getByRole('button', { name }).first().click();
        await catchPrint(page);
        await box.getByRole('button', { name: 'Print', exact: true }).click();
        await page.waitForTimeout(700);
        const sheet = page.locator('body > .print-root');
        await expect(sheet).toContainText(name);
        for (const [format, width] of [
          ['A4', 718],
          ['Letter', 740],
        ] as const) {
          const n = pages(await page.pdf({ format }));
          expect.soft(n, `${name} on ${format}`).toBeGreaterThan(0);
          expect.soft(n, `${name} on ${format}`).toBeLessThanOrEqual(most);
          // Nothing is wider than the paper between its margins.
          await page.emulateMedia({ media: 'print' });
          await page.setViewportSize({ width, height: 1000 });
          const over = await sheet.evaluate((s) => s.scrollWidth - s.clientWidth);
          expect.soft(over, `${name} is wider than ${format}`).toBeLessThanOrEqual(1);
          await page.emulateMedia({ media: null });
          await page.setViewportSize({ width: 1024, height: 700 });
        }
        await page.evaluate(() => {
          document.querySelectorAll('.print-root').forEach((x) => x.remove());
          document.body.classList.remove('printing');
        });
      });
    await finished(page, id);
  });
