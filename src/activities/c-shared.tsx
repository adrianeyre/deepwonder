import { useEffect, useState, type ReactNode } from 'react';
import map from '../../content/map.json';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { say } from '../content';
import { Icon, ReadButton, Say, Source, thumb, type Note, type Text } from './kit';
import './c.css';

export type { Note, Text };

/** A question inside an activity. With `open`, every answer is fine and has its own reply. */
export interface Quest {
  ask: Text;
  options: Text[];
  answer?: number;
  replies?: Text[];
  hint?: Text;
  why?: Text;
  source?: string;
  fact?: boolean;
}
export function Ask({ q, onDone, done }: { q: Quest; onDone?: (picked: number) => void; done?: boolean }) {
  const [picked, setPicked] = useState<number | null>(null);
  const [tried, setTried] = useState<number[]>([]);
  const open = q.answer === undefined;
  const solved = picked !== null || !!done;
  const shown = picked ?? q.answer ?? 0;
  const reply = open ? q.replies?.[shown] : q.why;
  return (
    <div className="c-ask">
      <p className="lead">
        <Say text={q.ask} /> <ReadButton small text={[q.ask, ...q.options]} />
      </p>
      <ul className="options">
        {q.options.map((o, i) => (
          <li key={i}>
            <button
              type="button"
              className={solved && shown === i ? 'right' : ''}
              disabled={tried.includes(i) || (solved && shown !== i)}
              onClick={() => {
                if (solved) return;
                if (!open && i !== q.answer) {
                  setTried((x) => [...x, i]);
                  play('hint');
                  return;
                }
                setPicked(i);
                play('right');
                const r = open ? q.replies?.[i] : q.why;
                if (r) captain(r, true);
                onDone?.(i);
              }}
            >
              <Say text={o} /> {solved && shown === i && <Icon name="tick" />}
            </button>
          </li>
        ))}
      </ul>
      <div aria-live="polite">
        {!solved && tried.length > 0 && q.hint && (
          <p className="note">
            <Say text={q.hint} /> <ReadButton small text={q.hint} />
          </p>
        )}
        {solved && reply && (
          <div className="note good">
            <Say text={reply} /> <ReadButton small text={reply} />
            <br />
            {q.source && <Source id={q.source} />}
          </div>
        )}
      </div>
    </div>
  );
}

/** One line with its source, for lists that would be too heavy with a box each. */
export const Line = ({ note }: { note: Note }) => (
  <p className="c-line">
    <Say text={note.text} /> <ReadButton small text={note.text} />{' '}
    {note.source && <Source id={note.source} />}
  </p>
);

/** Large cards for choosing what to look at. */
export function Cards<T extends { id: string; name: Text }>({
  items,
  value,
  set,
  label,
  picture,
  seen = [],
}: {
  items: T[];
  value: string | null;
  set: (id: string) => void;
  label: Text;
  picture?: (i: T) => ReactNode;
  seen?: string[];
}) {
  return (
    <ul className="c-cards" aria-label={say(label)}>
      {items.map((i) => (
        <li key={i.id}>
          <button type="button" aria-pressed={value === i.id} onClick={() => set(i.id)}>
            {picture?.(i)}
            <b>
              <Say text={i.name} /> {seen.includes(i.id) && <Icon name="tick" size={16} />}
            </b>
          </button>
        </li>
      ))}
    </ul>
  );
}

export type Place = [number, number];
export const X = (lon: number) => lon + 180;
export const Y = (lat: number) => 90 - lat;
/** The coastline, with shapes that cross the date line joined up beyond the edge of the map. */
const LAND = map.path
  .split('M')
  .slice(1)
  .map((part) => {
    let turn = 0;
    let last: number | null = null;
    const pts = part
      .replace('Z', '')
      .split('L')
      .map((xy) => {
        const [x, y] = xy.trim().split(' ').map(Number);
        if (last !== null && Math.abs(x - last) > 180) turn += x > last ? -360 : 360;
        last = x;
        return `${(x + turn).toFixed(1)} ${y}`;
      });
    return `M${pts.join('L')}Z`;
  })
  .join('');
const R = 6371;
/** Great-circle distance between two [longitude, latitude] places, in kilometres. */
export function km(a: Place, b: Place) {
  const r = Math.PI / 180;
  const h =
    Math.sin(((b[1] - a[1]) * r) / 2) ** 2 +
    Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(((b[0] - a[0]) * r) / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
export const along = (p: Place[]) => p.slice(1).reduce((s, x, i) => s + km(p[i], x), 0);

/** The world, or part of it, with a line and some marks. `box` is west, south, east, north. */
export function Chart({
  box = [-180, -80, 180, 84],
  line = [],
  past = [],
  marks = [],
  label,
  tall = 62,
}: {
  box?: [number, number, number, number];
  line?: Place[];
  past?: Place[];
  marks?: { at: Place; name?: string; here?: boolean; done?: boolean }[];
  label: string;
  /** The most of the window that it may fill from top to bottom, in per cent. */
  tall?: number;
}) {
  const [w, s, e, n] = box;
  const width = e - w;
  const height = n - s;
  const u = width / 100;
  const pts = (l: Place[]) => l.map((p) => `${X(p[0]).toFixed(3)},${Y(p[1]).toFixed(3)}`).join(' ');
  return (
    <svg
      className="c-chart"
      style={{ width: `min(100%, ${(tall * width) / height}vh)` }}
      viewBox={`${X(w)} ${Y(n)} ${width} ${height}`}
      role="img"
      aria-label={label}
    >
      <defs>
        <linearGradient id="c-sea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#bfe3ec" />
          <stop offset="1" stopColor="#8cc7d8" />
        </linearGradient>
      </defs>
      <rect x={X(w)} y={Y(n)} width={width} height={height} fill="url(#c-sea)" />
      {[-360, 0, 360].map((dx) => (
        <path
          key={dx}
          d={LAND}
          transform={`translate(${dx})`}
          fill="#efe0b8"
          stroke="#a98f55"
          strokeWidth={u * 0.25}
          strokeLinejoin="round"
        />
      ))}
      {line.length > 1 && (
        <polyline
          points={pts(line)}
          fill="none"
          stroke="#0a4d61"
          strokeWidth={u * 0.45}
          strokeDasharray={`${u * 1.4} ${u}`}
        />
      )}
      {past.length > 1 && (
        <polyline
          points={pts(past)}
          fill="none"
          stroke="#b63d20"
          strokeWidth={u * 0.65}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      )}
      {marks.map((m, i) => (
        <g key={i} transform={`translate(${X(m.at[0])} ${Y(m.at[1])}) scale(${u})`}>
          {m.here && <circle r="3" fill="none" stroke="#0c2b38" strokeWidth="0.5" />}
          <circle
            r="1.7"
            fill={m.here ? '#f2b632' : m.done ? '#1f6b3b' : '#fff'}
            stroke="#0c2b38"
            strokeWidth="0.45"
          />
          {m.done && <path d="M-.8 0l.6.6 1-1.200" stroke="#fff" strokeWidth="0.4" fill="none" />}
          {m.name && (
            <text
              x={X(m.at[0]) > X(w) + width * 0.7 ? -3.6 : 3.6}
              y="1"
              fontSize="3"
              fontWeight="700"
              textAnchor={X(m.at[0]) > X(w) + width * 0.7 ? 'end' : 'start'}
              fill="#0c2b38"
              stroke="#fbf6ea"
              strokeWidth="0.7"
              paintOrder="stroke"
            >
              {m.name}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

const cache = new Map<string, HTMLImageElement>();
/** The game's own pictures of Creatures, ready to be drawn on a canvas. */
export function usePictures(ids: string[]) {
  const all = ids.join(' ');
  useEffect(() => {
    for (const id of all.split(' ').filter(Boolean))
      if (!cache.has(id)) {
        const i = new Image();
        i.src = thumb(id);
        cache.set(id, i);
      }
  }, [all]);
  return (
    g: CanvasRenderingContext2D,
    id: string,
    x: number,
    y: number,
    w: number,
    flip = false,
    turn = 0,
  ) => {
    const i = cache.get(id);
    if (!i?.complete || !i.naturalWidth) return;
    const h = (w * i.naturalHeight) / i.naturalWidth;
    g.save();
    g.translate(x, y);
    g.rotate(turn);
    if (flip) g.scale(-1, 1);
    g.drawImage(i, -w / 2, -h / 2, w, h);
    g.restore();
  };
}

type G = CanvasRenderingContext2D;
export function fill(g: G, x: number, y: number, w: number, h: number, ...c: string[]) {
  const l = g.createLinearGradient(0, y, 0, y + h);
  c.forEach((k, i) => l.addColorStop(c.length === 1 ? 0 : i / (c.length - 1), k));
  g.fillStyle = l;
  g.fillRect(x, y, w, h);
}
export function blob(g: G, x: number, y: number, rx: number, ry: number, c: string, turn = 0) {
  g.fillStyle = c;
  g.beginPath();
  g.ellipse(x, y, rx, ry, turn, 0, 7);
  g.fill();
}
/** Water from the surface down, with soft light from above. */
export function sea(g: G, s: number, w: number, h: number, top = 0, a = '#5fc0d6', b = '#0b5a75') {
  fill(g, 0, top, w, h - top, a, b);
  g.save();
  g.globalAlpha = 0.1;
  g.fillStyle = '#fff';
  for (let i = 0; i < 5; i++) {
    const x = (i + 0.5) * (w / 5) + Math.sin(s * 0.25 + i * 2) * 24;
    g.beginPath();
    g.moveTo(x, top);
    g.lineTo(x + 30, top);
    g.lineTo(x + 90, h);
    g.lineTo(x - 40, h);
    g.fill();
  }
  g.restore();
}
/** A wavy line of water or sand, filled to the bottom. */
export function wave(
  g: G,
  y: number,
  w: number,
  h: number,
  size: number,
  shift: number,
  c: string,
  long = 90,
) {
  g.fillStyle = c;
  g.beginPath();
  g.moveTo(0, h);
  for (let x = 0; x <= w + 8; x += 8) g.lineTo(x, y + Math.sin(x / long + shift) * size);
  g.lineTo(w, h);
  g.fill();
}
/** The same scattered numbers every time, so that nothing jumps about. */
export const spot = (i: number, k = 1) => {
  const v = Math.sin(i * 127.1 * k + k * 311.7) * 43758.5453;
  return v - Math.floor(v);
};
export const num = (n: number) => Math.round(n).toLocaleString('en-GB');
