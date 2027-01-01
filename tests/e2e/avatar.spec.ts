import { board, dive, expect, open, test } from './game';

const gear = (page: import('@playwright/test').Page) =>
  page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].gear);

test('a new Player can take a ready-made Avatar and skip the editor', async ({ page }) => {
  await board(page);
  await page.getByRole('button', { name: 'Choose my Avatar' }).click();
  await page.getByRole('button', { name: 'Avatar 3', exact: true }).click();
  expect((await gear(page)).look.face).toBe('f3');
  await page.getByRole('button', { name: 'Close' }).click();
  // The offer is made once.
  await expect(page.getByText('Would you like to choose your Avatar?')).toHaveCount(0);
});

test('the Avatar is changed, undone and turned with only the keyboard', async ({ page }) => {
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Body and hair' }).press('Enter');
  await expect(box.getByRole('button', { name: 'Undo' })).toBeDisabled();
  await box.getByRole('button', { name: 'Afro puffs' }).press('Enter');
  await box.getByRole('button', { name: 'Tall', exact: true }).press('Enter');
  expect((await gear(page)).look).toMatchObject({ hair: 'puffs', body: 'tall' });
  await box.getByRole('button', { name: 'Undo' }).press('Enter');
  expect((await gear(page)).look).toMatchObject({ hair: 'puffs', body: 'medium' });
  await box.getByRole('button', { name: 'Undo' }).press('Enter');
  expect((await gear(page)).look.hair).toBe('short');
  // Several aids can be worn at once.
  await box.getByRole('button', { name: 'Aids', exact: true }).press('Enter');
  await box.getByRole('button', { name: 'Behind the ear' }).press('Enter');
  await box.getByRole('button', { name: 'Running blade' }).press('Enter');
  await box.getByRole('switch', { name: 'Cochlear implant' }).press('Enter');
  await box.getByRole('button', { name: 'Everyday wheelchair' }).press('Enter');
  expect((await gear(page)).look).toMatchObject({
    hearing: 'behind',
    leg: 'blade',
    cochlear: true,
    chair: 'active',
  });
  await box.getByRole('button', { name: 'Turn right' }).press('Enter');
  await box.getByRole('img', { name: /Your Avatar/ }).press('ArrowLeft');
});

test('a locked item says how to earn it, and cannot be worn yet', async ({ page }) => {
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Dive gear' }).click();
  const shorty = box.getByRole('button', { name: /Short wetsuit/ });
  await expect(shorty).toHaveAttribute('aria-disabled', 'true');
  await expect(shorty).toContainText('Scan 3 Creatures. 0 of 3 so far.');
  await expect(shorty.locator('svg')).toBeVisible();
  await shorty.click({ force: true });
  expect((await gear(page)).look.suit.id).toBe('full');
});

test('a new item is announced on the Boat and never during a Dive', async ({ page }) => {
  await board(page);
  await page.getByRole('button', { name: 'Later' }).click();
  await dive(page, { site: 'reef', way: 'scuba' });
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, scanned: ['clownfish', 'octopus'] })),
    })),
  );
  await page.evaluate(() => window.__deepwonder.recordScan('green-sea-turtle', 'scuba'));
  await page.waitForTimeout(500);
  await expect(page.getByText('New in your Locker')).toHaveCount(0);
  await page.evaluate(() => window.__deepwonder.useGame.setState({ screen: 'boat', panel: null }));
  await expect(page.getByText('New in your Locker')).toBeVisible();
  await expect(page.locator('.fresh')).toContainText('Short wetsuit');
  await page.getByRole('button', { name: 'Open the Locker' }).click();
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Dive gear' }).click();
  await box.getByRole('button', { name: 'Short wetsuit' }).click();
  expect((await gear(page)).look.suit.id).toBe('shorty');
});

test('a posed photo of the Avatar is saved in the Logbook', async ({ page }) => {
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Waving' }).click();
  await page.waitForTimeout(1000);
  await box.getByRole('button', { name: 'Take a photo' }).click();
  await expect(box.getByText('Your photo is in the Logbook.')).toBeVisible();
  await open(page, 'logbook');
  await page.getByRole('button', { name: 'Me', exact: true }).click();
  const photo = page.getByRole('img', { name: 'Me on the Boat' });
  await expect(photo).toBeVisible();
  // It is a picture, and not one flat colour.
  expect(((await photo.getAttribute('src')) ?? '').length).toBeGreaterThan(5000);
});

test('the Submarine cabin and paint change, and are only for looks', async ({ page }) => {
  await board(page);
  const rating = () =>
    page.evaluate(() => {
      const d = window.__deepwonder.session.dive!;
      return [d.opts.rating, d.isSub()];
    });
  const seen: string[] = [];
  const ratings: unknown[] = [];
  for (const interior of ['classic', 'brass', 'modern'] as const) {
    await page.evaluate(
      (interior) =>
        window.__deepwonder.useGame.setState((s) => ({
          screen: 'boat',
          panel: null,
          profiles: s.profiles.map((p) => ({ ...p, gear: { ...p.gear, interior } })),
        })),
      interior,
    );
    await dive(page, { site: 'reef', way: 'submarine' });
    await page.waitForTimeout(1200);
    const corner = await page.screenshot({ clip: { x: 0, y: 470, width: 150, height: 200 } });
    seen.push(corner.toString('base64'));
    ratings.push(await rating());
  }
  expect(new Set(seen).size).toBe(3);
  expect(new Set(ratings.map((x) => JSON.stringify(x))).size).toBe(1);
});

test('every button by the preview is in sight on a tablet', async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 768 });
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  for (const name of ['Turn left', 'Undo', 'Waving', 'Take a photo'])
    await expect(box.getByRole('button', { name })).toBeInViewport({ ratio: 1 });
});

test('the preview stays in sight in a narrow window while the choices scroll', async ({ page }) => {
  await page.setViewportSize({ width: 600, height: 800 });
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Body and hair' }).click();
  await box.getByRole('button', { name: 'Ginger hair' }).click();
  await expect(box.getByRole('img', { name: /Your Avatar/ })).toBeInViewport({ ratio: 0.95 });
  expect((await gear(page)).look.hairColour).toBe('ginger');
});

test('poses and sections can be read aloud', async ({ page }) => {
  await board(page);
  await open(page, 'locker');
  const box = page.locator('dialog[open]');
  await box.getByRole('group', { name: 'Pose' }).getByRole('button', { name: 'Read aloud' }).click();
  await expect(page.locator('.captions')).toContainText('Pose');
});
