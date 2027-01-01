import { board, expect, open, test } from './game';
import type { Page } from '@playwright/test';

const box = (page: Page) => page.locator('dialog[open]');
const start = async (page: Page, id: string, nth = 0) => {
  await open(page, 'activity', id);
  await box(page).getByRole('button', { name: 'Start this Dive' }).nth(nth).click();
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.5, null, {
    timeout: 60_000,
  });
};

test('the kit check is offered before a Scuba Dive, and can be skipped only after the first time', async ({
  page,
}) => {
  await board(page);
  await open(page, 'plan', 'reef');
  await box(page).getByRole('button', { name: 'Do the kit check' }).click();
  const skip = box(page).getByRole('button', { name: 'I know this. Skip the kit check.' });
  await expect(box(page).getByText('How do you check that the BCD works?')).toBeVisible();
  await expect(skip).toHaveCount(0);
  // A wrong answer is explained, and the right one is still open.
  await box(page).getByRole('button', { name: 'Check that the colour matches your fins.' }).click();
  await expect(box(page).locator('.note', { hasText: 'The colour makes no difference' })).toBeVisible();
  for (const answer of [
    /Press the inflate button/,
    /Fasten it, and check/,
    /That every clip is fastened/,
    /Check that the valve is fully open/,
    /Point it out/,
  ]) {
    await box(page).getByRole('button', { name: answer }).click();
    const next = box(page).getByRole('button', { name: /^Check: / });
    if (await next.count()) await next.click();
  }
  await expect(box(page).getByText(/Every piece is checked/)).toBeVisible();
  await skip.click();
  await expect(box(page).getByText('You can do the kit check again at any time.')).toBeVisible();
});

test('the compass gives the heading and the way to turn in words', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await start(page, 'F56');
  await expect(page.locator('.quest .facing')).toHaveText('You are facing north (0°).');
  await expect(page.locator('.quest .bearing')).toContainText('Swim north (0°).');
  await page.evaluate(() => (window.__deepwonder.session.dive!.body.yaw = -Math.PI / 2));
  await expect(page.locator('.quest .facing')).toHaveText('You are facing east (90°).');
  await page.keyboard.down('w');
  await expect(page.locator('.quest .bearing')).toContainText('Turn left');
  await page.keyboard.up('w');
});

test('the ice dive always says where the hole is, and that it needs special training', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await start(page, 'F58');
  await expect(page.locator('.dive .label.top')).toContainText('special training');
  await page.evaluate(() => {
    const d = window.__deepwonder.session.dive!;
    d.body.pos.z += 30;
    d.body.pos.y = -6;
    d.body.yaw = 0;
  });
  await expect(page.locator('.quest .hole')).toHaveText(/Follow the green light to the hole: \d+ m, ahead\./);
});

test('the safety stop tells the real length, and can be cut short', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await start(page, 'F57');
  await page.evaluate(() => (window.__deepwonder.session.dive!.deepest = 14));
  await page.getByRole('button', { name: 'Back to the Boat' }).click();
  const stop = page.locator('.quest.stop');
  await expect(stop).toContainText('Real divers wait here for 3 minutes');
  await expect(page.locator('.quest:not(.stop)')).toBeHidden();
  await stop.getByRole('button').click();
  await expect(box(page).getByRole('heading', { name: 'Drift dive' })).toBeVisible({ timeout: 30_000 });
});

test('a map of the seabed grows with each Sonar pulse, and an unfinished one is kept', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await start(page, 'F62');
  await expect(page.locator('.quest .relief')).toBeVisible();
  await expect(page.locator('.quest .mapped')).toHaveText(/^0% mapped/);
  await page.keyboard.press('q');
  await expect(page.locator('.quest .mapped')).toHaveText(/^[1-9]\d*% mapped\. The nearest gap is /);
  await page.getByRole('button', { name: 'Back to the Boat' }).click();
  await expect(box(page).getByRole('img', { name: /A solid map of/ })).toBeVisible({ timeout: 60_000 });
  const kept = () =>
    page.evaluate(
      () =>
        (window.__deepwonder.useGame.getState().profiles[0].made.F62 as { maps: { reef: number[] } }).maps
          .reef.length,
    );
  const n = await kept();
  expect(n).toBeGreaterThan(4);
  await page.waitForTimeout(400);
  await page.reload();
  await page.waitForFunction(() => window.__deepwonder.useGame.getState().profiles.length > 0);
  expect(await kept()).toBe(n);
});

test('the ballast puzzle floats, sinks and hovers by its weight', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F61');
  const picture = (words: RegExp) => box(page).getByRole('img', { name: words });
  await expect(picture(/It floats at the surface/)).toBeVisible();
  // It bobs for a moment first. Wait for each step to settle, as a child would.
  await page.waitForTimeout(3000);
  await box(page).getByRole('button', { name: 'Fill the tank with water' }).click();
  await expect(picture(/It sinks/)).toBeVisible();
  await expect(picture(/It rests on the seabed/)).toBeVisible({ timeout: 40_000 });
  await box(page).getByRole('button', { name: 'Blow all the water out with air' }).click();
  await expect(picture(/It rises.*Depth: [123]\d met/)).toBeVisible();
  await expect(picture(/Depth: (2\d|3[0-4]) metres/)).toBeVisible({ timeout: 20_000 });
  // 6,250 kg, two weights and 3,500 kg of water are the same as the water pushed aside.
  await box(page).getByRole('slider', { name: 'Water in the tank' }).fill('3500');
  await expect(picture(/It hovers/)).toBeVisible({ timeout: 20_000 });
  await expect(box(page).getByText(/Archimedes/)).toBeVisible({ timeout: 20_000 });
});

test('a repair is explained once it works, and hints are there to ask for', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F60');
  await box(page).getByRole('button', { name: 'Hint' }).click();
  await expect(box(page).getByText(/only flows around a complete loop/)).toBeVisible();
  await box(page).getByRole('group', { name: 'Gap A' }).getByRole('button', { name: 'Copper wire' }).click();
  await box(page).getByRole('group', { name: 'Gap B' }).getByRole('button', { name: 'Rubber band' }).click();
  await expect(box(page).getByText(/Metals are conductors/)).toHaveCount(0);
  await box(page).getByRole('group', { name: 'Gap B' }).getByRole('button', { name: 'Steel spoon' }).click();
  await expect(box(page).getByText(/Metals are conductors/)).toBeVisible();
});

test('sailing waits to be asked with reduced motion, and the map is always there', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await open(page, 'activity', 'F63');
  const boat = box(page).getByRole('img', { name: /The Boat from above/ });
  await expect(boat).toHaveAccessibleName(/Speed 0\.0 knots/);
  await page.waitForTimeout(1500);
  await expect(boat).toHaveAccessibleName(/Speed 0\.0 knots/);
  await box(page).getByRole('button', { name: 'Sail for ten seconds' }).click();
  await expect(boat).toHaveAccessibleName(/Speed [1-9]/);
  await box(page).getByRole('button', { name: 'Travel by map instead' }).click();
  await expect(box(page).getByRole('heading', { name: 'World map' })).toBeVisible();
});

test('Pip reacts to a discovery in words, and can be quiet and still', async ({ page }) => {
  await board(page);
  await page.evaluate(() => window.__deepwonder.recordScan('manta-ray', 'scuba'));
  await open(page, 'activity', 'F65');
  await expect(box(page).getByText(/She cannot be released/)).toBeVisible();
  await box(page).getByRole('button', { name: 'Manta ray' }).click();
  await expect(box(page).getByText(/makes herself small/)).toBeVisible();
  for (const name of ['Pip’s sounds', 'Pip’s movements']) {
    const toggle = box(page).getByRole('checkbox', { name }).or(box(page).getByRole('switch', { name }));
    await expect(toggle).toBeChecked();
    await box(page).getByText(name, { exact: true }).click();
    await expect(toggle).not.toBeChecked();
  }
});
