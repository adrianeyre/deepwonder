import AxeBuilder from '@axe-core/playwright';
import { board, dive, expect, open, test } from './game';

test('the Player chooses the time, weather and season on the Boat, and sees what is different', async ({
  page,
}) => {
  await board(page);
  await open(page, 'plan', 'reef');
  const box = page.locator('dialog[open]');
  await expect(box.getByRole('heading', { name: 'What is different now' })).toHaveCount(0);
  await box.getByText('Time of day, weather and season').click();
  await box.getByText('Night', { exact: true }).click();
  await box.getByText('Storm', { exact: true }).click();
  await box.getByText('Winter', { exact: true }).click();
  await expect(box.getByRole('heading', { name: 'What is different now' })).toBeVisible();
  await expect(box.getByText('Not here now')).toHaveCount(1);
  await expect(box.getByText('Resting now')).toHaveCount(3);
  const { violations } = await new AxeBuilder({ page }).include('dialog[open]').analyze();
  expect(violations.map((v) => v.id)).toEqual([]);
  await box.getByRole('button', { name: 'Dive', exact: true }).click();
  await page.waitForFunction(() => (window.__deepwonder.session.dive?.seconds ?? 0) > 0.3, null, {
    timeout: 60_000,
  });
  const plan = await page.evaluate(() => window.__deepwonder.session.dive!.plan);
  expect(plan).toMatchObject({ time: 'night', weather: 'storm', season: 'winter' });
});

test('a Mission says when its animal is away', async ({ page }) => {
  await board(page);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      // The reef Mission that needs the octopus.
      profiles: s.profiles.map((p) => ({ ...p, mission: 'reef-hide-and-seek' })),
    })),
  );
  await open(page, 'plan', 'reef');
  const box = page.locator('dialog[open]');
  await box.getByText('Time of day, weather and season').click();
  await expect(box.getByText(/Your Mission needs/)).toHaveCount(0);
  await box.getByText('Night', { exact: true }).click();
  await expect(box.getByText(/Your Mission needs the .*octopus/i)).toBeVisible();
});

test('camouflage hints build up, with words for every sound, and nothing runs out', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F24');
  const box = page.locator('dialog[open]');
  const notes = box.locator('p.note');
  await expect(notes).toHaveCount(0);
  for (let n = 1; n <= 3; n++) {
    await box.getByRole('button', { name: 'Hint', exact: true }).click();
    await expect(notes).toHaveCount(n);
  }
  await expect(notes.first()).toContainText('right');
  // The Captain's caption shows that the hint is also spoken.
  await expect(page.locator('.captions')).toContainText('It is somewhere inside the circle.');
  await box.getByRole('button', { name: 'On the right' }).click();
  await expect(box.getByText('You found it!')).toBeVisible();
});

test('the before-and-after slider works by keyboard, and ends with a recovery and something to do', async ({
  page,
}) => {
  await board(page);
  await open(page, 'activity', 'F50');
  const box = page.locator('dialog[open]');
  for (const topic of ['Coral bleaching', 'Plastic', 'Overfishing']) {
    await box.getByRole('button', { name: topic }).click();
    const slider = box.getByRole('slider');
    await slider.focus();
    await expect(slider).toHaveValue('0');
    await page.keyboard.press('End');
    await expect(slider).toHaveValue('1');
    await box.getByRole('button', { name: 'Show the recovery' }).click();
    await expect(box.getByRole('heading', { name: 'A real recovery' })).toBeVisible();
    await expect(box.getByRole('heading', { name: 'What you can do' })).toBeVisible();
  }
});

test('Calm Mode gives the gentle rescue, which still ends with the real advice', async ({ page }) => {
  await board(page, { calm: true });
  await open(page, 'activity', 'F49');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'A stranded dolphin' }).click();
  await expect(box.getByText(/swimming close to the beach/)).toBeVisible();
  await expect(box.getByText(/come ashore/)).toHaveCount(0);
  await box.getByRole('button', { name: 'Let us watch quietly from the beach' }).click();
  await box.getByRole('button', { name: 'Next step' }).click();
  await box.getByRole('button', { name: /Count how often/ }).click();
  await box.getByRole('button', { name: 'Next step' }).click();
  await expect(box.getByText(/01825 765546/)).toBeVisible();
  await expect(box.getByText(/Keep well back/)).toBeVisible();
});

test('coral grows between Dives, one real year at a time', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F48');
  const box = page.locator('dialog[open]');
  await box.getByRole('button', { name: 'Hang the broken pieces on the frame' }).click();
  await expect(box.getByText('Planted today')).toBeVisible();
  for (const text of ['1 year has passed', '2 years have passed']) {
    await dive(page, { site: 'reef', way: 'scuba' });
    await page.evaluate(() => window.__deepwonder.useGame.setState({ screen: 'boat' }));
    await open(page, 'activity', 'F48');
    await expect(box.getByText(text)).toBeVisible();
  }
});

test('reef surveys stay on the device and can be compared', async ({ page }) => {
  await board(page);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({
        ...p,
        made: {
          F91: {
            done: ['transect'],
            surveys: [
              { at: 1_790_000_000_000, mine: { parrotfish: 3 }, real: { parrotfish: 4, 'giant-clam': 7 } },
              { at: 1_791_000_000_000, mine: { parrotfish: 6 }, real: { parrotfish: 6, 'giant-clam': 7 } },
            ],
          },
        },
      })),
    })),
  );
  await open(page, 'activity', 'F91');
  const last = page.getByRole('row', { name: /Change since the last survey/ });
  await expect(last.getByRole('cell').first()).toHaveText('+2');
  await expect(page.getByText(/never sent anywhere/)).toBeVisible();
});
