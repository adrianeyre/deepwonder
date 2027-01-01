export interface Bird {
  x: number;
  y: number;
  z: number;
  yaw: number;
  pitch: number;
  roll: number;
  /** The angle of the wing at the shoulder and of its outer half, in radians above level. */
  arm: number;
  tip: number;
}
/** No gull comes closer than this to the middle of the Boat, which keeps them clear of the mast. */
export const CLEAR = 9;

const part = (i: number, k: number) => {
  const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
  return v - Math.floor(v);
};
/** A wide, wandering loop round the Boat. Every gull has a size, height, speed and direction of its own. */
function place(i: number, t: number): [number, number, number] {
  const way = i % 3 === 2 ? -1 : 1;
  const size = 13 + part(i, 1) * 15;
  const speed = (7 + part(i, 2) * 2) / size;
  const a = part(i, 3) * 6.283 + t * speed * way;
  const r = Math.max(CLEAR, size + Math.sin(t * 0.13 + i * 2.1) * 4 + Math.sin(a * 2 + i) * 2.5);
  const y = 6.5 + part(i, 4) * 6 + Math.sin(t * 0.21 + i * 1.7) * 2 + Math.sin(a * 2 + i * 3) * 0.8;
  return [Math.cos(a) * r, y, Math.sin(a) * r];
}

/** Where one gull is at a time in seconds, which way it leans, and how its wings are held. */
export function flight(i: number, t: number, out: Bird): Bird {
  const d = 0.12;
  const [x0, y0, z0] = place(i, t - d);
  const [x, y, z] = place(i, t);
  const [x1, y1, z1] = place(i, t + d);
  const vx = (x1 - x0) / (2 * d);
  const vy = (y1 - y0) / (2 * d);
  const vz = (z1 - z0) / (2 * d);
  const flat = Math.hypot(vx, vz) || 1;
  const ax = (x1 - 2 * x + x0) / (d * d);
  const az = (z1 - 2 * z + z0) / (d * d);
  // How hard it is turning to its right. A bird leans into a turn, as a bicycle does.
  const right = (ax * -vz + az * vx) / flat;
  out.yaw = Math.atan2(-vx, -vz);
  out.pitch = Math.atan2(vy, flat) * 0.8;
  out.roll = -Math.atan2(right, 9.8);
  // It beats its wings in bursts, and more when it climbs. In between it glides.
  const burst = Math.sin(t * (0.5 + part(i, 5) * 0.3) + i * 2.4) + vy * 0.9;
  const beat = Math.max(0, Math.min(1, burst * 1.6 + 0.2));
  const k = beat * beat * (3 - 2 * beat);
  const phase = t * (15 + part(i, 6) * 2.5) + i;
  out.arm = 0.16 + k * (0.08 + Math.sin(phase) * 0.62);
  out.tip = -0.06 + k * (0.04 + Math.sin(phase - 0.95) * 0.8);
  out.x = x;
  out.y = y + k * Math.sin(phase + Math.PI) * 0.05;
  out.z = z;
  return out;
}
