import AxeBuilder from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { board, dive, expect, open, test } from './game';

const rules = async (page: Page, where: string) => {
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect.soft(violations.map((v) => `${where} ${v.id}: ${v.nodes[0].html.slice(0, 160)}`)).toEqual([]);
};
const PANELS =
  'settings grownups credits sources map plan missions logbook quiz size awards locker photos activities'.split(
    ' ',
  );

test('every page passes the accessibility rules', async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto('./');
  await rules(page, 'title');
  await board(page, { motion: 'reduce' }, 3000);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({
        ...p,
        scanned: ['clownfish', 'octopus', 'green-turtle', 'manta-ray'],
      })),
    })),
  );
  await rules(page, 'boat');
  for (const p of PANELS) {
    await open(page, p);
    await expect(page.locator('dialog[open] h2').first()).toBeVisible();
    await page.waitForTimeout(200);
    await rules(page, p);
  }
  await open(page, 'creature', 'octopus');
  await expect(page.locator('dialog[open] h2').first()).toBeVisible();
  await rules(page, 'creature');
});

test('every page that the footer opens passes the accessibility rules', async ({ page }) => {
  await page.goto('./');
  for (const id of ['changelog', 'privacy', 'terms', 'cookies', 'accessibility']) {
    await open(page, 'policy', id);
    await expect(page.locator('dialog[open] h2').first()).toBeVisible();
    await rules(page, id);
  }
});

test('the pages about Creatures and Dive Sites pass the accessibility rules', async ({ page }) => {
  for (const at of ['creatures/', 'creatures/clownfish/', 'dive-sites/', 'dive-sites/reef/']) {
    await page.goto(`./${at}`);
    await expect(page.locator('h1')).toBeVisible();
    await rules(page, at);
    await page.setViewportSize({ width: 320, height: 700 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth), at).toBeLessThanOrEqual(320);
    await page.setViewportSize({ width: 1024, height: 700 });
  }
});

test('the Dive screen passes the accessibility rules', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  await rules(page, 'dive');
});

test('every page fits a small screen with text at twice the size', async ({ page }) => {
  await board(page, { textSize: 2, motion: 'reduce' }, 3000);
  await page.setViewportSize({ width: 640, height: 900 });
  for (const p of PANELS) {
    await open(page, p);
    const body = page.locator('dialog[open] .panel-body');
    await expect(body).toBeVisible();
    expect.soft(await body.evaluate((b) => b.scrollWidth - b.clientWidth), p).toBeLessThanOrEqual(1);
  }
});

test('the game can be started and a page opened and closed with only the keyboard', async ({ page }) => {
  await page.goto('./');
  await page.getByLabel('What shall we call you?').focus();
  await page.keyboard.type('Coral');
  await page.keyboard.press('Enter');
  const book = page.getByRole('button', { name: 'Logbook' });
  for (let i = 0; i < 30 && !(await book.evaluate((b) => b === document.activeElement)); i++)
    await page.keyboard.press('Tab');
  await expect(book).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'Logbook' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.locator('dialog[open]')).toHaveCount(0);
  await expect(book).toBeFocused();
});

test('one switch is enough to reach and press a button', async ({ page }) => {
  await board(page, { oneSwitch: true, switchSpeed: 0.6 });
  await page.waitForFunction(() => {
    const box = [...document.querySelectorAll<HTMLElement>('.switch-box')].find(
      (b) => b.style.display === 'block',
    );
    const target = [...document.querySelectorAll('button')].find((b) => b.textContent?.includes('Logbook'));
    if (!box || !target) return false;
    const a = box.getBoundingClientRect();
    const b = target.getBoundingClientRect();
    return Math.abs(a.left + 5 - b.left) < 2 && Math.abs(a.top + 5 - b.top) < 2;
  });
  await page.keyboard.press('Space');
  await expect(page.getByRole('heading', { name: 'Logbook' })).toBeVisible();
});

test('unplugging a gamepad pauses the Dive', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  await page.evaluate(() => window.dispatchEvent(new Event('gamepaddisconnected')));
  await expect(page.locator('dialog[open]')).toBeVisible();
  const seconds = () => page.evaluate(() => window.__deepwonder.session.dive!.seconds);
  await page.waitForTimeout(300);
  const at = await seconds();
  await page.waitForTimeout(700);
  expect(await seconds()).toBe(at);
});
