import { clamp, ease, forwardOf, pitchTo, v3, wrapAngle, yawTo, type Vec3 } from './math';

export interface SwimInput {
  /** -1 to 1 */
  forward: number;
  strafe: number;
  rise: number;
  /** Radians turned since the last step. */
  yaw: number;
  pitch: number;
}
export const noInput = (): SwimInput => ({ forward: 0, strafe: 0, rise: 0, yaw: 0, pitch: 0 });

export interface Body {
  pos: Vec3;
  vel: Vec3;
  yaw: number;
  pitch: number;
  /** Seconds since the Player last looked up or down. */
  sinceLook: number;
}
export const makeBody = (pos: Vec3 = v3(0, -4, 0), yaw = 0): Body => ({
  pos: { ...pos },
  vel: v3(),
  yaw,
  pitch: 0,
  sinceLook: 99,
});

export interface Handling {
  speed: number;
  accel: number;
  drag: number;
  maxPitch: number;
  /** Looking up or down does not steer up or down, as when only the breath does that. */
  level?: boolean;
}
export const HANDLING = {
  scuba: { speed: 2.6, accel: 3.2, drag: 2.2, maxPitch: 1.25 },
  scooter: { speed: 6.2, accel: 2.4, drag: 1.6, maxPitch: 1.1 },
  snorkel: { speed: 2.2, accel: 3, drag: 2.4, maxPitch: 1.3 },
  submarine: { speed: 9, accel: 1.1, drag: 0.9, maxPitch: 0.75 },
  robot: { speed: 3, accel: 3, drag: 2.4, maxPitch: 1 },
} satisfies Record<string, Handling>;

const LEVEL_DELAY = 1.4;

/** Moves a body. There is no roll at all, so the horizon can never tilt. */
export function swim(b: Body, input: SwimInput, h: Handling, dt: number, comfort = 1) {
  b.yaw = wrapAngle(b.yaw + input.yaw);
  if (Math.abs(input.pitch) > 1e-5) {
    b.pitch = clamp(b.pitch + input.pitch, -h.maxPitch, h.maxPitch);
    b.sinceLook = 0;
  } else {
    b.sinceLook += dt;
    if (b.sinceLook > LEVEL_DELAY) b.pitch = ease(b.pitch, 0, 0.9 * comfort, dt);
  }
  const f = forwardOf(b.yaw, h.level ? 0 : b.pitch);
  const right = { x: Math.cos(b.yaw), z: -Math.sin(b.yaw) };
  let wx = f.x * input.forward + right.x * input.strafe;
  let wy = f.y * input.forward + input.rise;
  let wz = f.z * input.forward + right.z * input.strafe;
  const len = Math.hypot(wx, wy, wz);
  if (len > 1) {
    wx /= len;
    wy /= len;
    wz /= len;
  }
  const rate = len > 0.01 ? h.accel : h.drag;
  b.vel.x = ease(b.vel.x, wx * h.speed, rate, dt);
  b.vel.y = ease(b.vel.y, wy * h.speed, rate, dt);
  b.vel.z = ease(b.vel.z, wz * h.speed, rate, dt);
  b.pos.x += b.vel.x * dt;
  b.pos.y += b.vel.y * dt;
  b.pos.z += b.vel.z * dt;
}

/** Input that steers towards a point. Used by "swim to where I tap", the autopilot and the Gentle Return. */
export function steerTo(b: Body, target: Vec3, stopAt: number, dt: number, turnRate = 1.6): SwimInput | null {
  const d = Math.hypot(target.x - b.pos.x, target.y - b.pos.y, target.z - b.pos.z);
  if (d <= stopAt) return null;
  const flat = Math.hypot(target.x - b.pos.x, target.z - b.pos.z);
  const dyaw = flat > 0.5 ? wrapAngle(yawTo(b.pos, target) - b.yaw) : 0;
  const wantPitch = clamp(pitchTo(b.pos, target), -0.7, 0.7);
  const yaw = clamp(dyaw, -turnRate * dt, turnRate * dt);
  const pitch = clamp(wantPitch - b.pitch, -turnRate * 0.6 * dt, turnRate * 0.6 * dt);
  const facing = Math.max(0, Math.cos(dyaw));
  const near = clamp((d - stopAt) / 3, 0.25, 1);
  const steep = clamp((target.y - b.pos.y) / Math.max(flat, 1), -1, 1);
  return { forward: facing * near, strafe: 0, rise: Math.abs(steep) > 0.6 ? steep * near : 0, yaw, pitch };
}
