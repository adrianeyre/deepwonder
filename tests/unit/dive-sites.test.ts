import { describe, expect, it } from 'vitest';
import { CAPTAIN, SITES, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { Dive, type DiveOptions } from '../../src/game/dive';
import { depthRating, isOpen } from '../../src/game/progress';
import { newProfile } from '../../src/game/save';
import type { DivePlan } from '../../src/game/store';
import { SCUBA_LIMIT, brightnessAt, zoneAt } from '../../src/sim/depth';
import { v3 } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';
import { confine, seabed, slopeAt } from '../../src/sim/terrain';
import { nextLamp } from '../../src/world/lamps';
import { GLOWS } from '../../src/world/looks';

/** The acceptance criteria of the first three Dive Sites: #66, #67 and #68. */
const options: DiveOptions = {
  scanned: [],
  rating: 200,
  sonar: 0,
  calm: false,
  airLimit: false,
  scanTime: 1,
  litterDone: 0,
  density: 1,
  safetyStop: false,
};
const go = (id: string, way: DivePlan['way'], more: Partial<DiveOptions> = {}, season = 'summer') =>
  new Dive(
    { site: id, way, time: 'day', weather: 'calm', season: season as 'summer', extra: null, tide: 'low' },
    { ...options, ...more },
  );
const STEP = 1 / 30;
/** Every place on a grid of the Dive Site. */
const everywhere = (id: string) => {
  const t = site(id).terrain;
  const at: { x: number; z: number; depth: number; slope: number }[] = [];
  for (let x = -t.half + 6; x < t.half - 6; x += 4)
    for (let z = -t.half + 6; z < t.half - 6; z += 4)
      at.push({ x, z, depth: -seabed(t, x, z), slope: slopeAt(t, x, z) });
  return at;
};

describe('the tropical reef (#66)', () => {
  it('has shallows, a steep reef wall and open water over a deep seabed', () => {
    const all = everywhere('reef');
    const shallows = all.filter((p) => p.depth < 8);
    const wall = all.filter((p) => p.depth > 15 && p.depth < 55 && p.slope > 1);
    const open = all.filter((p) => p.depth > 50);
    expect(shallows.length / all.length).toBeGreaterThan(0.1);
    expect(wall.length).toBeGreaterThan(10);
    expect(open.length / all.length).toBeGreaterThan(0.1);
  });
  it('has small spaces that a Scuba diver fits into and the Submarine does not', () => {
    const d = go('reef', 'scuba');
    expect(d.caves.length).toBeGreaterThan(0);
    const pushed = (p: { x: number; y: number; z: number }, radius: number) => {
      const q = v3(p.x, p.y, p.z);
      confine(d.site.terrain, d.env.solids, q, null, radius);
      return Math.hypot(q.x - p.x, q.y - p.y, q.z - p.z);
    };
    for (const p of d.caves.flatMap((c) => c.points)) {
      expect(p.y).toBeGreaterThan(-SCUBA_LIMIT);
      expect(pushed(p, 0.45)).toBeLessThan(0.6);
      expect(pushed(p, 2.6)).toBeGreaterThan(0.6);
    }
  });
});

describe.each(['reef', 'antarctic'])('%s', (id) => {
  it('can be explored by Scuba and by Submarine, and every Creature is there both ways', () => {
    expect(site(id).ways).toEqual(expect.arrayContaining(['scuba', 'submarine']));
    for (const way of ['scuba', 'submarine'] as const) {
      // One Dive shows only some of them, so this looks at a Dive that has no limit.
      const cast = { size: Infinity };
      const here = new Set(go(id, way, { cast }).agents.map((a) => a.creature));
      for (const c of creaturesAt(id)) expect(here, `${way} ${c.id}`).toContain(c.id);
    }
  });
  it('has no Creature that lives only below where a Scuba diver can go, but for a few that came later', () => {
    // Those are for the Submarine, such as the nautilus. "pnpm test:later" finds each of them.
    for (const c of creaturesAt(id).filter((x) => !LATER.has(x.id)))
      expect(c.behaviour.depth[0], c.id).toBeLessThan(SCUBA_LIMIT);
  });
});

describe('the Antarctic Peninsula (#67)', () => {
  it('explains cold-water diving before the Dive and at the start of it', () => {
    for (const level of ['easy', 'full'] as const) {
      expect(site('antarctic').about[level]).toMatch(/dry suit/);
      expect(CAPTAIN.lines.coldWater[level]).toMatch(/dry suit/);
    }
  });
  it.each([
    ['scuba', 'summer'],
    ['submarine', 'summer'],
    ['scuba', 'winter'],
    ['submarine', 'winter'],
  ] as const)('by %s in %s, going back always ends beside open water, from under any ice', (way, season) => {
    // The largest sheets have the longest way out.
    const floes = [...go('antarctic', way, {}, season).env.floes].sort((a, b) => b.radius - a.radius);
    expect(floes.length).toBeGreaterThan(5);
    for (const f of floes.slice(0, 8)) {
      const d = go('antarctic', way, {}, season);
      d.body.pos = v3(f.pos.x, -7, f.pos.z);
      confine(d.site.terrain, d.env.solids, d.body.pos, null, 1, -1.5);
      if (d.iceAbove()) {
        // The green light leads to open water before anybody asks to go back.
        const way = d.wayOut();
        expect(d.underIce(way)).toBe(false);
        expect(way.y).toBeGreaterThan(0);
      }
      d.finish();
      let t = 0;
      for (; t < 240 && !d.ended; t += STEP) {
        d.step(STEP, noInput());
        // Nobody passes through solid ice.
        if (d.underIce(d.body.pos)) expect(d.body.pos.y).toBeLessThan(-1.6);
      }
      expect(d.ended, `${Math.round(f.pos.x)}, ${Math.round(f.pos.z)}`).toBe(true);
      expect(d.underIce(d.body.pos)).toBe(false);
    }
  });
});

describe('sea ice', () => {
  it.each(['antarctic', 'arctic', 'baikal'])('at %s is solid from below and from the side', (id) => {
    const d = go(id, 'scuba');
    const f = [...d.env.floes].sort((a, b) => b.radius - a.radius)[0];
    d.body.pos = v3(f.pos.x, -4, f.pos.z);
    for (let t = 0; t < 6; t += STEP) {
      d.step(STEP, { ...noInput(), rise: 1 });
      if (d.underIce(d.body.pos)) expect(d.body.pos.y).toBeLessThan(-1.6);
    }
    d.body.pos = v3(f.pos.x + f.radius - 0.2, 0.4, f.pos.z);
    d.step(STEP, noInput());
    expect(d.underIce(d.body.pos)).toBe(false);
  });
});

describe('the deep ocean (#68)', () => {
  const player = (points: number) => ({ ...newProfile('Coral'), points });
  /** The fewest points that give a Depth Rating. */
  const least = (metres: number) => {
    let p = 0;
    while (depthRating(player(p)) < metres) p += 5;
    return p;
  };
  it('opens with the 1,000 m Upgrade, and is for the Submarine only', () => {
    expect(site('deep').ways).toEqual(['submarine']);
    expect(isOpen(player(least(1000) - 5), site('deep'))).toBe(false);
    expect(isOpen(player(least(1000)), site('deep'))).toBe(true);
  });
  it.each([
    [1000, 'twilight'],
    [4000, 'midnight'],
  ] as const)('with the %i m Upgrade, the Submarine reaches the %s Zone and stops there', (rating, zone) => {
    const d = go('deep', 'submarine', { rating });
    for (let t = 0; t < 240; t += STEP) d.step(STEP, { ...noInput(), forward: 1, rise: -1 });
    expect(d.deepest).toBeGreaterThan(rating * 0.8);
    expect(d.deepest).toBeLessThanOrEqual(rating);
    expect(zoneAt(d.deepest - 1)).toBe(zone);
  });
  it('says why Scuba cannot go there, as does every other place that has no Scuba and is deep', () => {
    for (const s of SITES.filter((x) => x.needsRating > 200 && !x.ways.includes('scuba')))
      expect(s.whyNotScuba, s.id).toBeDefined();
  });
  it('gets darker all the way down, until only the lights are left, and Calm Mode keeps some light', () => {
    const at = [0, 100, 200, 500, 1000, 4000];
    const light = at.map((m) => brightnessAt(m));
    for (let i = 1; i < light.length; i++) expect(light[i]).toBeLessThan(light[i - 1]);
    expect(brightnessAt(1000)).toBeLessThan(0.001);
    for (const m of at.slice(2)) expect(brightnessAt(m, false, true)).toBeGreaterThan(0.3);
    expect(go('deep', 'submarine').isSub()).toBe(true);
  });
  it('gives a light of its own to every kind that glows there', () => {
    const glows = creaturesAt('deep').filter((c) => c.behaviour.special?.includes('glow'));
    expect(glows.length).toBeGreaterThan(2);
    for (const c of glows) expect(GLOWS[c.id], c.id).toBeDefined();
  });
  it('moves those lights to the animals nearest the Player', () => {
    const school = Array.from({ length: 60 }, (_, i) => ({ pos: v3(i * 10, 0, 0) }));
    const lamps = [0, 1];
    for (let turn = 0; turn < 3; turn++)
      for (const n of [0, 1]) lamps[n] = nextLamp(lamps, n, school, v3(401, 0, 0));
    expect([...lamps].sort((a, b) => a - b)).toEqual([40, 41]);
    // Nobody shares a light, and one that is still near keeps it.
    expect(nextLamp([41, 40], 0, school, v3(401, 0, 0))).toBe(41);
    expect(nextLamp([0, 1], 0, school.slice(0, 1), v3(0, 0, 0))).toBe(0);
  });
});
