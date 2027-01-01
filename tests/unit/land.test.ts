import { describe, expect, it } from 'vitest';
import { CREATURES, SITES, creature, creaturesAt } from '../../src/content';
import { Dive, type DiveOptions } from '../../src/game/dive';
import type { DivePlan } from '../../src/game/store';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';
import { homeShore } from '../../src/world/HomeShore';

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
const plan = (site: string, way: DivePlan['way'], more: Partial<DivePlan> = {}): DivePlan => ({
  site,
  way,
  time: 'day',
  weather: 'calm',
  season: 'summer',
  extra: null,
  tide: 'low',
  ...more,
});
const go = (site: string, way: DivePlan['way'], more: Partial<DivePlan> = {}, o: Partial<DiveOptions> = {}) =>
  new Dive(plan(site, way, more), { ...options, ...o });
const STEP = 1 / 30;
const LANDS = ['amazon', 'antarctic', 'arctic', 'baikal', 'galapagos', 'kelp', 'scotland'];
const dives = LANDS.flatMap((id) => SITES.find((s) => s.id === id)!.ways.map((way) => [id, way] as const));

describe('the land beside the Boat', () => {
  it('is only where animals of that place really come ashore', () => {
    for (const s of SITES)
      for (const way of s.ways) expect(!!go(s.id, way).env.shore, s.id).toBe(LANDS.includes(s.id));
    for (const c of CREATURES.filter((x) => x.behaviour.ashore)) {
      expect(c.behaviour.haulsOut, c.id).toBe(true);
      expect(LANDS, c.id).toContain(c.site);
    }
    // Emperor penguins and ringed seals use sea ice. African penguins only visit the Wild Coast.
    for (const id of ['emperor-penguin', 'ringed-seal', 'african-penguin'])
      expect(creature(id)!.behaviour.ashore, id).toBeUndefined();
  });
  it.each(dives)('is dry, near the Boat and clear of the diver: %s by %s', (id, way) => {
    for (const from of [undefined, { x: 40, z: 20 }, { x: -200, z: -200 }]) {
      const d = go(id, way, {}, { from });
      const { x, z } = d.env.shore!.pos;
      expect(seabed(d.site.terrain, x, z)).toBeGreaterThan(0.5);
      expect(Math.hypot(x - d.body.pos.x, z - d.body.pos.z)).toBeLessThan(45);
      expect(seabed(d.site.terrain, d.body.pos.x, d.body.pos.z)).toBeLessThan(d.body.pos.y);
      for (const f of d.env.floes)
        expect(Math.hypot(f.pos.x - x, f.pos.z - z)).toBeGreaterThan(f.radius + d.env.shore!.radius);
    }
  });
  it.each(dives)('has animals that jump in, swim nearby and come back: %s by %s', (id, way) => {
    const d = go(id, way);
    d.body.pos.x = 5000; // far away, so that nothing is disturbed
    const locals = d.agents.filter((a) => a.local);
    const native = creaturesAt(id).map((c) => c.id);
    expect(locals.length).toBeGreaterThan(0);
    for (const a of locals) {
      expect(native).toContain(a.creature);
      expect(a.pos.y, a.creature).toBeGreaterThan(0.3);
    }
    const under = new Set<string>();
    const back = new Set<string>();
    let first = Infinity;
    for (let t = 0; t < 300; t += STEP) {
      d.step(STEP, noInput());
      d.body.pos.x = 5000;
      for (const a of locals) {
        const away = Math.hypot(a.pos.x - d.env.shore!.pos.x, a.pos.z - d.env.shore!.pos.z);
        expect(Number.isFinite(away)).toBe(true);
        if (a.pos.y < -0.9) {
          first = Math.min(first, t);
          under.add(a.creature);
        }
        if (under.has(a.creature) && a.doing === 'haulout') back.add(a.creature);
        // Nobody swims through the land.
        if (a.doing !== 'haulout' && a.doing !== 'toboggan' && a.doing !== 'leap')
          expect(a.pos.y, `${a.creature} ${a.doing}`).toBeLessThan(0.4);
      }
    }
    const kinds = [...new Set(locals.map((a) => a.creature))].sort();
    expect(first).toBeLessThan(15);
    expect([...under].sort()).toEqual(kinds);
    expect([...back].sort()).toEqual(kinds);
  });
  it('follows the seasons: Adélie penguins leave in winter, and the seals stay', () => {
    const kinds = (season: DivePlan['season']) =>
      new Set(
        go('antarctic', 'scuba', { season })
          .agents.filter((a) => a.local)
          .map((a) => a.creature),
      );
    expect([...kinds('summer')]).toEqual(expect.arrayContaining(['adelie-penguin', 'weddell-seal']));
    expect([...kinds('winter')]).toContain('weddell-seal');
    expect([...kinds('winter')]).not.toContain('adelie-penguin');
  });
  it('leaves Weddell seals to breathe at the holes in the ice', () => {
    for (const way of ['scuba', 'submarine'] as const) {
      const d = go('antarctic', way);
      const seals = d.agents.filter((a) => a.creature === 'weddell-seal');

      expect(seals.filter((a) => a.local).length).toBe(1);
      let breaths = 0;
      // It stops as soon as it has seen a whole breath.
      for (let t = 0; t < 1200 && breaths <= 30; t += STEP) {
        d.step(STEP, noInput());
        d.body.pos.x = 5000;
        for (const a of seals)
          if (
            a.doing === 'surface' &&
            a.pos.y > -0.6 &&
            d.env.holes.some((h) => Math.hypot(h.x - a.pos.x, h.z - a.pos.z) < 1.5)
          )
            breaths++;
      }
      expect(breaths, way).toBeGreaterThan(30);
    }
  });
  it('is never swum onto by the Player', () => {
    const d = go('antarctic', 'scuba');
    const { x, z } = d.env.shore!.pos;
    for (let t = 0; t < 40; t += STEP) {
      d.goTo({ x, y: 0.7, z });
      d.step(STEP, noInput());
      expect(d.body.pos.y).toBeLessThan(0.9);
      expect(seabed(d.site.terrain, d.body.pos.x, d.body.pos.z)).toBeLessThan(0);
    }
  });
  it('is on the Boat screen too, with the animals of the place that is chosen', () => {
    for (const s of SITES) {
      const home = homeShore(plan(s.id, 'scuba'));
      expect(!!home, s.id).toBe(LANDS.includes(s.id));
      for (const a of home?.agents ?? []) expect(creature(a.creature)!.site).toBe(s.id);
    }
  });
});
