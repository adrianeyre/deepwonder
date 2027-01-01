import AxeBuilder from '@axe-core/playwright';
import { readFileSync, readdirSync } from 'node:fs';
import { board, expect, open, test } from './game';

const ids = readdirSync('content/activity-lists').flatMap((f) =>
  (JSON.parse(readFileSync(`content/activity-lists/${f}`, 'utf8')) as { id: string }[]).map((a) => a.id),
);
const GROUP = 12;
for (let i = 0; i < ids.length; i += GROUP) {
  const some = ids.slice(i, i + GROUP);
  test(`activities ${some[0]} to ${some.at(-1)} open, pass the accessibility rules and fit a phone`, async ({
    page,
  }) => {
    test.setTimeout(240_000);
    await board(page, { motion: 'reduce' }, 20_000);
    for (const id of some)
      await test.step(id, async () => {
        await open(page, 'activity', id);
        const box = page.locator('dialog[open]');
        await expect(box.locator('h2').first()).toBeVisible();
        await expect(box.getByRole('alert')).toHaveCount(0);
        await page.waitForTimeout(250);
        const { violations } = await new AxeBuilder({ page })
          .include('dialog[open]')
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
          .analyze();
        expect.soft(violations.map((v) => `${id} ${v.id}: ${v.nodes[0].html.slice(0, 160)}`)).toEqual([]);
        await page.setViewportSize({ width: 390, height: 800 });
        const over = await box.evaluate((d) => {
          const body = d.querySelector('.panel-body') ?? d;
          return body.scrollWidth - body.clientWidth;
        });
        expect.soft(over, `${id} is wider than a phone`).toBeLessThanOrEqual(1);
        await page.setViewportSize({ width: 1024, height: 700 });
        await open(page, '');
      });
  });
}
