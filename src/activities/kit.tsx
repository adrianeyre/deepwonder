import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import type { ZodType } from 'zod';
import { captain } from '../audio/speech';
import { play, playRecording, recording } from '../audio/sound';
import { creature, say, t, type Text } from '../content';
import { prefersLessMotion, saveMade, useGame, useProfile } from '../game/store';
import { Source } from '../ui/Logbook';
import { Button, ReadButton, Say, thumb } from '../ui/kit';
import { Icon } from '../ui/icons';

export { Button, Choice, ReadButton, Say, Slider, Toggle, thumb } from '../ui/kit';
export { Dropdown } from '../ui/Dropdown';
export { Rich, Source } from '../ui/Logbook';
export { Icon } from '../ui/icons';
export type { ActivityProps } from './index';
export type { Text } from '../content';

/** One sourced statement, read aloud on request. */
export interface Note {
  text: Text;
  source?: string;
  /** Marks a Fact, which must then have a source. The build checks this. */
  fact?: boolean;
}
export const Fact = ({ note }: { note: Note }) => (
  <div className="entry">
    <p>
      <Say text={note.text} /> <ReadButton small text={note.text} />
    </p>
    {note.source && <Source id={note.source} />}
  </div>
);
export const Facts = ({ notes }: { notes: Note[] }) => (
  <div>
    {notes.map((n, i) => (
      <Fact key={i} note={n} />
    ))}
  </div>
);
export const Good = ({ children }: { children: ReactNode }) => (
  <div className="note good" aria-live="polite">
    {children}
  </div>
);
/** A picture of a Creature, from the game's own models. */
export const Pic = ({
  id,
  shadow,
  alt,
  size = 200,
}: {
  id: string;
  shadow?: boolean;
  alt?: string;
  size?: number;
}) => (
  <img
    src={thumb(id)}
    alt={alt ?? (shadow ? '' : creature(id)?.name)}
    width={size}
    height={size * 0.75}
    className={shadow ? 'shadow' : ''}
  />
);

export interface Round {
  id: string;
  ask: Text;
  options: Text[];
  /** Index of the right answer. */
  answer: number;
  /** Other sensible answers, with the reason that each one also works. */
  also?: Record<string, Text>;
  hints: Text[];
  why: Text;
  source?: string;
  /** Only used once this Creature has been Scanned. */
  creature?: string;
}
/** Questions with hints, no timer and no score. A wrong answer only ever adds a hint. */
export function Rounds<R extends Round>({
  list,
  finish,
  picture,
  end,
}: {
  list: R[];
  finish: () => void;
  picture?: (r: R, solved: boolean) => ReactNode;
  end?: ReactNode;
}) {
  const [at, setAt] = useState(0);
  const [tried, setTried] = useState<number[]>([]);
  const [hints, setHints] = useState(0);
  const [done, setDone] = useState<number | null>(null);
  const r = list[at];
  if (!list.length) return <p>{t('scanMore')}</p>;
  if (!r)
    return (
      <Good>
        <p>{t('allDone')}</p>
        {end}
        <Button
          icon="again"
          onClick={() => {
            setAt(0);
            setDone(null);
          }}
        >
          {t('playAgain')}
        </Button>
      </Good>
    );
  const pick = (i: number) => {
    if (done !== null) return;
    const other = r.also?.[String(i)];
    if (i === r.answer || other) {
      setDone(i);
      play('right');
      captain(i === r.answer ? r.why : other!, true);
    } else {
      setTried((x) => [...x, i]);
      setHints((n) => Math.min(r.hints.length, n + 1));
      play('hint');
    }
  };
  return (
    <div className="rounds">
      <p className="eyebrow">{t('roundOf', { n: at + 1, all: list.length })}</p>
      {picture?.(r, done !== null)}
      <p className="lead">
        <Say text={r.ask} /> <ReadButton small text={[r.ask, ...r.options]} />
      </p>
      <ul className="options">
        {r.options.map((o, i) => (
          <li key={i}>
            <button
              type="button"
              className={done === i ? 'right' : ''}
              disabled={tried.includes(i) || (done !== null && done !== i)}
              onClick={() => pick(i)}
            >
              <Say text={o} /> {done === i && <Icon name="tick" />}
            </button>
          </li>
        ))}
      </ul>
      <div aria-live="polite">
        {done === null &&
          r.hints.slice(0, hints).map((h, i) => (
            <p key={i} className="note">
              <Say text={h} /> <ReadButton small text={h} />
            </p>
          ))}
        {done !== null && (
          <div className="note good">
            <Say text={done === r.answer ? r.why : r.also![String(done)]} />
            <br />
            {r.source && <Source id={r.source} />}
          </div>
        )}
      </div>
      <div className="row">
        {done === null ? (
          hints < r.hints.length && <Button onClick={() => setHints(hints + 1)}>{t('hint')}</Button>
        ) : (
          <Button
            kind="main"
            onClick={() => {
              if (at + 1 === list.length) finish();
              setAt(at + 1);
              setTried([]);
              setHints(0);
              setDone(null);
            }}
          >
            {t('next')}
          </Button>
        )}
      </div>
    </div>
  );
}

export interface SortItem {
  id: string;
  name: Text;
  bin: string;
  hint: Text;
  why: Text;
  source?: string;
  creature?: string;
}
/** Put each thing where it belongs. Pick a thing, then pick a place: the same by keyboard, mouse and touch. */
export function Sort({
  items,
  bins,
  finish,
  picture,
}: {
  items: SortItem[];
  bins: { id: string; name: Text }[];
  finish: () => void;
  picture?: (i: SortItem) => ReactNode;
}) {
  const [placed, setPlaced] = useState<Record<string, true>>({});
  const [pick, setPick] = useState<string | null>(items[0]?.id ?? null);
  const [msg, setMsg] = useState<{ text: Text; good: boolean; source?: string } | null>(null);
  const cur = items.find((i) => i.id === pick);
  const drop = (bin: string) => {
    if (!cur) return;
    if (cur.bin !== bin) {
      play('hint');
      setMsg({ text: cur.hint, good: false });
      return;
    }
    play('right');
    setMsg({ text: cur.why, good: true, source: cur.source });
    captain(cur.why, true);
    const now = { ...placed, [cur.id]: true as const };
    setPlaced(now);
    const next = items.find((i) => !now[i.id]);
    setPick(next?.id ?? null);
    if (!next) finish();
  };
  return (
    <div>
      <ul className="tray">
        {items
          .filter((i) => !placed[i.id])
          .map((i) => (
            <li key={i.id}>
              <button type="button" aria-pressed={pick === i.id} onClick={() => setPick(i.id)}>
                {picture ? picture(i) : i.creature && <Pic id={i.creature} size={110} alt="" />}
                <b>
                  <Say text={i.name} />
                </b>
              </button>
            </li>
          ))}
      </ul>
      <div aria-live="polite">
        {msg && (
          <div className={`note ${msg.good ? 'good' : ''}`}>
            <Say text={msg.text} /> <ReadButton small text={msg.text} />{' '}
            {msg.source && <Source id={msg.source} />}
          </div>
        )}
      </div>
      <div className="bins">
        {bins.map((b) => (
          <section key={b.id}>
            <button type="button" className="btn" disabled={!cur} onClick={() => drop(b.id)}>
              {cur ? t('putHere', { name: say(cur.name) }) : ''} <Say text={b.name} />
            </button>
            <ul>
              {items
                .filter((i) => placed[i.id] && i.bin === b.id)
                .map((i) => (
                  <li key={i.id}>
                    <Say text={i.name} />
                  </li>
                ))}
            </ul>
          </section>
        ))}
      </div>
      {!cur && <Good>{t('allDone')}</Good>}
    </div>
  );
}

/** Asks for a prediction before anything can be seen. Any prediction is fine. */
export function Predict({
  ask,
  options,
  children,
}: {
  ask: Text;
  options: Text[];
  children: (picked: number) => ReactNode;
}) {
  const [picked, setPicked] = useState<number | null>(null);
  return (
    <>
      <fieldset className="choice">
        <legend>
          {t('predict')} <Say text={ask} /> <ReadButton small text={[ask, ...options]} />
        </legend>
        <div>
          {options.map((o, i) => (
            <button key={i} type="button" aria-pressed={picked === i} onClick={() => setPicked(i)}>
              <Say text={o} />
            </button>
          ))}
        </div>
      </fieldset>
      {picked === null ? <p className="note">{t('predictFirst')}</p> : children(picked)}
    </>
  );
}

export interface StoryNode extends Note {
  title?: Text;
  creature?: string;
  choices?: { text: Text; to: string }[];
  /** Names this ending. No ending is ever a failure. */
  ending?: Text;
}
/** A story with choices. The place is saved, so it can be left and continued. */
export function Story({
  id,
  start,
  nodes,
  finish,
  art,
}: {
  id: string;
  start: string;
  nodes: Record<string, StoryNode>;
  finish: () => void;
  art?: (node: string) => ReactNode;
}) {
  const p = useProfile();
  const saved = p?.made[id] as { at?: string; ends?: string[] } | undefined;
  const at = saved?.at && nodes[saved.at] ? saved.at : start;
  const ends = Array.isArray(saved?.ends) ? saved.ends.filter((e) => nodes[e]) : [];
  const n = nodes[at];
  const go = (to: string) => {
    const end = nodes[to].ending;
    saveMade(id, { at: to, ends: end && !ends.includes(to) ? [...ends, to] : ends });
    if (end) finish();
  };
  const all = Object.values(nodes).filter((x) => x.ending).length;
  return (
    <div className="story" aria-live="polite">
      {n.title && (
        <h3>
          <Say text={n.title} />
        </h3>
      )}
      {art?.(at)}
      {n.creature && <Pic id={n.creature} />}
      <p className="lead">
        <Say text={n.text} /> <ReadButton small text={n.text} />
      </p>
      {n.source && <Source id={n.source} />}
      {n.ending && (
        <Good>
          <b>
            <Say text={n.ending} />
          </b>{' '}
          {all > 1 && t('endingsFound', { n: ends.length, all })}
        </Good>
      )}
      <div className="options">
        {n.choices?.map((c) => (
          <button key={c.to} type="button" onClick={() => go(c.to)}>
            <Say text={c.text} />
          </button>
        ))}
      </div>
      {n.ending && (
        <Button icon="again" onClick={() => go(start)}>
          {t('startAgain')}
        </Button>
      )}
    </div>
  );
}

/** Pages to step through, one idea at a time. */
export function Pages({
  pages,
  finish,
}: {
  pages: { title?: Text; notes: Note[]; art?: ReactNode }[];
  finish?: () => void;
}) {
  const [at, setAt] = useState(0);
  const p = pages[at];
  return (
    <div>
      <p className="eyebrow">{t('pageOf', { n: at + 1, all: pages.length })}</p>
      <div aria-live="polite">
        {p.title && (
          <h3>
            <Say text={p.title} />
          </h3>
        )}
        {p.art}
        <Facts notes={p.notes} />
      </div>
      <div className="row">
        <Button disabled={at === 0} onClick={() => setAt(at - 1)}>
          {t('back')}
        </Button>
        <Button
          kind="main"
          disabled={at === pages.length - 1}
          onClick={() => {
            setAt(at + 1);
            if (at + 2 === pages.length) finish?.();
          }}
        >
          {t('next')}
        </Button>
      </div>
    </div>
  );
}

/** Prints only its own contents. The page fits both A4 and US Letter. */
export function Printable({
  children,
  name,
  onPrint,
}: {
  children: ReactNode;
  name: string;
  onPrint?: () => void;
}) {
  const [on, setOn] = useState(false);
  useEffect(() => {
    if (!on) return;
    document.body.classList.add('printing');
    const title = document.title;
    document.title = name;
    const id = setTimeout(() => {
      window.print();
      onPrint?.();
      setOn(false);
    }, 120);
    return () => {
      clearTimeout(id);
      document.body.classList.remove('printing');
      document.title = title;
    };
  }, [on, name, onPrint]);
  return (
    <>
      <Button icon="print" onClick={() => setOn(true)}>
        {t('print')}
      </Button>
      <div className="sheet" aria-hidden={on}>
        {children}
      </div>
      {on && createPortal(<div className="print-root sheet">{children}</div>, document.body)}
    </>
  );
}

/** A drawing that is redrawn each frame. With reduced motion it moves slowly. Always give it a description in words. */
export function Drawing({
  draw,
  label,
  width = 720,
  height = 400,
  onPoint,
}: {
  draw: (g: CanvasRenderingContext2D, seconds: number, w: number, h: number) => void;
  label: string;
  width?: number;
  height?: number;
  onPoint?: (x: number, y: number, phase: 'down' | 'move' | 'up') => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const f = useRef(draw);
  useEffect(() => {
    f.current = draw;
  });
  useEffect(() => {
    const c = ref.current;
    const g = c?.getContext('2d');
    if (!c || !g) return;
    const k = Math.min(2, devicePixelRatio || 1);
    c.width = width * k;
    c.height = height * k;
    let id = 0;
    let time = 0;
    let last = performance.now();
    const loop = (now: number) => {
      id = requestAnimationFrame(loop);
      time += Math.min(0.1, (now - last) / 1000) * (prefersLessMotion() ? 0.35 : 1);
      last = now;
      g.setTransform(k, 0, 0, k, 0, 0);
      g.clearRect(0, 0, width, height);
      f.current(g, time, width, height);
    };
    id = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(id);
  }, [width, height]);
  /** The finger, stylus or mouse that is drawing. A palm that touches the page meanwhile is ignored. */
  const held = useRef<number | null>(null);
  const at = (e: React.PointerEvent<HTMLCanvasElement>, phase: 'down' | 'move' | 'up') => {
    if (!onPoint || (held.current !== null && held.current !== e.pointerId)) return;
    if (phase === 'down') {
      e.currentTarget.setPointerCapture(e.pointerId);
      held.current = e.pointerId;
    }
    if (phase === 'up') held.current = null;
    const r = e.currentTarget.getBoundingClientRect();
    onPoint(((e.clientX - r.left) / r.width) * width, ((e.clientY - r.top) / r.height) * height, phase);
  };
  return (
    <canvas
      ref={ref}
      className="drawing"
      role={label ? 'img' : undefined}
      aria-label={label || undefined}
      aria-hidden={!label || undefined}
      style={{ aspectRatio: `${width} / ${height}`, touchAction: onPoint ? 'none' : 'auto' }}
      onPointerDown={(e) => at(e, 'down')}
      onPointerMove={(e) => at(e, 'move')}
      onPointerUp={(e) => at(e, 'up')}
      onPointerCancel={(e) => at(e, 'up')}
    />
  );
}

/** Something the Player made, saved with the Profile and checked each time it is read. */
export function useMade<T>(id: string, shape: ZodType<T>, empty: T): [T, (v: T) => void] {
  const raw = useProfile()?.made[id];
  const value = useMemo(() => {
    const r = shape.safeParse(raw);
    return r.success ? r.data : empty;
    // The shape and the empty value never change for one activity.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [raw]);
  return [value, (v) => saveMade(id, v)];
}
export const useScanned = () => useProfile()?.scanned ?? [];
export const useCalm = () => useGame((s) => s.settings.calm);
/** A steady order that differs between Players and days of play, without surprises while playing. */
export function shuffled<T>(list: T[], seed: number): T[] {
  const out = [...list];
  let s = seed || 1;
  for (let i = out.length - 1; i > 0; i--) {
    s = (Math.imul(s, 48271) >>> 0) % 2147483647;
    const j = s % (i + 1);
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** A real recording, drawn as a pattern of pitch against time so that it can be seen as well as heard. */
export function Call({
  file,
  label,
  hidePlay,
  drawn,
}: {
  file: string;
  label: string;
  hidePlay?: boolean;
  /** Shows the pattern at once, for a Player who cannot hear the recording or has the sound off. */
  drawn?: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [state, setState] = useState<'idle' | 'ready' | 'missing'>('idle');
  const show = async () => {
    const b = await recording(file);
    const c = ref.current;
    const g = c?.getContext('2d');
    if (!b || !g || !c) return setState('missing');
    setState('ready');
    spectrogram(b, g, c.width, c.height);
  };
  useEffect(() => {
    if (drawn) void show();
    // Only a new recording needs a new pattern.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [drawn, file]);
  return (
    <div className="call">
      <canvas ref={ref} width={360} height={110} role="img" aria-label={t('patternOf', { name: label })} />
      {!hidePlay && (
        <Button
          icon="play"
          onClick={() => {
            void show().then(() => playRecording(file));
          }}
        >
          {label}
        </Button>
      )}
      {state === 'missing' && <small>{t('soundMissing')}</small>}
    </div>
  );
}
/** Draws which pitches are present at each moment. Low sounds are at the bottom. */
export function spectrogram(b: AudioBuffer, g: CanvasRenderingContext2D, w: number, h: number) {
  const d = b.getChannelData(0);
  const size = 512;
  const cols = Math.min(w, 180);
  const bins = 48;
  g.fillStyle = '#062a38';
  g.fillRect(0, 0, w, h);
  const top = Math.min(b.sampleRate / 2, 8000);
  const grid: number[][] = [];
  let peak = 1e-9;
  for (let x = 0; x < cols; x++) {
    const at = Math.floor((x / cols) * Math.max(1, d.length - size));
    const col: number[] = [];
    for (let k = 0; k < bins; k++) {
      const f = 40 * (top / 40) ** (k / (bins - 1));
      const w0 = (2 * Math.PI * f) / b.sampleRate;
      const c = 2 * Math.cos(w0);
      let s1 = 0;
      let s2 = 0;
      for (let i = 0; i < size; i++) {
        const win = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / size);
        const s = (d[at + i] ?? 0) * win + c * s1 - s2;
        s2 = s1;
        s1 = s;
      }
      const m = Math.sqrt(Math.max(0, s1 * s1 + s2 * s2 - c * s1 * s2));
      col.push(m);
      peak = Math.max(peak, m);
    }
    grid.push(col);
  }
  grid.forEach((col, x) =>
    col.forEach((m, k) => {
      const v = Math.max(0, 1 + Math.log10(m / peak + 1e-6) / 2.4);
      if (v < 0.12) return;
      g.fillStyle = `hsl(${190 - v * 145} 90% ${18 + v * 55}%)`;
      g.fillRect((x / cols) * w, h - ((k + 1) / bins) * h, w / cols + 0.6, h / bins + 0.6);
    }),
  );
}
