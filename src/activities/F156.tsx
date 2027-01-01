import { useEffect, useRef, useState } from 'react';
import { play } from '../audio/sound';
import { creature, say, t } from '../content';
import { listPhotos } from '../game/photos';
import { useProfile } from '../game/store';
import { useSeed } from './b-shared';
import {
  Button,
  Choice,
  Good,
  ReadButton,
  Say,
  Toggle,
  shuffled,
  thumb,
  type ActivityProps,
  type Text,
} from './kit';
import './b.css';

type Data = Record<
  | 'choose'
  | 'none'
  | 'size'
  | 'start'
  | 'how'
  | 'piece'
  | 'row'
  | 'col'
  | 'space'
  | 'full'
  | 'chosen'
  | 'no'
  | 'yes'
  | 'hint'
  | 'here'
  | 'done'
  | 'other'
  | 'guide'
  | 'stay'
  | 'tray'
  | 'board',
  Text
> & { demo: string[] };
interface Picture {
  id: string;
  src: string;
  name: string;
}
const [W, H] = [480, 360];
const SIZES = [
  [3, 2],
  [4, 3],
  [6, 4],
] as const;

/** One edge of a piece from `a` to `b`, with a round tab to one side. `s` is 0 for a straight outer edge. */
function edge(a: [number, number], b: [number, number], s: number) {
  if (!s) return `L${b[0]} ${b[1]}`;
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
  const k = Math.min(1, 95 / Math.hypot(dx, dy));
  const p = (u: number, v: number) =>
    `${(a[0] + dx * (0.5 + (u - 0.5) * k) + dy * v * s * k).toFixed(1)} ${(a[1] + dy * (0.5 + (u - 0.5) * k) - dx * v * s * k).toFixed(1)}`;
  return `L${p(0.36, 0)} C${p(0.46, 0.02)} ${p(0.4, 0.09)} ${p(0.38, 0.14)} C${p(0.34, 0.29)} ${p(0.66, 0.29)} ${p(0.62, 0.14)} C${p(0.6, 0.09)} ${p(0.54, 0.02)} ${p(0.64, 0)} L${b[0]} ${b[1]}`;
}
function shape(i: number, cols: number, rows: number, seed: number) {
  const c = i % cols;
  const r = Math.floor(i / cols);
  const [w, h] = [W / cols, H / rows];
  const way = (n: number) => ((Math.imul(n + 3, seed * 2 + 1) >>> 4) % 2 ? 1 : -1);
  const [x, y] = [c * w, r * h];
  const across = (rr: number) => (rr === 0 || rr === rows ? 0 : way(rr * 31 + c));
  const down = (cc: number) => (cc === 0 || cc === cols ? 0 : way(cc * 57 + r * 7 + 500));
  const q: [number, number][] = [
    [x, y],
    [x + w, y],
    [x + w, y + h],
    [x, y + h],
  ];
  return `M${x} ${y} ${edge(q[0], q[1], across(r))} ${edge(q[1], q[2], down(c + 1))} ${edge(q[2], q[3], -across(r + 1))} ${edge(q[3], q[0], -down(c))}z`;
}
function PieceArt({
  i,
  cols,
  rows,
  seed,
  src,
}: {
  i: number;
  cols: number;
  rows: number;
  seed: number;
  src: string;
}) {
  const p = shape(i, cols, rows, seed);
  const id = `jig-${cols}-${i}`;
  return (
    <g>
      <clipPath id={id}>
        <path d={p} />
      </clipPath>
      <g clipPath={`url(#${id})`}>
        <rect width={W} height={H} fill="url(#jigsea)" />
        <image href={src} width={W} height={H} preserveAspectRatio="xMidYMid slice" />
      </g>
      <path d={p} fill="none" stroke="#0c2b38" strokeWidth="1.8" />
    </g>
  );
}
function Jigsaw({
  d,
  pic,
  cols,
  rows,
  finish,
}: {
  d: Data;
  pic: Picture;
  cols: number;
  rows: number;
  finish: () => void;
}) {
  const [seed] = useSeed();
  const total = cols * rows;
  const order = shuffled(
    Array.from({ length: total }, (_, i) => i),
    seed,
  );
  const [placed, setPlaced] = useState<number[]>([]);
  const [held, setHeld] = useState<number | null>(null);
  const [note, setNote] = useState<'' | 'no' | 'yes'>('');
  const [hint, setHint] = useState(false);
  const [guide, setGuide] = useState(true);
  const [drag, setDrag] = useState<{ x: number; y: number } | null>(null);
  const from = useRef<[number, number] | null>(null);
  const done = placed.length === total;
  const cell = (i: number) => `${say(d.row)} ${Math.floor(i / cols) + 1}, ${say(d.col)} ${(i % cols) + 1}`;
  const number = (i: number) => order.indexOf(i) + 1;
  const put = (space: number, piece = held) => {
    if (piece === null || placed.includes(space)) return;
    setHint(false);
    if (piece !== space) {
      setNote('no');
      play('hint');
      return;
    }
    const next = [...placed, piece];
    setPlaced(next);
    setHeld(null);
    setNote('yes');
    play(next.length === total ? 'right' : 'tap');
    if (next.length === total) finish();
  };
  const view = (i: number) => {
    const [w, h] = [W / cols, H / rows];
    const pad = Math.min(95, w) * 0.27;
    return `${(i % cols) * w - pad} ${Math.floor(i / cols) * h - pad} ${w + pad * 2} ${h + pad * 2}`;
  };
  const size = cols === 3 ? 150 : cols === 4 ? 122 : 92;
  return (
    <>
      <svg width="0" height="0" style={{ position: 'absolute' }} aria-hidden="true">
        <linearGradient id="jigsea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#c5f0f5" />
          <stop offset="0.6" stopColor="#4fa9c2" />
          <stop offset="1" stopColor="#d9c48f" />
        </linearGradient>
      </svg>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <div className="b-two">
        <div>
          <section className="b-jig" aria-label={say(d.board)} style={{ aspectRatio: `${W} / ${H}` }}>
            <svg
              viewBox={`0 0 ${W} ${H}`}
              style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
              aria-hidden="true"
            >
              {guide && (
                <>
                  <rect width={W} height={H} fill="url(#jigsea)" opacity="0.25" />
                  <image
                    href={pic.src}
                    width={W}
                    height={H}
                    opacity="0.28"
                    preserveAspectRatio="xMidYMid slice"
                  />
                </>
              )}
              {placed.map((i) => (
                <PieceArt key={i} i={i} cols={cols} rows={rows} seed={seed} src={pic.src} />
              ))}
              {hint && held !== null && (
                <path
                  d={shape(held, cols, rows, seed)}
                  fill="#ffd873"
                  fillOpacity="0.55"
                  stroke="#0c2b38"
                  strokeWidth="5"
                  strokeDasharray="9 6"
                />
              )}
            </svg>
            {Array.from({ length: total }, (_, i) => (
              <button
                key={i}
                type="button"
                data-space={i}
                aria-label={`${say(d.space)} ${cell(i)}${placed.includes(i) ? `, ${say(d.full)}` : ''}`}
                aria-disabled={placed.includes(i)}
                style={{
                  left: `${((i % cols) * 100) / cols}%`,
                  top: `${(Math.floor(i / cols) * 100) / rows}%`,
                  width: `${100 / cols}%`,
                  height: `${100 / rows}%`,
                  minHeight: 0,
                  minWidth: 0,
                  borderColor: placed.includes(i) ? 'transparent' : undefined,
                }}
                onClick={() => put(i)}
              />
            ))}
          </section>
          {!done && <Toggle label={say(d.guide)} on={guide} set={setGuide} />}
        </div>
        <div>
          <div aria-live="polite">
            {done ? (
              <Good>
                <b>
                  <Say text={d.done} />
                </b>{' '}
                {pic.name}
              </Good>
            ) : (
              <>
                {note && (
                  <p className="note">
                    <Say text={d[note]} />
                  </p>
                )}
                {held !== null && (
                  <p>
                    <Say text={d.chosen} /> {number(held)}.{' '}
                    {hint && (
                      <b>
                        <Say text={d.here} /> {cell(held)}
                      </b>
                    )}
                  </p>
                )}
              </>
            )}
          </div>
          {held !== null && !hint && (
            <Button onClick={() => setHint(true)}>
              <Say text={d.hint} />
            </Button>
          )}
          {!done && (
            <section className="b-tray" aria-label={say(d.tray)}>
              {order
                .filter((i) => !placed.includes(i))
                .map((i) => (
                  <button
                    key={i}
                    type="button"
                    aria-pressed={held === i}
                    aria-label={`${say(d.piece)} ${number(i)}`}
                    onClick={() => {
                      setHeld(i);
                      setNote('');
                      if (held !== i) setHint(false);
                    }}
                    onPointerDown={(e) => {
                      if (e.pointerType !== 'mouse' && held !== i) return;
                      from.current = [e.clientX, e.clientY];
                      e.currentTarget.setPointerCapture(e.pointerId);
                      setHeld(i);
                    }}
                    onPointerMove={(e) => {
                      const f = from.current;
                      if (f && (drag || Math.hypot(e.clientX - f[0], e.clientY - f[1]) > 8))
                        setDrag({ x: e.clientX, y: e.clientY });
                    }}
                    onPointerUp={(e) => {
                      from.current = null;
                      if (!drag) return;
                      setDrag(null);
                      const s = document
                        .elementsFromPoint(e.clientX, e.clientY)
                        .find((x) => x instanceof HTMLElement && x.dataset.space);
                      if (s) put(Number((s as HTMLElement).dataset.space), i);
                    }}
                    onPointerCancel={() => {
                      from.current = null;
                      setDrag(null);
                    }}
                  >
                    <svg
                      width={size}
                      height={(size * (H / rows + 40)) / (W / cols + 40)}
                      viewBox={view(i)}
                      aria-hidden="true"
                      style={drag && held === i ? { opacity: 0.3 } : undefined}
                    >
                      <PieceArt i={i} cols={cols} rows={rows} seed={seed} src={pic.src} />
                    </svg>
                  </button>
                ))}
            </section>
          )}
        </div>
      </div>
      {drag && held !== null && (
        <svg
          width={size * 1.3}
          viewBox={view(held)}
          aria-hidden="true"
          style={{
            position: 'fixed',
            left: drag.x,
            top: drag.y,
            transform: 'translate(-50%,-50%)',
            pointerEvents: 'none',
            zIndex: 99,
          }}
        >
          <PieceArt i={held} cols={cols} rows={rows} seed={seed} src={pic.src} />
        </svg>
      )}
    </>
  );
}
export default function F156({ data, finish }: ActivityProps) {
  const d = data as Data;
  const me = useProfile()?.id;
  const [photos, setPhotos] = useState<Awaited<ReturnType<typeof listPhotos>> | null>(null);
  const [pic, setPic] = useState<Picture | null>(null);
  const [size, setSize] = useState(0);
  const [on, setOn] = useState(false);
  useEffect(() => {
    if (me) void listPhotos(me).then(setPhotos);
  }, [me]);
  const demo = d.demo.map((id) => ({ id, src: thumb(id), name: creature(id).name }));
  const mine = (photos ?? []).map((p, i) => ({
    id: p.id,
    src: p.image,
    name:
      p.creature && creature(p.creature)
        ? t('photoOf', { name: creature(p.creature).name })
        : `${t('photoView')} ${i + 1}`,
  }));
  if (on && pic)
    return (
      <>
        <Jigsaw
          key={`${pic.id}-${size}`}
          d={d}
          pic={pic}
          cols={SIZES[size][0]}
          rows={SIZES[size][1]}
          finish={finish}
        />
        <Button icon="camera" onClick={() => setOn(false)}>
          <Say text={d.other} />
        </Button>
      </>
    );
  return (
    <>
      <h3>
        <Say text={d.choose} />
      </h3>
      {photos?.length === 0 && (
        <p className="note">
          <Say text={d.none} /> <ReadButton small text={d.none} />
        </p>
      )}
      <ul className="b-cards">
        {[...mine, ...demo].map((p) => (
          <li key={p.id}>
            <button type="button" aria-pressed={pic?.id === p.id} onClick={() => setPic(p)}>
              <img
                src={p.src}
                alt=""
                width="150"
                height="112"
                style={{
                  objectFit: 'cover',
                  borderRadius: 8,
                  background: 'linear-gradient(#c5f0f5,#4fa9c2)',
                }}
              />
              <span>{p.name}</span>
            </button>
          </li>
        ))}
      </ul>
      <p>
        <small>
          <Say text={d.stay} />
        </small>
      </p>
      <Choice
        label={say(d.size)}
        value={size}
        options={SIZES.map(([a, b], i) => ({ value: i, label: String(a * b) }))}
        set={setSize}
      />
      <Button kind="main" disabled={!pic} onClick={() => setOn(true)}>
        <Say text={d.start} />
      </Button>
    </>
  );
}
