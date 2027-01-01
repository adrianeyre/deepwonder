import { describe, expect, it } from 'vitest';
import { AIR_SECONDS, airNotice, breathe } from '../../src/sim/air';
import {
  DOINGS,
  populate,
  stepCreatures,
  type BehaviourSpec,
  type Surroundings,
} from '../../src/sim/creatures';
import { sceneDepth, trueDepth, zoneAt, type DepthScale } from '../../src/sim/depth';
import { dist, rng, v3 } from '../../src/sim/math';
import { inView, noScan, stepScan, type Scannable } from '../../src/sim/scan';
import { ping } from '../../src/sim/sonar';
import { HANDLING, makeBody, noInput, steerTo, swim } from '../../src/sim/swim';
import { confine, seabed, type TerrainSpec } from '../../src/sim/terrain';

const terrain: TerrainSpec = { kind: 'reef', seed: 11, half: 110, shallow: 3, deep: 62 };
const env: Surroundings = { terrain, solids: [], floes: [], holes: [] };
const dt = 1 / 60;

describe('swimming', () => {
  it('levels the view when the Player stops looking up or down', () => {
    const b = makeBody();
    swim(b, { ...noInput(), pitch: 0.9 }, HANDLING.scuba, dt);
    expect(b.pitch).toBeCloseTo(0.9);
    for (let i = 0; i < 60 * 8; i++) swim(b, noInput(), HANDLING.scuba, dt);
    expect(Math.abs(b.pitch)).toBeLessThan(0.02);
  });
  it('never turns upside down and never goes faster than its limit', () => {
    const b = makeBody();
    for (let i = 0; i < 600; i++)
      swim(b, { forward: 1, strafe: 1, rise: 1, yaw: 0.1, pitch: 0.2 }, HANDLING.scuba, dt);
    expect(b.pitch).toBeLessThan(Math.PI / 2);
    expect(Math.hypot(b.vel.x, b.vel.y, b.vel.z)).toBeLessThanOrEqual(HANDLING.scuba.speed + 1e-6);
  });
  it('moves straight up and down, and starts smoothly', () => {
    const b = makeBody(v3(0, -10, 0));
    swim(b, { ...noInput(), rise: 1 }, HANDLING.scuba, dt);
    expect(b.vel.y).toBeLessThan(0.3);
    for (let i = 0; i < 60; i++) swim(b, { ...noInput(), rise: 1 }, HANDLING.scuba, dt);
    expect(b.pos.y).toBeGreaterThan(-9);
    expect(b.pos.x).toBeCloseTo(0);
  });
  it('swims to a tapped place and stops there', () => {
    const b = makeBody(v3(0, -5, 0));
    const goal = v3(12, -9, 14);
    for (let i = 0; i < 60 * 40; i++) swim(b, steerTo(b, goal, 1, dt) ?? noInput(), HANDLING.scuba, dt);
    expect(dist(b.pos, goal)).toBeLessThan(1.6);
  });
});

describe('depth', () => {
  const scale: DepthScale = [
    [30, 30],
    [60, 200],
    [130, 1000],
    [330, 4000],
  ];
  it('shows true depth and converts back', () => {
    expect(trueDepth(scale, -330)).toBe(4000);
    expect(trueDepth(scale, -sceneDepth(scale, 640) * -1)).toBeCloseTo(640);
    expect(trueDepth(scale, 1)).toBe(0);
  });
  it('names every Zone', () => {
    expect([10, 200, 1000, 4000, 6000].map(zoneAt)).toEqual([
      'sunlight',
      'twilight',
      'midnight',
      'abyssal',
      'hadal',
    ]);
  });
  it('reaches 4,000 m in under a minute', () => {
    expect(330 / HANDLING.submarine.speed).toBeLessThan(60);
  });
});

describe('terrain', () => {
  it('keeps the Player out of the seabed and inside the area', () => {
    const p = v3(500, -500, -500);
    confine(terrain, [], p, v3(), 0.6);
    expect(p.y).toBeGreaterThanOrEqual(seabed(terrain, p.x, p.z) + 0.59);
    expect(Math.abs(p.x)).toBeLessThan(terrain.half);
  });
  it('gives the reef shallow water and a wall that passes 30 m', () => {
    expect(seabed(terrain, 0, 90)).toBeGreaterThan(-12);
    expect(seabed(terrain, 0, -95)).toBeLessThan(-40);
  });
});

describe('air', () => {
  it('lasts about ten minutes and warns three times', () => {
    let air = 1;
    const notices: (string | null)[] = [];
    for (let t = 0; t < AIR_SECONDS; t++) {
      const next = breathe(air, 1, false);
      const n = airNotice(air, next);
      if (n) notices.push(n);
      air = next;
    }
    expect(notices).toEqual(['half', 'low', 'return']);
    expect(breathe(0.5, 100, true)).toBe(0.5);
  });
});

describe('Scan', () => {
  const fish: Scannable = { id: 1, creature: 'clownfish', pos: v3(0, 0, -5), size: 0.1 };
  it('takes about three seconds, and a glance away does not start again', () => {
    const s = noScan();
    for (let i = 0; i < 90; i++) stepScan(s, [{ item: fish, score: 1 }], dt);
    const half = s.progress;
    for (let i = 0; i < 30; i++) stepScan(s, [], dt);
    expect(s.progress).toBeGreaterThan(half * 0.7);
    let done: string | null = null;
    let steps = 0;
    while (!done && steps++ < 300) done = stepScan(s, [{ item: fish, score: 1 }], dt);
    expect(done).toBe('clownfish');
  });
  it('only counts what is in front and in range', () => {
    expect(inView(v3(), 0, 0, fish, 11)).toBeGreaterThan(0.5);
    expect(inView(v3(), Math.PI, 0, fish, 11)).toBeLessThanOrEqual(0);
    expect(inView(v3(0, 0, 40), 0, 0, fish, 11)).toBe(0);
  });
});

describe('sonar', () => {
  it('points the right way and does not name what has not been Scanned', () => {
    const [e] = ping(v3(), 0, [{ creature: 'orca', pos: v3(-20, 0, 0) }], new Set(), 70);
    expect(e.bearing).toBeGreaterThan(1);
    expect(e.creature).toBeNull();
    expect(ping(v3(), 0, [{ creature: 'orca', pos: v3(-20, 0, 0) }], new Set(['orca']), 70)[0].creature).toBe(
      'orca',
    );
  });
});

describe('Creatures', () => {
  const turtle: BehaviourSpec = {
    style: 'roam',
    count: 1,
    depth: [2, 20],
    speed: 1.2,
    shy: 2.5,
    breath: 20,
    special: ['feed', 'rest'],
  };
  const run = (spec: BehaviourSpec, seconds: number, player = v3(500, 0, 0), size = 1, calm = false) => {
    const agents = populate(env, [{ creature: 'x', size, spec }], 5);
    const r = rng(1);
    const seen = new Set<string>();
    let closest = Infinity;
    for (let i = 0; i < seconds * 30; i++) {
      stepCreatures(agents, env, { pos: player, noise: 1, calm, keepAway: 0 }, 1 / 30, r);
      for (const a of agents) {
        seen.add(a.doing);
        closest = Math.min(closest, dist(a.pos, player));
        expect(a.pos.y).toBeGreaterThanOrEqual(seabed(terrain, a.pos.x, a.pos.z) - 0.05);
        expect(Number.isFinite(a.pos.x + a.pos.y + a.yaw)).toBe(true);
      }
    }
    return { agents, seen, closest };
  };
  it('surfaces to breathe, then dives again', () => {
    const { seen, agents } = run(turtle, 120);
    expect(seen).toContain('surface');
    expect(seen).toContain('rest');
    expect(agents[0].air).toBeGreaterThan(0);
  });
  it('keeps its distance from the Player', () => {
    const start = populate(env, [{ creature: 'x', size: 1, spec: turtle }], 5)[0].pos;
    const { agents } = run(turtle, 20, { ...start, x: start.x + 1 });
    expect(dist(agents[0].pos, { ...start, x: start.x + 1 })).toBeGreaterThan(1.05);
  });
  it('closes a giant clam when something passes over it, and opens it again', () => {
    const clam: BehaviourSpec = {
      style: 'fixed',
      count: 1,
      depth: [2, 20],
      speed: 0,
      shy: 2,
      special: ['close'],
    };
    const pos = populate(env, [{ creature: 'x', size: 1, spec: clam }], 5)[0].pos;
    expect(run(clam, 3, { ...pos, y: pos.y + 1 }).agents[0].doing).toBe('close');
    expect(run(clam, 3).agents[0].doing).toBe('hold');
  });
  it('has no behaviour that attacks the Player', () => {
    expect(DOINGS.filter((d) => /attack|bite|chase/.test(d))).toEqual([]);
  });
  it('hides hunting in Calm Mode', () => {
    const seal: BehaviourSpec = {
      style: 'roam',
      count: 1,
      depth: [2, 30],
      speed: 2,
      shy: 2,
      special: ['hunt'],
      hunts: 'x',
    };
    expect(run(seal, 200).seen).toContain('hunt');
    expect(run(seal, 200, v3(500, 0, 0), 1, true).seen).not.toContain('hunt');
  });
  it('steps 60 schooling fish well inside a frame', () => {
    const agents = populate(
      env,
      [{ creature: 'x', size: 0.2, spec: { style: 'school', count: 60, depth: [3, 20], speed: 1, shy: 1 } }],
      2,
    );
    const r = rng(3);
    const t0 = performance.now();
    for (let i = 0; i < 300; i++)
      stepCreatures(agents, env, { pos: v3(), noise: 1, calm: false, keepAway: 0 }, dt, r);
    expect((performance.now() - t0) / 300).toBeLessThan(4);
  });
});
