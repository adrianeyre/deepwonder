import { describe, expect, it } from 'vitest';
import { SITES } from '../../src/content';
import { layout } from '../../src/game/dive';
import { ACTIONS, DEFAULT_KEYS, DEFAULT_PAD } from '../../src/game/store';
import { rng, v3 } from '../../src/sim/math';
import { seabed } from '../../src/sim/terrain';
import { SPECS, VIEWS, between, nextView, place, tooClose } from '../../src/world/views';

const open = { terrain: { ...SITES[0].terrain, kind: 'abyss' as const, shallow: 60, deep: 90 }, solids: [] };
const body = { pos: v3(0, -20, 0), yaw: 0, pitch: 0 };

describe('camera views', () => {
  it('go round in a circle and come back to first person', () => {
    let v: (typeof VIEWS)[number] = VIEWS[0];
    const seen = VIEWS.map(() => (v = nextView(v)));
    expect(new Set(seen).size).toBe(VIEWS.length);
    expect(v).toBe('first');
  });
  it('are where their names say, for a Player who faces north', () => {
    const at = (v: (typeof VIEWS)[number]) => place(SPECS[v], body, 1.9, open);
    expect(at('first')).toEqual({ at: body.pos, yaw: 0, pitch: 0, distance: 0 });
    expect(at('behind').at.z).toBeGreaterThan(3);
    expect(at('front').at.z).toBeLessThan(-3);
    expect(Math.abs(at('side').at.x)).toBeGreaterThan(3);
    expect(at('above').at.y).toBeGreaterThan(-17);
  });
  it('look towards the Player from every side', () => {
    for (const v of VIEWS.slice(1))
      for (const yaw of [0, 1, 2.5, -2]) {
        const p = place(SPECS[v], { ...body, yaw }, 1.9, open);
        const f = [
          -Math.sin(p.yaw) * Math.cos(p.pitch),
          Math.sin(p.pitch),
          -Math.cos(p.yaw) * Math.cos(p.pitch),
        ];
        const to = [body.pos.x - p.at.x, body.pos.y - p.at.y, body.pos.z - p.at.z];
        const cos = (f[0] * to[0] + f[1] * to[1] + f[2] * to[2]) / Math.hypot(...to);
        expect(cos, v).toBeGreaterThan(0.93);
      }
  });
  it('never put the camera in the seabed, in a rock or out of the water, at any Dive Site', () => {
    const r = rng(5);
    for (const s of SITES) {
      const { solids } = layout(s);
      const sea = { terrain: s.terrain, solids };
      for (let i = 0; i < 60; i++) {
        const x = (r() - 0.5) * s.terrain.half * 1.6;
        const z = (r() - 0.5) * s.terrain.half * 1.6;
        const floor = seabed(s.terrain, x, z);
        if (floor > -2) continue;
        const pos = v3(x, floor + 0.7 + r() * (-floor - 1), z);
        if (
          solids.some((o) => Math.hypot(pos.x - o.pos.x, pos.y - o.pos.y, pos.z - o.pos.z) < o.radius + 0.6)
        )
          continue;
        for (const v of VIEWS) {
          const p = place(SPECS[v], { pos, yaw: r() * 6, pitch: r() - 0.5 }, 1.9, sea);
          expect(p.at.y, `${s.id} ${v}`).toBeLessThanOrEqual(Math.max(-0.3, pos.y) + 0.001);
          expect(p.at.y - seabed(s.terrain, p.at.x, p.at.z), `${s.id} ${v}`).toBeGreaterThan(0.2);
          for (const o of solids)
            expect(Math.hypot(p.at.x - o.pos.x, p.at.y - o.pos.y, p.at.z - o.pos.z)).toBeGreaterThan(
              o.radius,
            );
        }
      }
    }
  });
  it('fall back to first person when there is no room', () => {
    const wall = { ...open, solids: [{ pos: v3(0, -20, 4), radius: 3 }] };
    expect(tooClose(place(SPECS.behind, body, 1.9, wall).distance, 1.9)).toBe(true);
    expect(tooClose(place(SPECS.behind, body, 1.9, open).distance, 1.9)).toBe(false);
  });
  it('move from one to another without jumping', () => {
    let last = place(SPECS.behind, body, 1.9, open).at;
    for (let k = 0; k <= 1; k += 0.05) {
      const p = place(between(SPECS.behind, SPECS.front, k), body, 1.9, open);
      expect(Math.hypot(p.at.x - last.x, p.at.y - last.y, p.at.z - last.z)).toBeLessThan(0.9);
      expect(p.distance).toBeGreaterThan(3);
      last = p.at;
    }
  });
  it('have a key and a gamepad button that nothing else uses', () => {
    expect(ACTIONS).toContain('view');
    expect(new Set(Object.values(DEFAULT_KEYS)).size).toBe(Object.keys(DEFAULT_KEYS).length);
    expect(new Set(Object.values(DEFAULT_PAD)).size).toBe(Object.keys(DEFAULT_PAD).length);
  });
});
