import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import reviews from '../../content/reviews.json';
import { CREATURES, SOURCES } from '../../src/content';
import { EVERY_LIFE, LATER, LIFE } from '../../src/content/life';
import { waits } from '../../src/content/release';
import { BADGES } from '../../src/game/progress';
import { newProfile } from '../../src/game/save';
import { look } from '../../src/world/looks';
import { waiting } from '../../scripts/release-content.mjs';

/** Every page that has been written, whether or not somebody has checked it. */
const PAGES = readdirSync('content/creatures').map(
  (f) => JSON.parse(readFileSync(`content/creatures/${f}`, 'utf8')) as (typeof CREATURES)[number],
);
const both = PAGES.filter((p) => EVERY_LIFE.some((l) => l.id === p.id));

/** These hold as they are, and with SHOW_UNCHECKED=1, which opens every page for whoever checks it. */
describe('Creatures whose Facts nobody has checked yet', () => {
  it('are Supporting Life and nothing else: in the sea, but without a page or a Scan', () => {
    for (const { id } of both) {
      expect(
        LIFE.some((l) => l.id === id),
        id,
      ).toBe(waits(id));
      expect(
        CREATURES.some((c) => c.id === id),
        id,
      ).toBe(!waits(id));
    }
    expect(CREATURES.length + waiting().length).toBe(PAGES.length);
  });
  it('wait until there is a review, and only then', () => {
    const open = process.env.SHOW_UNCHECKED === '1';
    for (const { id } of both) expect(waits(id), id).toBe(!open && !(id in reviews));
    for (const p of PAGES) if (!both.includes(p)) expect(waits(p.id), p.id).toBe(false);
  });
  it('swim with the same model and in the same way before and after', () => {
    for (const p of both) {
      const l = EVERY_LIFE.find((x) => x.id === p.id)!;
      expect(l.kind, p.id).toBe('animal');
      if (l.kind === 'animal') expect(l.behaviour, p.id).toEqual(p.behaviour);
      expect(look(p.id).motion, p.id).toBeDefined();
    }
  });
  it('have pages that are ready: sources, questions, and something to see them do', () => {
    for (const p of both) {
      expect(p.facts.length, p.id).toBeGreaterThanOrEqual(4);
      expect(p.quiz.length, p.id).toBeGreaterThanOrEqual(3);
      expect(
        p.facts.some((f) => f.behaviour),
        p.id,
      ).toBe(true);
      for (const f of [...p.facts, p.diet, p.range, p.status, p.size])
        expect(SOURCES[f.source], `${p.id}: ${f.source}`).toBeDefined();
    }
  });
  it('take no Badge away from somebody who has met every Creature that came before them', () => {
    const before = CREATURES.filter((c) => !LATER.has(c.id)).map((c) => c.id);
    const p = { ...newProfile('a'), scanned: before };
    const all = { ...p, scanned: CREATURES.map((c) => c.id) };
    const earned = (who: typeof p) => BADGES.filter((b) => b.earned(who)).map((b) => b.id);
    const first = CREATURES.filter((c) => !LATER.has(c.id)).length;
    expect(first).toBe(117);
    for (const id of earned(all).filter((b) => !/^(ten|twenty|fifty|hundred)/.test(b)))
      expect(earned(p), id).toContain(id);
  });
});
