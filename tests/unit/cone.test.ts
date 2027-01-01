import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { Cone } from '../../src/world/cone';

const STEP = 2;
const camera = (fov = 62, aspect = 1.5) => {
  const c = new THREE.PerspectiveCamera(fov, aspect, 0.08, 700);
  c.position.set(3, -8, 5);
  c.rotation.set(-0.2, 0.7, 0, 'YXZ');
  return c;
};
/** What the graphics card would show of a ball. */
const shown = (c: THREE.PerspectiveCamera, p: THREE.Vector3, r: number) => {
  c.updateMatrixWorld(true);
  c.updateProjectionMatrix();
  const m = new THREE.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse);
  return new THREE.Frustum().setFromProjectionMatrix(m).intersectsSphere(new THREE.Sphere(p, r));
};

describe('which plants are drawn', () => {
  it('never leaves out one that is in view, until it looks again', () => {
    for (const [fov, aspect, zoom] of [
      [62, 1.5, 1],
      [62, 0.5, 1],
      [78, 2.2, 1],
      [62, 1.5, 3],
    ]) {
      const c = camera(fov, aspect);
      c.zoom = zoom;
      const cone = new Cone();
      expect(cone.look(c, STEP)).toBe(true);
      let drawn = 0;
      let all = 0;
      // It turns and moves almost as far as it can without a new look.
      for (const [turn, move] of [
        [0, 0],
        [0.19, 1.9],
        [-0.19, -1.9],
      ]) {
        const d = c.clone();
        d.rotation.y += turn;
        d.position.x += move;
        expect(cone.look(d, STEP)).toBe(false);
        for (let x = -60; x <= 60; x += 5)
          for (let y = -30; y <= 0; y += 6)
            for (let z = -60; z <= 60; z += 5) {
              const p = new THREE.Vector3(x, y, z);
              const seen = cone.sees(x, y, z, 1 + STEP);
              if (shown(d, p, 1)) expect(seen, `${x} ${y} ${z}`).toBe(true);
              all++;
              if (seen) drawn++;
            }
      }
      // At least half of everything is behind the camera or beside it.
      expect(drawn / all).toBeLessThan(aspect > 2 ? 0.6 : 0.5);
    }
  });
  it('looks again after a move, a turn or a zoom, and leaves nothing out in a headset', () => {
    const c = camera();
    const cone = new Cone();
    cone.look(c, STEP);
    expect(cone.look(c, STEP)).toBe(false);
    c.position.x += 2.1;
    expect(cone.look(c, STEP)).toBe(true);
    c.rotation.y += 0.25;
    expect(cone.look(c, STEP)).toBe(true);
    c.zoom = 2;
    expect(cone.look(c, STEP)).toBe(true);
    const behind = c.position.clone().add(new THREE.Vector3(0, 0, 40).applyQuaternion(c.quaternion));
    expect(cone.sees(behind.x, behind.y, behind.z, 3)).toBe(false);
    expect(cone.look(c, STEP, true)).toBe(true);
    expect(cone.sees(behind.x, behind.y, behind.z, 3)).toBe(true);
    cone.reset();
    expect(cone.look(c, STEP, true)).toBe(true);
  });
});
