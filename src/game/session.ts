import { CAPTAIN, creature, factsFor, has, site as siteOf, type Text } from '../content';
import { animalCalls } from '../audio/calls';
import { captain, cue, describe, loadPack, loadVoices, siteCue } from '../audio/speech';
import { play } from '../audio/sound';
import { directionKey, type Echo } from '../sim/sonar';
import { inTheAir } from '../sim/creatures';
import { dist, wrapAngle, yawTo } from '../sim/math';
import { neededBy } from './cast';
import { Controls } from './controls';
import { Dive, type DiveEvent } from './dive';
import { MAP_CELLS, MAP_ENOUGH, type Course } from './quest';
import { nextView } from '../world/views';
import { savedAnimals } from './offline';
import { addPhoto, storageUse } from './photos';
import { lessonRating } from './lesson';
import { depthRating, sonarLevel } from './progress';
import {
  deed,
  goTo,
  notify,
  openPanel,
  prefersLessMotion,
  profile,
  shownProfile,
  recordActivity,
  recordFact,
  recordScan,
  recordSignal,
  setPractice,
  setSettings,
  updateProfile,
  useGame,
  type Action,
} from './store';

/** What the heads-up display needs. Values that change every frame are read from `dive` instead. */
export interface HudState {
  echoes: Echo[];
  pinged: number;
  flash: string | null;
  signalMenu: boolean;
  filming?: boolean;
}
type Listener = (d: Dive, dt: number) => void;
const listeners = new Set<Listener>();
export const onFrame = (f: Listener) => {
  listeners.add(f);
  return () => void listeners.delete(f);
};

export const session = {
  dive: null as Dive | null,
  controls: null as unknown as Controls,
  hud: { echoes: [], pinged: 0, flash: null, signalMenu: false } as HudState,
  hudChanged: new Set<() => void>(),
  /** The scene sets this. It returns a picture of what the camera sees. */
  capture: null as (() => string | null) | null,
  /** The scene sets this too. It gives a moving picture of the Dive, for clips. */
  stream: null as (() => MediaStream | null) | null,
  /** The clip that is being filmed now. */
  clip: null as MediaRecorder | null,
  /** Where the place that the Player is aiming at appears, from 0 to 1 across and down. Null when it is out of sight. */
  aim: { x: 0.5, y: 0.5 } as { x: number; y: number } | null,
  paused: false,
  nextDescribe: 4,
  course: null as { id: string; course: Course } | null,
  /** Where the Boat is moored on the map of the Dive Site, if the Player chose. */
  from: null as { x: number; z: number } | null,
  told: new Set<string>(),
};
export function setHud(p: Partial<HudState>) {
  session.hud = { ...session.hud, ...p };
  for (const f of session.hudChanged) f();
}
export const subscribeHud = (f: () => void) => {
  session.hudChanged.add(f);
  return () => void session.hudChanged.delete(f);
};

export function act(a: Action) {
  const d = session.dive;
  if (!d || session.paused) return;
  if (a === 'sonar') {
    if (d.sonarReady > 0) return;
    d.ping();
    play('sonar', 0, d.isSub() ? 1 : 1.4);
  } else if (a === 'photo') void takePhoto();
  else if (a === 'lights') d.lights = !d.lights;
  else if (a === 'signal') setHud({ signalMenu: !session.hud.signalMenu });
  else if (a === 'autopilot') {
    d.autopilot = !d.autopilot;
    d.autoTarget = null;
    notify('info', d.autopilot ? 'autopilotOn' : 'autopilotOff');
  } else if (a === 'view') {
    // Playing as an animal has a view of its own, and the robot sees only through its camera.
    if (has('F43') && !d.animal && !d.robot)
      setSettings({ view: nextView(useGame.getState().settings.view) });
  } else if (a === 'finish') finishDive();
  else if (a === 'tool') {
    if (d.nearLitter()) d.collect();
    else if (d.isSub()) {
      if (has('F8')) d.toggleRobot();
    } else if (has('F7')) {
      d.toggleScooter();
      if (d.scooter && !session.told.has('scooter')) {
        session.told.add('scooter');
        notify('info', 'scooterNoise');
      }
    }
  }
}
session.controls = new Controls(act);

/** The settings that a Dive follows. They can change at any moment, also in the middle of one. */
function comfort(course: Course | undefined, pool: boolean) {
  const { settings: s } = useGame.getState();
  return {
    calm: s.calm,
    airLimit: s.airLimit && !pool && !course?.breathing && !course?.animal,
    scanTime: s.scanTime,
    safetyStop: s.safetyStop && !pool && has('F55'),
    gentle: prefersLessMotion(),
  };
}
useGame.subscribe((now, before) => {
  const d = session.dive;
  if (d && now.settings !== before.settings)
    Object.assign(d.opts, comfort(d.opts.course, d.plan.extra === 'pool'));
});

const surveysOf = (made: unknown): unknown[] => {
  const list = (made as { surveys?: unknown } | undefined)?.surveys;
  return Array.isArray(list) ? list : [];
};
const mapsOf = (made: unknown): Record<string, unknown> => {
  const maps = (made as { maps?: unknown } | undefined)?.maps;
  return maps && typeof maps === 'object' ? (maps as Record<string, unknown>) : {};
};
const squaresOf = (v: unknown): number[] =>
  Array.isArray(v)
    ? v.filter((n): n is number => Number.isInteger(n) && n >= 0 && n < MAP_CELLS * MAP_CELLS)
    : [];
const unfinished = (v: unknown) => {
  const s = squaresOf(v);
  return s.length < MAP_CELLS * MAP_CELLS * MAP_ENOUGH ? s : undefined;
};
/** Adds what this survey reached to the map in the Profile. Nothing already mapped is ever lost. */
function keepMap(d: Dive) {
  const id = session.course?.id;
  if (!id || !d.quest?.mapped.size) return;
  updateProfile((p) => {
    const made = p.made[id] as object | undefined;
    const maps = mapsOf(made);
    const all = [...new Set([...squaresOf(maps[d.site.id]), ...d.quest!.mapped])];
    return { made: { ...p.made, [id]: { ...made, maps: { ...maps, [d.site.id]: all } } } };
  });
}
export function startDive() {
  const { plan, settings } = useGame.getState();
  const pool = plan.extra === 'pool';
  const p = profile();
  const able = shownProfile();
  if (!p && !pool) return;
  setPractice(pool);
  if (!plan.extra?.startsWith('F')) session.course = null;
  const course = session.course?.course;
  session.dive = new Dive(plan, {
    course,
    from: session.from ?? undefined,
    // An unfinished map carries on where it was left. A finished one starts again.
    mapped: course?.steps.some((x) => x.kind === 'map')
      ? unfinished(mapsOf(p?.made[session.course!.id])[course.site])
      : undefined,
    // Seen on every third Dive. It follows the count, not chance, so waiting always works.
    rareSights: !p || p.dives % 3 === 2,
    cast: {
      turn: p?.dives ?? 0,
      needed: neededBy(p?.mission),
      saved: navigator.onLine ? undefined : savedAnimals.get(plan.site),
    },
    scanned: pool ? [] : (p?.scanned ?? []),
    rating: Math.max(able ? depthRating(able) : 200, course ? 200 : 0, lessonRating(siteOf(plan.site))),
    sonar: able ? sonarLevel(able) : 0,
    ...comfort(course, pool),
    litterDone: p?.litter[plan.site] ?? 0,
    density: settings.quality === 'low' ? 0.6 : 1,
    // The number of Dives makes each later survey different.
    survey: surveysOf(p?.made[session.course?.id ?? '']).length ? p?.dives : 0,
  });
  if (session.course) void loadPack(`act-${session.course.id}`);
  session.dive.lights =
    plan.time === 'night' || session.dive.site.needsRating > 0 || plan.way === 'expedition';
  session.from = null;
  session.paused = false;
  session.nextDescribe = 5;
  session.told = new Set();
  setHud({ echoes: [], pinged: 0, flash: null, signalMenu: false });
  loadVoices(session.dive);
  const first = !pool && p?.dives === 0;
  updateProfile((q) => ({
    dives: q.dives + 1,
    divesByWay: { ...q.divesByWay, [plan.way]: (q.divesByWay[plan.way] ?? 0) + 1 },
    visited: q.visited.includes(plan.site) ? q.visited : [...q.visited, plan.site],
  }));
  goTo('dive');
  const cold = plan.site === 'antarctic' && plan.way === 'scuba';
  if (cold) captain(CAPTAIN.lines.coldWater);
  if (course) captain(course.steps[0].text);
  else if (!cold && first && plan.way === 'scuba') captain(CAPTAIN.lines.firstDive);
  else if (!cold) tellAbout(session.dive, 'arrive');
  describe([siteCue(plan.site), cue('sunlight')]);
}
/** The practice pool: the calm reef, with no goals and nothing recorded. Changing vehicle starts it again. */
export function startPool(way: 'scuba' | 'submarine' = 'scuba') {
  useGame.setState((s) => ({
    plan: { ...s.plan, site: 'reef', way, time: 'day', weather: 'calm', season: 'summer', extra: 'pool' },
  }));
  session.from = null;
  startDive();
}
/** The Captain says what there is to know about the place itself. */
function tellAbout(d: Dive, when: 'arrive' | 'landmark') {
  for (const f of d.site.facts ?? []) if (f.when === when) captain(f.text);
}
/** Starts one of the special Dives. */
export function startCourse(id: string, course: Course) {
  session.course = { id, course };
  useGame.setState((s) => ({
    plan: {
      ...s.plan,
      site: course.site,
      way: course.way,
      time: course.time ?? 'day',
      season: course.season ?? 'summer',
      weather: 'calm',
      extra: id,
    },
  }));
  startDive();
}
export function finishDive() {
  const d = session.dive;
  if (!d || d.returning) return;
  d.finish();
}
function home() {
  const d = session.dive;
  if (!d) return;
  if (session.clip?.state === 'recording') session.clip.stop();
  // A map that is not finished is kept too, with its gaps.
  keepMap(d);
  session.dive = null;
  if (d.plan.extra === 'pool') {
    setPractice(false);
    useGame.setState((s) => ({ plan: { ...s.plan, extra: null } }));
    goTo(profile() ? 'boat' : 'title');
    return;
  }
  useGame.setState({
    lastDive: {
      site: d.site.id,
      scanned: d.scannedNow,
      seconds: d.seconds,
      deepest: d.deepest,
      track: d.track,
      marks: d.marks,
    },
    plan: { ...useGame.getState().plan, extra: null },
  });
  const from = session.course;
  session.course = null;
  goTo('boat');
  describe([cue('onBoat')]);
  if (from) openPanel('activity', from.id);
  else openPanel('after');
}
/** Films up to this many seconds at a time, so that a clip stays small. */
export const CLIP_SECONDS = 20;
/** Starts or stops filming. The clip has no sound, and it never leaves the device. */
export function film() {
  const d = session.dive;
  if (session.clip) return session.clip.stop();
  const stream = session.stream?.();
  const owner = profile()?.id;
  if (!d || !owner || !stream || typeof MediaRecorder === 'undefined') return notify('info', 'noFilm');
  const type = ['video/webm;codecs=vp9', 'video/webm', 'video/mp4'].find((x) =>
    MediaRecorder.isTypeSupported(x),
  );
  const r = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 4_000_000 });
  const parts: Blob[] = [];
  const from = performance.now();
  const stop = setTimeout(() => r.state === 'recording' && r.stop(), CLIP_SECONDS * 1000);
  r.ondataavailable = (e) => parts.push(e.data);
  r.onstop = () => {
    clearTimeout(stop);
    session.clip = null;
    setHud({ filming: false });
    for (const k of stream.getTracks()) k.stop();
    const seconds = Math.round((performance.now() - from) / 1000);
    void import('../activities/D-clips')
      .then((m) =>
        m.saveClip(new Blob(parts, { type: r.mimeType }), {
          owner,
          site: d.site.id,
          creature: d.scan.creature,
          seconds,
        }),
      )
      .then((id) => notify('info', id ? 'clipSaved' : 'noFilm'));
  };
  session.clip = r;
  r.start();
  setHud({ filming: true });
}
/** Leaves at once, for example when the page has to close a Dive. Everything found is already saved. */
export const leaveDive = home;

const near = (metres: number): 'near' | 'middle' | 'far' =>
  metres < 8 ? 'near' : metres < 22 ? 'middle' : 'far';
function describeCreature(d: Dive, id: string, pos: { x: number; y: number; z: number }) {
  const b = d.active;
  const metres = dist(b.pos, pos);
  const dir = directionKey(wrapAngle(yawTo(b.pos, pos) - b.yaw));
  const up = pos.y - b.pos.y;
  return [
    d.scanned.has(id) ? { text: creature(id).name } : cue('something'),
    cue(dir),
    ...(Math.abs(up) > 4 ? [cue(up > 0 ? 'above' : 'below')] : []),
    { ...cue(near(metres)), caption: `${Math.round(metres)} m` },
  ];
}
function surroundings(d: Dive) {
  const b = d.active.pos;
  const close = new Map<string, { x: number; y: number; z: number; d: number }>();
  for (const a of d.agents) {
    const m = dist(a.pos, b);
    const c = close.get(a.creature);
    if (m < 45 && (!c || m < c.d)) close.set(a.creature, { ...a.pos, d: m });
  }
  const list = [...close].sort((x, y) => x[1].d - y[1].d).slice(0, 2);
  const where = [{ ...cue(depthCue(d.depth)), caption: `${Math.round(d.depth).toLocaleString()} m` }];
  if (d.nearLitter()) return describe([...where, cue('litter')]);
  if (!list.length) return describe([...where, cue('nothing')]);
  const [id, pos] = list.find(([k]) => !d.scanned.has(k)) ?? list[0];
  describe([...where, ...describeCreature(d, id, pos)]);
}
const SPOKEN_DEPTHS = [5, 10, 15, 20, 25, 30, 50, 100, 200, 500, 1000, 2000, 3000, 4000] as const;
/** The nearest depth that has a recording. The caption gives the exact one. */
export function depthCue(metres: number) {
  if (metres < 2) return 'surface' as const;
  // Compared as a ratio, because 20 metres matter more near the surface than far below.
  const off = (d: number) => Math.abs(Math.log(d / metres));
  return `d${SPOKEN_DEPTHS.reduce((a, b) => (off(b) < off(a) ? b : a))}` as const;
}

function handle(d: Dive, e: DiveEvent) {
  const way = d.way === 'expedition' ? 'submarine' : d.way;
  switch (e.type) {
    case 'air':
      captain(CAPTAIN.air[e.level]);
      play('notice');
      break;
    case 'depth':
      if (e.level === 'rating') {
        if (!session.told.has('rating')) {
          session.told.add('rating');
          notify('info', 'atRating');
          setTimeout(() => session.told.delete('rating'), 20_000);
        }
      } else captain(CAPTAIN.depth[e.level], e.level === 'past');
      break;
    case 'zone':
      describe([cue(e.zone)]);
      if (e.zone === 'hadal' && !session.told.has('trieste')) {
        session.told.add('trieste');
        captain(CAPTAIN.lines.trieste);
      }
      notify('info', `zone-${e.zone}`);
      break;
    case 'scanStart':
      describe([
        d.scanned.has(e.creature) ? { text: creature(e.creature).name } : cue('something'),
        cue('canScan'),
      ]);
      break;
    case 'scan': {
      const c = creature(e.creature);
      const isNew = recordScan(e.creature, way);
      play('scan');
      notify('scan', e.creature);
      describe([cue('scanned'), { text: c.name }]);
      if (isNew) {
        const f = factsFor(c, new Set())[0];
        captain({ easy: c.name, full: c.name } as Text);
        captain(f.text);
      }
      break;
    }
    case 'behaviour': {
      const c = creature(e.creature);
      const p = profile();
      deed({ kind: 'behaviour', creature: e.creature, behaviour: e.doing, way });
      const f = c.facts.find((x) => x.behaviour === e.doing);
      if (f && p && !p.seen.includes(`${c.id}:${f.id}`)) {
        recordFact(c.id, f.id);
        notify('fact', `${c.id}:${f.id}`);
        // In Calm Mode the Fact waits in the Logbook, for whoever wants to read about hunting.
        if (!(d.opts.calm && e.doing === 'hunt')) captain(f.text);
      }
      break;
    }
    case 'echo': {
      setHud({ echoes: e.echoes, pinged: Date.now() });
      deed({ kind: 'sonar', way });
      e.echoes
        .slice(0, 6)
        .forEach((x, i) =>
          setTimeout(
            () => play('echo', -Math.sin(x.bearing), 1.3 - Math.min(0.6, x.distance / 200)),
            250 + x.distance * 12 + i * 40,
          ),
        );
      const first = e.echoes[0];
      if (first)
        describe([
          first.creature ? { text: creature(first.creature).name } : cue('something'),
          cue(directionKey(first.bearing)),
          cue(first.band),
        ]);
      else describe([cue('nothing')]);
      break;
    }
    case 'litter': {
      updateProfile((p) => ({
        litter: { ...p.litter, [d.site.id]: (p.litter[d.site.id] ?? 0) + 1 },
        litterKinds: p.litterKinds.includes(e.kind) ? p.litterKinds : [...p.litterKinds, e.kind],
      }));
      deed({ kind: 'litter', way });
      play('collect');
      const k = CAPTAIN.litter.find((x) => x.id === e.kind);
      if (k && !session.told.has(e.kind)) {
        session.told.add(e.kind);
        captain(k.text);
      }
      if (e.left === 0) captain(CAPTAIN.lines.cleanedUp);
      break;
    }
    case 'metres':
      deed({ kind: 'depth', metres: e.metres, way });
      break;
    case 'step':
      stepDone(d, e.step);
      break;
    case 'crowded':
      captain(CAPTAIN.lines.crowded, true);
      break;
    case 'touch':
      captain(CAPTAIN.lines.coralIsAlive, true);
      break;
    case 'caught':
      play('collect');
      break;
    case 'breath':
      captain(CAPTAIN.lines.needsBreath, true);
      break;
    case 'safety':
      if (e.done) play('right');
      else captain(CAPTAIN.lines.safetyStop, true);
      break;
    case 'visit':
      // During a safety stop the Captain has just said how long the wait is.
      if (d.safety === null) captain(CAPTAIN.lines.visitor);
      break;
    case 'lost':
      captain(CAPTAIN.lines.wayOut, true);
      break;
    case 'landmark':
      if (!d.quest) tellAbout(d, 'landmark');
      break;
    case 'pickup':
      captain(CAPTAIN.lines.pickup, true);
      break;
    case 'point':
      notify('info', 'buddyPoints');
      break;
    case 'home':
      home();
      break;
  }
}

function stepDone(d: Dive, n: number) {
  const q = d.quest!;
  const s = q.course.steps[n];
  play('right');
  setHud({});
  if (s.done) captain(s.done.text, true);
  if (s.panel) openPanel('activity', s.panel);
  const next = q.course.steps[n + 1];
  if (next) captain(next.text);
  else finishCourse(d);
}
function finishCourse(d: Dive) {
  const c = session.course;
  if (!c) return;
  captain(c.course.end.text);
  recordActivity(c.id);
  keepMap(d);
  const old = profile()?.made[c.id] as { done?: string[] } | undefined;
  const done = Array.isArray(old?.done) ? old.done : [];
  const q = d.quest!;
  updateProfile((p) => ({
    made: {
      ...p.made,
      [c.id]: {
        ...old,
        done: done.includes(c.course.id) ? done : [...done, c.course.id],
        ...(Object.keys(q.counted).length
          ? {
              surveys: [...surveysOf(old).slice(-19), { at: Date.now(), mine: q.tally, real: q.counted }],
            }
          : {}),
      },
    },
  }));
}

/** Moves the Dive on by one frame. The scene calls this, so the game has a single clock. */
export function tick(dt: number) {
  const d = session.dive;
  if (!d) return;
  if (!session.paused) {
    const input = session.controls.sample(dt);
    // Large gaps are split up, so that a slow frame never pushes anything through the seabed.
    const steps = Math.max(1, Math.ceil(dt / 0.034));
    for (let i = 0; i < steps; i++) {
      d.step(dt / steps, i ? { ...input, yaw: 0, pitch: 0 } : input);
      if (!session.dive) return;
    }
    for (const e of d.take()) handle(d, e);
    if (!session.dive) return;
    animalCalls(d);
    if (useGame.getState().settings.describe && d.seconds > session.nextDescribe) {
      session.nextDescribe = d.seconds + 14;
      surroundings(d);
    }
  }
  for (const f of listeners) f(d, dt);
}

export function giveSignal(id: string) {
  const d = session.dive;
  setHud({ signalMenu: false });
  recordSignal(id);
  deed({ kind: 'signal', way: d?.way ?? 'scuba' });
  if (d?.buddy) {
    // The Buddy answers in the way a real diver would.
    d.buddy.signal = id === 'ok' ? 'ok' : id === 'low-air' ? 'up' : id === 'problem' ? 'buddy-up' : 'ok';
    d.buddy.timer = 4;
    d.buddy.pointing = null;
    if (id === 'up') finishDive();
  }
}

/** The Creature nearest the middle of the picture. */
export function subjectOf(d: Dive) {
  const b = d.active;
  let best: { id: string; score: number } | null = null;
  for (const a of d.agents) {
    const m = dist(a.pos, b.pos);
    if (m > (inTheAir(a) ? 30 : 12) + a.size * 5) continue;
    const off =
      Math.abs(wrapAngle(yawTo(b.pos, a.pos) - b.yaw)) + Math.abs(Math.atan2(a.pos.y - b.pos.y, m) - b.pitch);
    const score = 1 - off / 0.55;
    if (score > 0 && (!best || score > best.score)) best = { id: a.creature, score };
  }
  return best?.id ?? null;
}
export async function takePhoto() {
  const d = session.dive;
  const p = profile();
  const image = session.capture?.();
  if (!d || !image) return;
  if (d.plan.extra === 'pool') {
    // The camera can be tried in the practice pool, but the picture is not kept.
    play('photo');
    setHud({ flash: subjectOf(d) ?? 'view' });
    setTimeout(() => setHud({ flash: null }), 1800);
    return;
  }
  if (!p) return;
  const subject = subjectOf(d);
  play('photo');
  d.quest?.photographed(d.watch());
  const b = d.active.pos;
  d.marks.push({ kind: 'photo', creature: subject, pos: [b.x, b.y, b.z], at: d.seconds });
  setHud({ flash: subject ?? 'view' });
  setTimeout(() => setHud({ flash: null }), 1800);
  if (subject) {
    if (!p.photoGoals.includes(subject)) updateProfile((q) => ({ photoGoals: [...q.photoGoals, subject] }));
    deed({ kind: 'photo', creature: subject, way: d.way });
  }
  try {
    await addPhoto(p.id, {
      id: crypto.randomUUID(),
      creature: subject,
      site: d.site.id,
      depth: Math.round(d.depth),
      taken: Date.now(),
      image,
    });
    if (!session.told.has('storage') && (await storageUse())?.nearlyFull) {
      session.told.add('storage');
      notify('info', 'storageNearlyFull');
    }
  } catch {
    notify('info', 'photoNotKept');
  }
}
