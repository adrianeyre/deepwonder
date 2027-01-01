import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import F111 from '../../content/activities/F111.json' with { type: 'json' };
import F113 from '../../content/activities/F113.json' with { type: 'json' };
import F121 from '../../content/activities/F121.json' with { type: 'json' };
import F126 from '../../content/activities/F126.json' with { type: 'json' };
import F132 from '../../content/activities/F132.json' with { type: 'json' };
import F133 from '../../content/activities/F133.json' with { type: 'json' };
import F142 from '../../content/activities/F142.json' with { type: 'json' };
import F161 from '../../content/activities/F161.json' with { type: 'json' };
import F181 from '../../content/activities/F181.json' with { type: 'json' };
import ASSETS from '../../content/assets.json' with { type: 'json' };
import SOUNDS from '../../content/sounds.json' with { type: 'json' };
import { SITES, SOURCES, creature, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { Dive, layout, type DiveEvent } from '../../src/game/dive';
import { UPGRADES } from '../../src/game/progress';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';
import { modelsFor } from '../../src/world/DiveScene';

/** Release 1.9, New Horizons: the Arctic (F101), Galápagos (F102), the Mariana Trench (F109) and ten activities. */
type Way = 'scuba' | 'submarine' | 'expedition';
const go = (id: string, way: Way) =>
  new Dive(
    { site: id, way, time: 'day', weather: 'calm', season: 'summer', extra: null },
    {
      scanned: [],
      rating: 200,
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 0,
      density: 1,
      safetyStop: false,
    },
  );
/** The Creatures of release 1.0. Those that came later are in later-creatures.test.ts. */
const names = (id: string) =>
  creaturesAt(id)
    .map((c) => c.id)
    .filter((c) => !LATER.has(c))
    .sort();
const guided = (id: string, way: Way) => {
  const d = go(id, way);
  d.autopilot = true;
  const all = names(id);
  for (let t = 0; t < 1200 && !all.every((c) => d.scannedNow.includes(c)); t += 0.05) d.step(0.05, noInput());
  return all.filter((c) => d.scannedNow.includes(c));
};
/** Runs a Dive with the Player far enough away to disturb nothing, and looks at every Creature of one kind. */
const watch = (
  id: string,
  who: string,
  seconds: number,
  see: (a: Dive['agents'][number], d: Dive) => void,
) => {
  const d = go(id, 'scuba');
  const at = { ...d.body.pos };
  for (let t = 0; t < seconds; t += 0.05) {
    d.step(0.05, noInput());
    d.body.pos = { ...at };
    for (const a of d.agents) if (a.creature === who) see(a, d);
  }
};
const said = (id: string, when: string) => site(id).facts!.filter((f) => f.when === when);

describe('F101: Arctic sea ice', () => {
  const arctic = site('arctic');
  it('has the six Creatures that the product document names, and the autopilot finds them all', () => {
    const six = ['beluga', 'bowhead-whale', 'narwhal', 'polar-cod', 'ringed-seal', 'walrus'];
    expect(names('arctic')).toEqual(expect.arrayContaining(six));
    // Others may live too deep for a Submarine with no Depth Rating.
    expect(guided('arctic', 'submarine')).toEqual(expect.arrayContaining(six));
  });
  it('has drifting pack ice where the Antarctic has rounder ice and icebergs', () => {
    expect(arctic.props).toContain('pack');
    expect(site('antarctic').props).not.toContain('pack');
    expect(modelsFor(go('arctic', 'scuba'))).toContain('ice-pack');
    expect(modelsFor(go('antarctic', 'scuba'))).not.toContain('ice-pack');
    const cover = (id: string) => layout(site(id)).floes.reduce((n, f) => n + f.radius ** 2, 0);
    expect(cover('arctic')).toBeGreaterThan(cover('antarctic'));
  });
  it('explains on arrival why there are no penguins, with a source', () => {
    const [f, ...more] = said('arctic', 'arrive');
    expect(more).toEqual([]);
    expect(f.text.easy).toContain('No penguins live here');
    expect(f.text.full).toContain('cannot fly');
    expect(SOURCES[f.source]).toBeDefined();
    expect(names('arctic').some((c) => c.includes('penguin'))).toBe(false);
  });
  it('lets Arctic cod shelter just under the ice, and walruses feed on the seabed', () => {
    let under = 0;
    watch('arctic', 'polar-cod', 240, (a, d) => {
      if (a.doing !== 'hide' || a.pos.y < -4) return;
      if (d.env.floes.some((f) => Math.hypot(f.pos.x - a.pos.x, f.pos.z - a.pos.z) < f.radius)) under++;
    });
    expect(under).toBeGreaterThan(100);
    let fed = 0;
    watch('arctic', 'walrus', 420, (a) => {
      if (a.doing === 'feed' && a.descent === 0 && a.pitch < -0.2) fed++;
    });
    expect(fed).toBeGreaterThan(100);
  });
});

describe('F102: Galápagos', () => {
  it('has the six Creatures that the product document names, and the autopilot finds them all', () => {
    const six = [
      'galapagos-penguin',
      'galapagos-sea-lion',
      'king-angelfish',
      'marine-iguana',
      'red-lipped-batfish',
      'scalloped-hammerhead',
    ];
    expect(names('galapagos')).toEqual(expect.arrayContaining(six));
    // Others may live too deep for a Submarine with no Depth Rating.
    expect(guided('galapagos', 'submarine')).toEqual(expect.arrayContaining(six));
  });
  it('shows marine iguanas grazing under water, with their heads at the rock', () => {
    let fed = 0;
    watch('galapagos', 'marine-iguana', 300, (a, d) => {
      if (a.doing !== 'feed' || a.descent !== 0 || a.pitch > -0.2) return;
      expect(a.pos.y).toBeLessThan(0);
      if (a.pos.y - seabed(d.env.terrain, a.pos.x, a.pos.z) < 1) fed++;
    });
    expect(fed).toBeGreaterThan(100);
  });
  it('explains the cold and warm water on arrival, with a source', () => {
    const [f] = said('galapagos', 'arrive');
    expect(f.text.easy).toMatch(/Cold water.*Warm water/s);
    expect(SOURCES[f.source]).toBeDefined();
  });
});

describe('F109: Mariana Trench', () => {
  const trench = site('mariana');
  it('has the four Creatures that the product document names, and the autopilot finds them all', () => {
    const six = ['hadal-amphipod', 'hadal-prawn', 'hadal-sea-cucumber', 'mariana-snailfish'];
    expect(names('mariana')).toEqual(expect.arrayContaining(six));
    // Others may live too deep for a Submarine with no Depth Rating.
    expect(guided('mariana', 'expedition')).toEqual(expect.arrayContaining(six));
  });
  it('is the only Expedition, in a vessel of its own that is saved with the Dive Site', () => {
    expect(SITES.filter((s) => s.ways.includes('expedition')).map((s) => s.id)).toEqual(['mariana']);
    expect(trench.ways).toEqual(['expedition']);
    const names = modelsFor(go('mariana', 'expedition'));
    expect(names).toContain('bathyscaphe');
    expect(names).not.toContain('submarine');
    expect(modelsFor(go('reef', 'submarine'))).not.toContain('bathyscaphe');
  });
  it('leaves the Depth Ratings of the Submarine as they were', () => {
    expect(trench.needsRating).toBe(0);
    expect(UPGRADES.filter((u) => u.id.startsWith('rating-')).map((u) => u.id)).toEqual([
      'rating-1000',
      'rating-4000',
    ]);
  });
  it('tells of 1960 on arrival, and gives the depth once at the floor of the trench', () => {
    const [first] = said('mariana', 'arrive');
    for (const text of Object.values(first.text)) {
      expect(text).toContain('1960');
      expect(text).toContain('Jacques Piccard and Don Walsh');
    }
    expect(said('mariana', 'landmark')[0].text.full).toContain('10,935 metres');
    const d = go('mariana', 'expedition');
    const events: DiveEvent[] = [];
    const wait = (seconds: number) => {
      for (let t = 0; t < seconds; t += 0.05) {
        d.step(0.05, noInput());
        events.push(...d.take());
      }
    };
    wait(2);
    expect(events.filter((e) => e.type === 'landmark')).toHaveLength(0);
    d.body.pos.y = -425;
    wait(3);
    expect(d.depth).toBeGreaterThan(10_500);
    expect(events.filter((e) => e.type === 'landmark')).toHaveLength(1);
  });
  it('gives a source for the depth and for the pressure', () => {
    const by = Object.fromEntries(trench.facts!.map((f) => [f.id, SOURCES[f.source].url]));
    expect(by['how-deep']).toContain('Challenger_Deep');
    expect(by.pressure).toContain('oceanservice.noaa.gov/facts/pressure');
  });
});

describe('the activities of release 1.9', () => {
  it('F111: is set in Japan, says that time is faster, and explains why with a source', () => {
    expect(F111.scene.full).toContain('Japan');
    expect(F111.notes[0].text.easy).toContain('very fast');
    const why = F111.notes.find((n) => n.text.full.startsWith('Why'))!;
    expect(SOURCES[why.source!]).toBeDefined();
  });
  it('F113: explains why empty shells should be left on the beach', () => {
    expect(
      F113.notes.some((n) => n.text.easy.toLowerCase().includes('shell') && /beach/.test(n.text.full)),
    ).toBe(true);
  });
  it('F121: uses measured insulation for at least three animals, and thicker blubber keeps more heat in', () => {
    expect(F121.animals.length).toBeGreaterThanOrEqual(3);
    for (const a of F121.animals) expect(SOURCES[a.source]).toBeDefined();
    const blubber = F121.animals.filter((a) => a.what.full === 'blubber').map((a) => a.mm / a.k);
    expect(blubber).toEqual([...blubber].sort((a, b) => a - b));
    expect(SOURCES[F121.model.source]).toBeDefined();
  });
  it('F126: keeps every heart rate inside the range that its Fact gives', () => {
    const { surface, down, feed, human } = F126.rates;
    expect(F126.facts[0].text.full).toContain('4 to 8 beats');
    for (const n of [down, feed]) expect(n >= 4 && n <= 8).toBe(true);
    expect(F126.facts[1].text.full).toContain('25 to 37');
    expect(surface >= 25 && surface <= 37).toBe(true);
    expect(human >= 60 && human <= 100).toBe(true);
  });
  it('F132: explains the part of the Sun, and says what is simplified', () => {
    expect(F132.facts[0].text.full).toContain('46 per cent');
    expect(F132.model.text.full).toContain('simplified');
  });
  it('F133: uses a full grid of measured currents, names where it is from, and calls a bottle litter', () => {
    const { nx, ny, u, v } = F133.data;
    expect([u.length, v.length]).toEqual([nx * ny, nx * ny]);
    expect(u.filter((x) => x !== null).length).toBeGreaterThan(500);
    expect(F133.facts.some((f) => f.text.full.includes('NOAA'))).toBe(true);
    expect(F133.litter.text.full).toContain('A bottle in the sea is litter');
  });
  it('F142: plays only real recordings, each in the public domain and each with a hint', () => {
    const calls = F142.list.flatMap((p) => p.calls);
    expect(calls).toHaveLength(9);
    for (const c of calls) {
      expect(
        SOUNDS.some((s) => s.file === c.file),
        c.file,
      ).toBe(true);
      const credit = ASSETS.find((a) => a.file === `sounds/${c.file}`)!;
      expect(credit.licence, c.file).toMatch(/public domain/i);
      expect(credit.source).toMatch(/^https:/);
      expect(c.hint.easy).toBeTruthy();
    }
    for (const p of F142.list) for (const o of p.others) expect(creature(o)).toBeDefined();
  });
  it('F161: starts with at least three possible causes, one of which fits, and ends with hope', () => {
    expect(F161.ideas.length).toBeGreaterThanOrEqual(3);
    expect(F161.ideas.filter((i) => i.fits).map((i) => i.id)).toEqual(['heat']);
    for (const f of [...F161.facts, ...F161.hope]) expect(SOURCES[f.source]).toBeDefined();
    expect(F161.hope.at(-1)!.text.full).toContain('Reefs can recover');
  });
  it('F181: has a seashore code and safety advice from recognised organisations', () => {
    for (const n of F181.code) expect(SOURCES[n.source].publisher).toContain('Wildlife Trust');
    expect(F181.safe.some((n) => /RNLI|Lifeboat/i.test(SOURCES[n.source].publisher))).toBe(true);
    for (const b of ['rocky', 'sandy'])
      expect(F181.items.filter((i) => i.beach === b || i.beach === 'both').length).toBeGreaterThan(5);
  });
  it('credits the ice and the vessel as made for the project, in three sizes', () => {
    for (const n of ['ice-pack', 'bathyscaphe']) {
      expect(
        ASSETS.some((a) => a.file === `models/${n}.glb` && a.licence === 'project-made'),
        n,
      ).toBe(true);
      for (const lod of [0, 1, 2])
        expect(readFileSync(`public/models/${n}.lod${lod}.glb`).length).toBeGreaterThan(5000);
    }
  });
});
