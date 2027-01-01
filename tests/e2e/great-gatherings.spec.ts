import { board, dive, expect, open, test } from './game';

test('a Player looks round the station, then stays for a day and a night', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F66:inside');
  const box = page.locator('dialog[open]');
  for (const name of ['The pool', 'The beds', 'The window', 'The desk'])
    await box.getByRole('button', { name, exact: true }).click();
  const times = box
    .getByRole('radiogroup', { name: /Stay for a day/ })
    .or(box.getByRole('group', { name: /Stay for a day/ }));
  await times.getByText('Night', { exact: true }).click();
  await expect(box.getByText(/six bunks|six beds/)).toBeVisible();
  await times.getByText('Going home').click();
  await expect(box.getByText(/17 hours/)).toBeVisible();
  await expect(box.getByRole('heading', { name: /air/i })).toBeVisible();
});

test('a visitor stops twice on the way to the penguins, then finds the chick by what is seen', async ({
  page,
}) => {
  await board(page, { sound: false } as never);
  await open(page, 'activity', 'F71');
  const box = page.locator('dialog[open]');
  await expect(box.getByText(/28 metres/).last()).toBeVisible();
  // Nobody can listen to the chicks from here.
  await expect(box.getByRole('button', { name: 'This is the one' })).toHaveCount(0);
  await box.getByRole('button', { name: /closer/ }).click();
  await expect(box.getByText(/15 metres/).first()).toBeVisible();
  await box.getByRole('button', { name: /closer/ }).click();
  await expect(box.getByText(/7 metres/).first()).toBeVisible();
  // The shape of the call is enough. Its sound is not needed.
  const shape = (card: number) =>
    box.locator('.card').nth(card).locator('svg[role=img]').first().getAttribute('aria-label');
  const want = await shape(0);
  for (let i = 0; i < 3; i++) {
    await box.getByRole('button', { name: 'Listen', exact: true }).last().click();
    if ((await shape(1)) === want) break;
    await box.getByRole('button', { name: 'Walk right' }).click();
  }
  await box.getByRole('button', { name: 'This is the one' }).click();
  await expect(box.getByText(/found each other|together again/)).toBeVisible();
});

test('the octopus opens a jar, and a Player who is stuck can ask for hints', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F72');
  const box = page.locator('dialog[open]');
  await expect(box.getByRole('img', { name: /octopus/ })).toBeVisible();
  await box.getByRole('button', { name: 'Your turn' }).click();
  await box.getByRole('button', { name: 'Pull up' }).click();
  await expect(box.getByText(/Nothing moves/)).toBeVisible();
  await box.getByRole('button', { name: 'Hint' }).click();
  await box.getByRole('button', { name: 'Hint' }).click();
  await expect(box.getByText(/left twice|left, two times/)).toBeVisible();
  for (const act of ['Turn left', 'Turn left', 'Pull up'])
    await box.getByRole('button', { name: act }).click();
  await expect(box.getByText(/It is open/)).toBeVisible();
});

test('Calm Mode shows another encounter in place of the hunt', async ({ page }) => {
  await board(page, { calm: true });
  await open(page, 'activity', 'F73');
  const box = page.locator('dialog[open]');
  await expect(box.getByRole('img', { name: /turtle glides past/ })).toBeVisible();
  await expect(box.getByText(/Nothing is hunting here|It is quiet here/)).toBeVisible();
  await expect(box.getByText(/gannets plunge|copper sharks/i)).toHaveCount(0);
});

test('the corals release their eggs only when the light is out', async ({ page }) => {
  await board(page, { motion: 'reduce' });
  await open(page, 'activity', 'F74');
  await page.locator('dialog[open]').getByRole('button', { name: 'Start this Dive' }).click();
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3, null, {
    timeout: 60_000,
  });
  const spawning = () => page.evaluate(() => window.__deepwonder.session.dive!.quest!.spawning);
  await page.evaluate(() => {
    const d = window.__deepwonder.session.dive!;
    d.body.pos = { ...d.quest!.place! };
  });
  await page.getByRole('button', { name: /sea, the moon and the dark/ }).click();
  await expect(page.getByText(/Turn off your light/).first()).toBeVisible();
  expect(await spawning()).toBe(false);
  await page.keyboard.press('l');
  await expect.poll(spawning, { timeout: 60_000 }).toBe(true);
});

test('eight kinds of plankton can be named, and then compared to scale', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F75');
  const box = page.locator('dialog[open]');
  for (let n = 1; n <= 8; n++) {
    await box.getByRole('button', { name: /something new/ }).click();
    const choices = box.locator('.a-picks button');
    for (let i = 0; i < (await choices.count()); i++) {
      await choices.nth(i).click();
      if (await box.getByText(new RegExp(`(Identified: ${n} of|have named ${n} of)`)).count()) break;
    }
    await expect(box.getByText(new RegExp(`(Identified: ${n} of|have named ${n} of)`))).toBeVisible();
  }
  await expect(box.getByRole('img', { name: /side by side/ })).toBeVisible();
  await expect
    .poll(() => page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].activities))
    .toContain('F75');
});

test('athletics gives its results in words, with a person and with labels for estimates', async ({
  page,
}) => {
  await board(page);
  await open(page, 'activity', 'F77');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Sailfish' }).click();
  await box.getByText('Sailfish', { exact: true }).last().click();
  await box.getByRole('button', { name: /^(Start|Go)$/ }).click();
  const results = box.locator('ol li');
  await expect(results).toHaveCount(2);
  await expect(results.first()).toContainText(/Sailfish: 35 km\/h\s*Estimate/);
  await expect(results.last()).toContainText(/Person swimming: 8\.6 km\/h\s*Measured/);
});

test('a track can be followed to its end, and says that it is not live', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F78');
  const box = page.locator('dialog[open]');
  await expect(box.getByText(/not live/)).toBeVisible();
  await expect(box.getByText(/under the CC0 licence|let everyone use/)).toBeVisible();
  await box.getByRole('slider').focus();
  await page.keyboard.press('End');
  await expect(box.getByText('End of the track')).toBeVisible();
});

test('the sardine run is planned for winter, when the shoal is there', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'sardinerun', way: 'scuba', season: 'winter' });
  const sardines = await page.evaluate(
    () => window.__deepwonder.session.dive!.agents.filter((a) => a.creature === 'sardine').length,
  );
  expect(sardines).toBeGreaterThan(5);
});
