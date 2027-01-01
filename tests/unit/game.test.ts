import { describe, expect, it } from 'vitest';
import { caller } from '../../src/audio/calls';
import { CREATURES, MISSIONS, SITES, creature, creaturesAt } from '../../src/content';
import { Dive, type DiveEvent, type DiveOptions } from '../../src/game/dive';
import {
  RANKS,
  UPGRADES,
  credit,
  depthRating,
  isOpen,
  missionOpen,
  rankOf,
  totalPoints,
} from '../../src/game/progress';
import { makeQuiz } from '../../src/game/quiz';
import {
  MAX_IMPORT_BYTES,
  SaveError,
  exportProfile,
  importProfile,
  newProfile,
  type Profile,
} from '../../src/game/save';
import type { DivePlan } from '../../src/game/store';
import { SCUBA_LIMIT } from '../../src/sim/depth';
import { dist, v3 } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';

const options: DiveOptions = {
  scanned: [],
  rating: 200,
  sonar: 0,
  calm: false,
  airLimit: true,
  scanTime: 3,
  litterDone: 0,
  density: 1,
  safetyStop: false,
};
const go = (plan: Partial<DivePlan>, more: Partial<DiveOptions> = {}) =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, ...plan },
    { ...options, ...more },
  );
/** Runs a Dive and returns everything that happened. */
const run = (d: Dive, seconds: number, input = noInput(), until?: (e: DiveEvent) => boolean) => {
  const all: DiveEvent[] = [];
  for (let t = 0; t < seconds; t += 0.05) {
    d.step(0.05, input);
    const now = d.take();
    all.push(...now);
    if (d.ended || (until && now.some(until))) break;
  }
  return all;
};
const reason = (f: () => unknown) => {
  try {
    f();
  } catch (e) {
    return e instanceof SaveError ? e.reason : e;
  }
  return null;
};

describe('saves', () => {
  it('come back exactly as they were', () => {
    const p: Profile = { ...newProfile('Coral'), scanned: ['clownfish'], points: 4 };
    expect(importProfile(exportProfile(p, [])).profile).toEqual(p);
  });
  it('from version 1 still open, with their Behaviours', () => {
    const old = {
      app: 'deepwonder',
      v: 1,
      profile: { id: 'a', name: 'Pearl', created: 1, behaviours: ['octopus:hide'] },
    };
    const { profile } = importProfile(JSON.stringify(old));
    expect(profile.seen).toEqual(['octopus:hide']);
    expect(profile.gear.look.suit.main).toBe('black');
  });
  it('that are damaged, too large, newer or from another game are refused', () => {
    expect(reason(() => importProfile('{'))).toBe('broken');
    expect(reason(() => importProfile('{"app":"other","v":2}'))).toBe('broken');
    expect(reason(() => importProfile(JSON.stringify({ app: 'deepwonder', v: 99 })))).toBe('newer');
    expect(reason(() => importProfile(' '.repeat(MAX_IMPORT_BYTES + 1)))).toBe('large');
  });
  it('cannot carry anything except pictures made by the game', () => {
    const photo = { id: 'x', creature: null, site: 'reef', depth: 1, taken: 1 };
    for (const image of [
      'https://example.org/a.png',
      'data:image/svg+xml;base64,AAAA',
      'javascript:alert(1)',
    ]) {
      const text = exportProfile(newProfile('Coral'), [{ ...photo, image }]);
      expect(reason(() => importProfile(text))).toBe('broken');
    }
  });
});

describe('progress', () => {
  it('opens every Dive Site from Missions and Scans, without a single Quiz', () => {
    let p = newProfile('Coral');
    for (let round = 0; round < 80; round++) {
      const open = SITES.filter((s) => isOpen(p, s)).map((s) => s.id);
      const m = MISSIONS.find(
        (x) => open.includes(x.site) && missionOpen(p, x) && !p.missionsDone.includes(x.id),
      );
      if (!m) break;
      const found = m.goals.flatMap((g) => (g.creature ? [g.creature] : []));
      p = {
        ...p,
        missionsDone: [...p.missionsDone, m.id],
        points: p.points + m.reward,
        scanned: [...new Set([...p.scanned, ...found])],
      };
    }
    expect(p.quizzes).toBe(0);
    expect(depthRating(p)).toBe(4000);
    expect(SITES.every((s) => isOpen(p, s))).toBe(true);
    expect(p.missionsDone.length).toBe(MISSIONS.length);
  });
  it('never lowers a Rank or takes an Upgrade away when more is found', () => {
    let p = newProfile('Coral');
    let rank = 0;
    let points = 0;
    for (const c of CREATURES) {
      p = { ...p, scanned: [...p.scanned, c.id] };
      expect(rankOf(p)).toBeGreaterThanOrEqual(rank);
      expect(totalPoints(p)).toBeGreaterThanOrEqual(points);
      rank = rankOf(p);
      points = totalPoints(p);
    }
    expect(rank).toBeLessThan(RANKS.length);
    expect([...UPGRADES].sort((a, b) => a.points - b.points)).toEqual([...UPGRADES]);
  });
  it('counts a Mission goal only for the right animal and Way of Exploring', () => {
    const m = MISSIONS.find((x) => x.goals.some((g) => g.kind === 'scan' && g.creature))!;
    const g = m.goals.find((x) => x.kind === 'scan' && x.creature)!;
    const p = { ...newProfile('Coral'), mission: m.id };
    const way = g.way ?? 'scuba';
    expect(credit(p, { kind: 'scan', creature: 'nothing', way }, m.site)?.goals ?? []).not.toContain(g.count);
    expect(credit(p, { kind: 'scan', creature: g.creature!, way }, m.site)).not.toBeNull();
  });
});

describe('quizzes', () => {
  const scanned = ['clownfish', 'octopus', 'green-turtle'];
  it('ask three to five questions about Scanned Creatures only', () => {
    for (let seed = 1; seed < 40; seed++) {
      const q = makeQuiz(CREATURES, scanned, seed);
      expect(q.length).toBeGreaterThanOrEqual(3);
      expect(q.length).toBeLessThanOrEqual(5);
      expect(q.every((x) => scanned.includes(x.creature))).toBe(true);
    }
    expect(makeQuiz(CREATURES, [], 1)).toEqual([]);
  });
});

describe('Dives', () => {
  it('return gently from too deep and keep every Scan', () => {
    const d = go({}, { scanned: ['clownfish'] });
    d.body.pos = { x: 0, y: -31, z: -d.site.terrain.half * 0.7 };
    const events = run(d, 90);
    expect(events.some((e) => e.type === 'depth' && e.level === 'past')).toBe(true);
    expect(d.returning).toBe(true);
    expect(d.ended).toBe(true);
    expect(d.scanned.has('clownfish')).toBe(true);
    expect(SCUBA_LIMIT).toBe(30);
  });
  it('never let the Submarine pass its Depth Rating', () => {
    const d = go({ site: 'deep', way: 'submarine' }, { rating: 1000 });
    run(d, 150, { ...noInput(), rise: -1 });
    expect(d.deepest).toBeGreaterThan(300);
    expect(d.deepest).toBeLessThanOrEqual(1000);
  });
  it('can be explored with only the autopilot, which finds and Scans Creatures', () => {
    const d = go({}, { airLimit: false });
    d.autopilot = true;
    const found = new Set<string>();
    for (const e of run(d, 400)) if (e.type === 'scan') found.add(e.creature);
    expect(found.size).toBeGreaterThanOrEqual(3);
  });
  it('leave the water open above the Boat and breathing holes in winter', () => {
    const summer = go({ site: 'antarctic' });
    const winter = go({ site: 'antarctic', season: 'winter' });
    expect(winter.env.floes!.length).toBeGreaterThan(summer.env.floes!.length);
    for (const f of winter.env.floes!)
      expect(Math.hypot(f.pos.x, f.pos.z - winter.startZ)).toBeGreaterThan(f.radius + 5);
  });
  it('have deeper water over the rock pools at high tide', () => {
    const low = go({ site: 'rockpools', tide: 'low' }).site.terrain;
    const d = go({ site: 'rockpools', tide: 'high' });
    expect(d.env.terrain.shallow).toBeGreaterThan(low.shallow);
  });
  it('have something to Scan in every place, way, time and season', () => {
    for (const s of SITES)
      for (const way of s.ways)
        for (const time of ['day', 'night'] as const)
          for (const season of ['summer', 'winter'] as const) {
            const d = go({ site: s.id, way, time, season }, { rating: 12_000 });
            expect(new Set(d.agents.map((a) => a.creature)).size, `${s.id} ${way} ${time}`).toBeGreaterThan(
              2,
            );
          }
  });
  it('show every Creature of a Dive Site at some time', () => {
    for (const s of SITES) {
      const met = new Set<string>();
      for (const time of ['day', 'night'] as const)
        for (const season of ['summer', 'winter'] as const)
          for (const tide of ['low', 'high'] as const)
            for (const a of go(
              { site: s.id, way: s.ways[0], time, season, tide },
              { cast: { size: Infinity } },
            ).agents)
              met.add(a.creature);
      expect(
        creaturesAt(s.id)
          .map((c) => c.id)
          .filter((id) => !met.has(id)),
        s.id,
      ).toEqual([]);
    }
  });
  it('only play a recording from the kind of animal that made it', () => {
    for (const s of SITES) {
      const c = caller(go({ site: s.id, way: s.ways[0] }));
      if (c) expect(creature(c.id).site).toBe(s.id);
    }
  });
});

describe('swimming to a tapped place', () => {
  /** Taps a place and swims until the Player stops there, or the time runs out. */
  const tap = (d: Dive, p: ReturnType<typeof v3>, seconds = 120) => {
    d.goTo(p);
    let deepest = 0;
    for (let t = 0; t < seconds && d.tapTarget && !d.returning; t += 0.05) {
      d.step(0.05, noInput());
      deepest = Math.max(deepest, d.depth);
    }
    // It must not glide on after it has arrived, either.
    for (let t = 0; t < 5 && !d.returning; t += 0.05) {
      d.step(0.05, noInput());
      deepest = Math.max(deepest, d.depth);
    }
    return deepest;
  };
  it('goes only as deep as Scuba is allowed, and never ends the Dive', () => {
    for (const site of SITES.filter((s) => s.ways.includes('scuba')))
      for (const scooter of [false, true]) {
        const d = go({ site: site.id }, { airLimit: false, density: 0.2 });
        d.scooter = scooter;
        const from = d.body.pos;
        const deepest = tap(d, v3(from.x + 6, -60, from.z - 10));
        expect(d.returning, site.id).toBe(false);
        expect(d.tapTarget, site.id).toBeNull();
        expect(deepest, site.id).toBeLessThanOrEqual(SCUBA_LIMIT);
      }
    // Open water has no seabed to stop at, so this is where the limit itself is reached.
    const open = go({ site: 'bluewater' }, { airLimit: false, density: 0.2 });
    expect(tap(open, v3(0, -60, open.body.pos.z - 5))).toBeGreaterThan(SCUBA_LIMIT - 3);
  });
  it('always comes to a stop, whatever is in the way', () => {
    for (const site of SITES)
      for (const way of site.ways)
        for (let i = 0; i < 12; i++) {
          const d = go({ site: site.id, way }, { airLimit: false, density: 0.2, rating: 1000 });
          const x = d.body.pos.x + Math.cos(i * 0.9) * 30;
          const z = d.body.pos.z + Math.sin(i * 0.9) * 30;
          tap(d, v3(x, i % 2 ? seabed(site.terrain, x, z) + 1.2 : -60, z));
          expect(d.tapTarget, `${site.id} ${way} ${i}`).toBeNull();
          expect(d.returning, `${site.id} ${way} ${i}`).toBe(false);
        }
  }, 240_000);
  it('goes over a rock that is straight ahead', () => {
    const d = go({}, { airLimit: false, density: 0.2 });
    const from = { ...d.body.pos };
    d.env.solids.push({ pos: v3(from.x, from.y - 1, from.z - 6), radius: 3 });
    const place = v3(from.x, from.y, from.z - 14);
    tap(d, place);
    expect(dist(d.body.pos, place)).toBeLessThan(1.5);
  });
});
