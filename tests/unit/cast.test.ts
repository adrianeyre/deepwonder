import { describe, expect, it, vi } from 'vitest';
import sizes from '../../content/cast-sizes.json';
import { MISSIONS, SITES, creaturesAt } from '../../src/content';
import { animalsHere } from '../../src/content/life';
import { chooseCast, neededBy } from '../../src/game/cast';
import { Dive } from '../../src/game/dive';
import { diveFiles } from '../../src/game/offline';
import type { DivePlan } from '../../src/game/store';
import { modelsFor } from '../../src/world/DiveScene';

const day = { time: 'day', season: 'summer', tide: 'low' } as const;
/** So small that every Dive Site has to choose, whatever is added to it later. */
const SMALL = 3;
const ids = (c: ReturnType<typeof chooseCast>) => [...c.creatures, ...c.life].map((x) => x.id);
const cast = (site: string, turn: number, more: object = {}, when: object = {}) =>
  chooseCast(site, { ...day, ...when } as DivePlan, { turn, scanned: [], size: SMALL, ...more });

describe('the Cast of a Dive (#336)', () => {
  it('shows every animal where there is room for all of them', () => {
    for (const s of SITES) {
      const all = chooseCast(s.id, day, { turn: 1, scanned: [], size: Infinity });
      expect(ids(all).length).toBe(
        ids(chooseCast(s.id, day, { turn: 9, scanned: [], size: Infinity })).length,
      );
    }
  });
  it('never has more kinds than the Dive Site allows', () => {
    for (const s of SITES)
      for (let turn = 0; turn < 20; turn++) {
        const n = ids(chooseCast(s.id, day, { turn, scanned: [] })).length;
        expect(n).toBeLessThanOrEqual(s.cast ?? Infinity);
      }
  });
  it('never takes more to download than the budget of the Dive Site', () => {
    const mb = (list: string[]) => list.reduce((n, id) => n + (sizes as Record<string, number>)[id], 0);
    const s = SITES.find((x) => x.id === 'reef')!;
    const kinds: number[] = [];
    for (const time of ['day', 'night'] as const)
      for (let turn = 0; turn < 60; turn++) {
        const there = ids(chooseCast('reef', { ...day, time }, { turn, scanned: [] }));
        expect(mb(there)).toBeLessThan(s.castMB! + 1e-6);
        kinds.push(there.length);
      }
    // The reef still has to feel full of life.
    expect(Math.min(...kinds)).toBeGreaterThanOrEqual(12);
  });
  it('is the same for the same Dive, and changes from one Dive to the next', () => {
    expect(ids(cast('reef', 4))).toEqual(ids(cast('reef', 4)));
    expect(new Set(Array.from({ length: 10 }, (_, i) => ids(cast('reef', i)).join())).size).toBeGreaterThan(
      3,
    );
  });
  it('always has the animals that the Mission needs', () => {
    for (const m of MISSIONS) {
      const needed = neededBy(m.id).filter((id) => creaturesAt(m.site).some((c) => c.id === id));
      for (const time of ['day', 'night'] as const)
        for (const season of ['summer', 'winter'] as const) {
          const could = new Set(ids(cast(m.site, 0, { size: Infinity }, { time, season })));
          for (let turn = 0; turn < 6; turn++) {
            const there = ids(cast(m.site, turn, { needed }, { time, season }));
            for (const id of needed) if (could.has(id)) expect(there, `${m.id} ${time}`).toContain(id);
          }
        }
    }
  });
  it('lets a Mission find an animal that is not there on every Dive', () => {
    const rare = SITES.flatMap((s) => creaturesAt(s.id)).filter((c) => c.behaviour.rare);
    for (const c of rare) {
      const when = { time: c.behaviour.when ?? 'day', season: c.behaviour.seasons?.[0] ?? 'summer' };
      expect(ids(cast(c.site, 0, { rareSights: false, size: Infinity }, when))).not.toContain(c.id);
      expect(ids(cast(c.site, 0, { rareSights: false, needed: [c.id] }, when))).toContain(c.id);
    }
  });
  it('chooses Creatures that are not yet Scanned more often', () => {
    const count = (scanned: string[]) =>
      Array.from({ length: 300 }, (_, i) => ids(cast('reef', i, { scanned })).includes('parrotfish')).filter(
        Boolean,
      ).length;
    const others = creaturesAt('reef')
      .map((c) => c.id)
      .filter((id) => id !== 'parrotfish');
    expect(count(others)).toBeGreaterThan(count(['parrotfish']) * 1.2);
  });
  it('shows every animal within a reasonable number of Dives', () => {
    for (const s of SITES) {
      // A Dive Site with a budget uses it. Any other is tried with 24, in case it grows.
      const size = s.castMB ? undefined : Math.min(s.cast ?? Infinity, 24);
      const most = s.castMB ? 20 : 15;
      for (const from of [0, 57, 1300]) {
        const met = new Set<string>();
        const all = ids(cast(s.id, 0, { size: Infinity }));
        // Everything has been Scanned, which is the slowest case for a Creature.
        for (let i = 0; i < most; i++)
          for (const id of ids(cast(s.id, from + i, { size, scanned: all }))) met.add(id);
        expect(
          all.filter((id) => !met.has(id)),
          `${s.id} from Dive ${from}`,
        ).toEqual([]);
      }
    }
  });
  it('follows the time of day and the season', () => {
    for (const s of SITES)
      for (const time of ['day', 'night'] as const) {
        const there = new Set(ids(cast(s.id, 2, {}, { time })));
        for (const c of creaturesAt(s.id))
          if (c.behaviour.when && c.behaviour.when !== time) expect(there.has(c.id)).toBe(false);
        for (const l of animalsHere(s.id, { ...day, time }))
          if (l.behaviour.when) expect(l.behaviour.when).toBe(time);
      }
  });
  it('shows only what is saved when there is no connection', () => {
    const saved = new Set(['clownfish', 'parrotfish']);
    for (let turn = 0; turn < 10; turn++)
      expect(ids(cast('reef', turn, { saved })).every((id) => saved.has(id))).toBe(true);
    expect(ids(cast('reef', 0, { saved })).sort()).toEqual(['clownfish', 'parrotfish']);
  });
  it('keeps animals that live together in the same Cast', async () => {
    vi.resetModules();
    const real = await vi.importActual<typeof import('../../src/content/life')>('../../src/content/life');
    const [a] = creaturesAt('reef');
    const friend = {
      ...({ kind: 'animal', site: 'reef', behaviour: {} } as object),
      id: 'friend',
      with: [a.id],
    };
    vi.doMock('../../src/content/life', () => ({
      ...real,
      animalsHere: (site: string) => (site === 'reef' ? [friend] : []),
    }));
    const { chooseCast: choose } = await import('../../src/game/cast');
    let together = 0;
    for (let turn = 0; turn < 150; turn++) {
      const there = ids(choose('reef', day, { turn, scanned: [], size: 4 }));
      expect(there.includes('friend')).toBe(there.includes(a.id));
      if (there.includes('friend')) together++;
    }
    expect(together).toBeGreaterThan(3);
    vi.doUnmock('../../src/content/life');
  });
});

describe('what a Dive loads (#336)', () => {
  const options = {
    scanned: [],
    rating: 12000,
    sonar: 0,
    calm: false,
    airLimit: false,
    scanTime: 1,
    litterDone: 0,
    density: 1,
  };
  it('is only the models and the voices of its Cast', () => {
    const plan: DivePlan = { site: 'reef', way: 'scuba', weather: 'calm', extra: null, ...day };
    for (let turn = 0; turn < 6; turn++) {
      const d = new Dive(plan, { ...options, cast: { turn, size: SMALL } });
      const there = new Set(d.creatures.keys());
      expect(d.creatures.size + new Set(d.life.map((a) => a.creature)).size).toBeLessThanOrEqual(SMALL);
      expect(d.agents.every((a) => there.has(a.creature))).toBe(true);
      const files = diveFiles('reef', [...there], modelsFor(d), 'en');
      for (const c of creaturesAt('reef')) {
        expect(files.includes(`audio/en/animal-${c.id}.mp3s`)).toBe(there.has(c.id));
        expect(files.includes(`models/${c.id}.lod0.glb`)).toBe(there.has(c.id));
      }
      // The cleaner comes only with the fish that it cleans. An anemone also grows here by itself.
      expect(modelsFor(d).includes('cleaner-wrasse')).toBe(there.has('parrotfish'));
    }
  });
});
