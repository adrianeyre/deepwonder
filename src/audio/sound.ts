import { useGame } from '../game/store';
import type { Way } from '../game/store';

type Bus = 'speech' | 'music' | 'effects' | 'recordings';
let ctx: AudioContext | null = null;
const buses = new Map<Bus, GainNode>();
let limiter: DynamicsCompressorNode | null = null;
let quietFilter: BiquadFilterNode | null = null;

/** Browsers only allow sound after a press, so this returns null until then. */
export function context() {
  if (ctx) return ctx;
  if (typeof AudioContext === 'undefined' || !navigator.userActivation?.hasBeenActive) return null;
  ctx = new AudioContext();
  limiter = ctx.createDynamicsCompressor();
  limiter.threshold.value = -14;
  limiter.ratio.value = 8;
  limiter.connect(ctx.destination);
  quietFilter = ctx.createBiquadFilter();
  quietFilter.type = 'lowpass';
  quietFilter.connect(limiter);
  for (const b of ['speech', 'music', 'effects', 'recordings'] as const) {
    const g = ctx.createGain();
    // Real recordings are never filtered: a dolphin's whistle would be lost, and it is what there is to learn.
    g.connect(b === 'speech' || b === 'recordings' ? limiter : quietFilter);
    buses.set(b, g);
  }
  volumes(true);
  return ctx;
}
export const bus = (b: Bus) => {
  context();
  return buses.get(b)!;
};
function volumes(now = false) {
  if (!ctx) return;
  const s = useGame.getState().settings;
  const t = ctx.currentTime;
  // The first sound must already have the right volume. Later changes are gradual.
  const to = (p: AudioParam, v: number, time: number) =>
    now ? p.setValueAtTime(v, t) : p.setTargetAtTime(v, t, time);
  // Quiet mode lowers everything but speech, softens it and removes sudden starts.
  const k = s.quiet ? 0.35 : 1;
  to(buses.get('speech')!.gain, s.speech, 0.05);
  to(buses.get('music')!.gain, s.music * 0.5 * k, 0.2);
  to(buses.get('effects')!.gain, s.effects * k, 0.1);
  to(buses.get('recordings')!.gain, s.effects * k, 0.1);
  to(quietFilter!.frequency, s.quiet ? 1400 : 20000, 0.2);
}
/** How long a sound takes to reach its full volume. In quiet mode nothing starts suddenly. */
export const attack = (seconds: number, quiet = useGame.getState().settings.quiet) =>
  quiet ? Math.max(0.15, seconds * 2) : seconds;
useGame.subscribe((s, p) => {
  if (s.settings !== p.settings) volumes();
});

function noise(c: AudioContext, seconds: number, brown: boolean) {
  const b = c.createBuffer(1, c.sampleRate * seconds, c.sampleRate);
  const d = b.getChannelData(0);
  let last = 0;
  for (let i = 0; i < d.length; i++) {
    const w = Math.random() * 2 - 1;
    last = brown ? (last + 0.02 * w) / 1.02 : w;
    d[i] = brown ? last * 3.2 : w * 0.4;
  }
  // Joins the end to the start so that the loop has no click.
  const n = Math.min(4000, d.length >> 2);
  for (let i = 0; i < n; i++) d[i] = d[i] * (i / n) + d[d.length - n + i] * (1 - i / n);
  return b;
}
let brown: AudioBuffer | null = null;
let white: AudioBuffer | null = null;

interface Ambience {
  stop(): void;
}
let ambience: Ambience | null = null;

/** Soft tones for the Boat and each kind of place. They are music, and are never presented as animal sounds. */
const CHORDS: Record<string, number[]> = {
  boat: [196, 246.9, 293.7, 392],
  reef: [220, 277.2, 329.6, 440],
  ice: [174.6, 220, 261.6, 349.2],
  deep: [98, 130.8, 146.8, 196],
  vent: [82.4, 123.5, 164.8, 185],
  kelp: [164.8, 207.7, 246.9, 311.1],
  shore: [207.7, 261.6, 311.1, 415.3],
  open: [146.8, 185, 220, 293.7],
  mangrove: [185, 233.1, 277.2, 370],
  forest: [164.8, 196, 246.9, 329.6],
  lake: [155.6, 196, 233.1, 311.1],
  cave: [138.6, 174.6, 207.7, 277.2],
};
/** Water, weather and music for a place. `rough` is 0 in calm weather and 1 in a storm. */
export function startAmbience(place: string, way: Way | null, rough = 0) {
  stopAmbience();
  const c = context();
  if (!c) return;
  brown ??= noise(c, 6, true);
  white ??= noise(c, 3, false);
  const out = c.createGain();
  out.gain.value = 0;
  out.gain.setTargetAtTime(1, c.currentTime, 1.2);
  out.connect(bus('effects'));
  const music = c.createGain();
  music.connect(bus('music'));
  const nodes: (AudioScheduledSourceNode | AudioNode)[] = [];
  const loop = (b: AudioBuffer, type: BiquadFilterType, f: number, gain: number, lfo = 0, depth = 0) => {
    const s = c.createBufferSource();
    s.buffer = b;
    s.loop = true;
    const fl = c.createBiquadFilter();
    fl.type = type;
    fl.frequency.value = f;
    const g = c.createGain();
    g.gain.value = gain;
    if (lfo) {
      const o = c.createOscillator();
      o.frequency.value = lfo;
      const og = c.createGain();
      og.gain.value = depth;
      o.connect(og).connect(g.gain);
      o.start();
      nodes.push(o);
    }
    s.connect(fl).connect(g).connect(out);
    s.start(0, Math.random() * 2);
    nodes.push(s);
  };
  if (!way) {
    loop(white, 'lowpass', 700, 0.12, 0.13, 0.08);
    loop(brown, 'lowpass', 260, 0.5, 0.09, 0.2);
  } else {
    loop(brown, 'lowpass', place === 'deep' || place === 'vent' ? 130 : 380, 0.55, 0.07, 0.15);
    if (place === 'shore' || way === 'snorkel' || rough)
      loop(white, 'lowpass', 600 + 300 * rough, 0.08 + 0.08 * rough, 0.16, 0.06);
    if (place === 'vent') loop(brown, 'bandpass', 90, 0.9, 0.3, 0.2);
    if (way === 'submarine' || way === 'expedition')
      for (const [f, g] of [
        [58, 0.05],
        [87, 0.028],
        [116.5, 0.014],
      ]) {
        const o = c.createOscillator();
        o.type = 'triangle';
        o.frequency.value = f;
        const og = c.createGain();
        og.gain.value = g;
        o.connect(og).connect(out);
        o.start();
        nodes.push(o);
      }
  }
  const chord = CHORDS[way ? place : 'boat'] ?? CHORDS.open;
  let stopped = false;
  const later = new Set<ReturnType<typeof setTimeout>>();
  const wait = (ms: number, f: () => void) => {
    const id = setTimeout(() => {
      later.delete(id);
      if (!stopped) f();
    }, ms);
    later.add(id);
  };
  const note = () => {
    if (c.state === 'running') {
      const f = chord[Math.floor(Math.random() * chord.length)] * (Math.random() < 0.25 ? 2 : 1);
      const t = c.currentTime;
      for (const [k, v] of [
        [1, 0.09],
        [2.001, 0.022],
        [0.5, 0.04],
      ]) {
        const o = c.createOscillator();
        o.frequency.value = f * k;
        const g = c.createGain();
        g.gain.setValueAtTime(0, t);
        g.gain.linearRampToValueAtTime(v, t + 1.6);
        g.gain.setTargetAtTime(0, t + 2.4, 1.5);
        o.connect(g).connect(music);
        o.start(t);
        o.stop(t + 11);
      }
    }
    wait(2600 + Math.random() * 3200, note);
  };
  wait(1500, note);
  if (way === 'scuba') {
    const breath = () => {
      if (c.state === 'running') {
        burst(1900, 0.045, 1.5, 'bandpass', out);
        wait(2100, () => bubbles(out));
      }
      wait(5600, breath);
    };
    wait(800, breath);
  }
  ambience = {
    stop() {
      stopped = true;
      for (const id of later) clearTimeout(id);
      out.gain.setTargetAtTime(0, c.currentTime, 0.4);
      music.gain.setTargetAtTime(0, c.currentTime, 0.6);
      setTimeout(() => {
        for (const n of nodes) if ('stop' in n) n.stop();
        out.disconnect();
        music.disconnect();
      }, 2500);
    },
  };
}
export function stopAmbience() {
  ambience?.stop();
  ambience = null;
}

function burst(f: number, gain: number, seconds: number, type: BiquadFilterType, to: AudioNode) {
  const c = ctx!;
  white ??= noise(c, 3, false);
  const s = c.createBufferSource();
  s.buffer = white;
  const fl = c.createBiquadFilter();
  fl.type = type;
  fl.frequency.value = f;
  const g = c.createGain();
  const t = c.currentTime;
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(gain, t + seconds * 0.4);
  g.gain.linearRampToValueAtTime(0, t + seconds);
  s.connect(fl).connect(g).connect(to);
  s.start(t, Math.random());
  s.stop(t + seconds + 0.1);
}
function bubbles(to: AudioNode) {
  const c = ctx!;
  // Bubbles are many tiny sudden sounds. They only decorate, so quiet mode leaves them out.
  if (useGame.getState().settings.quiet) return;
  for (let i = 0; i < 14; i++) {
    const t = c.currentTime + i * 0.09 + Math.random() * 0.06;
    const o = c.createOscillator();
    const f = 260 + Math.random() * 420;
    o.frequency.setValueAtTime(f, t);
    o.frequency.exponentialRampToValueAtTime(f * 1.9, t + 0.08);
    const g = c.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.035, t + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0006, t + 0.1);
    o.connect(g).connect(to);
    o.start(t);
    o.stop(t + 0.12);
  }
}

/** Interface sounds, all gentle: each one fades in, and none is loud. */
const TUNES: Record<string, [number[], number, OscillatorType, number]> = {
  tap: [[520], 0.05, 'sine', 0.05],
  sonar: [[880], 1.5, 'sine', 0.13],
  call: [[540], 0.28, 'triangle', 0.1],
  echo: [[1320], 0.5, 'sine', 0.05],
  scan: [[523, 659, 784], 0.16, 'sine', 0.11],
  reward: [[392, 523, 659, 784], 0.2, 'triangle', 0.1],
  right: [[587, 784], 0.15, 'sine', 0.1],
  hint: [[392, 349], 0.2, 'sine', 0.07],
  photo: [[1100, 700], 0.04, 'triangle', 0.08],
  notice: [[440, 554], 0.22, 'sine', 0.09],
  collect: [[330, 494], 0.12, 'triangle', 0.09],
};
export function play(name: keyof typeof TUNES | (string & {}), pan = 0, pitch = 1) {
  const c = context();
  const tune = TUNES[name];
  if (!c || !tune || c.state !== 'running') return;
  const [notes, len, type, vol] = tune;
  notes.forEach((f, i) => {
    const t = c.currentTime + i * len * 0.8;
    const o = c.createOscillator();
    o.type = type;
    o.frequency.value = f * pitch;
    const g = c.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol, t + attack(Math.min(0.03, len / 3)));
    g.gain.exponentialRampToValueAtTime(0.0005, t + len + 0.25);
    const p = c.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, pan));
    o.connect(g).connect(p).connect(bus('effects'));
    o.start(t);
    o.stop(t + len + 0.3);
  });
}

const recordings = new Map<string, Promise<AudioBuffer | null>>();
/** A real recording from public/sounds. */
export function recording(file: string) {
  let p = recordings.get(file);
  if (!p) {
    p = fetch(`${import.meta.env.BASE_URL}sounds/${file}`)
      .then(async (r) => (r.ok && context() ? await context()!.decodeAudioData(await r.arrayBuffer()) : null))
      .catch(() => null);
    recordings.set(file, p);
  }
  return p;
}
export async function playRecording(file: string, { gain = 0.7, pan = 0, rate = 1 } = {}) {
  const b = await recording(file);
  const c = context();
  if (!b || !c) return null;
  const s = c.createBufferSource();
  s.buffer = b;
  s.playbackRate.value = rate;
  const g = c.createGain();
  g.gain.setValueAtTime(0, c.currentTime);
  g.gain.linearRampToValueAtTime(gain, c.currentTime + attack(0.25));
  const p = c.createStereoPanner();
  p.pan.value = pan;
  s.connect(g).connect(p).connect(bus('recordings'));
  s.start();
  return s;
}
if (typeof document !== 'undefined') {
  const wake = () => {
    const c = context();
    if (c?.state === 'suspended') void c.resume();
  };
  document.addEventListener('pointerup', wake);
  document.addEventListener('keydown', wake);
  document.addEventListener('visibilitychange', () => {
    if (!ctx) return;
    void (document.hidden ? ctx.suspend() : ctx.resume());
  });
}
