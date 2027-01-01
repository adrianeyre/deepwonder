import { allPixels, board, dive, expect, open, test } from './game';

test('the quality level changes in the middle of a Dive, without starting again', async ({ page }) => {
  await allPixels(page);
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba', time: 'day' });
  const size = () =>
    page
      .locator('canvas')
      .first()
      .evaluate((c: HTMLCanvasElement) => c.width);
  const low = await size();
  await page.evaluate(() => {
    const g = window.__deepwonder;
    Object.assign(window, { __before: g.session.dive });
    g.useGame.setState((s) => ({ settings: { ...s.settings, quality: 'high' } }));
  });
  await expect.poll(size).toBeGreaterThan(low);
  expect(
    await page.evaluate(
      () => (window as unknown as { __before: object }).__before === window.__deepwonder.session.dive,
    ),
  ).toBe(true);
});

test('a tester can run the same route on any device and read the result', async ({ page }) => {
  test.slow();
  await board(page);
  await page.evaluate(() => (location.hash = '#perf'));
  await page.reload();
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({ settings: { ...s.settings, quality: 'low' } })),
  );
  await page.getByRole('button', { name: 'Run test route' }).click();
  await expect(page.locator('.perf output')).toContainText(/Test route: [\d.]+ fps, slowest 1% [\d.]+ fps/, {
    timeout: 150_000,
  });
  expect(await page.evaluate(() => localStorage.getItem('deepwonder-perf'))).toContain('"fps"');
});

test('a scene in an activity follows the quality level, and shows a tester its frame rate', async ({
  page,
}) => {
  test.slow();
  await allPixels(page);
  await board(page, { quality: 'high' });
  await page.evaluate(() => (location.hash = '#perf'));
  await open(page, 'activity', 'F118');
  const scene = page.locator('dialog[open] .stage');
  await expect(scene).toHaveAttribute('data-level', 'high');
  const width = () => scene.locator('canvas').evaluate((c: HTMLCanvasElement) => c.width);
  // Every canvas starts 300 pixels wide, until the scene has been given its size.
  await expect.poll(width).toBeGreaterThan(300);
  const high = await width();
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({ settings: { ...s.settings, quality: 'low' } })),
  );
  await expect(scene).toHaveAttribute('data-level', 'low');
  await expect.poll(width).toBeLessThan(high);
  await expect(scene.locator('.scene-rate')).toContainText(/[\d.]+ fps, slowest 1% [\d.]+ fps, low, \d+ s/, {
    timeout: 60_000,
  });
});
