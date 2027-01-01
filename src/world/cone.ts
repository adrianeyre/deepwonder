import * as THREE from 'three';

/** How far the camera can turn, in radians, before what it may see is worked out again. */
const TURN = 0.2;
const to = new THREE.Vector3();

/**
 * What a camera can see, as a cone that is a little too wide. Plants outside it are not drawn. They would cost as much
 * as the ones in view, because a graphics card works out every corner of a model before it knows that it is off screen.
 */
export class Cone {
  private at = new THREE.Vector3(1e9, 0, 0);
  private way = new THREE.Vector3();
  private half = 0;
  private sin = 0;
  private cos = 1;
  private all = false;

  /** Forgets the last view, so that the next one counts as new. */
  reset() {
    this.at.set(1e9, 0, 0);
  }
  /**
   * Looks again when the camera has moved `step` metres (0 is every time), turned or zoomed since the last time, and says whether it did.
   * `all` turns the cone off. A headset draws two views that turn faster than this can follow.
   */
  look(camera: THREE.Camera, step: number, all = false) {
    const c = camera as THREE.PerspectiveCamera;
    to.set(0, 0, -1).applyQuaternion(c.quaternion);
    // From the middle of the picture to its corner.
    const up = Math.tan((c.getEffectiveFOV() * Math.PI) / 360);
    const half = Math.atan(up * Math.hypot(1, c.aspect));
    const same =
      this.all === all &&
      this.at.distanceToSquared(c.position) < step * step &&
      (all || (to.angleTo(this.way) < TURN && Math.abs(half - this.half) < 0.02));
    if (same) return false;
    this.at.copy(c.position);
    this.way.copy(to);
    this.half = half;
    this.all = all;
    // Wide enough for every view until the next time.
    const wide = half + TURN + 0.03;
    this.sin = Math.sin(wide);
    this.cos = Math.cos(wide);
    return true;
  }
  /** Whether any of a ball may be in view. Its `radius` has to cover how far the camera moves between two looks. */
  sees(x: number, y: number, z: number, radius: number) {
    if (this.all) return true;
    to.set(x, y, z).sub(this.at);
    if (to.lengthSq() < radius * radius) return true;
    const along = to.dot(this.way);
    const aside = Math.sqrt(Math.max(0, to.lengthSq() - along * along));
    return aside * this.cos - along * this.sin < radius;
  }
}
