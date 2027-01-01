import { board, dive, expect, follow, letGo, open, reload, take, test } from './game';

test('a new Player dives, Scans, reads the Logbook and comes back to find it saved', async ({
  page,
  problems,
}) => {
  await board(page, { scanTime: 0.5 });
  await take(page, 'reef-first-dive');
  await page.getByRole('button', { name: 'Plan a Dive' }).click();
  await page.getByRole('button', { name: 'Dive', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Back to the Boat' })).toBeVisible({ timeout: 60_000 });
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3);

  // Swimming forward moves the diver.
  const at = () => page.evaluate(() => ({ ...window.__deepwonder.session.dive!.body.pos }));
  const start = await at();
  await page.keyboard.down('w');
  await expect
    .poll(async () => Math.hypot((await at()).x - start.x, (await at()).z - start.z), { timeout: 30_000 })
    .toBeGreaterThan(1);
  await page.keyboard.up('w');

  await follow(page, 'clownfish');
  const scanned = () =>
    page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].scanned as string[]);
  await expect.poll(scanned, { timeout: 60_000 }).toContain('clownfish');
  await letGo(page);

  await page.keyboard.press('b');
  await expect
    .poll(() => page.evaluate(() => window.__deepwonder.useGame.getState().screen), { timeout: 60_000 })
    .toBe('boat');

  await reload(page, problems);
  await page.getByRole('button', { name: 'Coral' }).click();
  await page.getByRole('button', { name: 'Logbook' }).click();
  await expect(page.getByRole('button', { name: 'Clownfish' })).toBeVisible();
});

test('a click on the water swims there', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  const at = () => page.evaluate(() => ({ ...window.__deepwonder.session.dive!.body.pos }));
  const start = await at();
  await page.mouse.click(560, 300);
  await expect
    .poll(async () => Math.hypot((await at()).x - start.x, (await at()).z - start.z), { timeout: 30_000 })
    .toBeGreaterThan(1);
});

test('the Submarine dives at night', async ({ page }) => {
  await board(page, {}, 300);
  await dive(page, { site: 'reef', way: 'submarine', time: 'night' });
  await expect(page.getByRole('button', { name: 'Sonar', exact: false }).first()).toBeVisible();
});

test('progress can be saved to a file and opened again', async ({ page, problems }) => {
  await board(page, {}, 120);
  await open(page, 'grownups');
  // A small sum keeps the page for grown-ups.
  const sum = (await page.locator('label[for=gate]').innerText()).match(/\d+/g)!.map(Number);
  await page.locator('#gate').fill(String(sum[0] * sum[1]));
  await page.locator('#gate').press('Enter');
  const [file] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Save a backup' }).first().click(),
  ]);
  const path = await file.path();
  // A different device: nobody has played here before.
  await page.evaluate(() => window.__deepwonder.useGame.setState({ profiles: [], current: null }));
  await reload(page, problems);
  await page.locator('input[type=file]').first().setInputFiles(path);
  await expect(page.getByRole('button', { name: 'Coral' })).toBeVisible();
  expect(await page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].points)).toBe(120);
});

test('the Logbook and activities still work when the browser has no 3D graphics', async ({
  page,
  problems,
}) => {
  await page.addInitScript(() => {
    // oxlint-disable-next-line typescript/unbound-method -- It is called with its canvas below.
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: []) {
      return kind.startsWith('webgl') ? null : (get as (...a: unknown[]) => null).call(this, kind, ...rest);
    } as typeof get;
  });
  await board(page);
  await page.getByRole('button', { name: 'Logbook' }).click();
  await expect(page.getByRole('heading', { name: 'Logbook' })).toBeVisible();
  // The browser and React both report the missing graphics. Nothing else may go wrong.
  // Firefox gives React's report without its message.
  problems.splice(0, problems.length, ...problems.filter((p) => !/WebGL|^console: Error$/.test(p)));
});
