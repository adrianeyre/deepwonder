import { board, expect, open, test } from './game';

test('a treasure hunt has a chart that follows the diver, and hints on request', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F44');
  await page.getByRole('button', { name: 'Start this Dive' }).first().click();
  const chart = page.locator('.paper-chart');
  await expect(chart).toContainText('You are in square E6.', { timeout: 60_000 });
  await page.evaluate(() => {
    window.__deepwonder.session.dive!.body.pos.x = -24;
  });
  await expect(chart).toContainText('You are in square B');
  await page.getByRole('button', { name: 'Hint' }).click();
  await expect(page.locator('.quest .note')).toContainText('compass');
});

test('the scooter explains its noise, and goes away again', async ({ page }) => {
  await board(page);
  await page.evaluate(() => window.__deepwonder.startDive());
  await page.getByRole('button', { name: /Use scooter/ }).click();
  await expect(page.getByText('The scooter is fast but noisy.').first()).toBeVisible();
  await page.getByRole('button', { name: /Put scooter away/ }).click();
  await expect(page.getByRole('button', { name: /Use scooter/ })).toBeVisible();
});

test('the Logbook says why real wrecks are left alone', async ({ page }) => {
  await board(page);
  await open(page, 'logbook');
  await page.getByRole('button', { name: 'Shipwrecks' }).click();
  await expect(page.getByRole('heading', { name: 'Why real wrecks are left alone' })).toBeVisible();
  await expect(page.getByText(/Real wrecks belong to history/)).toBeVisible();
  await expect(page.getByText('You have not explored a wreck yet.')).toBeVisible();
});

test('a hologram habitat shows every hologram, a few at a time, and is saved', async ({ page }) => {
  await board(page);
  const reef = [
    'clownfish',
    'green-turtle',
    'manta-ray',
    'octopus',
    'parrotfish',
    'seahorse',
    'giant-clam',
    'blacktip-reef-shark',
  ];
  await page.evaluate(
    (ids) =>
      window.__deepwonder.useGame.setState((s) => ({
        profiles: s.profiles.map((p) => ({ ...p, scanned: ids })),
      })),
    reef,
  );
  await open(page, 'activity', 'F45');
  await page.getByRole('button', { name: 'Arrange them all by where I Scanned them' }).click();
  await page.getByRole('button', { name: 'Look', exact: true }).click();
  const more = page.getByRole('button', { name: /1 of 2/ });
  await expect(more).toBeVisible();
  await more.click();
  await expect(page.getByRole('button', { name: /2 of 2/ })).toBeVisible();
  await page.waitForTimeout(400);
  await page.reload();
  const placed = await page.evaluate(
    () => (window.__deepwonder.useGame.getState().profiles[0].made.F45 as { placed: object }).placed,
  );
  expect(Object.keys(placed)).toHaveLength(8);
});

test('the robotic arm works by keyboard, and stops at living things', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F59');
  await page.getByRole('button', { name: 'Take a sample here' }).click();
  await expect(page.getByText('Collected: Middle water')).toBeVisible();
  // Down to the seabed from here is where the coral grows.
  const forward = page.getByRole('button', { name: 'Arm forward' });
  const down = page.getByRole('button', { name: 'Arm down' });
  await forward.focus();
  for (let i = 0; i < 3; i++) await page.keyboard.press('Enter');
  await down.focus();
  for (let i = 0; i < 6; i++) await page.keyboard.press('Enter');
  for (const tool of ['Water bottle', 'Mud tube']) {
    await page.getByRole('button', { name: tool }).click();
    await page.getByRole('button', { name: 'Take a sample here' }).click();
    await expect(page.getByText(/coral is alive/)).toBeVisible();
  }
  await expect(page.getByText(/^Collected/)).toHaveCount(0);
});

test('two Players share a Scan, and even the help needs both of them', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F96');
  const box = page.locator('dialog[open]');
  await box.getByText('Help from the ring').click();
  // The Pilot steers up beside the first Creature. The ring drifts towards it, and the Spotter does nothing yet.
  // At the top of the picture and a little to the right, the Creature is in range wherever it drifts.
  await page.keyboard.down('KeyD');
  await page.waitForTimeout(500);
  await page.keyboard.up('KeyD');
  await page.keyboard.down('KeyW');
  await page.waitForTimeout(4000);
  await page.keyboard.up('KeyW');
  await expect(box.getByText('The ring needs to be on the Clownfish.')).toBeVisible();
  await page.waitForTimeout(6000);
  await expect(box.getByText('The ring needs to be on the Clownfish.')).toBeVisible();
  // Then the Spotter puts the ring on it, and the Scan is made by both.
  const picture = box.locator('canvas').first();
  const size = (await picture.boundingBox())!;
  await picture.click({ position: { x: (350 / 760) * size.width, y: (135 / 420) * size.height } });
  await expect(box.locator('li', { hasText: 'Clownfish' })).toBeVisible();
  await page.getByRole('button', { name: 'Swap jobs' }).click();
  await expect(page.getByText('Left-hand player: Spotter')).toBeVisible();
});

test('bedtime mode dims, ends by itself and does not start again', async ({ page }) => {
  await page.clock.install();
  await board(page, { narration: false });
  await open(page, 'activity', 'F98');
  await page.getByRole('button', { name: 'Begin the drift' }).click();
  await expect(page.getByText(/It is night, and the sea is calm/).first()).toBeVisible();
  for (let i = 0; i < 13; i++) await page.clock.runFor(19_100);
  await expect(page.getByText(/Goodnight, and sleep well/)).toBeVisible();
  await page.clock.runFor(300_000);
  await expect(page.getByText(/Goodnight, and sleep well/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Begin the drift' })).toHaveCount(0);
  const done = await page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].activities);
  expect(done).not.toContain('F98');
});
