import { describe, expect, it } from 'vitest';
import { creature } from '../../src/content';
import { Dive, type DiveOptions } from '../../src/game/dive';
import { trueDepth } from '../../src/sim/depth';
import { dist, flatDist } from '../../src/sim/math';
import type { Agent } from '../../src/sim/creatures';
import { noInput } from '../../src/sim/swim';
import { look } from '../../src/world/looks';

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
};
const go = (site: string) =>
  new Dive(
    { site, way: 'submarine', time: 'day', weather: 'calm', season: 'summer', extra: null, tide: 'low' },
    options,
  );
const STEP = 1 / 30;
/** Follows every animal of one kind, with the Player too far away to disturb it. */
function watch(d: Dive, id: string, seconds: number, see: (a: Agent, was: Agent['doing']) => void) {
  const all = d.agents.filter((a) => a.creature === id);
  expect(all.length, id).toBeGreaterThan(0);
  for (let t = 0; t < seconds; t += STEP) {
    const was = all.map((a) => a.doing);
    d.body.pos.x = 5000;
    d.step(STEP, noInput());
    all.forEach((a, i) => see(a, was[i]));
  }
}

describe('whales', () => {
  it.each([
    // The dark begins where the twilight Zone does.
    ['deep', 'sperm-whale', 200],
    ['antarctic', 'humpback-whale', 10],
  ])(
    'at %s: the %s raises its tail only before a deep dive, and comes back to breathe',
    (site, id, least) => {
      const d = go(site);
      const deepest = new Map<number, number>();
      let dives = 0;
      watch(d, id, 900, (a, was) => {
        if (was === 'fluke' && a.doing !== 'fluke') deepest.set(a.id, 0);
        const so = deepest.get(a.id);
        if (so === undefined) return;
        if (a.doing === 'surface') {
          expect(so, id).toBeGreaterThan(least);
          deepest.delete(a.id);
          dives++;
        } else deepest.set(a.id, Math.max(so, trueDepth(d.site.depthScale, a.pos.y)));
      });
      expect(dives).toBeGreaterThan(1);
    },
  );
  it.each(['orca', 'humpback-whale'])('breathe in open water, never through the ice: %s', (id) => {
    const d = go('antarctic');
    let breaths = 0;
    watch(d, id, 600, (a, was) => {
      if (was !== 'surface' || a.doing !== 'surface' || a.timer > 4 || a.timer + STEP <= 4) return;
      breaths++;
      for (const f of d.env.floes) expect(flatDist(f.pos, a.pos), id).toBeGreaterThan(f.radius);
    });
    // A humpback whale stays down for minutes at a time.
    expect(breaths).toBeGreaterThan(0);
  });
  it('that eat krill open their mouths only at a swarm', () => {
    const d = go('antarctic');
    const krill = d.agents.filter((a) => a.creature === 'krill');
    const size = creature('humpback-whale').size.metres;
    let meals = 0;
    watch(d, 'humpback-whale', 600, (a, was) => {
      if (was === 'lunge' || a.doing !== 'lunge' || a.timer < 5.9) return;
      const near = Math.min(...krill.map((k) => dist(k.pos, a.pos)));
      // One that has only just decided to eat swims there first.
      if (near > size * 1.3) return;
      meals++;
    });
    expect(meals).toBeGreaterThan(3);
  });
});

describe('small animals', () => {
  it('krill fill a swarm of thousands, and each can be seen through', () => {
    const { count } = creature('krill').behaviour;
    expect(count * (1 + look('krill').crowd!)).toBeGreaterThan(10_000);
    expect(look('krill').clear).toBeGreaterThan(0);
  });
  it('the vampire squid folds its arms over itself when somebody comes close', () => {
    const d = go('deep');
    const a = d.agents.find((x) => x.creature === 'vampire-squid')!;
    Object.assign(d.body.pos, { x: a.pos.x + 2, y: a.pos.y, z: a.pos.z });
    d.step(STEP, noInput());
    expect(a.doing).toBe('fold');
  });
  it('icefish rest on the seabed', () => {
    let rests = 0;
    watch(go('antarctic'), 'icefish', 120, (a) => (rests += +(a.doing === 'rest')));
    expect(rests).toBeGreaterThan(0);
  });
});
