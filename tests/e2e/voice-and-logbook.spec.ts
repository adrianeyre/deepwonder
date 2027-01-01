import AxeBuilder from '@axe-core/playwright';
import { board, expect, open, test } from './game';

/** The acceptance criteria of the Logbook (#51) and of narration and captions (#55). */
const PAGES = 8;

test('every page of the Logbook can be heard, passes the accessibility rules and is reached by keyboard', async ({
  page,
}) => {
  test.setTimeout(180_000);
  await board(page, { motion: 'reduce' });
  await open(page, 'logbook');
  const pages = page.locator('dialog[open] fieldset').first().getByRole('button');
  const names = await pages.allInnerTexts();
  expect(names.length).toBe(PAGES);
  for (let i = 0; i < names.length; i++) {
    // Only the keyboard is used.
    await pages.nth(i).focus();
    await page.keyboard.press('Enter');
    await expect(pages.nth(i)).toHaveAttribute('aria-pressed', 'true');
    const read = page.locator('dialog[open] .panel-body').getByRole('button', { name: /^Read aloud/ });
    // A new Player has found nothing yet, and the page still has something to say.
    await expect(read.first(), names[i]).toBeVisible();
    await read.first().focus();
    await page.keyboard.press('Enter');
    await expect(page.locator('dialog[open] .captions p'), names[i]).not.toBeEmpty();
    const { violations } = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect.soft(violations.map((v) => `${names[i]} ${v.id}: ${v.nodes[0].html.slice(0, 160)}`)).toEqual([]);
  }
});

test('a Creature that has not been found gives a kind hint, which can be heard, and never its name', async ({
  page,
}) => {
  await board(page, { level: 'easy' });
  await open(page, 'logbook');
  const card = page.locator('.cards .unknown').first();
  await expect(card).toContainText('Not found yet');
  await expect(card).not.toContainText(/fail|wrong|missed/i);
  const hint = await card.locator('small').innerText();
  await card.getByRole('button').click();
  await expect(page.locator('dialog[open] .captions p')).toHaveText(hint);
  await expect(page.locator('dialog[open]').getByText('Clownfish')).toHaveCount(0);
});

test('the reading level changes the page that is open', async ({ page }) => {
  await board(page, { level: 'full' });
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, scanned: ['octopus'] })),
    })),
  );
  for (const p of ['creature', 'size', 'quiz']) {
    await open(page, p, p === 'quiz' ? undefined : 'octopus');
    const body = page.locator('dialog[open] .panel-body');
    const levels = body.locator('fieldset', { hasText: 'Reading level' }).getByRole('button');
    await expect(levels, p).toHaveCount(2);
    await levels.first().click();
    expect(await page.evaluate(() => window.__deepwonder.useGame.getState().settings.level)).toBe('easy');
    await levels.last().click();
    expect(await page.evaluate(() => window.__deepwonder.useGame.getState().settings.level)).toBe('full');
  }
});

test('captions follow the chosen size, and the voice can be controlled without them', async ({ page }) => {
  await board(page);
  const set = (settings: object) =>
    page.evaluate(
      (settings) =>
        window.__deepwonder.useGame.setState((s) => ({ settings: { ...s.settings, ...settings } })),
      settings,
    );
  await open(page, 'plan', 'deep');
  const words = page.locator('dialog[open] .captions p');
  await expect(words).toBeVisible();
  const size = () => words.evaluate((p) => parseFloat(getComputedStyle(p).fontSize));
  const normal = await size();
  await set({ captionSize: 2 });
  await expect.poll(size).toBeCloseTo(normal * 2, 0);

  await set({ captionSize: 1, captions: false });
  await expect(words).toHaveCount(0);
  const press = (name: string) => page.locator('dialog[open]').getByRole('button', { name, exact: true });
  await press('Pause').click();
  await press('Carry on').click();
  await press('Say that again').click();
  await expect(press('Pause')).toBeVisible();
  await press('Stop').click();
  await expect(press('Pause')).toHaveCount(0);
});

test('turning narration off stops what is being said', async ({ page }) => {
  await board(page);
  await open(page, 'plan', 'deep');
  await expect(page.locator('dialog[open] .captions')).toBeVisible();
  await open(page, 'settings');
  await expect(page.locator('dialog[open] .captions')).toBeVisible();
  await page.getByRole('switch', { name: 'Narration' }).click();
  await expect(page.locator('dialog[open] .captions')).toHaveCount(0);
});
