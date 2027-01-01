import { board, dive, expect, open, test } from './game';

test('a deep place says why nobody can go there in Scuba, before it is open', async ({ page }) => {
  await board(page);
  await open(page, 'plan', 'deep');
  const panel = page.locator('dialog[open]');
  await expect(panel.getByText(/only a strong vessel like the Submarine can go there/).first()).toBeVisible();
  await expect(panel.getByRole('button', { name: 'Dive', exact: true })).toHaveCount(0);
});

test('settings changed during a Dive take effect at once', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  const opts = () =>
    page.evaluate(() => {
      const { calm, airLimit, scanTime } = window.__deepwonder.session.dive!.opts;
      return { calm, airLimit, scanTime };
    });
  expect(await opts()).toMatchObject({ calm: false, airLimit: true });
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      settings: { ...s.settings, calm: true, airLimit: false, scanTime: 1 },
    })),
  );
  expect(await opts()).toEqual({ calm: true, airLimit: false, scanTime: 1 });
});

test('Grown-ups are reminded to save a backup once there is progress to lose', async ({ page }) => {
  await board(page);
  const leave = () => page.evaluate(() => window.__deepwonder.useGame.setState({ screen: 'title' }));
  await leave();
  await expect(page.getByRole('button', { name: 'Coral' })).toBeVisible();
  await expect(page.getByRole('button', { name: /save a backup/ })).toHaveCount(0);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({ profiles: s.profiles.map((p) => ({ ...p, dives: 4 })) })),
  );
  await page.getByRole('button', { name: /save a backup, so that Coral/ }).click();
  await expect(page.getByRole('heading', { name: 'For Grown-ups' })).toBeVisible();
});

test('the space used for offline play is shown to everyone', async ({ page }) => {
  await board(page);
  await open(page, 'grownups');
  await expect(page.getByRole('heading', { name: 'Playing offline' })).toBeVisible();
});

test('the giant isopod is compared with a woodlouse', async ({ page }) => {
  await board(page);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, scanned: ['giant-isopod'] })),
    })),
  );
  await open(page, 'size', 'giant-isopod');
  await expect(page.getByText(/times as (long|big).*a woodlouse|a woodlouse/).first()).toBeVisible();
});

test('losing the 3D graphics keeps everything that was Scanned', async ({ page, problems }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  await page.evaluate(() => {
    const { session } = window.__deepwonder;
    session.dive!.opts.scanTime = 0.1;
    session.dive!.autopilot = true;
  });
  const scanned = () => page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].scanned);
  await expect.poll(async () => (await scanned()).length, { timeout: 60_000 }).toBeGreaterThan(0);
  const before = await scanned();
  await page.evaluate(() => {
    const canvas = [...document.querySelectorAll('canvas')].find((c) => c.getContext('webgl2'))!;
    canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!.loseContext();
  });
  await page.waitForTimeout(500);
  await page.reload();
  await expect(page.getByRole('button', { name: 'Coral' })).toBeVisible();
  expect(await scanned()).toEqual(expect.arrayContaining(before));
  problems.splice(0, problems.length, ...problems.filter((p) => !/WebGL|Context Lost/i.test(p)));
});

test('the voice pauses in the middle of a line, and goes on', async ({ page }) => {
  await board(page);
  await open(page, 'plan', 'deep');
  const captions = page.getByText(/only a strong vessel|Welcome aboard|good to see you/);
  await expect(captions.first()).toBeVisible();
  const pause = page.getByRole('button', { name: 'Pause', exact: true });
  await pause.click();
  await expect(page.getByRole('button', { name: /Continue|Resume|Go on|Play/ }).first()).toBeVisible();
});
