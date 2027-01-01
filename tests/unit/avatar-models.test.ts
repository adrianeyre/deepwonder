import { existsSync, readFileSync } from 'node:fs';
import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { AvatarLook, EARNED, FREE } from '../../src/game/avatar';
import { barOf, bend, bonesFor, dress, hinge, snorkelPath } from '../../src/world/avatar/body';
import type { Piece } from '../../src/world/avatar/pieces';
import { filesFor, outfit } from '../../src/world/avatar/outfit';
import rig from '../../src/world/avatar/rig.json';

/** F43: the models that an Avatar is built from. */
const look = (x: object = {}) => AvatarLook.parse(x);
const names = (l: AvatarLook, wear: 'boat' | 'dive', view?: 'all' | 'arms' | 'legs') =>
  outfit(l, wear, view).map((i) => i.name);
const worn = ['suit', 'mask', 'fins', 'gloves', 'tank', 'torch', 'hat', 'jacket'] as const;

/** One look for every single choice. */
const each = [
  ...(['body', 'face', 'skin', 'hair', 'hairColour', 'hearing', 'arm', 'leg', 'chair'] as const).flatMap(
    (k) => FREE[k].map((id) => look({ [k]: id })),
  ),
  ...(['cover', 'glasses'] as const).flatMap((k) => FREE[k].map((id) => look({ [k]: { id } }))),
  ...worn.flatMap((k) => EARNED[k].map((i) => look({ [k]: { id: i.id } }))),
  look({ cochlear: true }),
];

describe('Avatar models', () => {
  it('has a file for every choice, at every detail level', () => {
    const files = new Set(each.flatMap((l) => filesFor(l, [0, 1, 2])));
    expect([...files].filter((f) => !existsSync(`public/${f}`))).toEqual([]);
  });

  it('fits a jacket, a Badge patch and aids round a hijab', () => {
    const l = look({ cover: { id: 'hijab' }, hearing: 'behind', cochlear: true });
    const of = (x: AvatarLook, wear: 'boat' | 'dive', name: string) =>
      outfit(x, wear).find((i) => i.name === name);
    expect(of(l, 'boat', 'jacket-wind')?.collarless).toBe(true);
    expect(of(l, 'boat', 'skin-head')?.flat).toBe(true);
    expect(of(l, 'boat', 'hearing-behind')?.over).toBe(true);
    expect(of(l, 'boat', 'cochlear')?.over).toBe(true);
    // A hat goes over the coil of the implant, but comes off for a Dive.
    const hat = look({ ...l, hat: { id: 'cap' } });
    expect(of(hat, 'boat', 'cochlear')?.over).toBe(false);
    expect(of(hat, 'dive', 'cochlear')?.over).toBe(true);
    expect(of(look(), 'boat', 'jacket-wind')?.collarless).toBe(false);
  });

  it('shows a patch only when a Badge is chosen', () => {
    const tri = (slot: string, material: string, x: number): Piece => ({
      slot,
      material,
      position: new Float32Array([x, 1, 0, x + 0.01, 1, 0, x, 1.01, 0]),
      normal: new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1]),
      joints: new Uint16Array(12),
      weights: new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]),
      uv: null,
      index: new Uint32Array([0, 1, 2]),
      morphs: {},
    });
    // The stitched edge comes first in the file, and another trim is far from the patch.
    const pieces = [tri('trim', 'cloth', 0.06), tri('trim', 'cloth', 0.3), tri('fixed', 'patch', 0.06)];
    const made = (l: AvatarLook) =>
      dress(l, 'boat', [{ item: outfit(l, 'boat').find((i) => i.name === 'jacket-wind')!, pieces }]);
    const kept = (l: AvatarLook) => {
      const more = made(l).solid!.getAttribute('aMore');
      return Array.from({ length: more.count }, (_, i) => more.getY(i) > 0);
    };
    expect(made(look()).patch).toBeUndefined();
    expect(kept(look())).toEqual([false, false, false, true, true, true]);
    const badge = look({ patch: 'first-scan' });
    expect(made(badge).patch).toBeDefined();
    expect(kept(badge)).toEqual([true, true, true, true, true, true]);
  });

  it('bends the rim of a socket with the thigh, and keeps the rest on the shin', () => {
    const [thigh, calf, foot] = ['thigh_r', 'calf_r', 'foot_r'].map((b) => rig.bones.indexOf(b));
    const [a, b] = [rig.joints[0][calf], rig.joints[0][foot]];
    const along = (t: number) => a.map((v, k) => v + (b[k] - v) * t);
    const p = new Float32Array([...along(-0.17), ...along(0.4)]);
    const on = {
      joints: new Uint16Array([calf, 0, 0, 0, calf, 0, 0, 0]),
      weights: new Float32Array([1, 0, 0, 0, 1, 0, 0, 0]),
    };
    const { joints, weights } = hinge(on, p, 0, 'leg');
    expect([joints[1], weights[0], weights[1]]).toEqual([thigh, 0, 1]);
    expect([joints[4], weights[4]]).toEqual([calf, 1]);
  });

  it('uses one skeleton for every part', () => {
    const files = new Set(each.flatMap((l) => filesFor(l, [2])).filter((f) => f.endsWith('.glb')));
    for (const f of files) {
      const b = readFileSync(`public/${f}`);
      const json = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()) as {
        meshes: { primitives: { attributes: Record<string, number> }[] }[];
      };
      for (const p of json.meshes.flatMap((m) => m.primitives))
        expect(p.attributes, f).toMatchObject({
          JOINTS_0: expect.any(Number),
          WEIGHTS_0: expect.any(Number),
        });
    }
    expect(rig.parents).toHaveLength(rig.bones.length);
  });

  it('changes into dive gear and back', () => {
    const l = look({ hat: { id: 'cap' }, glasses: { id: 'round' } });
    expect(names(l, 'dive')).toEqual(expect.arrayContaining(['suit-full', 'mask-two', 'tank-single']));
    expect(names(l, 'dive')).not.toEqual(expect.arrayContaining(['jacket-wind']));
    expect(names(l, 'boat')).toEqual(expect.arrayContaining(['jacket-wind', 'hat-cap', 'glasses-round']));
    expect(names(l, 'boat')).not.toEqual(expect.arrayContaining(['suit-full']));
  });

  it('leaves the tank behind for a Snorkel, and the torch while the scooter is held', () => {
    const gear = (without: ('tank' | 'torch')[], view: 'all' | 'arms' = 'all') =>
      outfit(look({}), 'dive', view, without).map((i) => i.name.split('-')[0]);
    expect(gear([])).toEqual(expect.arrayContaining(['tank', 'torch', 'mask']));
    expect(gear(['tank'])).not.toContain('tank');
    expect(gear(['tank'])).toContain('torch');
    expect(gear(['torch'])).not.toContain('torch');
    expect(gear(['torch'], 'arms')).not.toContain('torch');
  });

  it.each(['medium', 'slim', 'broad', 'tall'] as const)(
    'holds the scooter by both grips, and breathes through a snorkel, with a %s body',
    (body) => {
      const l = look({ body });
      const s = bonesFor(l);
      const hand = (side: string) =>
        new Vector3().setFromMatrixPosition(s.getBoneByName(`middle_01_${side}`)!.matrixWorld);
      const head = () => new Vector3().setFromMatrixPosition(s.getBoneByName('head')!.matrixWorld);
      for (const view of ['all', 'arms'] as const) {
        bend(s, l, 'dive', 'swim', view, 0, 1, true);
        const bar = barOf(s, l, new Vector3());
        expect(bar.x, 'in the middle').toBeCloseTo(0, 3);
        // The grips are 0.17 to 0.28 m from the middle of the scooter.
        for (const side of ['l', 'r']) {
          expect(Math.abs(hand(side).x), view).toBeGreaterThan(0.17);
          expect(Math.abs(hand(side).x), view).toBeLessThan(0.28);
          expect(hand(side).y, view).toBeCloseTo(bar.y, 3);
        }
        // Ahead of a swimmer is past the top of the head. In first person it is in front of the chest.
        if (view === 'all') expect(bar.y).toBeGreaterThan(head().y + 0.15);
        else expect(bar.z).toBeGreaterThan(0.25);
      }
      const tube = snorkelPath(l);
      expect(tube.at(-1)!.y, 'the end is above the head').toBeGreaterThan(0.3);
    },
  );

  it('holds the scooter with one hand when the other arm is made for swimming', () => {
    const l = look({ arm: 'swim' });
    const s = bonesFor(l);
    bend(s, l, 'dive', 'swim', 'all', 0, 1, true);
    expect(barOf(s, l, new Vector3()).x).toBe(0);
  });

  it('wears several aids at once', () => {
    const l = look({
      glasses: { id: 'round' },
      hearing: 'behind',
      cochlear: true,
      arm: 'hand',
      leg: 'blade',
      chair: 'active',
    });
    expect(names(l, 'boat')).toEqual(
      expect.arrayContaining([
        'glasses-round',
        'hearing-behind',
        'cochlear',
        'arm-hand',
        'leg-blade',
        'chair-active',
      ]),
    );
    expect(names(l, 'boat')).not.toContain('skin-hand-r');
  });

  it('shows sleeves, gloves and fins in first person, but never a mask or a head', () => {
    expect(names(look(), 'dive', 'arms')).toEqual(expect.arrayContaining(['suit-full', 'gloves-five']));
    expect(names(look(), 'dive', 'legs')).toEqual(expect.arrayContaining(['suit-full', 'fins-paddle']));
    for (const view of ['arms', 'legs'] as const)
      expect(names(look(), 'dive', view).filter((n) => /^(mask|skin-head|hair|tank)/.test(n))).toEqual([]);
  });

  it('never leaves out the clothes', () => {
    for (const l of each) {
      expect(names(l, 'boat').filter((n) => /^(jacket|trousers)/.test(n))).toHaveLength(2);
      expect(names(l, 'dive').filter((n) => n.startsWith('suit'))).toHaveLength(1);
    }
  });
});
