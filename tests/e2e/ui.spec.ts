import type { Page } from '@playwright/test';
import { board, dive, expect, open, test } from './game';

/** Which of these are on top of each other. */
const overlaps = (page: Page, one: string, other: string) =>
  page.evaluate(
    ([one, other]) => {
      const boxes = (q: string) => [...document.querySelectorAll(q)].map((e) => e.getBoundingClientRect());
      return boxes(one).flatMap((a) =>
        boxes(other).filter(
          (b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top,
        ),
      ).length;
    },
    [one, other],
  );

test('the words of the Captain never cover the buttons of the Boat', async ({ page }) => {
  await board(page);
  await expect(page.locator('.captions')).toBeVisible();
  for (const width of [1280, 1024, 820]) {
    await page.setViewportSize({ width, height: 900 });
    await expect.poll(() => overlaps(page, '.captions', '.deck button')).toBe(0);
  }
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({ settings: { ...s.settings, textSize: 1.6 } })),
  );
  await expect.poll(() => overlaps(page, '.captions', '.deck button')).toBe(0);
});

test('a message never covers the button that closes a page', async ({ page }) => {
  await board(page);
  await open(page, 'settings');
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState({
      notices: [{ id: 1, kind: 'badge', value: 'first-scan' }] as never,
    }),
  );
  await expect(page.locator('.notice')).toBeVisible();
  await expect.poll(() => overlaps(page, '.notice', 'dialog[open] > header .btn')).toBe(0);
});

test('on a tablet or phone, nothing at the top of a Dive is on top of anything else', async ({ page }) => {
  await board(page);
  await page.setViewportSize({ width: 820, height: 1000 });
  await dive(page, { site: 'reef', way: 'scuba' });
  await expect.poll(() => overlaps(page, '.corner button', '.gauge, .air, .heading')).toBe(0);
  await page.setViewportSize({ width: 360, height: 740 });
  await expect.poll(() => overlaps(page, '.corner button', '.gauge, .air')).toBe(0);
  const outside = await page
    .locator('.corner button, .tools button')
    .evaluateAll((all) =>
      all.map((e) => e.getBoundingClientRect()).filter((r) => r.left < 0 || r.right > innerWidth),
    );
  expect(outside).toEqual([]);
  // The words are out of sight here, but a screen reader still needs them.
  await expect(page.locator('.tools').getByRole('button', { name: 'Photo' })).toBeVisible();
});

test('every Badge and Upgrade is the same height, in every list', async ({ page }) => {
  await board(page);
  await open(page, 'awards');
  for (const width of [1280, 820, 360]) {
    await page.setViewportSize({ width, height: 800 });
    for (const part of ['.badges li', '.badges button']) {
      const spread = () =>
        page.locator(part).evaluateAll((all) => {
          const heights = all.map((e) => e.getBoundingClientRect().height);
          return Math.max(...heights) - Math.min(...heights);
        });
      await expect.poll(spread, `${part} at ${width}`).toBeLessThan(1);
    }
  }
});

test('things to do can be narrowed down by kind and by word', async ({ page }) => {
  await board(page);
  await open(page, 'activities');
  const box = page.locator('dialog[open]');
  const cards = box.locator('.activities button');
  const all = await cards.count();
  await box.getByRole('button', { name: 'Puzzles and games', exact: true }).click();
  expect(await cards.count()).toBeLessThan(all);
  await expect(box.getByRole('heading', { level: 3 })).toHaveCount(1);
  await box.getByLabel('Find something to do').fill('zzzz');
  await expect(box.getByText('Nothing matches that')).toBeVisible();
  await box.getByRole('button', { name: 'Show everything' }).click();
  await expect(cards).toHaveCount(all);
});

test('a photo is deleted only after a second, clear answer', async ({ page }) => {
  await board(page, { captions: false, narration: false });
  await open(page, 'locker');
  await expect(page.locator('dialog[open] .mirror canvas')).toBeVisible();
  await page.waitForTimeout(1500);
  await page.getByRole('button', { name: 'Take a photo' }).click();
  await expect(page.locator('dialog[open] .mirror [role=status]')).not.toBeEmpty();
  await open(page, 'photos');
  const photos = page.locator('.photos li');
  await expect(photos).toHaveCount(1);
  await page.getByRole('button', { name: 'Delete this photo' }).click();
  const keep = page.getByRole('button', { name: 'No, keep it' });
  await expect(keep).toBeFocused();
  await keep.click();
  await expect(photos).toHaveCount(1);
  await page.getByRole('button', { name: 'Delete this photo' }).click();
  await page.getByRole('button', { name: 'Yes, delete' }).click();
  await expect(photos).toHaveCount(0);
});

test('the buttons that start a Dive stay in sight while the plan scrolls', async ({ page }) => {
  await board(page);
  for (const size of [
    { width: 1024, height: 700 },
    { width: 360, height: 640 },
  ]) {
    await page.setViewportSize(size);
    await open(page, 'plan', 'reef');
    const footer = page.locator('dialog[open] .panel-footer');
    const go = footer.getByRole('button', { name: 'Dive', exact: true });
    await expect(footer.getByRole('button', { name: 'Do the kit check' })).toBeInViewport({ ratio: 1 });
    const at = (await go.boundingBox())!;
    const body = page.locator('dialog[open] .panel-body');
    await body.evaluate((b) => b.scrollTo(0, b.scrollHeight));
    expect(await body.evaluate((b) => b.scrollTop)).toBeGreaterThan(0);
    await expect(go).toBeInViewport({ ratio: 1 });
    expect((await go.boundingBox())!.y).toBeCloseTo(at.y, 0);
    // The Captain says something about each choice, and the captions have to stay above the buttons.
    await page.locator('.ways button', { hasText: 'Submarine' }).click();
    await expect(page.locator('.captions')).toBeVisible();
    await expect.poll(() => overlaps(page, '.captions', '.panel-footer')).toBe(0);
    // A page that is moved up takes its buttons with it. On a phone it cannot be moved.
    if (size.width > 640) {
      await page.locator('dialog[open] .window-move').focus();
      await page.keyboard.press('ArrowUp');
      await page.keyboard.press('ArrowUp');
      await expect.poll(() => overlaps(page, '.captions', '.panel-footer')).toBe(0);
    }
    await open(page, 'map');
  }
});

test('the map says where Snorkel is offered, and it can be chosen there', async ({ page }) => {
  await board(page);
  const box = page.locator('dialog[open]');
  await open(page, 'map');
  await expect(box.locator('.site-list button', { hasText: 'Snorkel' })).toHaveCount(8);
  for (const site of [
    'reef',
    'kelp',
    'galapagos',
    'rockpools',
    'mangrove',
    'sargasso',
    'scotland',
    'amazon',
  ]) {
    await open(page, 'plan', site);
    const snorkel = box.locator('.ways button', { hasText: 'Snorkel' });
    await snorkel.click();
    await expect(snorkel, site).toHaveAttribute('aria-pressed', 'true');
    // There is no tank to check.
    await expect(box.getByRole('button', { name: 'Do the kit check' })).toHaveCount(0);
  }
});

const box = async (page: Page, q: string) => (await page.locator(q).boundingBox())!;
async function drag(page: Page, from: { x: number; y: number }, dx: number, dy: number) {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(from.x + dx, from.y + dy, { steps: 5 });
  await page.mouse.up();
}

test('the first screen can be moved, resized, made small and made big, and remembers it', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('./');
  const card = '.title-card';
  const first = await box(page, card);
  await drag(page, { x: first.x + 100, y: first.y + 60 }, 300, 20);
  const moved = await box(page, card);
  expect(moved.x - first.x).toBeCloseTo(300, 0);
  const corner = await box(page, '.window-grip');
  await drag(page, { x: corner.x + 15, y: corner.y + 15 }, 120, -80);
  const sized = await box(page, card);
  expect(sized.width - moved.width).toBeCloseTo(120, 0);
  expect(moved.height - sized.height).toBeCloseTo(80, 0);

  await page.reload();
  await expect(page.locator(card)).toBeVisible();
  await expect.poll(() => box(page, card)).toEqual(sized);

  await page.getByRole('button', { name: 'Fill the screen' }).click();
  expect((await box(page, card)).width).toBeGreaterThan(1240);
  expect(await overlaps(page, card, 'footer')).toBe(0);
  await page.getByRole('button', { name: 'Back to its usual size' }).click();
  expect(await box(page, card)).toEqual(sized);

  await page.getByRole('button', { name: 'Make this window small' }).click();
  await expect(page.getByLabel('What shall we call you?')).toBeHidden();
  await page.reload();
  await page.getByRole('button', { name: 'Back to its usual size' }).click();
  await expect(page.getByLabel('What shall we call you?')).toBeVisible();

  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByRole('button', { name: 'Put all the windows back' }).click();
  expect(await page.evaluate(() => localStorage.getItem('deepwonder-windows'))).toBeNull();
  await page.keyboard.press('Escape');
  expect(await box(page, card)).toEqual(first);
});

test('a page can be moved, and one that is small leaves the Boat free to use', async ({ page }) => {
  await board(page, { captions: false });
  await open(page, 'logbook');
  const panel = 'dialog[open]';
  await page.waitForTimeout(300);
  const first = await box(page, panel);
  // It fills most of this screen, so it is made smaller first, with the keyboard.
  const grip = page.getByRole('button', { name: 'Change the size of this window' });
  for (let i = 0; i < 10; i++) await grip.press('ArrowLeft');
  const narrow = await box(page, panel);
  expect(first.width - narrow.width).toBeCloseTo(240, 0);
  await drag(page, { x: narrow.x + 200, y: narrow.y + 20 }, 100, 0);
  expect((await box(page, panel)).x - narrow.x).toBeCloseTo(100, 0);
  // A press on the handle moves it as well, for anybody who cannot drag.
  const before = await box(page, panel);
  await page.getByRole('button', { name: 'Move this window' }).click();
  expect((await box(page, panel)).x).not.toBeCloseTo(before.x, 0);

  await page.getByRole('button', { name: 'Make this window small' }).click();
  await expect(page.locator('.panel-body')).toBeHidden();
  expect(await overlaps(page, panel, '.deck button, .boat-top button')).toBe(0);
  await page.getByRole('button', { name: 'Missions' }).click();
  await expect(page.locator(panel).getByRole('heading', { name: 'Missions' })).toBeVisible();
  await expect(page.locator('.panel-body')).toBeVisible();
  await page.getByRole('button', { name: 'Make this window small' }).click();
  await page.keyboard.press('Escape');
  await expect(page.locator(panel)).toHaveCount(0);
});

test('on a phone a page fills the screen and has no handles', async ({ page }) => {
  await board(page);
  await page.setViewportSize({ width: 390, height: 780 });
  await open(page, 'settings');
  await expect(page.locator('dialog[open] h2')).toBeVisible();
  await expect(page.locator('.window-tool, .window-grip')).toHaveCount(0);
  expect((await box(page, 'dialog[open]')).width).toBe(390);
});
