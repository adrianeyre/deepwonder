import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CREATURES, SITES } from '../../src/content';
import { Creature } from '../../src/content/schema';

const pages = readdirSync('content/drafts').map((f) => ({
  file: f,
  page: Creature.parse(JSON.parse(readFileSync(`content/drafts/${f}`, 'utf8'))),
}));
const promote = (...ids: string[]) =>
  spawnSync(process.execPath, ['scripts/promote.mjs', ...ids], { encoding: 'utf8' });

describe('pages that wait for a person to check them', () => {
  it('are complete: Facts, a Quiz, and a real Dive Site', () => {
    for (const { file, page } of pages) {
      expect(`${page.id}.json`).toBe(file);
      expect(page.facts.length, page.id).toBeGreaterThanOrEqual(3);
      expect(page.quiz.length, page.id).toBeGreaterThanOrEqual(3);
      // One Fact comes from watching it. The xenophyophore is a single cell that does nothing to see.
      if (page.group !== 'single cell')
        expect(
          page.facts.some((f) => f.behaviour),
          page.id,
        ).toBe(true);
      expect(SITES.map((s) => s.id)).toContain(page.site);
    }
  });
  it('are not Creatures of the game', () => {
    const ids = new Set(CREATURES.map((c) => c.id));
    expect(pages.filter(({ page }) => ids.has(page.id))).toEqual([]);
  });
  it('are promoted all or not at all', () => {
    const ready = pages.find(({ page }) => existsSync(`public/models/${page.id}.lod0.glb`));
    const other = pages.find(({ page }) => !existsSync(`public/models/${page.id}.lod0.glb`));
    if (!ready) return;
    // One of the two cannot go in, so neither does.
    const second = other?.page.id ?? 'no-such-animal';
    expect(promote(ready.page.id, second).status).toBe(1);
    expect(existsSync(`content/drafts/${ready.file}`)).toBe(true);
    expect(existsSync(`content/creatures/${ready.file}`)).toBe(false);
    expect(promote().status).toBe(1);
  });
});
