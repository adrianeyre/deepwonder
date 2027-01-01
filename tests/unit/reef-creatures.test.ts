import { describe, expect, it } from 'vitest';
import { CREATURES, creature } from '../../src/content';
import { Dive } from '../../src/game/dive';
import { backdropAt, type Agent, type Doing } from '../../src/sim/creatures';
import { v3 } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';
import { BACKDROPS, look } from '../../src/world/looks';

const STEP = 1 / 30;
const flat = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
const reef = () =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, tide: 'low' },
    {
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
    },
  );
/** Runs a Dive with the diver out of everybody's way, and looks at the animals of one species after every step. */
function watch(id: string, seconds: number, look: (a: Agent, d: Dive) => void) {
  const d = reef();
  for (let i = 0; i < seconds * 30; i++) {
    Object.assign(d.body.pos, { x: 100, y: -2, z: 100 });
    d.step(STEP, noInput());
    for (const a of d.agents) if (a.creature === id) look(a, d);
  }
  return d;
}

describe('the parrotfish', () => {
  it('lets go of sand after a meal of coral, and at no other time', () => {
    const before = new Map<number, Doing>();
    let trails = 0;
    watch('parrotfish', 180, (a) => {
      const was = before.get(a.id);
      if (a.doing === 'sand' && was !== 'sand') {
        expect(was).toBe('feed');
        trails++;
      }
      before.set(a.id, a.doing);
    });
    expect(trails).toBeGreaterThan(0);
  });
  it('gives its Fact about sand to a Player who sees that', () => {
    const c = creature('parrotfish')!;
    expect(c.behaviour.special).toContain('sand');
    expect(c.facts.some((f) => f.behaviour === 'sand')).toBe(true);
  });
});

describe('the octopus', () => {
  it('crawls, jets and hides, and never jumps from one place to another', () => {
    const seen = new Set<Doing>();
    const last = new Map<number, ReturnType<typeof v3>>();
    watch('octopus', 240, (a) => {
      seen.add(a.doing);
      const p = last.get(a.id);
      if (p) expect(Math.hypot(p.x - a.pos.x, p.y - a.pos.y, p.z - a.pos.z)).toBeLessThan(0.4);
      last.set(a.id, v3(a.pos.x, a.pos.y, a.pos.z));
    });
    for (const doing of ['crawl', 'jet', 'camouflage'] as const) expect(seen).toContain(doing);
  });
  it('matches what is beside it', () => {
    const d = watch('octopus', 1, (a) => expect(Object.keys(BACKDROPS)).toContain(a.backdrop));
    const { coral, seagrass } = d.env.pastures!;
    expect(backdropAt(d.env, coral[0])).toBe('coral');
    const grass = seagrass.find((g) => coral.every((c) => flat(c, g) > 4))!;
    expect(backdropAt(d.env, grass)).toBe('seagrass');
    expect(backdropAt({ ...d.env, pastures: {} }, coral[0])).toBe('sand');
    expect(look('octopus').camouflage).toBe(true);
  });
  it('hides on the seabed beside the corals, where it can be seen, and not inside one', () => {
    let hidden = 0;
    let lost = 0;
    watch('octopus', 240, (a, d) => {
      if (a.doing !== 'camouflage' || a.timer > 2) return;
      hidden++;
      if (d.env.pastures!.coral.some((c) => flat(c, a.pos) < 0.9)) lost++;
      expect(a.pos.y - seabed(d.env.terrain, a.pos.x, a.pos.z)).toBeLessThan(1);
    });
    expect(hidden).toBeGreaterThan(0);
    expect(lost / hidden).toBeLessThan(0.1);
  });
});

describe('the blacktip reef shark', () => {
  it('stays in the shallows', () => {
    expect(creature('blacktip-reef-shark')!.behaviour.depth[1]).toBeLessThanOrEqual(10);
  });
  it('is never a threat: it hunts nobody on show, and keeps away from the diver', () => {
    const b = creature('blacktip-reef-shark')!.behaviour;
    expect(b.hunts).toBeUndefined();
    expect(b.special ?? []).not.toContain('hunt');
    expect(b.shy).toBeGreaterThanOrEqual(2);
  });
});

describe('the first Creatures of the reef', () => {
  it.each(['clownfish', 'green-turtle', 'manta-ray', 'parrotfish', 'blacktip-reef-shark', 'octopus'])(
    'has a full Logbook page: %s',
    (id) => {
      const c = CREATURES.find((x) => x.id === id)!;
      expect(c.facts.length).toBeGreaterThanOrEqual(3);
      expect(c.quiz.length).toBeGreaterThanOrEqual(3);
      for (const f of c.facts) {
        expect(f.source).toBeTruthy();
        expect(f.text.easy).toBeTruthy();
        expect(f.text.full).toBeTruthy();
      }
    },
  );
});
