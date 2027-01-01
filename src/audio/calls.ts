import soundsJson from '../../content/sounds.json';
import type { Dive } from '../game/dive';
import { notify } from '../game/store';
import { dist, wrapAngle, yawTo } from '../sim/math';
import { playRecording } from './sound';

/** Animals whose recording was made in air. They are only heard from an animal at the surface or out of the water. */
const IN_AIR = new Set([
  'adelie-penguin',
  'emperor-penguin',
  'african-penguin',
  'atlantic-puffin',
  'grey-seal',
  'california-sea-lion',
  'giant-otter',
]);
const FAR = 70;
const next = new WeakMap<Dive, number>();
const told = new WeakMap<Dive, Set<string>>();

/** The nearest animal that can be heard now, and the recordings of its kind. */
export function caller(d: Dive) {
  const b = d.active.pos;
  let best: { id: string; far: number; yaw: number } | null = null;
  for (const a of d.agents) {
    if (!soundsJson.some((s) => s.creature === a.creature)) continue;
    if (IN_AIR.has(a.creature) && a.pos.y < -0.6) continue;
    const far = dist(a.pos, b);
    if (far < FAR && (!best || far < best.far)) best = { id: a.creature, far, yaw: yawTo(b, a.pos) };
  }
  return best;
}
/** Plays a real recording when an animal that has one is near, softer with distance and from its direction. */
export function animalCalls(d: Dive) {
  if (d.quest || d.seconds < (next.get(d) ?? 9)) return;
  const c = caller(d);
  next.set(d, d.seconds + (c ? 34 : 4));
  if (!c) return;
  const list = soundsJson.filter((s) => s.creature === c.id);
  const pick = list[Math.floor(d.seconds) % list.length];
  void playRecording(pick.file, {
    gain: 0.5 * (1 - (0.8 * c.far) / FAR),
    pan: -Math.sin(wrapAngle(c.yaw - d.active.yaw)) * 0.8,
  });
  // The words say it too, so nothing depends on hearing. An animal that is not in the Logbook keeps its secret.
  const seen = told.get(d) ?? new Set();
  told.set(d, seen);
  if (!seen.has(c.id)) {
    seen.add(c.id);
    notify('sound', c.id);
  }
}
