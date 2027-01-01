import { describe, expect, it } from 'vitest';
import F112 from '../../content/activities/F112.json';
import F115 from '../../content/activities/F115.json';
import F116 from '../../content/activities/F116.json';
import F118 from '../../content/activities/F118.json';
import F119 from '../../content/activities/F119.json';
import F122 from '../../content/activities/F122.json';
import F125 from '../../content/activities/F125.json';
import F127 from '../../content/activities/F127.json';
import F129 from '../../content/activities/F129.json';
import F130 from '../../content/activities/F130.json';
import { LENGTH, bloom, drift, windowAt } from '../../src/activities/F118';
import { SOURCES, creature } from '../../src/content';

/** Release 2.1. Each test names the feature whose acceptance criteria it checks. */
const sourced = (id: string | undefined) => expect(SOURCES[id ?? ''], id).toBeDefined();

describe('F118, the jellyfish bloom', () => {
  const spots = bloom();
  it('is a large bloom', () => expect(spots.length).toBeGreaterThanOrEqual(150));
  it.each([false, true])('leaves the Submarine a clear way through (calm motion: %s)', (calm) => {
    let closest = Infinity;
    for (const p of spots)
      for (let s = 0; s <= LENGTH; s += 0.2) {
        const at = drift(p, s, calm);
        const w = windowAt(s / LENGTH);
        closest = Math.min(closest, Math.hypot(at.x - w.x, at.y - w.y, at.z - w.z) - p.size / 2);
      }
    expect(closest).toBeGreaterThan(0.6);
  });
  it('lifts each jellyfish as its bell squeezes, and lets it sink as the bell opens', () => {
    for (const p of spots.slice(0, 40)) {
      // Without the slow wander of the current, which is the same for both moments.
      const lift = (s: number) => drift(p, s, false).y - Math.sin(s * 0.1 + p.start) * 0.4;
      for (let s = 0; s < 8; s += 0.05) {
        const squeezing = Math.cos(drift(p, s, false).beat) < -0.1;
        const opening = Math.cos(drift(p, s, false).beat) > 0.1;
        const up = lift(s + 0.001) - lift(s - 0.001);
        if (squeezing) expect(up).toBeGreaterThan(0);
        if (opening) expect(up).toBeLessThan(0);
      }
    }
  });
  it('pulses gently, about once in two to five seconds, and never flashes by', () => {
    for (const p of spots) {
      expect((Math.PI * 2) / p.rate).toBeGreaterThan(2);
      expect((Math.PI * 2) / p.rate).toBeLessThan(5);
    }
  });
  it('says what to do about a sting at both reading levels, from the NHS', () => {
    const stings = F118.notes.filter((n) => n.source === 'd-nhs-stings');
    expect(stings).toHaveLength(3);
    for (const level of ['easy', 'full'] as const) {
      const all = stings.map((n) => n.text[level]).join(' ');
      for (const word of [/lifeguard/, /seawater/, /very warm water/, /\bice\b/, /999/, /touch/])
        expect(all, level).toMatch(word);
    }
  });
});

describe('the other features of release 2.1', () => {
  it('F112, F116 and F119 explain what is seen, with sources', () => {
    for (const f of [F112, F116, F119])
      for (const n of [...f.parts, ...f.notes] as { source?: string; fact?: boolean }[])
        if (n.fact) sourced(n.source);
  });
  it('F115 has at least three patterns to decode, each described in words', () => {
    expect(F115.rounds.length).toBeGreaterThanOrEqual(3);
    for (const p of F115.patterns) expect(p.words.full.length).toBeGreaterThan(10);
    for (const r of F115.rounds) sourced(r.source);
  });
  it('F122 follows oxygen through gills and lungs in the same number of steps', () =>
    expect(F122.stepsG).toHaveLength(F122.stepsL.length));
  it('F125 has at least three Creatures, seen from above, below and the side', () => {
    expect(F125.animals.length).toBeGreaterThanOrEqual(3);
    for (const a of F125.animals) expect(creature(a), a).toBeDefined();
    expect(Object.keys(F125.views).sort()).toEqual(['above', 'below', 'side']);
  });
  it('F127 matches at least eight mouths, and explains every one', () => {
    expect(F127.items.length).toBeGreaterThanOrEqual(8);
    const bins = F127.bins.map((b) => b.id);
    for (const i of F127.items) {
      expect(bins).toContain(i.bin);
      expect(i.why.full.length).toBeGreaterThan(10);
      sourced(i.source);
    }
  });
  it('F129 gives hints, and says how scientists get their samples', () => {
    expect(F129.hints.length).toBeGreaterThan(0);
    sourced(F129.honest.source);
  });
  it('F130 compares the eyes of at least four Creatures', () => {
    expect(F130.eyes.filter((e) => e.creature).length).toBeGreaterThanOrEqual(4);
    for (const e of F130.eyes) sourced(e.source);
  });
});
