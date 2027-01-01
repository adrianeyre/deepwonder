import { readFileSync } from 'node:fs';
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from './game';

const ui = JSON.parse(readFileSync('content/ui.json', 'utf8')) as Record<string, string>;
// The ordinary web pages about the game, which search engines read.
const PLAIN = ['how-it-works/', 'creatures/', 'creatures/clownfish/', 'dive-sites/', 'dive-sites/deep/'];

test('the ordinary pages pass the accessibility rules and fit a phone', async ({ page }) => {
  for (const width of [1280, 360]) {
    await page.setViewportSize({ width, height: 780 });
    for (const path of PLAIN) {
      await page.goto(`./${path}`);
      await expect(page.locator('h1')).toBeVisible();
      if (path === PLAIN[0]) await expect(page.locator('[data-demo] .ss-stage')).toHaveCount(5);
      const { violations } = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
        .analyze();
      expect(
        violations.map((v) => `${v.id}: ${v.nodes[0].target.join(' ')}`),
        `${path} at ${width}`,
      ).toEqual([]);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      expect(over, `${path} at ${width}`).toBeLessThanOrEqual(0);
    }
  }
});

test('the moving pictures move, can be stopped and stay still with reduced motion', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('link', { name: ui.howItWorks }).click();
  const found = page.locator('[data-demo="scan"] .book-count');
  const depth = page.locator('[data-demo="depth"] .gauge-big');
  await expect(page.locator('[data-demo="scan"] .scan-world')).toHaveAttribute('data-facing', 'true');
  await depth.scrollIntoViewIfNeeded();
  const seen = async () => (await depth.textContent()) ?? '';
  const first = await seen();
  await expect.poll(seen, { timeout: 20_000 }).not.toBe(first);
  // Stopped, each picture shows its story at the end, and stays there.
  await page.getByRole('button', { name: 'Stop the moving pictures' }).click();
  await expect(page.getByRole('button', { name: 'Play the moving pictures' })).toBeVisible();
  await expect(depth).toHaveText('600 m');
  await page.waitForTimeout(4000);
  await expect(depth).toHaveText('600 m');
  await expect(found).toContainText('3');

  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.reload();
  await expect(depth).toHaveText('600 m');
  await expect(page.getByRole('button', { name: /the moving pictures/ })).toHaveCount(0);
  await page.waitForTimeout(3000);
  await expect(depth).toHaveText('600 m');
});

test('"How it works" says everything in words when scripts are off', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ javaScriptEnabled: false, baseURL });
  const page = await context.newPage();
  await page.goto('./how-it-works/');
  await expect(page.locator('[data-demo]')).toHaveCount(5);
  for (const name of [
    'Start with a real place',
    'Go down into the dark',
    'Make it calmer',
    'Read it your way',
  ])
    await expect(page.getByRole('heading', { name })).toBeVisible();
  await expect(page.getByText(/^Moving picture:/)).toHaveCount(5);
  await context.close();
});
