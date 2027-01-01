import { board, dive, expect, open, take, test } from './game';

test('a visited Dive Site, the Logbook and bedtime mode work without a connection', async ({
  page,
  context,
  problems,
}) => {
  test.setTimeout(150_000);
  await board(page);
  // The game keeps itself first, then takes control of the page.
  await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 60_000 });
  await dive(page, { site: 'reef', way: 'scuba' });
  // Polled, because waitForFunction does not wait for the answer of an async function.
  await expect
    .poll(
      () =>
        page.evaluate(async () => {
          const c = await caches.open('deepwonder-site-reef');
          return !!(await c.match(new URL('ready', document.baseURI).href));
        }),
      { timeout: 60_000 },
    )
    .toBe(true);

  await context.setOffline(true);
  await page.reload();
  await page.getByRole('button', { name: 'Coral' }).click();
  await dive(page, { site: 'reef', way: 'scuba' });
  await page.evaluate(() => window.__deepwonder.useGame.setState({ screen: 'boat' }));
  await open(page, 'map');
  await expect(page.getByText('Ready offline').first()).toBeVisible();
  for (const id of ['F98', 'F188']) {
    await open(page, 'activity', id);
    await expect(page.locator('dialog[open] h2').first()).toBeVisible();
    await expect(page.locator('dialog[open]').getByRole('alert')).toHaveCount(0);
  }
  await context.setOffline(false);
  // Files for places that were never visited cannot arrive, and the game says so instead of failing.
  problems.splice(0, problems.length, ...problems.filter((p) => !/Failed to fetch|ERR_INTERNET/.test(p)));
});

test('without a connection, a Dive shows only animals that are saved', async ({
  page,
  context,
  problems,
}) => {
  test.setTimeout(150_000);
  await board(page);
  await take(page, 'reef-first-dive');
  await page.waitForFunction(() => !!navigator.serviceWorker.controller, null, { timeout: 60_000 });
  await dive(page, { site: 'reef', way: 'scuba' });
  const there = () => page.evaluate(() => [...window.__deepwonder.session.dive!.creatures.keys()]);
  expect(await there()).toContain('parrotfish');
  await expect
    .poll(
      () =>
        page.evaluate(async () => {
          const c = await caches.open('deepwonder-site-reef');
          return !!(await c.match(new URL('ready', document.baseURI).href));
        }),
      { timeout: 60_000 },
    )
    .toBe(true);
  // As if the parrotfish had not been in any Cast yet.
  await page.evaluate(async () => {
    const c = await caches.open('deepwonder-site-reef');
    await c.delete(new URL('models/parrotfish.lod0.glb', document.baseURI).href);
  });
  await context.setOffline(true);
  await page.reload();
  await page.getByRole('button', { name: 'Coral' }).click();
  await dive(page, { site: 'reef', way: 'scuba' });
  const now = await there();
  expect(now).not.toContain('parrotfish');
  expect(now).toContain('clownfish');
  await context.setOffline(false);
  problems.splice(0, problems.length, ...problems.filter((p) => !/Failed to fetch|ERR_INTERNET/.test(p)));
});

test('the first load is under 15 MB', async ({ page }) => {
  let bytes = 0;
  page.on('response', async (r) => {
    if (r.request().serviceWorker()) return;
    bytes += Number(r.headers()['content-length'] ?? (await r.body().catch(() => Buffer.alloc(0))).length);
  });
  await page.goto('./');
  await expect(page.getByRole('button', { name: 'Go aboard' })).toBeVisible();
  await page.waitForLoadState('networkidle');
  expect(bytes / 1e6).toBeLessThan(15);
});
