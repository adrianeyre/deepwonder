import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { describe, expect, it } from 'vitest';
import { CREATURES, SITES, SOURCES, creaturesAt, site } from '../../src/content';
import { animalsAt, thingsAt, LATER } from '../../src/content/life';
import { Dive, type DiveEvent } from '../../src/game/dive';
import { isOpen, UPGRADES } from '../../src/game/progress';
import { newProfile } from '../../src/game/save';
import { floraModels } from '../../src/world/Place';
import { modelsFor } from '../../src/world/DiveScene';
import { noInput } from '../../src/sim/swim';

/** Release 1.5, Deep Time: the hydrothermal vents (F11) and the Prehistoric Dive (F27). */
const go = (id: string, rating = 4000) =>
  new Dive(
    { site: id, way: 'submarine', time: 'day', weather: 'calm', season: 'summer', extra: null },
    {
      scanned: [],
      rating,
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 0,
      density: 1,
      safetyStop: false,
    },
  );
const wait = (d: Dive, seconds: number) => {
  const all: DiveEvent[] = [];
  for (let t = 0; t < seconds; t += 0.05) {
    d.step(0.05, noInput());
    all.push(...d.take());
  }
  return all;
};
/** The Creatures of release 1.0. Those that came later are in later-creatures.test.ts. */
const names = (id: string) =>
  creaturesAt(id)
    .map((c) => c.id)
    .filter((c) => !LATER.has(c))
    .sort();

describe('F11: hydrothermal vents', () => {
  const vents = site('vents');
  it('is on the Mid-Atlantic Ridge, for the Submarine only, and opens with the 4,000 m Depth Rating', () => {
    expect(vents.place).toBe('Mid-Atlantic Ridge');
    expect(vents.ways).toEqual(['submarine']);
    expect(vents.whyNotScuba).toBeDefined();
    const need = (metres: number) => UPGRADES.find((u) => u.id === `rating-${metres}`)!.points;
    const p = newProfile('Coral');
    expect(isOpen({ ...p, points: need(1000) }, vents)).toBe(false);
    expect(isOpen({ ...p, points: need(4000) - 1 }, vents)).toBe(false);
    expect(isOpen({ ...p, points: need(4000) }, vents)).toBe(true);
  });
  it('has the six Creatures that the product document names', () => {
    expect(names('vents')).toEqual(
      expect.arrayContaining([
        'vent-anemone',
        'vent-crab',
        'vent-eelpout',
        'vent-mussel',
        'vent-shrimp',
        'vent-snail',
      ]),
    );
  });
  it('explains the smoke, and how life survives without sunlight, with a source for each', () => {
    const said = vents.facts!.filter((f) => f.when === 'landmark').map((f) => f.id);
    expect(said).toEqual(['smoke', 'no-sunlight']);
    for (const f of vents.facts!) expect(SOURCES[f.source]).toBeDefined();
  });
  it('has every chimney within the Depth Rating, and close to the place where the Submarine comes down', () => {
    const d = go('vents');
    expect(d.env.vents!.length).toBeGreaterThan(5);
    for (const v of d.env.vents!) {
      d.body.pos.y = v.pos.y;
      expect(d.depth).toBeGreaterThan(3500);
      expect(d.depth).toBeLessThan(4000);
    }
    const d2 = go('vents');
    const nearest = Math.min(
      ...d2.env.vents!.map((v) => Math.hypot(v.pos.x - d2.body.pos.x, v.pos.z - d2.body.pos.z)),
    );
    expect(nearest).toBeLessThan(20);
  });
  it('keeps each Creature as far from the chimneys as its Facts say, even after a long time', () => {
    const d = go('vents');
    wait(d, 90);
    const far = (id: string) =>
      d.agents
        .filter((a) => a.creature === id)
        .map((a) =>
          Math.min(...d.env.vents!.map((v) => Math.hypot(v.pos.x - a.pos.x, v.pos.z - a.pos.z) - v.radius)),
        );
    // "Look at the sides of the chimneys."
    expect(Math.max(...far('vent-shrimp'))).toBeLessThan(5);
    for (const id of ['vent-crab', 'vent-mussel', 'vent-snail', 'vent-eelpout'])
      expect(Math.max(...far(id)), id).toBeLessThan(15);
    // "A wide ring around a black smoker, about 15 to 60 metres from it."
    expect(Math.min(...far('vent-anemone'))).toBeGreaterThanOrEqual(15);
    expect(Math.max(...far('vent-anemone'))).toBeLessThan(60);
  });
  it('tells the Captain once when the Player comes close to a chimney', () => {
    const d = go('vents');
    expect(wait(d, 1).some((e) => e.type === 'landmark')).toBe(false);
    const v = d.env.vents![0];
    d.body.pos = { x: v.pos.x, y: v.pos.y + 4, z: v.pos.z + 12 };
    expect(wait(d, 3).filter((e) => e.type === 'landmark')).toHaveLength(1);
  });
  it('does not let the Submarine through a chimney', () => {
    const d = go('vents');
    const v = d.env.vents![0];
    d.body.pos = { x: v.pos.x + 0.3, y: v.pos.y + v.height / 3, z: v.pos.z + 9 };
    let nearest = 99;
    for (let t = 0; t < 12; t += 0.05) {
      d.step(0.05, { ...noInput(), forward: 1 });
      if (d.body.pos.y < v.pos.y + v.height)
        nearest = Math.min(nearest, Math.hypot(d.body.pos.x - v.pos.x, d.body.pos.z - v.pos.z));
    }
    // It reaches the chimney, and its hull of 2.6 metres stops there.
    expect(nearest).toBeLessThan(6);
    expect(nearest).toBeGreaterThan(2.6);
  });
  it('lets the guided autopilot find all six Creatures between the chimneys', () => {
    const d = go('vents');
    d.autopilot = true;
    const all = names('vents');
    for (let t = 0; t < 900 && !all.every((c) => d.scannedNow.includes(c)); t += 0.05)
      d.step(0.05, noInput());
    expect(all.filter((c) => !d.scannedNow.includes(c))).toEqual([]);
  });
  it('saves the chimney with the Dive Site, so that it works offline', () => {
    expect(modelsFor(go('vents'))).toContain('vent-chimney');
  });
});

describe('F27: Prehistoric Dive', () => {
  const sea = site('cretaceous');
  it('has the four Creatures that the product document names', () => {
    expect(names('cretaceous')).toEqual(
      expect.arrayContaining(['ammonite', 'archelon', 'elasmosaur', 'mosasaur']),
    );
  });
  it('lets the guided autopilot find all four', () => {
    const d = go('cretaceous', 200);
    d.autopilot = true;
    const all = names('cretaceous');
    for (let t = 0; t < 900 && !all.every((c) => d.scannedNow.includes(c)); t += 0.05)
      d.step(0.05, noInput());
    expect(all.filter((c) => !d.scannedNow.includes(c))).toEqual([]);
  });
  it('is labelled as a reconstruction, and is the only one', () => {
    expect(SITES.filter((s) => s.reconstruction).map((s) => s.id)).toEqual(['cretaceous']);
  });
  it('says on arrival that marine reptiles were not dinosaurs', () => {
    const f = sea.facts!.find((x) => x.when === 'arrive')!;
    expect(f.text.easy).toContain('dinosaurs, but they are not');
    expect(f.text.full).toContain('not dinosaurs');
  });
  it('holds only animals that were alive at the same time, each with a source', () => {
    for (const c of creaturesAt('cretaceous')) {
      const [first, last] = c.lived!.ago;
      expect(first, c.id).toBeGreaterThanOrEqual(sea.ago!);
      expect(last, c.id).toBeLessThanOrEqual(sea.ago!);
      expect(SOURCES[c.lived!.source], c.id).toBeDefined();
      expect(c.status.code, c.id).toBe('EX');
    }
    // Nothing alive today, and no plants or corals from a later time, grows on its seabed.
    expect(floraModels(sea)).toEqual(['inoceramid']);
    // Its Supporting Life has rules of its own, in supporting-life.test.ts.
    const life = new Set([...animalsAt('cretaceous'), ...thingsAt('cretaceous')].map((l) => l.id));
    expect(
      modelsFor(go('cretaceous'))
        .filter((id) => !life.has(id) && !LATER.has(id))
        .sort(),
    ).toEqual(['ammonite', 'archelon', 'boat', 'elasmosaur', 'inoceramid', 'mosasaur', 'submarine'].sort());
    expect(new Set(CREATURES.filter((c) => c.lived).map((c) => c.site))).toEqual(new Set(['cretaceous']));
  });
  it('shows an elasmosaur whose neck is longer than the rest of it, as its clue says', async () => {
    await MeshoptDecoder.ready;
    const io = new NodeIO()
      .registerExtensions(ALL_EXTENSIONS)
      .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
    const model = await io.read('public/models/elasmosaur.lod0.glb');
    // The model is one unit long and faces -z. The neck ends where the body becomes wide.
    const wide = Array.from({ length: 50 }, () => [9, -9]);
    for (const node of model.getRoot().listNodes())
      for (const part of node.getMesh()?.listPrimitives() ?? []) {
        const at = part.getAttribute('POSITION')!;
        const m = node.getWorldMatrix();
        const v = [0, 0, 0];
        for (let i = 0; i < at.getCount(); i++) {
          at.getElement(i, v);
          const x = m[0] * v[0] + m[12];
          const slice = wide[Math.min(49, Math.max(0, Math.floor((m[10] * v[2] + m[14] + 0.5) * 50)))];
          slice[0] = Math.min(slice[0], x);
          slice[1] = Math.max(slice[1], x);
        }
      }
    const neck = wide.findIndex(([a, b]) => b - a > 0.09) / 50;
    expect(neck).toBeGreaterThan(0.5);
    expect(neck).toBeLessThan(0.75);
  });
});
