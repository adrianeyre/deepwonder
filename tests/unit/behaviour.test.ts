import { describe, expect, it } from 'vitest';
import { MISSIONS, SITES, creaturesAt } from '../../src/content';
import { Dive, type DiveEvent, type DiveOptions } from '../../src/game/dive';
import { UPGRADES } from '../../src/game/progress';
import type { DivePlan } from '../../src/game/store';
import { noInput } from '../../src/sim/swim';
import { sceneDepth, trueDepth, type DepthScale } from '../../src/sim/depth';
import { seabed } from '../../src/sim/terrain';
import { look } from '../../src/world/looks';
import { FIRST_24 } from './first';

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
/** Runs a Dive and looks at it after every step. */
function watch(d: Dive, seconds: number, look: (events: DiveEvent[], t: number) => boolean | void) {
  for (let t = 0; t < seconds && !d.ended; t += STEP) {
    d.step(STEP, noInput());
    if (look(d.take(), t)) return;
  }
}
const FIRST = ['reef', 'antarctic', 'deep'];
const first = (site: string) => FIRST_24[site]!;

describe('animals of version 1.0', () => {
  it('climb out only onto ice or the land beside the Boat, close to where they left the water, in one short leap', () => {
    const d = go('antarctic', 'scuba');
    d.body.pos.x = 5000; // far away, so that nothing is disturbed
    const left = new Map<number, { x: number; z: number; t: number }>();
    let out = 0;
    watch(d, 400, (_, t) => {
      d.agents.forEach((a, i) => {
        if (a.doing === 'leap') {
          const from = left.get(i);
          if (!from) left.set(i, { x: a.pos.x, z: a.pos.z, t });
          else {
            expect(t - from.t, a.creature).toBeLessThan(2.5);
            expect(Math.hypot(a.pos.x - from.x, a.pos.z - from.z), a.creature).toBeLessThan(14);
          }
        } else left.delete(i);
        if (a.doing === 'haulout') {
          out++;
          const on = [...d.env.floes, ...(d.env.shore ? [d.env.shore] : [])].some(
            (f) => Math.hypot(a.pos.x - f.pos.x, a.pos.z - f.pos.z) <= f.radius,
          );
          expect(on, `${a.creature} stands on ice or land`).toBe(true);
        }
      });
    });
    expect(out).toBeGreaterThan(0);
  });
  it('that live in groups leave the ice together', () => {
    const d = go('antarctic', 'scuba');
    d.body.pos.x = 5000;
    const penguins = d.agents.filter((a) => a.creature === 'adelie-penguin');
    const entered = new Map<number, number[]>();
    let was = penguins.map((a) => a.doing);
    watch(d, 400, (_, t) => {
      penguins.forEach((a, i) => {
        const wet = a.doing === 'leap' && (was[i] === 'haulout' || was[i] === 'toboggan');
        if (wet) entered.set(a.leader ?? a.id, [...(entered.get(a.leader ?? a.id) ?? []), t]);
      });
      was = penguins.map((a) => a.doing);
    });
    const times = [...entered.values()].flat().sort((a, b) => a - b);
    expect(times.length).toBeGreaterThan(3);
    // Nobody goes alone: each one follows another within a few seconds.
    const alone = [...entered.values()].flatMap((list) =>
      list.filter((t) => !list.some((u) => u !== t && Math.abs(u - t) < 8)),
    );
    expect(alone.length).toBeLessThanOrEqual(times.length * 0.2);
  });
  it('that are blacktip reef sharks patrol the shallows, and never come at the Player', () => {
    const d = go('reef', 'scuba');
    const sharks = d.agents.filter((a) => a.creature === 'blacktip-reef-shark');
    const close = new Map<number, number>();
    let patrols = 0;
    watch(d, 300, () => {
      for (const a of sharks) {
        patrols += +(a.doing === 'patrol');
        expect(trueDepth(d.site.depthScale, a.pos.y)).toBeLessThan(12);
        const { x, y, z } = d.body.pos;
        close.set(a.id, Math.min(close.get(a.id) ?? 99, Math.hypot(a.pos.x - x, a.pos.y - y, a.pos.z - z)));
      }
    });
    expect(patrols).toBeGreaterThan(0);
    for (const gap of close.values()) expect(gap).toBeGreaterThan(1.5);
  });
  it('that are octopuses crawl, jet and take on the look of what is round them', () => {
    const d = go('reef', 'scuba');
    const seen = new Set<string>();
    watch(d, 900, () => {
      d.body.pos.x = 5000;
      for (const a of d.agents)
        if (a.creature === 'octopus') {
          seen.add(a.doing);
          if (a.doing === 'camouflage') expect(a.backdrop).toBeTruthy();
        }
      return ['crawl', 'jet', 'camouflage'].every((x) => seen.has(x));
    });
    expect([...seen]).toEqual(expect.arrayContaining(['crawl', 'jet', 'camouflage']));
  });
  it('that are orcas travel as one family', () => {
    const d = go('antarctic', 'submarine');
    const family = d.agents.filter((a) => a.creature === 'orca');
    expect(family.length).toBeGreaterThan(2);
    let looks = 0;
    let together = 0;
    watch(d, 400, () => {
      d.body.pos.x = 5000;
      for (const a of family) {
        looks++;
        const near = Math.min(
          ...family.filter((b) => b !== a).map((b) => Math.hypot(a.pos.x - b.pos.x, a.pos.z - b.pos.z)),
        );
        // About three lengths of a whale.
        together += +(near < 20);
      }
    });
    expect(together / looks).toBeGreaterThan(0.9);
  });
  it('that are seahorses hold on to seagrass, in the shallows', () => {
    const d = go('reef', 'scuba');
    const all = d.agents.filter((a) => a.creature === 'seahorse');
    expect(all.length).toBeGreaterThan(0);
    for (const a of all) {
      expect(a.doing).toBe('hold');
      expect(d.env.pastures!.seagrass.some((p) => Math.hypot(p.x - a.pos.x, p.z - a.pos.z) < 0.1)).toBe(true);
    }
  });
  it('that are giant clams partly close under a shadow, and open again', () => {
    const d = go('reef', 'scuba');
    const clam = d.agents.find((a) => a.creature === 'giant-clam')!;
    // Nothing else passes over while this looks.
    d.agents.splice(0, d.agents.length, clam);
    const wait = (x: number, y: number, seconds: number) => {
      for (let t = 0; t < seconds; t += STEP) {
        Object.assign(d.body.pos, { x: clam.pos.x + x, y: clam.pos.y + y, z: clam.pos.z });
        d.step(STEP, noInput());
      }
    };
    wait(8, 1, 4);
    expect(clam.doing).toBe('hold');
    // Too far away to be noticed for itself, but right between the clam and the light.
    wait(0, 6, 1.5);
    expect(clam.doing).toBe('close');
    expect(clam.pose).toBeGreaterThan(0.9);
    wait(8, 1, 6);
    expect(clam.doing).toBe('hold');
    expect(clam.pose).toBeLessThan(0.1);
  });
  it('that are Weddell seals rest on the ice and on the seabed', () => {
    const d = go('antarctic', 'scuba');
    const seals = d.agents.filter((a) => a.creature === 'weddell-seal');
    let ice = false;
    let seafloor = false;
    watch(d, 600, () => {
      d.body.pos.x = 5000;
      for (const a of seals) {
        ice ||= a.doing === 'haulout' && a.perch !== d.env.shore;
        if (a.doing !== 'rest' || (a.settled ?? 0) < 0.9) continue;
        seafloor = true;
        expect(a.pos.y - seabed(d.site.terrain, a.pos.x, a.pos.z)).toBeLessThan(1.2);
      }
      return ice && seafloor;
    });
    expect({ ice, seafloor }).toEqual({ ice: true, seafloor: true });
  });
  it('that are emperor penguins leap out onto the ice', () => {
    const d = go('antarctic', 'scuba');
    const penguins = d.agents.filter((a) => a.creature === 'emperor-penguin');
    const leaping = new Set<number>();
    let landed = false;
    watch(d, 600, () => {
      d.body.pos.x = 5000;
      for (const a of penguins) {
        if (a.doing === 'leap' && a.target.y > 0) leaping.add(a.id);
        landed ||= a.doing === 'haulout' && leaping.has(a.id);
      }
      return landed;
    });
    expect(landed).toBe(true);
  });
  it('that are Adélie penguins both walk and toboggan on the ice', () => {
    const d = go('antarctic', 'scuba');
    const seen = new Set<string>();
    const last = new Map<number, { x: number; z: number; doing: string }>();
    watch(d, 300, () => {
      d.body.pos.x = 5000;
      for (const a of d.agents)
        if (a.creature === 'adelie-penguin') {
          const was = last.get(a.id);
          const moved = was && was.doing === a.doing && Math.hypot(a.pos.x - was.x, a.pos.z - was.z) > 1e-4;
          if (moved && (a.doing === 'haulout' || a.doing === 'toboggan')) seen.add(a.doing);
          last.set(a.id, { x: a.pos.x, z: a.pos.z, doing: a.doing });
        }
      return seen.size === 2;
    });
    expect([...seen].sort()).toEqual(['haulout', 'toboggan']);
  });
  it('that graze go down to the reef to do it', () => {
    const d = go('reef', 'scuba');
    d.body.pos.x = 5000;
    let near = 0;
    watch(d, 300, () => {
      for (const a of d.agents)
        if (a.creature === 'parrotfish' && a.doing === 'feed' && a.descent === 0)
          near = Math.max(near, +(a.pos.y - seabed(d.site.terrain, a.pos.x, a.pos.z) < 1.5));
    });
    expect(near).toBe(1);
  });
  it('that eat what sinks walk to it, and eat only there', () => {
    const d = go('deep', 'submarine');
    d.body.pos.x = 5000;
    const falls = d.env.falls!;
    expect(falls.length).toBeGreaterThan(0);
    const ate = new Set<number>();
    watch(d, 400, () => {
      for (const a of d.agents) {
        if (a.creature !== 'giant-isopod' || a.doing !== 'feed') continue;
        const near = Math.min(...falls.map((f) => Math.hypot(a.pos.x - f.pos.x, a.pos.z - f.pos.z)));
        expect(near).toBeLessThan(1);
        expect(a.pos.y - seabed(d.site.terrain, a.pos.x, a.pos.z)).toBeLessThan(0.2);
        ate.add(a.id);
      }
    });
    expect(ate.size).toBeGreaterThan(1);
  });
  it('that live only in the deepest part never leave it, even to get away', () => {
    const d = go('deep', 'submarine');
    const least = -sceneDepth(d.site.depthScale as DepthScale, 2800);
    const dumbos = d.agents.filter((a) => a.creature === 'dumbo-octopus');
    expect(dumbos.length).toBeGreaterThan(0);
    let rested = 0;
    watch(d, 400, (_, t) => {
      // For part of the time the Submarine follows one of them from the deep side, which drives it upwards.
      const a = dumbos[0];
      d.body.pos = t % 40 < 15 ? { x: a.pos.x, y: a.pos.y + 1, z: a.pos.z - 3 } : { x: 5000, y: -20, z: 0 };
      for (const o of dumbos) {
        const floor = seabed(d.site.terrain, o.pos.x, o.pos.z);
        expect(-floor).toBeGreaterThanOrEqual(least - 0.5);
        if (o.doing === 'rest' && o.pose > 0.95 && o.pos.y - floor < 0.2) rested++;
      }
    });
    expect(rested).toBeGreaterThan(0);
  });
  it('of the dark show their light where it really is, and open their jaws only to feed', () => {
    // The gulper eel shines at the tip of its tail, which is behind it. Models face -z.
    expect(look('gulper-eel').lights!.at[0][2]).toBeGreaterThan(0.45);
    expect(look('lanternfish').lights!.at.length).toBeGreaterThan(2);
    const d = go('deep', 'submarine');
    d.body.pos.x = 5000;
    const eels = d.agents.filter((a) => a.creature === 'gulper-eel');
    const most = { gape: 0, glow: 0 };
    const since = new Map<number, number>();
    watch(d, 400, () => {
      for (const a of eels) {
        if (a.doing !== 'gape' && a.doing !== 'glow') {
          since.set(a.id, 0);
          continue;
        }
        const n = (since.get(a.id) ?? 0) + STEP;
        since.set(a.id, n);
        if (n > 3) most[a.doing] = Math.max(most[a.doing], a.pose);
      }
    });
    expect(most.gape).toBeGreaterThan(0.9);
    expect(most.glow).toBeLessThan(0.1);
  });
  it('are all there, except that the giant squid is a rare sight', () => {
    const has = (rareSights: boolean) =>
      go('deep', 'submarine', { rareSights }).agents.some((a) => a.creature === 'giant-squid');
    expect(has(true)).toBe(true);
    expect(has(false)).toBe(false);
    // Its own Mission is an extra. Nothing else waits for it.
    const needs = MISSIONS.filter((m) => JSON.stringify(m.goals).includes('giant-squid')).map((m) => m.id);
    expect(needs).toEqual(['deep-giant-squid']);
    for (const m of MISSIONS) expect(m.after ?? [], m.id).not.toContain('deep-giant-squid');
  });
  it('are 24 real kinds, eight in each place', () => {
    for (const id of FIRST) {
      expect(first(id).length, id).toBe(8);
      expect(creaturesAt(id).map((c) => c.id)).toEqual(expect.arrayContaining(first(id)));
    }
    for (const id of FIRST)
      expect(MISSIONS.filter((m) => m.site === id).length, id).toBeGreaterThanOrEqual(5);
  });
  it('are all goals of a Mission, and Missions alone earn both Depth Ratings', () => {
    const missions = MISSIONS.filter((m) => FIRST.includes(m.site));
    const goals = missions.flatMap((m) => m.goals).map((g) => ('creature' in g ? g.creature : null));
    for (const id of FIRST) for (const c of first(id)) expect(goals, c).toContain(c);
    const points = (...sites: string[]) =>
      missions.filter((m) => sites.includes(m.site)).reduce((n, m) => n + m.reward, 0);
    const needs = (id: string) => UPGRADES.find((u) => u.id === id)!.points;
    expect(points('reef')).toBeGreaterThanOrEqual(needs('rating-1000'));
    expect(points('reef', 'antarctic')).toBeGreaterThanOrEqual(needs('rating-4000'));
  });
});

describe('the guided autopilot', () => {
  it('leads the Submarine to every Creature of version 1.0, and turns smoothly', () => {
    for (const id of FIRST) {
      const d = go(id, 'submarine', { cast: { needed: first(id) } });
      d.autopilot = true;
      const found = new Set<string>();
      let yaw = d.body.yaw;
      let rate = 0;
      let jerk = 0;
      watch(d, 900, (events) => {
        for (const e of events) if (e.type === 'scan') found.add(e.creature);
        const turn = Math.atan2(Math.sin(d.body.yaw - yaw), Math.cos(d.body.yaw - yaw)) / STEP;
        jerk = Math.max(jerk, Math.abs(turn - rate) / STEP);
        rate = turn;
        yaw = d.body.yaw;
        return first(id).every((c) => found.has(c));
      });
      expect(
        first(id).filter((c) => !found.has(c)),
        id,
      ).toEqual([]);
      expect(jerk, id).toBeLessThan(5);
    }
  }, 120_000);
});

describe('comfort', () => {
  it('gives the hunting Fact in Calm Mode without showing a hunt', () => {
    const d = go('antarctic', 'submarine', { calm: true, scanned: ['leopard-seal'] });
    const seal = d.agents.find((a) => a.creature === 'leopard-seal')!;
    let fact = false;
    watch(d, 240, (events) => {
      Object.assign(d.body.pos, { ...seal.pos, z: seal.pos.z + 14 });
      Object.assign(d.body, { yaw: 0, pitch: 0 });
      expect(seal.doing).not.toBe('hunt');
      fact ||= events.some((e) => e.type === 'behaviour' && e.doing === 'hunt');
      return fact;
    });
    expect(fact).toBe(true);
  });
  it('leaves all the litter within reach wherever Scuba can go', () => {
    for (const s of SITES.filter(
      (s) => s.ways.includes('scuba') && !['bluewater', 'sargasso'].includes(s.id),
    ))
      expect(go(s.id, 'scuba').litter.length, s.id).toBe(8);
  });
});

describe('animals that float', () => {
  it('keep the float of the man o’ war at the surface, with its tentacles below', () => {
    const site = SITES.find((s) => creaturesAt(s.id).some((c) => c.id === 'portuguese-man-o-war'))!;
    const d = go(site.id, 'scuba');
    const all = d.agents.filter((a) => a.creature === 'portuguese-man-o-war');
    expect(all.length).toBeGreaterThan(0);
    watch(d, 20, (_, t) => {
      if (t < 1) return;
      // The water line of the model is 1.5 times its size above its middle.
      for (const a of all) expect(Math.abs(a.pos.y + 1.5 * a.size * a.scale)).toBeLessThan(0.05);
    });
  });
});
