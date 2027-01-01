import { describe, expect, it } from 'vitest';
import { CREATURES, creature, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { Dive, type DiveOptions } from '../../src/game/dive';
import type { DivePlan } from '../../src/game/store';
import { inTheAir } from '../../src/sim/creatures';
import { v3 } from '../../src/sim/math';
import { scanRange } from '../../src/sim/scan';
import { noInput } from '../../src/sim/swim';

/**
 * Creatures that came after version 1.0. Until somebody has checked their pages there are none, and nothing here
 * runs. "pnpm test:later" opens them all.
 */
const places = [...new Set(CREATURES.filter((c) => LATER.has(c.id)).map((c) => c.site))];
const options = (scanned: string[]): DiveOptions => ({
  scanned,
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
});
/** The Dives that somebody would try: each way, by day and by night, in each season when somebody new is there. */
function plans(id: string): DivePlan[] {
  const s = site(id);
  const seasons = new Set<DivePlan['season']>([s.season ?? 'summer']);
  for (const c of creaturesAt(id))
    if (c.behaviour.seasons && !c.behaviour.seasons.some((x) => seasons.has(x)))
      seasons.add(c.behaviour.seasons[0]);
  const all: DivePlan[] = [];
  for (const season of seasons)
    for (const time of ['day', 'night'] as const)
      for (const way of s.ways)
        all.push({ site: id, way, time, weather: 'calm', season, extra: null, tide: 'low' });
  return all;
}

describe('Creatures that came after version 1.0', () => {
  it('are at a Dive Site as soon as one of them has been checked', () => {
    expect(places.length > 0).toBe(LATER.size > 0);
  });
  it.each(places)(
    'can all be found and Scanned at %s, within a few Dives on the guided autopilot',
    (id) => {
      const scanned = creaturesAt(id)
        .filter((c) => !LATER.has(c.id))
        .map((c) => c.id);
      const wanted = creaturesAt(id).map((c) => c.id);
      const told: string[] = [];
      for (const plan of plans(id)) {
        if (wanted.every((c) => scanned.includes(c))) break;
        const d = new Dive(plan, options([...scanned]));
        d.autopilot = true;
        for (
          let t = 0;
          t < 600 && !wanted.every((c) => scanned.includes(c) || d.scannedNow.includes(c));
          t += 0.05
        )
          d.step(0.05, noInput());
        const found = d.scannedNow.filter((c) => !scanned.includes(c));
        scanned.push(...found);
        told.push(`${plan.way} ${plan.time} ${plan.season}: ${found.join(', ')}`);
      }
      if (process.env.TELL) console.log(`${id}\n  ${told.join('\n  ')}`);
      expect(
        wanted.filter((c) => !scanned.includes(c)),
        told.join('; '),
      ).toEqual([]);
    },
    240_000,
  );
  it.each(CREATURES.filter((c) => LATER.has(c.id)).map((c) => c.id))(
    'do on a Dive what their Facts say, where somebody can see it: %s',
    (id) => {
      const c = creature(id);
      const wanted = new Set(c.facts.flatMap((f) => (f.behaviour ? [f.behaviour as string] : [])));
      for (const plan of plans(c.site)) {
        if (!wanted.size) break;
        const d = new Dive(plan, options(CREATURES.map((x) => x.id)));
        const a = d.agents.find((x) => x.creature === id);
        if (!a) continue;
        // Some only hide or puff up when somebody comes too close.
        const startled = wanted.has('hide') || wanted.has('fold');
        const range = scanRange(plan.way === 'submarine' ? 'submarine' : 'scuba', a.size);
        for (let t = 0; t < 700 && wanted.size; t += 0.05) {
          // Somebody who keeps near it, tries each side in turn, and comes closer for a while on each.
          const air = inTheAir(a);
          const near = air ? 4 : startled ? Math.max(0.7, a.spec.shy * 0.7) : range * 0.16;
          const away = t % 30 > 20 ? near : air ? 14 : range * 0.65;
          const side = Math.floor(t / 30) * (Math.PI / 2);
          const b = d.body;
          b.pos = v3(
            a.pos.x + Math.sin(side) * away,
            air ? 1 : a.pos.y + 0.3 + away * 0.25,
            a.pos.z + Math.cos(side) * away,
          );
          b.vel = v3();
          b.yaw = side;
          b.pitch = Math.atan2(a.pos.y - b.pos.y, away);
          d.step(0.05, noInput());
          for (const e of d.take()) if (e.type === 'behaviour' && e.creature === id) wanted.delete(e.doing);
        }
      }
      expect([...wanted]).toEqual([]);
    },
    240_000,
  );
});
