import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CAPTAIN, CHECKED_LANGUAGES, CREATURES, LANGUAGES, MISSIONS, SITES } from '../../src/content';
import { LATER } from '../../src/content/life';
import { FIRST_24 } from './first';

const text = readFileSync('docs/guides/feature-list.md', 'utf8');
const rows = [...text.matchAll(/^\| F(\d+) \|[^|]+\|[^|]+\| (.+?) \|/gm)];

describe('the feature list', () => {
  it('has every feature from F1 to F200 once, in order', () => {
    expect(rows.map((r) => Number(r[1]))).toEqual(Array.from({ length: 200 }, (_, i) => i + 1));
  });
  it('points to files that exist, and names the one feature that is not built', () => {
    const missing = rows.filter((r) => {
      const file = /\.\.\/\.\.\/([^)]+)/.exec(r[2])?.[1];
      return !file || !existsSync(file);
    });
    expect(missing.map((r) => `F${r[1]}`)).toEqual(['F99']);
  });
});

describe('the content', () => {
  it('has the Dive Sites, Creatures, Missions, signals and languages that the product document promises', () => {
    expect(SITES).toHaveLength(19);
    expect(CREATURES.filter((c) => !LATER.has(c.id))).toHaveLength(117);
    expect(CAPTAIN.signals.length).toBeGreaterThanOrEqual(6);
    expect(Object.keys(LANGUAGES)).toEqual(['en', 'cy', 'fr', 'es']);
    // A draft is offered only after a fluent speaker has checked it.
    for (const l of ['cy', 'fr', 'es'] as const) {
      const { checked } = JSON.parse(readFileSync(`tools/languages/${l}.json`, 'utf8')) as {
        checked: boolean;
      };
      expect(CHECKED_LANGUAGES.includes(l), l).toBe(checked);
    }
    for (const id of ['reef', 'antarctic', 'deep'])
      expect(MISSIONS.filter((m) => m.site === id).length, id).toBeGreaterThanOrEqual(5);
  });
  it('leads to all of the first 24 Creatures through Missions', () => {
    const named = new Set(MISSIONS.flatMap((m) => m.goals.map((g) => g.creature)));
    expect(
      Object.values(FIRST_24)
        .flat()
        .filter((id) => !named.has(id)),
    ).toEqual([]);
  });
  it('has a Mission that needs both Scuba and the Submarine', () => {
    expect(MISSIONS.some((m) => ['scuba', 'submarine'].every((w) => m.goals.some((g) => g.way === w)))).toBe(
      true,
    );
  });
});
