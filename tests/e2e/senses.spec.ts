import { board, expect, open, test } from './game';

test('a migration can be stopped and carried on after the browser closes', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F26');
  const box = page.locator('dialog[open]');
  await expect(box.getByText('Stop 1 / 4')).toBeVisible();
  await expect(box.getByText(/16 March and 15 July|middle of March/)).toBeVisible();
  for (let i = 0; i < 4; i++) await box.getByRole('button', { name: 'Blow bubbles' }).click();
  await box.getByRole('button', { name: /Lunge up|middle/ }).click();
  await box.getByRole('button', { name: 'Swim on north' }).click();
  await expect(box.getByText('Stop 2 / 4')).toBeVisible();
  await page.waitForTimeout(1200);
  await page.reload();
  await page.waitForFunction(() => window.__deepwonder.useGame.getState().profiles.length > 0);
  const at = await page.evaluate(
    () => (window.__deepwonder.useGame.getState().profiles[0].made.F26 as { at: number }).at,
  );
  expect(at).toBe(1);
});

test('partners that are found are kept in the Logbook', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F69');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Shrimp goby' }).click();
  await box.getByRole('button', { name: 'Snapping shrimp' }).click();
  await expect(box.getByRole('heading', { name: 'Shrimp goby + Snapping shrimp' })).toBeVisible();
  await open(page, 'logbook');
  await box.getByRole('button', { name: 'Partners' }).click();
  await expect(box.getByText('Shrimp goby + Snapping shrimp')).toBeVisible();
});

test('a click shows the hidden shape on the Sonar, by name and first in the list', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await open(page, 'activity', 'F21');
  await page.locator('dialog[open]').getByRole('button', { name: 'Start this Dive' }).click();
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.5, null, {
    timeout: 60_000,
  });
  await page.keyboard.press('q');
  await expect(page.locator('.sonar li').first()).toContainText('The shape to find');
  await expect(page.locator('.sonar .target')).toHaveCount(1);
});
