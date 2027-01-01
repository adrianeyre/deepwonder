import * as THREE from 'three';
import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { CAPTAIN, CREATURES, SITES } from '../../src/content';
import { BOAT, LIFE, animalsAt, animalsHere, thingCount, thingsAt } from '../../src/content/life';
import type { LifeThing } from '../../src/content/schema';
import { Dive, LITTER_KINDS, landmarkSolids, standsAt, underIce } from '../../src/game/dive';
import type { DivePlan } from '../../src/game/store';
import { populate, stepCreatures, type BehaviourSpec, type Surroundings } from '../../src/sim/creatures';
import { rng, v3 } from '../../src/sim/math';
import type { Plant } from '../../src/sim/plants';
import { noInput } from '../../src/sim/swim';
import { seabed, type TerrainSpec } from '../../src/sim/terrain';
import { modelsFor } from '../../src/world/DiveScene';
import { look } from '../../src/world/looks';
import { counted, skeleton, wet } from '../../src/world/wet';

const options = {
  scanned: [],
  rating: 12000,
  sonar: 0,
  calm: false,
  airLimit: false,
  scanTime: 1,
  litterDone: 0,
  density: 1,
  // Every animal at once: how a Dive chooses some of them has tests of its own.
  cast: { size: Infinity },
};
const go = (site: string, more: Partial<DivePlan> = {}) => {
  const way = SITES.find((s) => s.id === site)!.ways[0];
  return new Dive(
    { site, way, time: 'day', weather: 'calm', season: 'summer', extra: null, ...more },
    options,
  );
};
const terrain: TerrainSpec = { kind: 'shelf', seed: 3, half: 80, shallow: 12, deep: 30 };
const env: Surroundings = { terrain, solids: [], floes: [], holes: [] };
const bird = (spec: Partial<BehaviourSpec>) =>
  populate(
    env,
    [
      {
        creature: 'bird',
        size: 0.5,
        spec: { style: 'fly', count: 6, depth: [0, 1], speed: 7, shy: 3, ...spec },
      },
    ],
    5,
  );
const nobody = { pos: v3(900, 0, 900), noise: 1, calm: false, keepAway: 0.2 };

describe('Supporting Life', () => {
  it('has no animal that is also a Creature, and none at an unknown place', () => {
    const creatures = new Set(CREATURES.map((c) => c.id));
    expect(LIFE.filter((l) => creatures.has(l.id))).toEqual([]);
    const sites = new Set(SITES.map((s) => s.id));
    expect(LIFE.filter((l) => !sites.has(l.site) && l.site !== BOAT)).toEqual([]);
  });
  it('can never be Scanned, and never appears in sonar or among the Creatures of a Dive', () => {
    for (const s of SITES) {
      const d = go(s.id);
      const life = new Set(animalsAt(s.id).map((l) => l.id));
      expect(d.agents.filter((a) => life.has(a.creature))).toEqual([]);
      expect([...d.creatures.keys()].filter((id) => life.has(id))).toEqual([]);
      expect(new Set(d.life.map((a) => a.creature))).toEqual(
        new Set(animalsHere(s.id, d.plan).map((l) => l.id)),
      );
    }
  });
  it('loads the model of everything that is there', () => {
    for (const s of SITES) {
      const d = go(s.id);
      const models = modelsFor(d);
      for (const l of animalsHere(s.id, d.plan)) expect(models).toContain(look(l.id).model ?? l.id);
      for (const l of thingsAt(s.id)) expect(models).toContain(l.model ?? l.id);
    }
  });
  it('keeps every animal at its own depth, and brings those that breathe air to the surface', () => {
    for (const s of SITES) {
      const d = go(s.id);
      if (!d.life.length) continue;
      const up = new Set<string>();
      for (let i = 0; i < 1500; i++) {
        d.step(0.1, noInput());
        for (const a of d.life) if (a.pos.y > -1.2) up.add(a.creature);
      }
      for (const a of d.life) {
        expect(Number.isFinite(a.pos.x + a.pos.y + a.pos.z), a.creature).toBe(true);
        if (a.pos.y < 0)
          expect(a.pos.y, a.creature).toBeGreaterThan(seabed(d.site.terrain, a.pos.x, a.pos.z) - 0.5);
      }
      for (const l of animalsHere(s.id, d.plan))
        if (l.behaviour.breath && l.behaviour.breath <= 90 && !l.behaviour.night)
          expect([...up], `${l.id} comes up to breathe`).toContain(l.id);
    }
  }, 120_000);
  it('hangs brinicles below the sea ice of winter, clear of the seabed, and has none in summer', () => {
    const l = thingsAt('antarctic').find((x) => x.id === 'brinicle')!;
    const d = go('antarctic', { season: 'winter' });
    const all = underIce(d, l);
    expect(all).toHaveLength(l.count);
    for (const p of all) {
      expect(d.env.floes.some((f) => Math.hypot(f.pos.x - p.x, f.pos.z - p.z) < f.radius)).toBe(true);
      expect(p.y - p.size / 2).toBeGreaterThan(seabed(d.site.terrain, p.x, p.z));
    }
    expect(underIce(go('antarctic'), l)).toEqual([]);
  });
  it('finds a place for every plant, coral and landmark, at every tide', () => {
    const short: string[] = [];
    for (const s of SITES)
      for (const tide of ['low', 'high'] as const) {
        const d = go(s.id, { tide });
        for (const l of thingsAt(s.id).filter((x) => !x.place)) {
          const at = standsAt(d.env.terrain, d.inScene(l), 1);
          const stands = at.length;
          if (l.solid && l.large)
            for (const [i, p] of at.entries())
              for (const q of at.slice(i + 1))
                if (Math.hypot(p.x - q.x, p.z - q.z) < (p.size + q.size) / 2) short.push(`${l.id} overlap`);
          if (stands < l.count * (l.count > 40 ? 0.9 : 1))
            short.push(`${l.id} ${tide}: ${stands}/${l.count}`);
        }
      }
    expect(short).toEqual([]);
  });
  it('has ice round a breathing hole of seals in every season, and open water by the Boat', () => {
    for (const way of SITES.find((s) => s.id === 'arctic')!.ways)
      for (const season of ['spring', 'summer', 'autumn', 'winter'] as const) {
        const d = go('arctic', { way, season });
        const round = d.env.floes.filter((f) =>
          d.env.holes.some((h) => Math.hypot(f.pos.x - h.x, f.pos.z - h.z) < f.radius * 0.9),
        );
        expect(round.length, `${way} ${season}`).toBeGreaterThan(0);
        for (const f of round)
          expect(Math.hypot(f.pos.x - d.body.pos.x, f.pos.z - d.startZ)).toBeGreaterThan(f.radius + 5);
        // Somebody in the hole can come up through it. The Submarine is far too wide, so the ice stops it there.
        if (d.isSub()) expect(round.every((f) => d.underIce(f.pos))).toBe(true);
        else expect(d.env.holes.every((h) => !d.underIce(h))).toBe(true);
      }
  });
  it('is solid from end to end where a landmark is long, and turns with it', () => {
    const tree = { solid: { radius: 0.1, height: 0.1, length: 1 } } as unknown as LifeThing;
    const at = { x: 5, y: -8, z: 3, size: 10, wide: [1, 1], turn: Math.PI / 2 } as unknown as Plant;
    const balls = landmarkSolids(tree, at);
    // Turned a quarter, what lay from front to back lies from side to side.
    expect(Math.min(...balls.map((b) => b.pos.x - b.radius))).toBeCloseTo(0, 5);
    expect(Math.max(...balls.map((b) => b.pos.x + b.radius))).toBeCloseTo(10, 5);
    for (const b of balls) expect(b.pos.z).toBeCloseTo(3, 5);
    const xs = balls.map((b) => b.pos.x).sort((a, b) => a - b);
    for (let i = 1; i < xs.length; i++) expect(xs[i] - xs[i - 1]).toBeLessThan(balls[0].radius * 1.3);
  });
  it('thins out only what grows in large numbers', () => {
    const thing = (count: number) => ({ count }) as LifeThing;
    expect(thingCount(thing(200), 0.5)).toBe(100);
    expect(thingCount(thing(4), 0.5)).toBe(4);
  });
});

describe('seabirds', () => {
  it('fly above the water, inside their own heights', () => {
    const birds = bird({ air: [5, 14] });
    const r = rng(1);
    for (let i = 0; i < 3000; i++) stepCreatures(birds, env, nobody, 1 / 30, r);
    for (const b of birds) {
      expect(b.pos.y).toBeGreaterThanOrEqual(5);
      expect(b.pos.y).toBeLessThan(18);
      expect(Math.hypot(b.vel.x, b.vel.z)).toBeGreaterThan(1);
    }
  });
  it('float on the surface, and paddle away from a Player', () => {
    const [b] = bird({ style: 'float', speed: 1, count: 1 });
    const player = { ...nobody, pos: v3(b.pos.x + 1, 0, b.pos.z) };
    const r = rng(1);
    for (let i = 0; i < 300; i++) stepCreatures([b], env, player, 1 / 30, r);
    expect(Math.abs(b.pos.y)).toBeLessThan(0.2);
    expect(Math.hypot(b.pos.x - player.pos.x, b.pos.z - player.pos.z)).toBeGreaterThan(3);
  });
});

describe('joints', () => {
  it('follow their parents, and can take a stance and a swing from a table', () => {
    const code = skeleton([
      { at: [0.1, 0, 0], axis: [0, 0, 1], parent: 0, move: [0.4, 0, 0, 0.2, 1] },
      { at: [0.2, 0, 0], axis: [0, 0, 1], parent: 1, move: [0, 0, 0, 0, 1], keys: [0, 0.2, 0.4, 0.1] },
    ]);
    expect(code).toContain('const int jointUp[2] = int[2](0, 1);');
    expect(code).toContain('float k[4]');
  });
});

describe('where things stand', () => {
  const thing = (more: Partial<LifeThing>) =>
    ({
      kind: 'thing',
      id: 'a-thing',
      site: 'vents',
      count: 6,
      depth: [0, 100],
      grows: [2, 2],
      ...more,
    }) as LifeThing;
  it('uses the exact places that it is given, on the seabed', () => {
    const [p] = standsAt(terrain, thing({ count: 1, at: [[4, -7, 1.2]], sink: 0 }), 1);
    expect([p.x, p.z, p.turn]).toEqual([4, -7, 1.2]);
    expect(p.y).toBeCloseTo(seabed(terrain, 4, -7));
  });
  it('floats as high as it rides, or hangs from the roof of a cave', () => {
    expect(standsAt(terrain, thing({ count: 1, at: [[0, 0, 0]], up: 'surface', rides: 1.5 }), 1)[0].y).toBe(
      1.5,
    );
    expect(standsAt(terrain, thing({ count: 3, up: 'surface', rides: -4 }), 1).every((p) => p.y === -4)).toBe(
      true,
    );
    expect(standsAt(terrain, thing({ count: 1, at: [[0, 0, 0]], up: 'ceiling' }), 1)[0].y).toBeCloseTo(-1.2);
  });
  it('gathers round the chimneys of a vent field without touching them', () => {
    const { site, env } = go('vents');
    const all = standsAt(site.terrain, thing({ place: 'vents' }), 1);
    expect(all).toHaveLength(6);
    for (const p of all) {
      const away = env.vents!.map((v) => Math.hypot(v.pos.x - p.x, v.pos.z - p.z) - v.radius);
      expect(Math.min(...away)).toBeGreaterThan(0.2);
      expect(Math.min(...away)).toBeLessThan(5);
    }
  });
  it('lets a Player look above the water wherever something stands out of it', () => {
    const out = SITES.filter((s) => thingsAt(s.id).some((l) => l.up === 'surface' && (l.rides ?? 0) > 0));
    expect(out.length).toBeGreaterThan(0);
    for (const s of out) expect(go(s.id).lookout, s.id).toBe(true);
  });
  it('pushes a vessel away from a rock wall, and never lifts it to the top', () => {
    const d = go('mariana', { way: 'expedition' });
    const [x, z, level] = d.site.terrain.pads![0];
    for (let y = -180; y > -380; y -= 1.7) {
      Object.assign(d.body.pos, { x: x - level * 1.1, y, z });
      d.step(0.05, noInput());
      expect(Math.abs(d.body.pos.y - y)).toBeLessThan(4);
    }
  });
  it('gives every fixed place a depth that its site has there, and keeps the start of a Dive clear', () => {
    for (const s of SITES) {
      const d = go(s.id);
      for (const l of thingsAt(s.id).filter((x) => x.at && !x.place && !x.up)) {
        const [min, max] = d.inScene(l).depth;
        for (const [x, z] of l.at!) {
          const floor = -seabed(s.terrain, x, z);
          expect(floor, l.id).toBeGreaterThan(min - 1);
          expect(floor, l.id).toBeLessThan(max + 1);
        }
      }
      for (const way of s.ways) {
        const { body, env, landmarks } = go(s.id, { way });
        if (landmarks.length)
          for (const o of env.solids)
            expect(
              Math.hypot(o.pos.x - body.pos.x, o.pos.y - body.pos.y, o.pos.z - body.pos.z),
              s.id,
            ).toBeGreaterThan(o.radius);
      }
    }
  });
});

describe('litter', () => {
  it('has every kind somewhere, with its own words, model and size', () => {
    const met = new Set<string>();
    for (const s of SITES.filter((x) => x.ways.includes('scuba'))) {
      const d = go(s.id, { way: 'scuba' });
      const models = modelsFor(d);
      for (const l of d.litter) {
        met.add(l.kind);
        expect(models).toContain(`litter-${l.kind}`);
      }
    }
    expect([...met].sort()).toEqual([...LITTER_KINDS].sort());
    expect(new Set(LITTER_KINDS).size).toBe(21);
    for (const l of CAPTAIN.litter) {
      expect(existsSync(`public/models/litter-${l.id}.lod0.glb`), l.id).toBe(true);
      expect(l.size, l.id).toBeGreaterThan(0.1);
    }
  });
});

it('a large thing is drawn at the detail that it was sorted for, so a ship does not dissolve from far away', () => {
  for (const large of [false, true]) {
    const m = wet(new THREE.MeshStandardMaterial(), { dissolve: { from: 6, to: 20, bias: 1, large } });
    const shader = { uniforms: {}, vertexShader: '#include <begin_vertex>', fragmentShader: '' };
    m.onBeforeCompile(shader as never, null as never);
    expect(shader.vertexShader).toContain(`0.5, ${counted(large).toFixed(1)})`);
  }
  expect(counted(true)).toBeGreaterThan(counted());
});
