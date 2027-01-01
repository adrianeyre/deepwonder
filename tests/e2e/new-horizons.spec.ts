import type { Page } from '@playwright/test';
import F111 from '../../content/activities/F111.json' with { type: 'json' };
import F113 from '../../content/activities/F113.json' with { type: 'json' };
import F121 from '../../content/activities/F121.json' with { type: 'json' };
import F133 from '../../content/activities/F133.json' with { type: 'json' };
import F142 from '../../content/activities/F142.json' with { type: 'json' };
import F161 from '../../content/activities/F161.json' with { type: 'json' };
import F181 from '../../content/activities/F181.json' with { type: 'json' };
import SOUNDS from '../../content/sounds.json' with { type: 'json' };
import type { Profile } from '../../src/game/save';
import { board, dive, expect, open, test } from './game';

/** Release 1.9, New Horizons. Each test plays one feature as its acceptance criteria describe. */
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
/** Moves an Encounter to a part of its scene, as a Player can with the slider. */
const moveTo = (page: Page, part: number) =>
  page.locator('dialog[open]').getByRole('slider', { name: 'Move through the scene' }).fill(String(part));

for (const [site, words] of [
  ['arctic', 'There are no wild penguins in the Arctic'],
  ['galapagos', 'Three currents meet here'],
] as const)
  test(`${site}: the Captain explains the place on arrival, and the plan page lists it with a source`, async ({
    page,
  }) => {
    await board(page, { narration: false }, 100);
    // The first Dive of all is about how to dive, so this is a later one.
    await page.evaluate(() =>
      window.__deepwonder.useGame.setState((s) => ({
        profiles: s.profiles.map((p) => ({ ...p, visited: ['reef'] })),
      })),
    );
    await dive(page, { site, way: 'submarine' });
    await expect(page.getByText(words).first()).toBeVisible({ timeout: 20_000 });
    await page.evaluate(() => {
      const d = window.__deepwonder.session.dive!;
      d.finish();
      d.body.pos.y = -0.5;
    });
    await page.waitForFunction(() => !window.__deepwonder.session.dive, null, { timeout: 60_000 });
    await open(page, 'plan', site);
    const fact = page.locator('dialog[open]').getByRole('listitem').filter({ hasText: words });
    await expect(fact).toBeVisible();
    await expect(fact.getByRole('link').first()).toBeVisible();
  });

test('mariana: the Expedition tells of 1960, shows depth and pressure, and has a vessel of its own', async ({
  page,
}) => {
  const models: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('/models/')) models.push(r.url());
  });
  await board(page, { narration: false, view: 'behind' });
  await dive(page, { site: 'mariana', way: 'expedition' });
  await expect(page.getByText(/Jacques Piccard and Don Walsh/).first()).toBeVisible({ timeout: 20_000 });
  expect(models.some((m) => m.includes('bathyscaphe'))).toBe(true);
  await page.evaluate(() => (window.__deepwonder.session.dive!.body.pos.y = -426));
  await expect(page.getByText(/^10,\d{3} m$/)).toBeVisible();
  await expect(page.getByText(/^× 1,0\d\d$/)).toBeVisible();
  await expect(page.getByText(/measured it at 10,935 metres/).first()).toBeVisible({ timeout: 60_000 });
});

test('F111: nine days pass in Japan, the reason has a source, and nothing can disturb the fish', async ({
  page,
}) => {
  const box = await start(page, 'F111');
  await expect(box.getByText(F111.parts[0].text.full).first()).toBeVisible();
  await expect(box.getByText('Day 1 of 9')).toBeVisible();
  await moveTo(page, 98);
  await expect(box.getByText('Day 9 of 9')).toBeVisible();
  await expect(box.getByText(F111.parts[3].text.full).first()).toBeVisible();
  await expect(box.getByText(F111.notes[1].text.full)).toBeVisible();
  // Only the film can be controlled: there is nothing to press that acts on the fish.
  const names = await box.locator('.row.wrap').first().getByRole('button').allTextContents();
  expect(names.map((n) => n.trim())).toEqual(['Pause', 'Start again']);
  await finished(page, 'F111');
});

test('F113: the Player predicts each swap first, and the crabs then swap by themselves', async ({ page }) => {
  const box = await start(page, 'F113');
  const watch = box.getByRole('button', { name: F113.watch.full });
  await expect(watch).toBeDisabled();
  for (let i = 0; i < 3; i++)
    await box.locator('fieldset').nth(i).getByRole('button', { name: F113.shells[i].full }).click();
  await watch.focus();
  await page.keyboard.press('Enter');
  await moveTo(page, 99);
  await expect(box.getByText(F113.same.full)).toBeVisible();
  await expect(box.getByText(F113.notes[1].text.full)).toBeVisible();
  await finished(page, 'F113');
});

test('F121: a prediction comes first, then three animals are compared with and without insulation', async ({
  page,
}) => {
  const box = await start(page, 'F121');
  await expect(box.locator('canvas')).toHaveCount(0);
  await box.getByRole('button', { name: F121.predict.options[2].full }).click();
  const watts = async () =>
    (await box.locator('canvas').getAttribute('aria-label'))!.match(/[\d,.]+ watts/g)!.map(parseFloat);
  for (const a of F121.animals.slice(0, 3)) {
    await box.getByRole('button', { name: a.name.full, exact: true }).click();
    const [bare, kept] = await watts();
    // The heat lost is the difference in temperature over the resistance of muscle, water and the layer.
    const base = 0.038 / 0.56 + 1 / 200;
    // The page rounds the watts, so the two are compared to within one part in twenty.
    const times = (base + a.mm / 1000 / a.k) / base;
    expect(Math.abs(bare / kept / times - 1)).toBeLessThan(0.05);
  }
  await expect(box.getByText(F121.model.text.full)).toBeVisible();
  await finished(page, 'F121');
});

test('F126: the heart is slow in a dive and fast at the top, and is drawn as well as heard', async ({
  page,
}) => {
  test.setTimeout(180_000);
  const box = await start(page, 'F126');
  const rate = async () =>
    Number(/beats (\d+) times/.exec((await box.locator('canvas').getAttribute('aria-label'))!)![1]);
  await box.getByRole('button', { name: '5 times faster' }).click();
  await box.getByRole('button', { name: 'Feeding at depth' }).click();
  await expect.poll(rate, { timeout: 60_000 }).toBeLessThan(9);
  await expect(box.getByText('See the heartbeat at depth').locator('..')).toContainText('Done', {
    timeout: 60_000,
  });
  await box.getByRole('button', { name: 'Coming back up' }).click();
  await expect.poll(rate, { timeout: 60_000 }).toBeGreaterThan(24);
  await box.getByRole('switch', { name: 'Compare with a person' }).click();
  await finished(page, 'F126');
  await expect(box.getByText(/faster than a real one/)).toBeVisible();
});

test('F132: the Moon makes spring and neap tides, and the Sun can be switched off', async ({ page }) => {
  const box = await start(page, 'F132');
  const range = async () =>
    parseFloat(
      (await box.getByText('Difference between high and low', { exact: true }).locator('..').textContent())!
        .replace('Difference between high and low', '')
        .trim(),
    );
  await box.getByRole('button', { name: /Full moon/ }).click();
  await expect(box.getByText('a spring tide', { exact: true })).toBeVisible();
  const spring = await range();
  await box.getByRole('button', { name: /First quarter/ }).click();
  await expect(box.getByText('a neap tide', { exact: true })).toBeVisible();
  const neap = await range();
  expect(spring).toBeGreaterThan(neap * 1.5);
  await box.getByRole('switch', { name: 'Include the pull of the Sun' }).click();
  await expect.poll(range).toBeGreaterThan(neap);
  await expect(box.getByText(/This page is simplified/)).toBeVisible();
});

test('F133: a flag is moved by keyboard, then the float drifts and is compared with it', async ({ page }) => {
  const box = await start(page, 'F133');
  const before = await box.locator('canvas').getAttribute('aria-label');
  await box.getByRole('button', { name: 'North', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(box.locator('canvas')).not.toHaveAttribute('aria-label', before!);
  await box.getByRole('button', { name: F133.ui.go.full }).click();
  await expect(box.getByText(F133.ui.apart.full).first()).toBeVisible({ timeout: 60_000 });
  await expect(box.getByRole('table')).toContainText('Florida');
  await expect(box.getByText(F133.litter.text.full)).toBeVisible();
  await finished(page, 'F133');
});

test('F142: each caller at a post is worked out from its pattern, and a hint takes two away', async ({
  page,
}) => {
  const box = await start(page, 'F142');
  const post = F142.list[2];
  await box.getByRole('button', { name: post.name.full }).click();
  let turn = 3;
  for (const [i, c] of post.calls.entries()) {
    for (; turn !== c.at; turn = (turn + 7) % 8)
      await box.getByRole('button', { name: F142.left.full }).click();
    await expect(box.getByText(F142.strength[2].full).first()).toBeVisible();
    await box.getByRole('button', { name: F142.play.full }).first().click();
    if (i === 0) {
      const choices = box.locator('.b-cards button:enabled');
      await expect(choices).toHaveCount(4);
      await box.getByRole('button', { name: F142.hint.full, exact: true }).click();
      await expect(box.getByText(c.hint.full).first()).toBeVisible();
      await expect(choices).toHaveCount(2);
    }
    const name = SOUNDS.find((s) => s.file === c.file)!.name.full;
    await box.getByRole('button', { name, exact: true }).click();
  }
  await expect(box.getByText(F142.all.full)).toBeVisible();
  await finished(page, 'F142');
});

test('F161: evidence comes before ideas, a wrong judgement explains, and progress is saved', async ({
  page,
}) => {
  let box = await start(page, 'F161');
  const judge = (n: number, fits: boolean) =>
    box
      .locator('.c-path > li')
      .nth(n)
      .getByRole('button', { name: fits ? F161.fits.full : F161.not.full, exact: true });
  await expect(judge(0, true)).toBeDisabled();
  for (const c of F161.clues) await box.getByRole('button', { name: c.name.full }).click();
  await expect(box.getByRole('img', { name: /Last year.*Many tall clicks/ })).toBeVisible();
  await expect(box.getByRole('img', { name: /This year.*Hardly any clicks/ })).toBeVisible();
  await judge(0, true).click();
  await expect(box.getByText(F161.think.full)).toBeVisible();
  await judge(0, false).click();
  await expect(box.locator('.c-path').getByText(F161.ideas[0].why.full)).toBeVisible();
  await page.reload();
  await open(page, 'activity', 'F161');
  box = page.locator('dialog[open]');
  await expect(box.locator('.c-path').getByText(F161.ideas[0].why.full)).toBeVisible();
  for (const [n, i] of F161.ideas.entries()) if (n) await judge(n, i.fits).click();
  await expect(box.getByText(F161.solved.full)).toBeVisible();
  for (const s of F161.spots) await box.getByRole('button', { name: s.full }).click();
  await expect(box.getByText(F161.hope[1].text.full)).toBeVisible();
  await finished(page, 'F161');
});

test('F171: a label is written or chosen, and the exhibition is saved', async ({ page }) => {
  let box = await start(page, 'F171', { scanned: ['narwhal', 'walrus'] });
  await expect(box.getByText('stay on this device')).toBeVisible();
  await box.getByLabel('Name of the exhibition').fill('Ice museum');
  for (const name of ['Narwhal', 'Walrus']) {
    await box.getByRole('group', { name: 'Pictures to hang' }).getByRole('button', { name }).first().click();
    await box.getByRole('button', { name: 'Hang this picture' }).click();
  }
  await box.getByRole('button', { name: 'I chose this one for its colours.' }).click();
  await box.getByRole('button', { name: /^Change picture 1/ }).click();
  await box.getByLabel('What the label says').fill('A tusk is a tooth');
  await page.reload();
  await open(page, 'activity', 'F171');
  box = page.locator('dialog[open]');
  const wall = box.getByRole('region', { name: /Ice museum/ });
  await expect(wall).toContainText('A tusk is a tooth');
  await expect(wall).toContainText('I chose this one for its colours.');
});

for (const format of ['A4', 'Letter'] as const) {
  test(`F171: an exhibition of four prints on one page of ${format}`, async ({ page }) => {
    const items = ['narwhal', 'walrus', 'beluga', 'ringed-seal'].map((c, i) => ({
      id: `i${i}`,
      ref: `c:${c}`,
      name: c,
      text: 'Look closely at its eyes. What do you think it can see?',
    }));
    const box = await start(page, 'F171', { made: { F171: { title: 'Ice', items } } });
    await catchPrint(page);
    await box.getByRole('button', { name: 'Print', exact: true }).click();
    await expect(page.locator('body > .print-root')).toHaveCount(1);
    await page.waitForTimeout(600);
    expect(pages(await page.pdf({ format }))).toBe(1);
  });
  test(`F181: the checklist, code and safety advice print on two pages of ${format}`, async ({ page }) => {
    const box = await start(page, 'F181');
    await expect(box.locator('input, textarea')).toHaveCount(0);
    await box.getByRole('button', { name: 'Rocky, with pools' }).click();
    await catchPrint(page);
    await box.getByRole('button', { name: 'Print', exact: true }).click();
    const sheet = page.locator('body > .print-root');
    await expect(sheet).toHaveCount(1);
    for (const n of [...F181.code, ...F181.safe]) await expect(sheet).toContainText(n.text.full);
    await expect(sheet).not.toContainText('Coral');
    await page.waitForTimeout(600);
    expect(pages(await page.pdf({ format }))).toBe(2);
    await finished(page, 'F181');
  });
}
