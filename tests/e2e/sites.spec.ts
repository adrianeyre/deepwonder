import { readFileSync, readdirSync } from 'node:fs';
import { board, dive, test, expect } from './game';

const sites = readdirSync('content/sites').map(
  (f) =>
    JSON.parse(readFileSync(`content/sites/${f}`, 'utf8')) as { id: string; name: string; ways: string[] },
);
for (const s of sites)
  test(`${s.name} opens and runs`, async ({ page }) => {
    await board(page, {}, 20_000);
    await dive(page, { site: s.id, way: s.ways[0] as 'scuba' });
    const count = await page.evaluate(() => window.__deepwonder.session.dive!.agents.length);
    expect(count).toBeGreaterThan(5);
    // Something is drawn: the picture is not one flat colour.
    const shot = await page.screenshot();
    expect(shot.length).toBeGreaterThan(12_000);
  });
