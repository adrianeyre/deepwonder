import { readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import release from '../../content/release.json';
import reviews from '../../content/reviews.json';
import { ACTIVITIES } from '../../src/activities';
import { CREATURES, MISSIONS, SITES, has, reviewed } from '../../src/content';
import { waiting } from '../../scripts/release-content.mjs';
import { BADGES, UPGRADES } from '../../src/game/progress';

describe('what the first Players see', () => {
  it('is everything: all 19 Dive Sites, every Creature and every activity', () => {
    const files = (d: string) => readdirSync(`content/${d}`).length;
    expect(SITES).toHaveLength(19);
    // One that nobody has checked yet is Supporting Life until somebody does.
    expect(CREATURES).toHaveLength(files('creatures') - waiting().length);
    expect(ACTIVITIES.length).toBeGreaterThan(140);
    expect(ACTIVITIES.map((x) => x.id)).toContain('F195');
  });
  it('leaves out only what was removed from the roadmap', () => {
    const out = Object.keys(release.features).filter((f) => !has(f));
    expect(out).toEqual(['F99', 'F194']);
  });
  it('says that no expert has reviewed the Facts, until one has', () => {
    // Only a review marked as an expert's counts, so the owner's own check never hides the note.
    const checks = reviews as Record<string, { expert?: boolean }>;
    for (const c of CREATURES) expect(reviewed(c.id), c.id).toBe(checks[c.id]?.expert === true);
  });
  it('has only Missions that can be finished, and enough of them for every Upgrade', () => {
    const ids = new Set(CREATURES.map((c) => c.id));
    for (const m of MISSIONS)
      for (const g of m.goals)
        if (g.creature) expect(ids.has(g.creature), `${m.id}: ${g.creature}`).toBe(true);
    const points = MISSIONS.reduce((n, m) => n + m.reward, 0) + Math.floor(CREATURES.length / 4);
    expect(points).toBeGreaterThanOrEqual(UPGRADES.at(-1)!.points);
  });
  it('offers every Badge', () => {
    const ids = BADGES.map((b) => b.id);
    for (const b of ['fifty-scans', 'world-traveller', 'word-collector', 'curious-mind', 'boat-scientist'])
      expect(ids).toContain(b);
    expect(ids).toContain('reef-guide');
  });
});

describe('the list of releases', () => {
  it('says the same as the product document', () => {
    const prd = readFileSync('docs/product-requirements-document/deepwonder-prd.md', 'utf8');
    const rows = [...prd.matchAll(/^\| (F\d+) \|.*\| (\d\.\d|Removed) \|$/gm)];
    expect(rows).toHaveLength(200);
    expect(release.features).toEqual(
      Object.fromEntries(rows.map((r) => [r[1], r[2] === 'Removed' ? null : r[2]])),
    );
  });
});
