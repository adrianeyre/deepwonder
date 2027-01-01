import { describe, expect, it } from 'vitest';
import F151 from '../../content/activities/F151.json';
import F152 from '../../content/activities/F152.json';
import F158 from '../../content/activities/F158.json';
import F159 from '../../content/activities/F159.json';
import F173 from '../../content/activities/F173.json';
import F176 from '../../content/activities/F176.json';
import F178 from '../../content/activities/F178.json';
import { PAPERS } from '../../src/activities/D-paper';
import { keepNear, newSchool, school, together, type School } from '../../src/activities/F159';
import { SITES, SOURCES, creature } from '../../src/content';

/** Release 2.3. Each test names the feature whose acceptance criteria it checks. */
const ALL = { close: true, line: true, space: true };
const DT = 1 / 20;
const swim = (
  on: typeof ALL,
  seconds: number,
  steer: (t: number) => { yaw: number; pitch: number } = () => ({ yaw: 0, pitch: 0 }),
  s: School = newSchool(),
) => {
  let fewest = Infinity;
  for (let t = 0; t < seconds; t += DT) {
    school(s, on, steer(t), DT);
    if (t > 5) fewest = Math.min(fewest, together(s));
  }
  return { s, fewest };
};
/** The mean distance from each fish to its nearest neighbour. */
const gap = ({ p }: School) => {
  const n = p.length / 3;
  let sum = 0;
  for (let i = 1; i < n; i++) {
    let near = Infinity;
    for (let j = 1; j < n; j++)
      if (i !== j)
        near = Math.min(
          near,
          Math.hypot(p[i * 3] - p[j * 3], p[i * 3 + 1] - p[j * 3 + 1], p[i * 3 + 2] - p[j * 3 + 2]),
        );
    sum += near;
  }
  return sum / (n - 1);
};
/** 1 when every fish swims the same way, and near 0 when they mill about. */
const order = ({ v }: School) => {
  const sum = [0, 0, 0];
  const n = v.length / 3;
  for (let i = 1; i < n; i++) {
    const speed = Math.hypot(v[i * 3], v[i * 3 + 1], v[i * 3 + 2]);
    for (let k = 0; k < 3; k++) sum[k] += v[i * 3 + k] / speed;
  }
  return Math.hypot(...sum) / (n - 1);
};

describe('F159, steering a shoal', { timeout: 60_000 }, () => {
  const whole = newSchool().p.length / 3 - 1;
  const usual = swim(ALL, 30);
  it('follows a Player who turns, climbs and dives', () => {
    const { fewest } = swim(ALL, 40, (t) => ({
      yaw: Math.sin(t * 0.25) * 1.6,
      pitch: Math.sin(t * 0.2) * 0.4,
    }));
    expect(fewest).toBeGreaterThan(whole * 0.9);
  });
  it('swims as one, with room for each fish', () => {
    expect(order(usual.s)).toBeGreaterThan(0.85);
    expect(gap(usual.s)).toBeGreaterThan(0.4);
  });
  it('comes apart without "stay close"', () =>
    expect(together(swim({ ...ALL, close: false }, 40).s)).toBeLessThan(whole * 0.75));
  it('mills about without "swim the same way"', () =>
    expect(order(swim({ ...ALL, line: false }, 30).s)).toBeLessThan(order(usual.s) - 0.12));
  it('crowds into a knot without "do not bump"', () =>
    expect(gap(swim({ ...ALL, space: false }, 30).s)).toBeLessThan(gap(usual.s) / 3));
  it.each(['close', 'line', 'space'])('gathers again when "%s" is switched back on', (rule) => {
    const { s } = swim({ ...ALL, [rule]: false }, 30);
    expect(together(swim(ALL, 30, undefined, s).s)).toBeGreaterThan(whole * 0.9);
  });
  it('never leaves the seabed behind, and moves back without changing the shoal', () => {
    const { s } = swim(ALL, 6);
    for (let i = 0; i < s.p.length; i += 3) s.p[i] += 130;
    const before = [gap(s), together(s)];
    keepNear(s);
    expect(Math.hypot(s.p[0], s.p[2])).toBeLessThan(1);
    expect(gap(s)).toBeCloseTo(before[0], 3);
    expect(together(s)).toBe(before[1]);
  });
  it('is honest that the Player’s fish counts for more than a real one', () =>
    expect(F159.notes.some((n) => /simple model/.test(n.text.full))).toBe(true));
});

describe('the other features of release 2.3', () => {
  it.each([
    ['F151, tracks', F151.list],
    ['F152, eggs', F152.list],
  ])('%s: at least eight, each with hints, a reason and a source', (_, list) => {
    expect(list.length).toBeGreaterThanOrEqual(8);
    for (const x of list) {
      expect(x.options[x.answer], x.id).toBeDefined();
      expect(x.hints.length, x.id).toBeGreaterThan(0);
      expect(x.why.full.length, x.id).toBeGreaterThan(10);
      expect(SOURCES[x.source], x.source).toBeDefined();
    }
  });
  it('F158 starts without repeats, and adds them later', () => {
    const first = F158.levels.findIndex((l) => (l.kit as string[]).includes('rep'));
    expect(first).toBeGreaterThan(0);
    expect(F158.levels.length).toBeGreaterThan(first);
  });
  it('F173 has a postcard for every Dive Site', () =>
    expect(Object.keys(F173.cards).sort()).toEqual(SITES.map((s) => s.id).sort()));
  it('F176 has at least six Creatures to fold, each with its own instructions', () => {
    expect(PAPERS.length).toBeGreaterThanOrEqual(6);
    for (const p of PAPERS) {
      expect(creature(p.id), p.id).toBeDefined();
      expect(Object.keys(F176.extra)).toContain(p.id);
    }
  });
  it('F178 names real stations, with sources', () => {
    expect(F178.real.length).toBeGreaterThan(0);
    for (const r of F178.real) expect(SOURCES[r.note.source], r.name).toBeDefined();
  });
});
