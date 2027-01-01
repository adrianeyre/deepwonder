import { describe, expect, it } from 'vitest';
import {
  inTheAir,
  populate,
  stepCreatures,
  type Agent,
  type BehaviourSpec,
  type Surroundings,
} from '../../src/sim/creatures';
import { dist, rng, v3 } from '../../src/sim/math';
import { seabed, type TerrainSpec } from '../../src/sim/terrain';

const terrain: TerrainSpec = { kind: 'shelf', seed: 3, half: 80, shallow: 12, deep: 30 };
const env = (): Surroundings => ({ terrain, solids: [], floes: [], holes: [] });
const nobody = { pos: v3(900, 0, 900), noise: 1, calm: false, keepAway: 0.2 };
/** Follows some animals for a while, and looks at each of them after every step. */
function watch(
  spec: BehaviourSpec,
  size: number,
  seconds: number,
  see: (a: Agent, all: Agent[]) => void,
  { at = env(), player = nobody, creature = 'animal' } = {},
) {
  const all = populate(at, [{ creature, size, spec }], 5);
  const r = rng(4);
  for (let t = 0; t < seconds; t += 0.05) {
    stepCreatures(all, at, player, 0.05, r);
    for (const a of all) see(a, all);
  }
  return all;
}
const bird: BehaviourSpec = { style: 'fly', count: 3, depth: [1, 7], air: [5, 9], speed: 7, shy: 3 };

describe('birds over the sea', () => {
  it('dive under the water and come back to their own height, without a jump', () => {
    let deepest = 0;
    let after = 0;
    const last = new Map<number, number>();
    const all = watch({ ...bird, special: ['plunge'] }, 0.9, 120, (a) => {
      deepest = Math.min(deepest, a.pos.y);
      if (deepest < -1 && a.pos.y >= 5) after++;
      expect(Math.abs(a.pos.y - (last.get(a.id) ?? a.pos.y))).toBeLessThan(1);
      last.set(a.id, a.pos.y);
      if (a.pos.y < 0) expect(a.doing).toBe('plunge');
      expect(a.pos.y).toBeGreaterThan(seabed(terrain, a.pos.x, a.pos.z));
    });
    expect(deepest).toBeLessThan(-1);
    expect(deepest).toBeGreaterThan(-8);
    expect(after).toBeGreaterThan(0);
    expect(all.every((a) => Math.abs(a.pos.x) < 80 && Math.abs(a.pos.z) < 80)).toBe(true);
  });
  it('soar, and feed just above the waves without going in', () => {
    const seen = new Set<string>();
    watch({ ...bird, special: ['glide', 'feed'] }, 0.3, 150, (a) => {
      seen.add(a.doing);
      expect(a.pos.y).toBeGreaterThan(0);
      if (a.doing === 'feed' && a.aloft !== undefined) expect(a.pos.y).toBeLessThan(3);
    });
    expect([...seen].sort()).toEqual(['feed', 'glide', 'swim']);
  });
  it('never hunt in Calm Mode', () => {
    const hunted = (calm: boolean) => {
      let n = 0;
      watch({ ...bird, special: ['hunt'] }, 0.9, 90, (a) => void (n += Number(a.doing === 'hunt')), {
        player: { ...nobody, calm },
      });
      return n;
    };
    expect(hunted(false)).toBeGreaterThan(0);
    expect(hunted(true)).toBe(0);
  });
  it('dive from where they float, and float again', () => {
    const seen = new Set<string>();
    const all = watch(
      { style: 'float', count: 2, depth: [0, 8], speed: 0.8, shy: 3, special: ['plunge'] },
      0.5,
      120,
      (a) => seen.add(a.pos.y < -1 ? 'down' : a.doing),
    );
    expect(seen).toContain('down');
    expect(seen).toContain('swim');
    for (const a of all) if (a.doing !== 'plunge') expect(Math.abs(a.pos.y)).toBeLessThan(0.3);
  });
});

describe('a flyingfish', () => {
  it('leaves the water with its shoal, glides, and drops back in', () => {
    let high = 0;
    let together = 0;
    const all = watch(
      { style: 'school', count: 8, depth: [1, 6], speed: 2, shy: 3, special: ['glide'] },
      0.3,
      120,
      (a, all) => {
        high = Math.max(high, a.pos.y);
        together = Math.max(together, all.filter((x) => x.pos.y > 0).length);
        expect(Math.max(Math.abs(a.pos.x), Math.abs(a.pos.z))).toBeLessThan(80);
      },
    );
    expect(high).toBeGreaterThan(0.6);
    expect(high).toBeLessThan(2);
    expect(together).toBeGreaterThan(3);
    expect(all.some((a) => a.pos.y < 0)).toBe(true);
  });
});

describe('a sharksucker', () => {
  const clings: BehaviourSpec = {
    style: 'roam',
    count: 2,
    depth: [2, 20],
    speed: 1.5,
    shy: 1,
    clings: { to: 'shark', at: [[0.1, -0.1], [-0.1, -0.1]] }, // prettier-ignore
  };
  it('rides on its host, lets go now and then, and comes back', () => {
    const at = env();
    const sharks = populate(
      at,
      [
        {
          creature: 'shark',
          size: 3,
          spec: { style: 'patrol', count: 1, depth: [4, 20], speed: 1.6, shy: 3 },
        },
      ],
      8,
    );
    at.others = sharks;
    const r = rng(1);
    let held = 0;
    let free = 0;
    watch(
      clings,
      0.5,
      150,
      (a, all) => {
        if (a === all[0]) stepCreatures(sharks, at, nobody, 0.05, r);
        if (a.doing === 'hold' && a.settled === 1) held++;
        if (a.doing === 'swim') free++;
      },
      { at },
    ).forEach((a) => expect(dist(a.pos, sharks[0].pos)).toBeLessThan(5));
    expect(held).toBeGreaterThan(200);
    expect(free).toBeGreaterThan(50);
  });
  it('swims by itself when there is no host', () => {
    for (const a of watch(clings, 0.5, 20, () => {})) expect(a.pos.y).toBeLessThan(0);
  });
});

describe('a wading bird', () => {
  it('stays at the edge of the sea, feeds there, and walks off when somebody comes close', () => {
    const shore: TerrainSpec = { kind: 'shore', seed: 53, half: 45, shallow: 0.65, deep: 4.65 };
    const at = { ...env(), terrain: shore };
    const spec: BehaviourSpec = {
      style: 'bottom',
      count: 3,
      depth: [-0.9, 0.12],
      speed: 0.5,
      shy: 4,
      side: 0.8,
      wades: true,
      special: ['feed', 'rest'],
    };
    const seen = new Set<string>();
    const all = watch(spec, 0.42, 90, (a) => seen.add(a.doing), { at });
    expect([...seen].sort()).toEqual(['crawl', 'feed', 'rest']);
    for (const a of all) expect(-seabed(shore, a.pos.x, a.pos.z)).toBeLessThan(0.3);
    const before = { ...all[0].pos };
    const player = { ...nobody, pos: v3(before.x + 1, 0, before.z) };
    const r = rng(2);
    for (let t = 0; t < 6; t += 0.05) stepCreatures(all, at, player, 0.05, r);
    expect(dist(all[0].pos, player.pos)).toBeGreaterThan(2);
    expect(inTheAir(all[0])).toBe(false);
  });
});

describe('a colony of garden eels', () => {
  it('stands on the seabed, faces one way, and hides when somebody comes close', () => {
    const at = env();
    const spec: BehaviourSpec = { style: 'fixed', group: true, count: 20, depth: [12, 30], speed: 0, shy: 3, special: ['hide'] }; // prettier-ignore
    const all = populate(at, [{ creature: 'eel', size: 0.6, spec }], 5);
    for (const a of all) {
      expect(a.pos.y - seabed(terrain, a.pos.x, a.pos.z)).toBeCloseTo(0.15, 1);
      expect(a.doing).toBe('hold');
      expect(Math.abs(a.yaw - all[0].yaw)).toBeLessThan(0.6);
      expect(dist(a.pos, all[0].pos)).toBeLessThan(8);
    }
    stepCreatures(all, at, { ...nobody, pos: { ...all[3].pos } }, 0.05, rng(1));
    expect(all[3].doing).toBe('hide');
  });
});
