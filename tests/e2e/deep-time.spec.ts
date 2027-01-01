import type { Page } from '@playwright/test';
import cretaceous from '../../content/sites/cretaceous.json' with { type: 'json' };
import vents from '../../content/sites/vents.json' with { type: 'json' };
import ui from '../../content/ui.json' with { type: 'json' };
import { board, dive, expect, open, test } from './game';

/** Release 1.5, Deep Time: the hydrothermal vents (F11) and the Prehistoric Dive (F27). */
const fact = (s: { facts: { id: string; text: { full: string } }[] }, id: string) =>
  s.facts.find((f) => f.id === id)!.text.full;
const sheet = (page: Page) => page.locator('dialog[open]');

test('F11: the vents are locked for a new Player, and open with the 4,000 m Depth Rating for the Submarine only', async ({
  page,
}) => {
  await board(page);
  await open(page, 'plan', 'vents');
  await expect(sheet(page).getByRole('button', { name: 'Dive', exact: true })).toHaveCount(0);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, points: 20_000 })),
    })),
  );
  await expect(sheet(page).getByRole('button', { name: 'Dive', exact: true })).toBeVisible();
  await expect(sheet(page).locator('.ways button')).toHaveCount(1);
  await expect(sheet(page).locator('.ways button')).toContainText('Submarine');
  await expect(sheet(page).getByText(vents.whyNotScuba.full)).toBeVisible();
  // The Facts can be read before the Dive, each with its source.
  await expect(sheet(page).getByRole('heading', { name: ui.factsHere })).toBeVisible();
  for (const f of vents.facts) await expect(sheet(page).getByText(f.text.full)).toBeVisible();
});

test('F11: the Captain explains the smoke, then how life survives without sunlight', async ({ page }) => {
  await board(page, { narration: false }, 20_000);
  await dive(page, { site: 'vents', way: 'submarine' });
  await page.evaluate(() => {
    const d = window.__deepwonder.session.dive!;
    const v = d.env.vents![0];
    d.body.pos = { x: v.pos.x, y: v.pos.y + 5, z: v.pos.z + 12 };
  });
  await expect(page.getByText(fact(vents, 'smoke'))).toBeVisible();
  await expect(page.getByText(fact(vents, 'no-sunlight'))).toBeVisible({ timeout: 60_000 });
});

test('F27: the Prehistoric Dive is labelled before and during it, and says that nothing here is a dinosaur', async ({
  page,
}) => {
  await board(page, { narration: false }, 20_000);
  await open(page, 'plan', 'cretaceous');
  await expect(sheet(page).getByText(ui.reconstruction)).toBeVisible();
  await expect(sheet(page).getByText(fact(cretaceous, 'together'))).toBeVisible();
  await sheet(page).getByRole('button', { name: 'Dive', exact: true }).click();
  await expect(page.getByText(fact(cretaceous, 'not-dinosaurs'))).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(ui.reconstruction)).toBeVisible();
});

test('F27: the Logbook says that these animals are known from fossils, and not from their senses', async ({
  page,
}) => {
  await board(page, {}, 20_000);
  await page.evaluate(() =>
    window.__deepwonder.useGame.setState((s) => ({
      profiles: s.profiles.map((p) => ({ ...p, scanned: ['mosasaur'], seen: ['mosasaur:tail'] })),
    })),
  );
  await open(page, 'creature', 'mosasaur');
  await expect(sheet(page).getByText(ui.reconstruction)).toBeVisible();
  await expect(sheet(page).getByText(ui.fossilIdea).first()).toBeVisible();
  await expect(sheet(page).getByText(ui.interpretation)).toHaveCount(0);
});

test('Shift and ` open everything, and lock it again when pressed again', async ({ page }) => {
  await board(page);
  await open(page, 'plan', 'vents');
  const go = sheet(page).getByRole('button', { name: 'Dive', exact: true });
  await expect(go).toHaveCount(0);
  await page.keyboard.press('Shift+Backquote');
  await expect(go).toBeVisible();
  await expect(page.getByText(ui.unlockedAll)).toBeVisible();
  await page.keyboard.press('Shift+Backquote');
  await expect(go).toHaveCount(0);
  await page.keyboard.press('Shift+Backquote');
  await go.click();
  await page.waitForFunction(() => window.__deepwonder.session.dive?.opts.rating === 4000);
});
