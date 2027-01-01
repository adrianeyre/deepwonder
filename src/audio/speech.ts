import { create } from 'zustand';
import { original, say, site as siteOf, type Text } from '../content';
import describeJson from '../../content/describe.json';
import { textKey } from '../content/key';
import { animalPack } from '../content/spoken';
import { useGame } from '../game/store';
import { bus, context } from './sound';

export type Cue = keyof typeof describeJson;
interface Line {
  /** What the caption shows. */
  caption: string;
  /** English originals, which name the recordings. More than one is played in order. */
  parts: string[];
  kind: 'captain' | 'read' | 'describe';
}
interface Speech {
  line: Line | null;
  paused: boolean;
  last: Line | null;
  /** The latest description, for screen readers. */
  spoken: string;
}
export const useSpeech = create<Speech>(() => ({ line: null, paused: false, last: null, spoken: '' }));

type Index = Record<string, [number, number, number]>;
const packs = new Map<string, Promise<{ index: Index; data: ArrayBuffer } | null>>();
const KEPT = 40;
const folder = () => {
  const l = useGame.getState().settings.language;
  return `${import.meta.env.BASE_URL}audio/${l}/`;
};
/** Loads the narration of one Dive Site or activity. Missing narration leaves the captions working. */
export function loadPack(name: string) {
  const url = folder() + name;
  let p = packs.get(url);
  if (!p) {
    p = Promise.all([fetch(`${url}.json`), fetch(`${url}.mp3s`)])
      .then(async ([i, d]) =>
        i.ok && d.ok ? { index: (await i.json()) as Index, data: await d.arrayBuffer() } : null,
      )
      .catch(() => {
        packs.delete(url);
        return null;
      });
    packs.set(url, p);
    // Only the latest stay in memory. The largest Cast needs one pack for each Creature, and most are below 1 MB.
    const old = [...packs.keys()].filter((k) => !k.endsWith('/core'));
    for (const k of old.slice(0, -KEPT)) packs.delete(k);
  }
  return p;
}
/** Loads what a Dive can say: about the place, and about each Creature of its Cast. */
export function loadVoices(d: { site: { id: string }; creatures: ReadonlyMap<string, unknown> }) {
  void loadPack(d.site.id);
  for (const id of d.creatures.keys()) void loadPack(animalPack(id));
}
/** Forgets the recordings of the last language, so that the next one is never mixed with it. */
export function changeVoice() {
  for (const url of packs.keys()) if (!url.startsWith(folder())) packs.delete(url);
}
async function clip(text: string): Promise<ArrayBuffer | null> {
  const key = textKey(text);
  for (const p of packs.values()) {
    const pack = await p;
    const e = pack?.index[key];
    if (pack && e) return pack.data.slice(e[0], e[0] + e[1]);
  }
  return null;
}

const queue: Line[] = [];
let source: AudioBufferSourceNode | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;
/** What pausing stopped, and how to go on from the same place. */
let goOn: (() => void) | null = null;
/** Stops what is being said and prepares to go on. It is null while nothing can be paused. */
let holdOn: (() => () => void) | null = null;
let token = 0;

const set = useSpeech.setState;
/** Long enough to read, for when there is no sound to follow. */
const readingTime = (s: string) => 1400 + s.length * 62;

async function next() {
  const line = queue.shift();
  const mine = ++token;
  holdOn = null;
  if (!line) {
    set({ line: null });
    return;
  }
  set({ line, last: line.kind === 'describe' ? useSpeech.getState().last : line });
  const s = useGame.getState().settings;
  const ctx = s.narration || line.kind === 'describe' ? context() : null;
  let played = false;
  if (ctx && ctx.state === 'running' && s.speech > 0) {
    for (const part of line.parts) {
      const data = await clip(part);
      if (mine !== token) return;
      if (!data) continue;
      try {
        const buffer = await ctx.decodeAudioData(data);
        if (mine !== token) return;
        // Paused while the recording was still arriving.
        if (useSpeech.getState().paused) await new Promise<void>((r) => (goOn = r));
        if (mine !== token) return;
        await speak(ctx, buffer);
        played = true;
      } catch {
        // A damaged recording is skipped and the caption stays.
      }
      if (mine !== token) return;
    }
  }
  rest(played ? 350 : readingTime(line.caption), () => mine === token && void next());
}
/** Plays one recording. Only the voice pauses: the sea goes on, and other sounds cannot start the voice again. */
function speak(ctx: AudioContext, buffer: AudioBuffer) {
  return new Promise<void>((done) => {
    const from = (offset: number) => {
      const s = ctx.createBufferSource();
      const began = ctx.currentTime;
      s.buffer = buffer;
      s.connect(bus('speech'));
      s.onended = () => done();
      s.start(0, offset);
      source = s;
      holdOn = () => {
        s.onended = null;
        stopSource();
        const at = Math.min(buffer.duration, offset + ctx.currentTime - began);
        return () => from(at);
      };
    };
    from(0);
  });
}
/** Waits, and can be paused too, so that a caption with no voice stays for as long as it is needed. */
function rest(ms: number, then: () => void) {
  const began = performance.now();
  const wait = () => {
    clearTimeout(timer);
    timer = setTimeout(then, ms);
  };
  holdOn = () => {
    clearTimeout(timer);
    const left = Math.max(0, ms - (performance.now() - began));
    return () => rest(left, then);
  };
  if (useSpeech.getState().paused) goOn = wait;
  else wait();
}
function stopSource() {
  try {
    source?.stop();
  } catch {
    // It had already ended.
  }
  source = null;
}
export function hush() {
  queue.length = 0;
  token++;
  clearTimeout(timer);
  goOn = holdOn = null;
  stopSource();
  set({ line: null, paused: false });
}
function push(line: Line, now: boolean) {
  if (now) {
    hush();
    queue.push(line);
    void next();
    return;
  }
  // The same thing is not said twice in a row, such as when a page is opened again.
  const latest = queue.at(-1) ?? useSpeech.getState().line;
  if (latest?.caption === line.caption) return;
  // Descriptions never talk over the Captain, and old ones are dropped instead of piling up.
  if (line.kind === 'describe') {
    for (let i = queue.length - 1; i >= 0; i--) if (queue[i].kind === 'describe') queue.splice(i, 1);
  }
  queue.push(line);
  if (!useSpeech.getState().line) void next();
}

/** The Captain says something. */
export const captain = (t: Text, now = false) =>
  push({ caption: say(t), parts: [original(t)], kind: 'captain' }, now);
/** Reads a page aloud, replacing whatever was being read. */
export const readAloud = (t: Text | Text[]) => {
  const list = Array.isArray(t) ? t : [t];
  hush();
  for (const x of list) queue.push({ caption: say(x), parts: [original(x)], kind: 'read' });
  void next();
};
/** Audio description, built from short recorded phrases. */
export function describe(parts: { text: string; caption?: string }[]) {
  const caption = parts.map((p) => p.caption ?? p.text).join(', ');
  set({ spoken: caption });
  if (useGame.getState().settings.describe)
    push({ caption, parts: parts.map((p) => p.text), kind: 'describe' }, false);
}
export const cue = (c: Cue) => ({ text: describeJson[c] });
export const siteCue = (id: string) => ({ text: siteOf(id).name });

export function togglePause() {
  const paused = !useSpeech.getState().paused;
  set({ paused });
  if (paused) goOn = holdOn?.() ?? null;
  else {
    const go = goOn;
    goOn = null;
    go?.();
  }
}
export function repeat() {
  const l = useSpeech.getState().last;
  if (l) push(l, true);
}
