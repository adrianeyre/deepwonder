import { board, expect, open, test } from './game';

test('a classroom link opens its topic, and a wrong link opens the first screen', async ({ page }) => {
  await board(page);
  await page.goto('about:blank');
  await page.goto('./#class=reef.F69');
  await page.getByRole('button', { name: 'Coral' }).click();
  await expect(page.locator('dialog[open] h2')).toBeVisible();
  for (const bad of ['#class=nowhere.F69', '#class=reef.%3Cscript%3E', '#class=']) {
    await page.goto('about:blank');
    await page.goto(`./${bad}`);
    await page.getByRole('button', { name: 'Coral' }).click();
    await expect(page.locator('.boat')).toBeVisible();
    await expect(page.locator('dialog[open]')).toHaveCount(0);
  }
});

test('draft languages are not offered until a fluent speaker has checked them', async ({ page }) => {
  await board(page);
  await open(page, 'settings');
  await expect(page.locator('dialog[open] h2')).toBeVisible();
  for (const name of ['Cymraeg', 'Français', 'Español'])
    await expect(page.locator('dialog[open]').getByText(name, { exact: true })).toHaveCount(0);
});
