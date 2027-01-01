import * as THREE from 'three';
import type { Level3d } from './quality';

/** Where the viewer floats, and which way they started facing. */
export interface Spot {
  x: number;
  z: number;
  turn: number;
}
/** The lowest frame rate that is comfortable in a headset. Below this, many people feel sick. */
export const COMFORT_RATE = 72;
/** How sharp the picture starts. A slower device starts softer, so that it is smooth from the first moment. */
export const SHARPNESS: Record<Level3d, number> = { low: 0.75, medium: 0.9, high: 1 };

/** The slowest rate that is still comfortable, which leaves the most time to draw each frame. */
export const chooseRate = (rates?: ArrayLike<number> | null) =>
  Array.from(rates ?? [])
    .filter((r) => r >= COMFORT_RATE)
    .sort((a, b) => a - b)[0] ?? COMFORT_RATE;

/**
 * Keeps a headset smooth. When frames come too slowly it asks for less detail, one step at a time.
 * It never asks for more again, because a picture that keeps changing is uncomfortable too.
 */
export class Pace {
  /** 1 is full sharpness. */
  level = 1;
  private seconds = 0;
  private frames = 0;
  constructor(public rate = COMFORT_RATE) {}
  frame(dt: number) {
    // The first frame, and any after a pause, say nothing about speed.
    if (dt <= 0 || dt > 0.5) return this.level;
    this.seconds += dt;
    this.frames++;
    if (this.seconds >= 1) {
      if (this.frames / this.seconds < this.rate * 0.92) this.level = Math.max(0.5, this.level - 0.125);
      this.seconds = this.frames = 0;
    }
    return this.level;
  }
  /** With little left to give, distant extras in a shoal go too. */
  get fewer() {
    return this.level < 0.7;
  }
}

/** Turns the viewer without moving their head: `head` is how far they lean from the middle of their space. */
export function turned(s: Spot, by: number, head: { x: number; z: number }): Spot {
  const at = (a: number) => ({
    x: Math.cos(a) * head.x + Math.sin(a) * head.z,
    z: -Math.sin(a) * head.x + Math.cos(a) * head.z,
  });
  const a = at(s.turn);
  const b = at(s.turn + by);
  return { x: s.x + a.x - b.x, z: s.z + a.z - b.z, turn: s.turn + by };
}

/** A stick that turns in single steps. It has to come back to the middle before it counts again. */
export class Step {
  private ready = true;
  read(x: number): -1 | 0 | 1 {
    if (Math.abs(x) < 0.3) this.ready = true;
    if (!this.ready || Math.abs(x) < 0.7) return 0;
    this.ready = false;
    return x > 0 ? 1 : -1;
  }
}

/** A dark cover over the eyes. A hop or a turn happens behind it, so the eyes never see the world slide. */
export function makeBlink() {
  const m = new THREE.Mesh(
    new THREE.SphereGeometry(0.4, 16, 12),
    new THREE.MeshBasicMaterial({
      color: '#02141c',
      side: THREE.BackSide,
      transparent: true,
      opacity: 0,
      depthTest: false,
      depthWrite: false,
      fog: false,
    }),
  );
  m.renderOrder = 9999;
  m.frustumCulled = false;
  m.visible = false;
  return m;
}
