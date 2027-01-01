import { describe, expect, it } from 'vitest';
import { SITES, creature, creaturesAt } from '../../src/content';
import { Dive, SUB_ROOM, subRoom, type DiveOptions } from '../../src/game/dive';
import { compared, rates, type RouteResult } from '../../src/game/perf-route';
import type { DivePlan } from '../../src/game/store';
import { PASTURES, plants } from '../../src/sim/plants';
import { trueDepth } from '../../src/sim/depth';
import { noInput } from '../../src/sim/swim';
import { confine, mound, seabed } from '../../src/sim/terrain';
import { v3 } from '../../src/sim/math';
import { LEVELS, SCENE_LEVELS, adapt, targetRate } from '../../src/world/quality';

const options: DiveOptions = {
  scanned: [],
  rating: 4000,
  sonar: 0,
  calm: false,
  airLimit: false,
  scanTime: 1,
  litterDone: 0,
  density: 1,
  safetyStop: false,
  // Every animal at once: how a Dive chooses some of them has tests of its own.
  cast: { size: Infinity },
};
const go = (site: string, way: DivePlan['way'], more: Partial<DiveOptions> = {}) =>
  new Dive(
    { site, way, time: 'day', weather: 'calm', season: 'summer', extra: null, tide: 'low' },
    { ...options, ...more },
  );
const STEP = 1 / 30;
const flat = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
const far = (a: { x: number; y: number; z: number }, b: { x: number; y: number; z: number }) =>
  Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

describe('the Submarine', () => {
  it.each(SITES.filter((s) => s.ways.includes('submarine')).map((s) => s.id))(
    'never comes closer to a Creature than its set distance: %s',
    (id) => {
      const d = go(id, 'submarine');
      d.step(STEP, noInput());
      for (let i = 0; i < 30 * 40; i++) {
        d.step(STEP, { ...noInput(), forward: 1, rise: i % 300 < 150 ? -0.5 : 0.3 });
        for (const a of d.agents)
          if (a.pos.y <= 0) expect(far(a.pos, d.body.pos), a.creature).toBeGreaterThan(subRoom(a) - 0.1);
      }
    },
  );
  it('gives way even to small Creatures that are attached, and does not move them', () => {
    const d = go('vents', 'submarine');
    const a = d.agents.find((x) => x.spec.style === 'fixed')!;
    const was = { ...a.pos };
    d.body.pos = v3(a.pos.x + 2.7, a.pos.y + 2.7, a.pos.z);
    d.step(STEP, noInput());
    expect(far(d.body.pos, a.pos)).toBeGreaterThan(SUB_ROOM - 0.1);
    expect(far(a.pos, was)).toBeLessThan(0.01);
  });
  it('goes round a giant clam in shallow water, where it cannot go over it', () => {
    const d = go('reef', 'submarine');
    const clam = d.agents.find((a) => a.creature === 'giant-clam')!;
    d.agents = [clam];
    clam.pos = v3(clam.pos.x, -1.5, clam.pos.z);
    Object.assign(d.body.pos, { x: clam.pos.x, y: -0.2, z: clam.pos.z + 9 });
    d.body.yaw = 0;
    for (let i = 0; i < 30 * 25 && d.body.pos.z > clam.pos.z - 5; i++) {
      d.step(STEP, { ...noInput(), forward: 1 });
      expect(far(clam.pos, d.body.pos)).toBeGreaterThan(subRoom(clam) - 0.1);
    }
    expect(d.body.pos.z).toBeLessThan(clam.pos.z - 4.9);
  });
  it('does not get stuck in the corner between two animals', () => {
    const d = go('reef', 'submarine');
    const clam = d.agents.find((a) => a.creature === 'giant-clam')!;
    const other = { ...clam, id: 9999, pos: v3(clam.pos.x + 6, -1.5, clam.pos.z) };
    clam.pos = v3(clam.pos.x, -1.5, clam.pos.z);
    d.agents = [clam, other];
    Object.assign(d.body.pos, { x: clam.pos.x + 3, y: -0.2, z: clam.pos.z + 9 });
    const goal = { x: clam.pos.x + 3, z: clam.pos.z - 14 };
    for (let i = 0; i < 30 * 40 && flat(d.body.pos, goal) > 5; i++) {
      d.body.yaw = Math.atan2(-(goal.x - d.body.pos.x), -(goal.z - d.body.pos.z));
      d.step(STEP, { ...noInput(), forward: 1 });
    }
    expect(flat(d.body.pos, goal)).toBeLessThanOrEqual(5);
  });
  it('stops at its Depth Rating', () => {
    const d = go('deep', 'submarine', { rating: 1000 });
    for (let i = 0; i < 30 * 90; i++) d.step(STEP, { ...noInput(), rise: -1 });
    expect(d.depth).toBeLessThanOrEqual(1001);
    expect(d.depth).toBeGreaterThan(900);
  });
  it.each(SITES.filter((s) => s.ways.includes('submarine')).map((s) => s.id))(
    'gets from the surface to the deepest seabed in under a minute, with the true depth on the gauge: %s',
    (id) => {
      const d = go(id, 'submarine');
      const t = d.site.terrain;
      const at = { x: 0, z: 0 };
      for (let x = -t.half + 15; x < t.half - 15; x += 5)
        for (let z = -t.half + 15; z < t.half - 15; z += 5)
          if (seabed(t, x, z) < seabed(t, at.x, at.z)) Object.assign(at, { x, z });
      Object.assign(d.body.pos, { ...at, y: -3 });
      let seconds = 0;
      let still = 0;
      while (still < 1.5 && seconds < 90) {
        const was = d.depth;
        // It stays over the deepest place, whatever the current does.
        Object.assign(d.body.pos, at);
        d.step(STEP, { ...noInput(), rise: -1 });
        seconds += STEP;
        still = d.depth - was < 0.01 ? still + STEP : 0;
        expect(d.depth).toBeCloseTo(trueDepth(d.scale, d.body.pos.y), 5);
      }
      const floor = seabed(t, d.body.pos.x, d.body.pos.z);
      expect(d.body.pos.y - floor, 'it reached the seabed').toBeLessThan(d.size + 3);
      expect(seconds - still).toBeLessThan(60);
    },
  );
  it('does not fit through a gap that a diver can swim through', () => {
    const terrain = go('deep', 'submarine').site.terrain;
    const gap = [
      { pos: v3(-3, -20, 0), radius: 1.5 },
      { pos: v3(3, -20, 0), radius: 1.5 },
    ];
    const diver = v3(0, -20, 0);
    const vessel = v3(0, -20, 0);
    confine(terrain, gap, diver, null, 0.6);
    confine(terrain, gap, vessel, null, go('deep', 'submarine').size);
    expect(far(diver, v3(0, -20, 0))).toBeLessThan(0.01);
    expect(far(vessel, v3(0, -20, 0))).toBeGreaterThan(0.5);
  });
  it('has no air limit, even when Scuba has one', () => {
    const d = go('reef', 'submarine', { airLimit: true });
    for (let i = 0; i < 30 * 60; i++) d.step(STEP, noInput());
    expect(d.air).toBe(1);
  });
});

describe('Creatures of the reef', () => {
  it('graze where their food really grows', () => {
    const d = go('reef', 'scuba');
    const corner = { x: 100, y: -2, z: 100 };
    const close: Record<string, boolean[]> = { 'green-turtle': [], parrotfish: [] };
    for (let i = 0; i < 30 * 240; i++) {
      Object.assign(d.body.pos, corner);
      d.step(STEP, noInput());
      if (i % 15) continue;
      for (const a of d.agents)
        if (a.creature in close && a.doing === 'feed' && a.descent === 0)
          close[a.creature].push(
            // At the open edge of a coral, or beside the grass.
            d.env.pastures![a.spec.eats!].some(
              (p) => flat(p.stand ?? p, a.pos) < (p.stand ? 0.6 : 1 + a.size * a.scale * 0.6),
            ),
          );
    }
    for (const [id, l] of Object.entries(close)) {
      expect(l.length, id).toBeGreaterThan(5);
      expect(l.filter(Boolean).length / l.length, id).toBeGreaterThan(0.75);
    }
  });
  it('that eat from coral have room at its edge, and are not hidden inside it', () => {
    const { pastures } = go('reef', 'scuba').env;
    const open = pastures!.coral.filter((c) => c.stand);
    expect(open.length).toBeGreaterThan(100);
    // The others are still there, because an octopus keeps out from under all of them.
    expect(pastures!.coral.length).toBeGreaterThan(open.length);
    for (const c of open) expect(flat(c, c.stand!)).toBeGreaterThan(0.6);
  });
  it('come up for air no more often than their species does', () => {
    // Seconds: a green turtle that is active breathes every few minutes, and time in the game runs faster.
    expect(creature('green-turtle')!.behaviour.breath).toBeGreaterThanOrEqual(60);
    for (const s of SITES)
      for (const c of creaturesAt(s.id))
        if (c.behaviour.breath) expect(c.behaviour.breath, c.id).toBeGreaterThanOrEqual(15);
  });
  it('live as clownfish do: one larger female, a smaller male, and home to the anemone when anybody comes', () => {
    const d = go('reef', 'scuba', { cast: { needed: ['clownfish'] } });
    const fish = d.agents.filter((a) => a.creature === 'clownfish');
    const group = fish.filter((a) => flat(a.home, fish[0].home) < 0.01);
    const sizes = group.map((a) => a.scale).sort((a, b) => b - a);
    expect(sizes[0]).toBeGreaterThan(sizes[1]);
    const a = fish[0];
    for (let i = 0; i < 30 * 12; i++) {
      Object.assign(d.body.pos, { x: a.home.x + 0.9, y: a.home.y + 0.4, z: a.home.z });
      d.step(STEP, noInput());
    }
    expect(far(a.pos, a.home)).toBeLessThan(1);
  });
});

describe('the reef', () => {
  const t = SITES.find((s) => s.id === 'reef')!.terrain;
  const share = (kind: string) => {
    const f = SITES.find((s) => s.id === 'reef')!.flora.find((x) => x.kind === kind)!;
    const l = plants(t, kind, { size: [0.7, 1.8] }, { count: 400, many: true, depth: f.depth });
    return l.filter((p) => mound(t, p.x, p.z) > 0.5).length / l.length;
  };
  it('has its corals on raised rock and its seagrass on the sand between', () => {
    expect(share('staghorn')).toBeGreaterThan(share('seagrass') + 0.3);
  });
  it('feeds every grazing Creature with something that grows there', () => {
    for (const c of creaturesAt('reef')) {
      const eats = c.behaviour.eats;
      if (!eats) continue;
      const kinds: string[] = PASTURES[eats];
      expect(SITES.find((s) => s.id === 'reef')!.flora.some((f) => kinds.includes(f.kind))).toBe(true);
    }
  });
});

describe('the automatic quality level', () => {
  it('aims for 60 frames each second on a laptop and 30 on a tablet', () => {
    expect([targetRate(false), targetRate(true)]).toEqual([60, 30]);
    expect(adapt('high', 45, 60, false)).toBe('medium');
    expect(adapt('high', 45, 30, false)).toBe('high');
    expect(adapt('medium', 24, 30, false)).toBe('low');
    expect(adapt('low', 60, 60, false)).toBe('medium');
  });
  it('never goes back up after it had to go down, and never below Low', () => {
    expect(adapt('low', 60, 60, true)).toBe('low');
    expect(adapt('low', 5, 60, true)).toBe('low');
  });
  it('gives the scenes in activities less to draw at each lower level', () => {
    const { low, medium, high } = SCENE_LEVELS;
    for (const k of ['dpr', 'ground', 'plants', 'specks', 'beams'] as const) {
      expect(low[k], k).toBeLessThan(medium[k]);
      expect(medium[k], k).toBeLessThan(high[k]);
    }
    expect(low.bias).toBeGreaterThan(medium.bias);
    expect(medium.bias).toBeGreaterThan(high.bias);
    expect(low.dpr).toBe(LEVELS.low.dpr);
  });
});

describe('the test route', () => {
  const result = (more: Partial<RouteResult> = {}): RouteResult => ({
    when: '2026-12-31T00:00:00Z',
    quality: 'high',
    screen: '1024 x 768',
    fps: 60,
    low: 50,
    ...more,
  });
  it('reports the average and the slowest hundredth', () => {
    const r = rates([...Array.from({ length: 980 }, () => 10), ...Array.from({ length: 20 }, () => 50)]);
    expect(r.low).toBe(20);
    expect(r.fps).toBeCloseTo(92.6, 1);
    expect(rates([])).toEqual({ fps: 0, low: 0 });
  });
  it('compares only results that were measured the same way', () => {
    expect(compared(result({ fps: 54 }), result())).toBe('-10% since 2026-12-31');
    expect(compared(result({ quality: 'low' }), result())).toBe('');
    expect(compared(result(), null)).toBe('');
  });
});
