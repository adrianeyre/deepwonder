import type { Page } from '@playwright/test';
import F84 from '../../content/activities/F84.json' with { type: 'json' };
import F86 from '../../content/activities/F86.json' with { type: 'json' };
import F87 from '../../content/activities/F87.json' with { type: 'json' };
import F89 from '../../content/activities/F89.json' with { type: 'json' };
import F90 from '../../content/activities/F90.json' with { type: 'json' };
import F94 from '../../content/activities/F94.json' with { type: 'json' };
import F95 from '../../content/activities/F95.json' with { type: 'json' };
import F100 from '../../content/activities/F100.json' with { type: 'json' };
import type { Profile } from '../../src/game/save';
import { board, dive, expect, open, test } from './game';

/** Release 1.8, Ocean Studio. Each test plays one activity as its acceptance criteria describe. */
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
  await page.locator('dialog[open]').getByRole('button', { name, exact }).first().focus();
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

test('F84: a clip from a Dive joins a film with a caption, a Grown-up saves it as a file, and it can be deleted', async ({
  page,
}) => {
  const ui = F84.ui;
  await board(page, { narration: false });
  await dive(page, { site: 'reef', way: 'scuba' });
  await page.getByRole('button', { name: 'Film a clip' }).click();
  await page.waitForTimeout(1600);
  await page.getByRole('button', { name: 'Stop filming' }).click();
  const kept = () =>
    page.evaluate(
      () =>
        new Promise<number>((done) => {
          const r = indexedDB.open('deepwonder-clips');
          r.onsuccess = () => {
            const db = r.result;
            if (!db.objectStoreNames.contains('clips')) return done(0);
            const n = db.transaction('clips').objectStore('clips').count();
            n.onsuccess = () => {
              db.close();
              done(n.result);
            };
          };
        }),
    );
  await expect(page.getByText('saved', { exact: false }).first()).toBeAttached();
  await page.evaluate(() => window.__deepwonder.useGame.setState({ screen: 'boat', panel: null }));
  await open(page, 'activity', 'F84');
  const box = page.locator('dialog[open]');
  await expect(box.getByText(ui.note.full)).toBeVisible();
  await expect(box.getByText(/Your clips use \d+\.\d MB/)).toBeVisible();
  await expect(box.locator('video').first()).toBeVisible();
  expect(await kept()).toBe(1);
  await box
    .getByRole('button', { name: /^Add to the film: Clip from Tropical reef/ })
    .first()
    .click();
  await box.getByLabel('Name of the film').fill('Life on the reef');
  await box.getByLabel('Caption for part 1').fill('Who lives here?');
  await box.getByRole('button', { name: ui.play.full }).click();
  await finished(page, 'F84');
  // The file is only for a Grown-up.
  await box.getByRole('button', { name: ui.export.full }).click();
  await expect(box.getByRole('button', { name: ui.make.full })).toHaveCount(0);
  const [, a, b] = /(\d+) times (\d+)/.exec((await box.locator('label[for=gate]').textContent())!)!;
  await box.locator('#gate').fill(String(Number(a) * Number(b)));
  await box.locator('#gate').press('Enter');
  const file = page.waitForEvent('download');
  await box.getByRole('button', { name: ui.make.full }).click();
  expect((await file).suggestedFilename()).toMatch(/^deepwonder-film\.(webm|mp4)$/);
  await expect(box.getByText(ui.ready.full)).toBeVisible();
  // Deleting asks first.
  await box
    .getByRole('button', { name: /^Delete this clip/ })
    .first()
    .click();
  await box.getByRole('button', { name: ui.no.full }).click();
  expect(await kept()).toBe(1);
  await box
    .getByRole('button', { name: /^Delete this clip/ })
    .first()
    .click();
  await box.getByRole('button', { name: ui.yes.full }).click();
  await expect(box.getByText(ui.none.full)).toBeVisible();
  await expect(box.getByText('Your clips use 0.0 MB')).toBeVisible();
  expect(await kept()).toBe(0);
});

test('F85: pieces are saved with the Profile, an idea never replaces one, and the pattern is described', async ({
  page,
}) => {
  // A piece saved before release 1.8 is still there.
  const box = await start(page, 'F85', { made: { F85: { speed: 0.28, rows: { orca: [0, 4] } } } });
  await expect(box.getByRole('button', { name: 'Orca, beat 1', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  await expect(box.getByRole('img', { name: /Orca: beat 1, 5\./ })).toBeVisible();
  await key(page, 'Orca, beat 9');
  await expect(box.getByRole('img', { name: /Orca: beat 1, 5, 9\./ })).toBeVisible();
  await box.getByText('Busy reef', { exact: true }).click();
  await expect(box.getByText('Piece 2', { exact: true })).toBeVisible();
  await box.getByText('Piece 1', { exact: true }).click();
  await expect(box.getByRole('img', { name: /Orca: beat 1, 5, 9\./ })).toBeVisible();
  await box.getByRole('button', { name: 'Play', exact: true }).click();
  await finished(page, 'F85');
  await box.getByRole('button', { name: 'Stop', exact: true }).first().click();
  await page.reload();
  await page.getByRole('button', { name: 'Coral' }).click();
  await open(page, 'activity', 'F85');
  await expect(box.getByRole('img', { name: /Orca: beat 1, 5, 9\./ })).toBeVisible();
  await box.getByRole('button', { name: 'Delete this piece' }).click();
  await box.getByRole('button', { name: 'Yes, delete' }).click();
  await expect(box.getByText('Piece 2', { exact: true })).toHaveCount(0);
});

test('F86: every part of a scan is chosen and named with the keyboard', async ({ page }) => {
  const box = await start(page, 'F86');
  const scan = F86.scans[0];
  for (const p of scan.parts) {
    await key(page, new RegExp(`^(✓ )?${p.name.full}$`));
    await expect(box.getByText(p.text.full)).toBeVisible();
  }
  await finished(page, 'F86');
});

test('F87: at least six legends each end with a clear mark, the real animal and a source', async ({
  page,
}) => {
  expect(F87.list.length).toBeGreaterThanOrEqual(6);
  const box = await start(page, 'F87');
  for (const l of F87.list) {
    await expect(box.getByText(l.legend.full).first()).toBeVisible();
    await box.getByRole('button', { name: l.options[l.answer].full, exact: true }).click();
    const verdict = F87[l.verdict as 'myth' | 'part' | 'fact'].full;
    await expect(box.locator('.label').filter({ hasText: `${F87.legend.full}: ${verdict}` })).toBeVisible();
    await expect(box.getByText(l.real.full).first()).toBeVisible();
    await box.getByRole('button', { name: /^(Next|Finish)/ }).click();
  }
  await finished(page, 'F87');
  await expect(box.locator('.entry')).toHaveCount(F87.list.length);
  await expect(box.locator('.entry a')).toHaveCount(F87.list.length);
});

test('F88: the vet, the engineer and the ranger each have a day of work, and a path into the job', async ({
  page,
}) => {
  const box = await start(page, 'F88');
  const slide = (name: string, to: number) => box.getByRole('slider', { name }).fill(String(to));
  await box.getByRole('button', { name: /Vet/ }).first().click();
  for (const part of ['Eyes', 'Flipper', 'Shell'])
    await box.getByRole('button', { name: part, exact: true }).click();
  await slide('Weights', 34);
  await box.getByRole('button', { name: /one more week/ }).click();
  await expect(box.getByText('You have done a good day’s work.')).toBeVisible();
  await expect(box.getByText('Study veterinary science at university', { exact: false })).toBeVisible();

  await box
    .getByRole('button', { name: /Engineer/ })
    .first()
    .click();
  await slide('Foam blocks', 2);
  await box.getByRole('button', { name: 'Fit the sampler' }).click();
  await expect(box.getByText('It sinks slowly.')).toBeVisible();
  await slide('Foam blocks', 3);
  await slide('Lead weights', 5);
  await box.getByRole('button', { name: 'Balanced and ready to dive.' }).click();
  await expect(box.getByText('You have done a good day’s work.')).toBeVisible();

  await box
    .getByRole('button', { name: /Ranger/ })
    .first()
    .click();
  for (let i = 0; i < 3; i++) {
    // The seals can be counted by listening too.
    const label = await box.getByRole('img', { name: /Grey seals/ }).getAttribute('aria-label');
    const n = label!.match(/\d+/g)!.reduce((a, b) => a + Number(b), 0);
    await box.getByRole('button', { name: String(n), exact: true }).click();
  }
  await box.getByRole('button', { name: /share my telescope/ }).click();
  await expect(box.getByText('You have done a good day’s work.')).toBeVisible();
  await finished(page, 'F88');
});

test('F89: a wrong answer costs nothing, and the working is always explained', async ({ page }) => {
  const box = await start(page, 'F89');
  const points = (await profile(page)).points;
  const answer = (n: number) => box.getByLabel('Your answer').fill(String(n));
  const check = box.getByRole('button', { name: 'Check', exact: true });
  const [first, ...rest] = F89.sets[0];
  await answer(first.answer + 1);
  await check.click();
  await expect(box.getByText(F89.close.full)).toBeVisible();
  expect((await profile(page)).points).toBe(points);
  await box.getByRole('button', { name: F89.show.full }).click();
  for (const s of first.steps) await expect(box.getByText(s.full)).toBeVisible();
  await box.getByRole('button', { name: 'Next', exact: true }).click();
  for (const q of rest) {
    await answer(q.answer);
    await check.click();
    await expect(box.getByText(F89.right.full)).toBeVisible();
    for (const s of q.steps) await expect(box.getByText(s.full, { exact: true })).toBeVisible();
    await box.getByRole('button', { name: 'Next', exact: true }).click();
  }
  await finished(page, 'F89');
});

for (const width of [390, 768, 1024])
  test(`F90: the keyboard scrolls to the bottom of the ocean, and no labels overlap at ${width} pixels`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 760 });
    const box = await start(page, 'F90');
    await page.waitForTimeout(600);
    const clash = await page.evaluate(() => {
      const all = [...document.querySelectorAll('.a-stop')].map((e) => ({
        r: e.getBoundingClientRect(),
        t: e.textContent.slice(0, 40),
      }));
      return all.flatMap((a, i) =>
        all
          .slice(i + 1)
          .filter(
            (b) =>
              a.r.left < b.r.right - 1 &&
              b.r.left < a.r.right - 1 &&
              a.r.top < b.r.bottom - 1 &&
              b.r.top < a.r.bottom - 1,
          )
          .map((b) => `${a.t} / ${b.t}`),
      );
    });
    expect(clash).toEqual([]);
    const sea = box.locator('.a-deep');
    await sea.focus();
    await page.keyboard.press('PageDown');
    await expect.poll(() => sea.evaluate((e) => e.scrollTop)).toBeGreaterThan(100);
    await page.keyboard.press('End');
    await expect(box.getByText(F90.end.full)).toBeVisible();
    await expect(box.locator('.a-gauge')).toContainText('10,935');
    await finished(page, 'F90');
  });

test('F93: fish respond over 20 years, and small boats can keep the harbour', async ({ page }) => {
  const box = await start(page, 'F93');
  const stat = (name: string) => box.locator('.c-stats li').filter({ hasText: name }).locator('b');
  const before = parseInt(await stat('Fish in the bay').innerText());
  const squares = box.locator('.c-board button');
  // Ama is heard: closing the harbour squares hurts her most, and small boats are an answer to it.
  const near = box.locator('.c-board button[aria-label*="Close to the harbour"]');
  const n = await near.count();
  for (let i = 0; i < n; i++) await near.nth(i).click();
  await expect(box.getByText('You closed the water by the harbour.', { exact: false })).toBeVisible();
  await box.getByText('Small boats only', { exact: true }).first().click();
  for (let i = 0; i < n; i++) await near.nth(i).click();
  await expect(box.getByText('You kept water by the harbour', { exact: false })).toBeVisible();
  await box.getByText('Protected', { exact: true }).first().click();
  const reefs = squares.filter({ hasText: 'Reef' });
  for (let i = 0; i < (await reefs.count()); i++)
    if (!(await reefs.nth(i).getAttribute('aria-label'))!.includes('harbour')) await reefs.nth(i).click();
  for (let i = 0; i < 4; i++) await box.getByRole('button', { name: 'Let 5 years pass' }).click();
  await expect(stat('Year').first()).toHaveText('20');
  expect(parseInt(await stat('Fish in the bay').innerText())).toBeGreaterThan(before);
  await expect(box.getByRole('img', { name: /Year 20: Fish \d+%, Catch \d+%/ })).toBeVisible();
  await expect(box.getByText('Real seas are far more complicated.', { exact: false })).toBeVisible();
  await finished(page, 'F93');
});

test('F94: the methods tried stay on show, so that they can be compared', async ({ page }) => {
  const box = await start(page, 'F94');
  for (const trip of F94.trips.slice(0, 3)) {
    await box.getByRole('button', { name: trip.name.full }).first().click();
    for (const o of [...trip.options].sort((a, b) => Number(!!a.best) - Number(!!b.best))) {
      await box.locator('.options button').filter({ hasText: o.name.full }).first().click();
      await expect(box.getByText(o.say.text.full)).toBeVisible();
    }
    for (const how of ['more likely', 'less likely', 'least likely'])
      await expect(box.locator('.options').getByText(how)).toBeVisible();
    await box.getByRole('button', { name: 'Fish for something else' }).click();
  }
  await finished(page, 'F94');
});

for (const format of ['A4', 'Letter'] as const)
  test(`F95: eight pledge cards fill two pages of ${format}, with no name on them`, async ({ page }) => {
    const box = await start(page, 'F95');
    // Two are chosen at the start.
    for (const i of F95.ideas.slice(2, 8)) await box.getByRole('button', { name: i.text.full }).click();
    await expect(box.getByText(F95.ui.never.full)).toBeVisible();
    await catchPrint(page);
    await box
      .getByRole('button', { name: /^Print/ })
      .first()
      .click();
    const sheet = page.locator('body > .print-root');
    await expect(sheet).toHaveCount(1);
    await expect(sheet).not.toContainText('Coral');
    await page.waitForTimeout(600);
    expect(pages(await page.pdf({ format }))).toBe(2);
  });

test('F97: a link opens a deep Dive Site for a new Player, shows the topic, and changes no progress', async ({
  page,
}) => {
  const box = await start(page, 'F97');
  await box.getByRole('button', { name: /^Dive Site/ }).click();
  await box.getByRole('option', { name: /^Deep ocean/ }).click();
  await box.getByRole('button', { name: /^Topic/ }).click();
  await box.getByRole('option', { name: 'Dumbo octopus' }).click();
  const id = 'dumbo-octopus';
  const link = await box.getByLabel('Your link').inputValue();
  expect(link).toMatch(new RegExp(`/#class=deep\\.${id}$`));
  const before = await profile(page);
  await page.goto('about:blank');
  await page.goto(link);
  await page.getByRole('button', { name: 'Coral' }).click();
  await expect(box.getByRole('heading', { name: 'Deep ocean' })).toBeVisible();
  await expect(box.getByText('Today’s topic: Dumbo octopus.')).toBeVisible();
  await box.getByRole('button', { name: 'Dive', exact: true }).click();
  await page.waitForFunction(() => window.__deepwonder.session.dive?.site.id === 'deep');
  // The Dumbo octopus lives below 2,800 metres, so the Submarine may go that deep on this Dive.
  expect(await page.evaluate(() => window.__deepwonder.session.dive!.opts.rating)).toBe(4000);
  expect((await profile(page)).points).toBe(before.points);
  // A Creature that does not live there, and a page for Grown-ups, are not links that the game makes.
  for (const bad of [`#class=reef.${id}`, '#class=reef.F97', '#class=reef.F69x']) {
    await page.goto('about:blank');
    await page.goto(`./${bad}`);
    await page.getByRole('button', { name: 'Coral' }).click();
    await expect(page.locator('.boat')).toBeVisible();
    await expect(box).toHaveCount(0);
  }
  // A link pasted into a game that is already open works too.
  await page.evaluate(() => (location.hash = '#class=reef.F69'));
  await expect(box.locator('h2')).toBeVisible();
});

test('F100: an event is open in the wrong month, and its stamp stays', async ({ page }) => {
  // The game thinks that it is February, when the sardine run is not on.
  await page.clock.setFixedTime(new Date('2027-02-10T10:00:00'));
  const box = await start(page, 'F100');
  const e = F100.events.find((x) => x.id === 'sardines')!;
  await box.getByRole('button', { name: e.name.full }).first().click();
  await box.getByRole('button', { name: e.ask.options[e.ask.answer].full }).click();
  await expect(box.getByText(e.seen.full)).toBeVisible();
  await finished(page, 'F100');
  await box.getByRole('button', { name: 'See it again' }).click();
  await expect(box.getByRole('button', { name: e.ask.options[e.ask.answer].full })).toBeVisible();
  expect((await profile(page)).made.F100).toContain('sardines');
});
