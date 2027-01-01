// A canvas has no other tag that a screen reader would call a picture.
/* oxlint-disable jsx-a11y/prefer-tag-over-role */
import { useEffect, useRef, useState } from 'react';
import { z } from 'zod';
import { attack, bus, context, playRecording, recording } from '../audio/sound';
import { say } from '../content';
import { SOUNDS, soundOf } from './b-shared';
import {
  Button,
  Choice,
  Good,
  ReadButton,
  Say,
  Source,
  spectrogram,
  useMade,
  type ActivityProps,
  type Text,
} from './kit';

type Data = Record<
  | 'how'
  | 'play'
  | 'stop'
  | 'clear'
  | 'speed'
  | 'slow'
  | 'mid'
  | 'quick'
  | 'hear'
  | 'beat'
  | 'pieces'
  | 'piece'
  | 'fresh'
  | 'sure'
  | 'yes'
  | 'no'
  | 'many'
  | 'empty'
  | 'saved'
  | 'start'
  | 'pattern'
  | 'patternLabel'
  | 'real',
  Text
> & { ideas: { name: Text; rows: Record<string, number[]> }[] };
const ROWS = [
  'humpback-whale',
  'humpback-whale-2',
  'beluga',
  'orca',
  'common-dolphin',
  'sperm-whale',
  'minke-whale',
  'toadfish',
  'haddock',
  'snapping-shrimp',
  'ice-calving',
  'rain-on-sea',
];
const BEATS = 16;
/** Where the best part of each recording starts, and how long it sounds, in seconds. */
const CUT: Record<string, [number, number]> = {
  'humpback-whale': [0.6, 3],
  'humpback-whale-2': [0.7, 3],
  beluga: [1.5, 1.6],
  orca: [0.7, 1.1],
  'common-dolphin': [1.6, 1.4],
  'sperm-whale': [0.1, 0.9],
  'minke-whale': [0.4, 1.6],
  toadfish: [1.2, 1.4],
  haddock: [0.3, 1],
  'snapping-shrimp': [0.5, 0.6],
  'ice-calving': [2, 3.4],
  'rain-on-sea': [1, 3.4],
};
const Piece = z.object({
  speed: z.number().min(0.2).max(1),
  rows: z.record(
    z.string().max(40),
    z
      .array(
        z
          .number()
          .int()
          .min(0)
          .max(BEATS - 1),
      )
      .max(BEATS),
  ),
});
type Piece = z.infer<typeof Piece>;
export const MOST = 8;
/** Every piece, and which one is open. Before release 1.8 there was only one piece, which is kept as the first. */
export const Shape = z.preprocess(
  (x) => (x && typeof x === 'object' && 'rows' in x ? { at: 0, pieces: [x] } : x),
  z
    .object({ at: z.number().int().min(0), pieces: z.array(Piece).min(1).max(MOST) })
    .refine((x) => x.at < x.pieces.length),
);
const NEW: Piece = { speed: 0.42, rows: {} };
const EMPTY: z.infer<typeof Shape> = { at: 0, pieces: [NEW] };
/** How long a piece lasts, in seconds, with time for its last sound to end. */
const length = (p: Piece) => BEATS * p.speed + 2;
const used = (p: Piece) => ROWS.filter((r) => p.rows[r]?.length);

function slice(b: AudioBuffer, file: string, when: number, nodes: AudioBufferSourceNode[]) {
  const c = context();
  if (!c) return;
  const [from, long] = CUT[file];
  const s = c.createBufferSource();
  s.buffer = b;
  const g = c.createGain();
  g.gain.setValueAtTime(0, when);
  g.gain.linearRampToValueAtTime(0.5, when + Math.min(attack(0.05), long * 0.6));
  g.gain.setValueAtTime(0.5, when + long * 0.7);
  g.gain.linearRampToValueAtTime(0, when + long);
  s.connect(g).connect(bus('recordings'));
  s.start(when, from, long);
  nodes.push(s);
}

export default function F85({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [all, saveAll] = useMade('F85', Shape, EMPTY);
  const made = all.pieces[all.at];
  const save = (p: Piece) => saveAll({ ...all, pieces: all.pieces.map((x, i) => (i === all.at ? p : x)) });
  const [asking, setAsking] = useState(false);
  const [beat, setBeat] = useState(-1);
  /** Goes up at every start and stop, so that a piece still loading never plays after it was stopped. */
  const turn = useRef(0);
  const nodes = useRef<AudioBufferSourceNode[]>([]);
  const timer = useRef(0);
  const canvas = useRef<HTMLCanvasElement>(null);
  const stop = () => {
    turn.current++;
    clearInterval(timer.current);
    for (const n of nodes.current) n.stop();
    nodes.current = [];
    setBeat(-1);
  };
  useEffect(
    () => () => {
      turn.current++;
      clearInterval(timer.current);
      for (const n of nodes.current) n.stop();
    },
    [],
  );
  // The whole piece as one picture, made from the pattern of each sound where it is placed.
  useEffect(() => {
    let live = true;
    const g = canvas.current?.getContext('2d');
    if (!g) return;
    const w = g.canvas.width;
    const h = g.canvas.height;
    const total = length(made);
    g.globalCompositeOperation = 'source-over';
    g.fillStyle = '#062a38';
    g.fillRect(0, 0, w, h);
    void Promise.all(
      ROWS.filter((r) => made.rows[r]?.length).map(async (r) => {
        const b = await recording(`${r}.mp3`);
        if (!b || !live) return;
        const c = document.createElement('canvas');
        c.width = 180;
        c.height = h;
        const k = c.getContext('2d');
        if (!k) return;
        const [from, long] = CUT[r];
        const part = new AudioBuffer({ length: Math.ceil(long * b.sampleRate), sampleRate: b.sampleRate });
        part.copyToChannel(b.getChannelData(0).slice(from * b.sampleRate, (from + long) * b.sampleRate), 0);
        spectrogram(part, k, c.width, h);
        g.globalCompositeOperation = 'lighten';
        for (const x of made.rows[r])
          g.drawImage(c, ((x * made.speed) / total) * w, 0, (long / total) * w, h);
      }),
    );
    return () => {
      live = false;
    };
  }, [made]);
  const toggle = (r: string, b: number) => {
    const now = made.rows[r] ?? [];
    save({
      ...made,
      rows: { ...made.rows, [r]: now.includes(b) ? now.filter((x) => x !== b) : [...now, b] },
    });
  };
  const start = async () => {
    stop();
    const mine = turn.current;
    const sounds = await Promise.all(used(made).map(async (r) => [r, await recording(`${r}.mp3`)] as const));
    const c = context();
    if (!c || turn.current !== mine) return;
    const t0 = c.currentTime + 0.1;
    for (const [r, b] of sounds)
      if (b) for (const x of made.rows[r]) slice(b, r, t0 + x * made.speed, nodes.current);
    timer.current = window.setInterval(() => {
      const b = Math.floor((c.currentTime - t0) / made.speed);
      setBeat(b);
      if (b >= BEATS) {
        clearInterval(timer.current);
        setBeat(-1);
      }
    }, 60);
    finish();
  };
  const any = used(made).length > 0;
  const full = all.pieces.length >= MOST;
  const open = (at: number) => {
    stop();
    setAsking(false);
    saveAll({ ...all, at });
  };
  const add = (p: Piece) => {
    stop();
    setAsking(false);
    saveAll({ at: all.pieces.length, pieces: [...all.pieces, p] });
  };
  const remove = () => {
    stop();
    setAsking(false);
    const pieces = all.pieces.filter((_, i) => i !== all.at);
    saveAll(pieces.length ? { at: Math.max(0, all.at - 1), pieces } : EMPTY);
  };
  /** The picture in words: each sound, and the beats where it plays. */
  const inWords = used(made)
    .map((r) => {
      const beats = [...made.rows[r]].sort((x, y) => x - y).map((x) => x + 1);
      return `${say(soundOf(`${r}.mp3`).name)}: ${say(d.beat)} ${beats.join(', ')}.`;
    })
    .join(' ');
  return (
    <>
      <p>
        <Say text={d.how} /> <Say text={d.real} /> <ReadButton small text={[d.how, d.real]} />
      </p>
      <Choice
        label={say(d.pieces)}
        value={all.at}
        options={all.pieces.map((_, i) => ({ value: i, label: `${say(d.piece)} ${i + 1}` }))}
        set={open}
      />
      <div className="row wrap">
        <Button disabled={full || !any} onClick={() => add(NEW)}>
          <Say text={d.fresh} />
        </Button>
        {asking ? (
          <span className="row wrap" role="alert">
            <Say text={d.sure} />
            <Button onClick={remove}>
              <Say text={d.yes} />
            </Button>
            <Button kind="main" onClick={() => setAsking(false)}>
              <Say text={d.no} />
            </Button>
          </span>
        ) : (
          <Button icon="bin" disabled={!any && all.pieces.length === 1} onClick={() => setAsking(true)}>
            <Say text={d.clear} />
          </Button>
        )}
      </div>
      {full && (
        <p className="note">
          <Say text={d.many} />
        </p>
      )}
      <div className="row wrap">
        <Button kind="main" icon="play" disabled={!any} onClick={() => void start()}>
          <Say text={d.play} />
        </Button>
        <Button icon="pause" onClick={stop}>
          <Say text={d.stop} />
        </Button>
      </div>
      <Choice
        label={say(d.speed)}
        value={made.speed}
        options={[
          { value: 0.6, label: say(d.slow) },
          { value: 0.42, label: say(d.mid) },
          { value: 0.28, label: say(d.quick) },
        ]}
        set={(speed) => {
          stop();
          save({ ...made, speed });
        }}
      />
      <Choice
        label={say(d.start)}
        value={-1}
        options={d.ideas.map((x, i) => ({ value: i, label: say(x.name) }))}
        set={(i) => {
          // An idea never replaces something that the Player made. It opens as a new piece.
          if (any && !full) add({ ...made, rows: d.ideas[i].rows });
          else if (!any) save({ ...made, rows: d.ideas[i].rows });
        }}
      />
      <div className="b-scroll">
        <table style={{ borderCollapse: 'separate', borderSpacing: 3 }}>
          <tbody>
            {ROWS.map((r) => {
              const s = soundOf(`${r}.mp3`);
              return (
                <tr key={r}>
                  <th
                    style={{
                      position: 'sticky',
                      left: 0,
                      background: 'var(--paper)',
                      textAlign: 'left',
                      minWidth: '9rem',
                      zIndex: 1,
                    }}
                  >
                    <button
                      type="button"
                      className="b-sq"
                      style={{ width: '100%', padding: '0 .5rem', textAlign: 'left' }}
                      aria-label={`${say(d.hear)}: ${say(s.name)}`}
                      onClick={() => void playRecording(s.file)}
                    >
                      ▶ <Say text={s.name} />
                    </button>
                  </th>
                  {Array.from({ length: BEATS }, (_, b) => {
                    const on = !!made.rows[r]?.includes(b);
                    return (
                      <td key={b} style={{ padding: 0 }}>
                        <button
                          type="button"
                          className="b-sq"
                          aria-pressed={on}
                          aria-label={`${say(s.name)}, ${say(d.beat)} ${b + 1}`}
                          style={{
                            background: on ? '#0b6078' : b % 4 === 0 ? '#e9f7fa' : '#fff',
                            color: '#fff',
                            outline: beat === b ? '3px solid #f2b632' : undefined,
                          }}
                          onClick={() => toggle(r, b)}
                        >
                          {on ? '●' : ''}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <h3>
        <Say text={d.pattern} />
      </h3>
      <div style={{ position: 'relative' }}>
        <canvas
          ref={canvas}
          width={720}
          height={150}
          role="img"
          aria-label={`${say(d.patternLabel)} ${inWords || say(d.empty)}`}
          style={{ width: '100%', borderRadius: 12 }}
        />
        {beat >= 0 && (
          <span
            aria-hidden="true"
            style={{
              position: 'absolute',
              top: 0,
              bottom: 0,
              left: `${((beat * made.speed) / length(made)) * 100}%`,
              width: 4,
              background: '#f2b632',
            }}
          />
        )}
      </div>
      {any && (
        <Good>
          <Say text={d.saved} />
        </Good>
      )}
      <p>
        {[
          ...new Set(SOUNDS.filter((s) => ROWS.includes(s.file.replace('.mp3', ''))).map((s) => s.source)),
        ].map((s) => (
          <span key={s}>
            <Source id={s} />{' '}
          </span>
        ))}
      </p>
    </>
  );
}
