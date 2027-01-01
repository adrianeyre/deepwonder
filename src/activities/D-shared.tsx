import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { creature, say, t, type Text } from '../content';
import { listPhotos } from '../game/photos';
import type { Photo } from '../game/save';
import { useProfile } from '../game/store';
import { trueDepth } from '../sim/depth';
import { seabed } from '../sim/terrain';
import type { Site } from '../content';
import { Drawing, Icon, thumb } from './kit';

export type Vars = Record<string, string | number>;
export type Ui = Record<string, Text>;
/** Content text with its {gaps} filled in. */
export function fill(x: Text, vars: Vars = {}) {
  let s = say(x);
  for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
/** Short labels of one activity, from the "ui" part of its content file. */
export const words = (ui: Ui) => (key: string, vars?: Vars) => (ui[key] ? fill(ui[key], vars) : key);

/** Creature names that start with the name of a place or a person, which always keeps its capital letter. */
const PROPER =
  /^(Adélie|African|Amazon|Amazonian|Antarctic|Atlantic|Baikal|Bryde|California|Cape|European|Galápagos|Mariana|Mayan|Mexican|Portuguese|Weddell|West Indian|Yucatán)\b/;
/** A Creature's name as it is written in the middle of a sentence. */
export const inSentence = (name: string) =>
  PROPER.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1);

/** Keeps typed text short, on one line and free of control characters. It is only ever shown as text. */
export const clean = (s: string, max: number) =>
  s.replace(/[\p{Cc}\u202a-\u202e\u2066-\u2069]/gu, ' ').slice(0, max);

export function TextBox({
  label,
  value,
  max,
  set,
  long,
}: {
  label: string;
  value: string;
  max: number;
  set: (v: string) => void;
  long?: boolean;
}) {
  const style = {
    width: '100%',
    minHeight: 48,
    font: 'inherit',
    padding: '0.5rem 0.8rem',
    border: '2px solid var(--ink)',
    borderRadius: 12,
    background: '#fff',
    color: '#0c2b38',
  };
  const p = {
    value,
    maxLength: max,
    style,
    autoComplete: 'off',
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      set(clean(e.target.value, max)),
  };
  return (
    <label style={{ display: 'block', margin: '0.5rem 0' }}>
      <span style={{ fontWeight: 700 }}>
        {label} <small aria-hidden="true">{`${value.length}/${max}`}</small>
      </span>
      {long ? <textarea rows={3} {...p} /> : <input type="text" {...p} />}
    </label>
  );
}

export interface Picture {
  key: string;
  src: string;
  name: string;
  photo?: Photo;
}
/** The Player's own photos, then pictures of the Creatures they have Scanned. Nothing leaves the device. */
export function usePictures(models = true): Picture[] | null {
  const p = useProfile();
  const [photos, setPhotos] = useState<Photo[] | null>(null);
  const owner = p?.id ?? '';
  useEffect(() => {
    let live = true;
    void listPhotos(owner).then((x) => live && setPhotos(x));
    return () => {
      live = false;
    };
  }, [owner]);
  const scanned = p?.scanned;
  return useMemo(
    () =>
      photos && [
        ...photos.map((x) => ({
          key: `p:${x.id}`,
          src: x.image,
          name: (x.creature && creature(x.creature)?.name) || t('photoView'),
          photo: x,
        })),
        ...(models
          ? [...new Set(['clownfish', 'green-turtle', 'octopus', ...(scanned ?? [])])]
              .filter((id) => creature(id))
              .map((id) => ({ key: `c:${id}`, src: thumb(id), name: creature(id).name }))
          : []),
      ],
    [photos, scanned, models],
  );
}
export function PicturePicker({
  list,
  value,
  set,
  label,
}: {
  list: Picture[];
  value: string | null;
  set: (k: string) => void;
  label: string;
}) {
  return (
    <fieldset className="choice">
      <legend>{label}</legend>
      <div style={{ maxHeight: 250, overflow: 'auto', padding: 4 }}>
        {list.map((p) => (
          <button
            key={p.key}
            type="button"
            aria-pressed={value === p.key}
            onClick={() => set(p.key)}
            style={{ display: 'grid', justifyItems: 'center', width: 122, fontSize: '0.9rem', padding: 5 }}
          >
            <img
              src={p.src}
              alt=""
              width={106}
              height={72}
              style={{ objectFit: 'contain', background: '#d9eef4', borderRadius: 8 }}
            />
            <span>
              {p.photo && <Icon name="camera" size={14} />} {p.name}
            </span>
          </button>
        ))}
      </div>
    </fieldset>
  );
}

/** Four large arrow buttons that do the same as the arrow keys. */
export function Pad({
  move,
  labels,
  middle,
}: {
  move: (dx: number, dy: number) => void;
  /** Up, down, left, right. */
  labels: [string, string, string, string];
  middle?: ReactNode;
}) {
  const b = (dx: number, dy: number, i: number, turn: number, area: string) => (
    <button
      type="button"
      className="btn round"
      aria-label={labels[i]}
      style={{ gridArea: area, width: 52, minHeight: 52 }}
      onClick={() => move(dx, dy)}
    >
      <span style={{ display: 'inline-flex', transform: `rotate(${turn}deg)` }}>
        <Icon name="up" />
      </span>
    </button>
  );
  return (
    <div
      style={{
        display: 'inline-grid',
        gap: 4,
        gridTemplateAreas: "'. u .' 'l m r' '. d .'",
        placeItems: 'center',
      }}
    >
      {b(0, -1, 0, 0, 'u')}
      {b(-1, 0, 2, -90, 'l')}
      {b(1, 0, 3, 90, 'r')}
      {b(0, 1, 1, 180, 'd')}
      <div style={{ gridArea: 'm' }}>{middle}</div>
    </div>
  );
}
export const ARROWS: Record<string, [number, number] | undefined> = {
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
};
/** Makes its contents one stop for the Tab key, with the arrow keys moving something inside. */
export function KeyArea({
  label,
  move,
  onKey,
  children,
}: {
  label: string;
  move?: (dx: number, dy: number, big: boolean) => void;
  onKey?: (key: string) => boolean;
  children: ReactNode;
}) {
  return (
    // The picture takes the focus so that the arrow keys can move things in it. Buttons do the same job beside it.
    // oxlint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div
      role="application"
      aria-label={label}
      // oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      style={{ borderRadius: 16 }}
      onKeyDown={(e) => {
        if (e.target !== e.currentTarget) return;
        const d = ARROWS[e.key];
        if (d && move) {
          e.preventDefault();
          move(d[0], d[1], e.shiftKey);
        } else if (onKey?.(e.key)) e.preventDefault();
      }}
    >
      {children}
    </div>
  );
}

export const depthAt = (s: Site, x: number, z: number) => trueDepth(s.depthScale, seabed(s.terrain, x, z));
const chartCache = new Map<string, HTMLCanvasElement>();
const mix = (a: number[], b: number[], k: number) => a.map((v, i) => Math.round(v + (b[i] - v) * k));
/** Colour of the seabed on a chart: pale where it is shallow, dark where it is deep. */
export const chartColour = (k: number) => {
  const stops = [
    [240, 226, 178],
    [150, 214, 214],
    [62, 150, 180],
    [22, 84, 124],
    [10, 44, 78],
  ];
  const v = Math.max(0, Math.min(0.999, k)) * (stops.length - 1);
  return `rgb(${mix(stops[Math.floor(v)], stops[Math.floor(v) + 1], v % 1).join(' ')})`;
};
/** A picture of the real shape of a Dive Site's seabed from above, with lines of equal depth. */
export function chartOf(s: Site): HTMLCanvasElement {
  const had = chartCache.get(s.id);
  if (had) return had;
  const n = 128;
  const c = document.createElement('canvas');
  c.width = c.height = n * 4;
  const g = c.getContext('2d')!;
  const { half, shallow, deep } = s.terrain;
  const h: number[][] = [];
  for (let j = 0; j <= n; j++) {
    h.push([]);
    for (let i = 0; i <= n; i++)
      h[j].push(-seabed(s.terrain, (i / n) * 2 * half - half, (j / n) * 2 * half - half));
  }
  const step = Math.max(1, (deep - shallow) / 8);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const d = h[j][i];
      g.fillStyle = d <= 0 ? '#e2cf98' : chartColour((d - Math.max(0, shallow)) / (deep - shallow));
      g.fillRect(i * 4, j * 4, 4.5, 4.5);
      const b = Math.floor(d / step);
      if (b !== Math.floor(h[j][i + 1] / step) || b !== Math.floor(h[j + 1][i] / step)) {
        g.fillStyle = 'rgba(255,255,255,.4)';
        g.fillRect(i * 4 + 1, j * 4 + 1, 2.4, 2.4);
      }
    }
  chartCache.set(s.id, c);
  return c;
}
export interface Mark {
  x: number;
  z: number;
  text: string;
  colour?: string;
}
/** A chart of one Dive Site. Tap it, or use the arrow keys, to move the marker. North is at the top. */
export function SeaMap({
  site,
  at,
  move,
  marks = [],
  route = [],
  label,
  path = [],
}: {
  site: Site;
  at: [number, number];
  move: (x: number, z: number) => void;
  marks?: Mark[];
  route?: [number, number][];
  path?: [number, number][];
  label: string;
}) {
  const size = 480;
  const half = site.terrain.half;
  const px = (v: number) => ((v + half) / (2 * half)) * size;
  const keep = (v: number) => Math.max(-half + 3, Math.min(half - 3, v));
  const chart = useMemo(() => chartOf(site), [site]);
  return (
    <KeyArea
      label={label}
      move={(dx, dy, big) => {
        const s = (half / 20) * (big ? 4 : 1);
        move(keep(at[0] + dx * s), keep(at[1] + dy * s));
      }}
    >
      <div style={{ maxWidth: 520, margin: '0 auto' }}>
        <Drawing
          label={label}
          width={size}
          height={size}
          onPoint={(x, y, ph) => {
            if (ph === 'down') move(keep((x / size) * 2 * half - half), keep((y / size) * 2 * half - half));
          }}
          draw={(g, s) => {
            g.drawImage(chart, 0, 0, size, size);
            const line = (pts: [number, number][], colour: string, dash: number[]) => {
              if (pts.length < 2) return;
              g.lineCap = g.lineJoin = 'round';
              for (const [w, c] of [
                [7, 'rgba(6,42,56,.75)'],
                [3.5, colour],
              ] as const) {
                g.setLineDash(w === 7 ? [] : dash);
                g.lineWidth = w;
                g.strokeStyle = c;
                g.beginPath();
                pts.forEach(([a, b], i) => (i ? g.lineTo(px(a), px(b)) : g.moveTo(px(a), px(b))));
                g.stroke();
              }
              g.setLineDash([]);
            };
            line(path, '#e9f7fa', [3, 7]);
            line(route, '#f2b632', []);
            for (const m of marks) disc(g, px(m.x), px(m.z), m.text, m.colour ?? '#f2b632');
            const [cx, cy] = [px(at[0]), px(at[1])];
            const r = 15 + Math.sin(s * 2) * 2;
            for (const [w, c] of [
              [6, '#062a38'],
              [2.5, '#fff'],
            ] as const) {
              g.lineWidth = w;
              g.strokeStyle = c;
              g.beginPath();
              g.arc(cx, cy, r, 0, 7);
              g.moveTo(cx - r - 8, cy);
              g.lineTo(cx - 5, cy);
              g.moveTo(cx + 5, cy);
              g.lineTo(cx + r + 8, cy);
              g.moveTo(cx, cy - r - 8);
              g.lineTo(cx, cy - 5);
              g.moveTo(cx, cy + 5);
              g.lineTo(cx, cy + r + 8);
              g.stroke();
            }
            disc(g, size - 26, 26, t('point-N'), '#fff');
          }}
        />
      </div>
    </KeyArea>
  );
}
export const FONT = 'Atkinson, system-ui, sans-serif';
export function disc(
  g: CanvasRenderingContext2D,
  x: number,
  y: number,
  text: string,
  colour: string,
  r = 14,
) {
  g.beginPath();
  g.arc(x, y, r, 0, 7);
  g.fillStyle = colour;
  g.fill();
  g.lineWidth = 2.5;
  g.strokeStyle = '#062a38';
  g.stroke();
  g.fillStyle = '#062a38';
  g.font = `700 ${r * 1.15}px ${FONT}`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(text, x, y + 1);
}
export function tag(
  g: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  size = 15,
  align: 'left' | 'center' | 'right' = 'center',
) {
  g.font = `700 ${size}px ${FONT}`;
  const w = g.measureText(text).width + size;
  const left = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
  g.fillStyle = 'rgba(6,42,56,.86)';
  g.beginPath();
  g.roundRect(left, y - size * 0.85, w, size * 1.7, 6);
  g.fill();
  g.fillStyle = '#fff';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(text, left + w / 2, y + 1);
}
/** Clear water with light from above, for the background of a drawing. */
export function water(
  g: CanvasRenderingContext2D,
  w: number,
  h: number,
  s: number,
  top = '#6cc3d8',
  low = '#0b4a66',
) {
  const c = g.createLinearGradient(0, 0, 0, h);
  c.addColorStop(0, top);
  c.addColorStop(1, low);
  g.fillStyle = c;
  g.fillRect(0, 0, w, h);
  g.save();
  g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 6; i++) {
    const x = ((i * 0.19 + 0.04) % 1) * w + Math.sin(s * 0.22 + i * 1.7) * 24;
    const b = g.createLinearGradient(0, 0, 0, h * 0.85);
    b.addColorStop(0, `rgba(255,255,255,${0.09 + 0.03 * Math.sin(s * 0.3 + i)})`);
    b.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = b;
    g.beginPath();
    g.moveTo(x, 0);
    g.lineTo(x + 34, 0);
    g.lineTo(x + 110, h);
    g.lineTo(x + 10, h);
    g.fill();
  }
  g.restore();
}
/** Pictures for a canvas, loaded once. */
export function useImages(srcs: string[]) {
  const [, tick] = useState(0);
  const all = useRef(new Map<string, HTMLImageElement>());
  const key = srcs.join('|');
  useEffect(() => {
    let live = true;
    for (const s of key.split('|')) {
      if (!s || all.current.has(s)) continue;
      const i = new Image();
      i.onload = () => live && tick((n) => n + 1);
      i.src = s;
      all.current.set(s, i);
    }
    return () => {
      live = false;
    };
  }, [key]);
  return (s: string) => {
    const i = all.current.get(s);
    return i?.complete && i.naturalWidth ? i : null;
  };
}
/** Plays a canvas game forward. Gives the time since the last picture, already slowed for reduced motion. */
export function useStep() {
  const last = useRef(0);
  return (s: number) => {
    const dt = Math.max(0, Math.min(0.1, s - last.current));
    last.current = s;
    return dt;
  };
}
/** A picture tile for anything that can be chosen. */
export function Tiles<T extends string>({
  label,
  options,
  value,
  set,
}: {
  label: string;
  options: { value: T; label: string; art?: ReactNode; note?: string }[];
  value: T | T[] | null;
  set: (v: T) => void;
}) {
  return (
    <fieldset className="choice">
      <legend>{label}</legend>
      <div>
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            aria-pressed={Array.isArray(value) ? value.includes(o.value) : value === o.value}
            onClick={() => set(o.value)}
            style={
              o.art || o.note
                ? {
                    display: 'grid',
                    justifyItems: o.art ? 'center' : 'start',
                    padding: o.art ? 8 : '0.5rem 1rem',
                  }
                : undefined
            }
          >
            {o.art}
            <span>{o.label}</span>
            {o.note && <span style={{ fontWeight: 400, fontSize: '0.875rem' }}>{o.note}</span>}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
/** A bar that says in words how much of what is needed is there. */
export function Meter({
  name,
  have,
  need,
  show,
  ok,
  status,
}: {
  name: string;
  have: number;
  need: number;
  show: string;
  ok: boolean;
  status: string;
}) {
  const top = Math.max(have, need, 1e-9) * 1.1;
  return (
    <div style={{ margin: '0.6rem 0' }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0 1rem', justifyContent: 'space-between' }}>
        <b>{name}</b>
        <span>
          {show}{' '}
          <b>
            <Icon name={ok ? 'tick' : 'tool'} size={16} /> {status}
          </b>
        </span>
      </div>
      <div
        aria-hidden="true"
        style={{
          position: 'relative',
          height: 18,
          borderRadius: 9,
          background: '#dccfae',
          overflow: 'hidden',
        }}
      >
        <i
          style={{
            position: 'absolute',
            inset: 0,
            width: `${(have / top) * 100}%`,
            background: ok ? '#1f6b3b' : '#b63d20',
          }}
        />
        <i
          style={{
            position: 'absolute',
            top: 0,
            bottom: 0,
            left: `${(need / top) * 100}%`,
            width: 4,
            background: '#0c2b38',
          }}
        />
      </div>
    </div>
  );
}
export const uid = () => crypto.randomUUID().slice(0, 8);
export const swap = <T,>(list: T[], i: number, j: number) => {
  if (j < 0 || j >= list.length) return list;
  const out = [...list];
  [out[i], out[j]] = [out[j], out[i]];
  return out;
};
