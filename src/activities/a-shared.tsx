import type { CSSProperties, ReactNode } from 'react';
import { say } from '../content';
import { Facts, Good, Predict, ReadButton, Say, thumb, type Note, type Text } from './kit';
import './a.css';

/** The content file that every activity in this set has in common. */
export interface Words {
  ui: Record<string, Text>;
  facts: Note[];
  predict?: { ask: Text; options: Text[]; reply?: Text[] };
}
type Vars = Record<string, string | number>;
/** Text at the Player's reading level, with `{name}` replaced from vars. */
export function fill(text: Text, vars?: Vars) {
  let s = say(text);
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
/** Looks up a line of an activity's own words. */
export const words = (d: { ui: Record<string, Text> }) => (key: string, vars?: Vars) => fill(d.ui[key], vars);
export const num = (n: number, digits = 0) =>
  n.toLocaleString('en-GB', { maximumFractionDigits: digits, minimumFractionDigits: digits });
export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
export const mix = (a: number, b: number, k: number) => a + (b - a) * k;
/** The value of a table of [x, y] rows at x, in straight lines between the rows. */
export function along(table: number[][], x: number) {
  if (x <= table[0][0]) return table[0][1];
  for (let i = 1; i < table.length; i++)
    if (x <= table[i][0])
      return mix(table[i - 1][1], table[i][1], (x - table[i - 1][0]) / (table[i][0] - table[i - 1][0]));
  return table[table.length - 1][1];
}

/** Lead text with a button that reads it aloud. */
export const Lead = ({ text }: { text: Text }) => (
  <p className="lead">
    <Say text={text} /> <ReadButton small text={text} />
  </p>
);
/** What was found out, once the Player has done the main thing. */
export const Found = ({ title, text, notes }: { title?: Text; text?: Text; notes?: Note[] }) => (
  <Good>
    {title && (
      <b>
        <Say text={title} />
      </b>
    )}
    {text && (
      <p>
        <Say text={text} /> <ReadButton small text={text} />
      </p>
    )}
    {notes && <Facts notes={notes} />}
  </Good>
);
export function Guess({ d, children }: { d: Words; children: (n: number) => ReactNode }) {
  const p = d.predict!;
  return (
    <Predict ask={p.ask} options={p.options}>
      {children}
    </Predict>
  );
}
/** Compares the prediction with what happened, without any marks. */
export const Reply = ({ d, picked }: { d: Words; picked: number }) =>
  d.predict?.reply ? (
    <p className="note" aria-live="polite">
      <Say text={d.predict.reply[picked]} />
    </p>
  ) : null;
/** A row of readings. */
export const Readings = ({ list }: { list: [label: string, value: string][] }) => (
  <dl className="a-readings">
    {list.map(([k, v]) => (
      <div key={k}>
        <dt>{k}</dt>
        <dd>{v}</dd>
      </div>
    ))}
  </dl>
);
/** A bar with its value in words, so that nothing depends on colour. */
export const Bar = ({
  label,
  value,
  of = 100,
  text,
  colour = '#0b6078',
}: {
  label: string;
  value: number;
  of?: number;
  text: string;
  colour?: string;
}) => (
  <div className="a-bar">
    <span>{label}</span>
    <i style={{ '--w': `${clamp((value / of) * 100, 0, 100)}%`, '--c': colour } as CSSProperties} />
    <b>{text}</b>
  </div>
);
/** Goals to try in any order. A tick and a word show which are done. */
export const Goals = ({
  list,
  done,
  word,
}: {
  list: { id: string; text: Text }[];
  done: string[];
  word: Text;
}) => (
  <ul className="a-goals">
    {list.map((g) => (
      <li key={g.id} className={done.includes(g.id) ? 'done' : ''}>
        <span aria-hidden="true">{done.includes(g.id) ? '✓' : '○'}</span> <Say text={g.text} />{' '}
        {done.includes(g.id) && (
          <b>
            <Say text={word} />
          </b>
        )}
      </li>
    ))}
  </ul>
);

type G = CanvasRenderingContext2D;
export const INK = '#0c2b38';
export function sea(g: G, x: number, y: number, w: number, h: number, top = '#7fd0e0', bottom = '#0a4d61') {
  const f = g.createLinearGradient(0, y, 0, y + h);
  f.addColorStop(0, top);
  f.addColorStop(1, bottom);
  g.fillStyle = f;
  g.fillRect(x, y, w, h);
}
export function sky(g: G, w: number, h: number) {
  const f = g.createLinearGradient(0, 0, 0, h);
  f.addColorStop(0, '#bfe3f2');
  f.addColorStop(1, '#eef8fa');
  g.fillStyle = f;
  g.fillRect(0, 0, w, h);
}
export function sand(g: G, w: number, h: number, y: number, seed = 1) {
  const f = g.createLinearGradient(0, y, 0, h);
  f.addColorStop(0, '#e3cf9d');
  f.addColorStop(1, '#a98f5b');
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(0, h);
  for (let x = 0; x <= w; x += 12)
    g.lineTo(x, y + Math.sin(x * 0.021 + seed) * 5 + Math.sin(x * 0.053) * 2.5);
  g.lineTo(w, h);
  g.fill();
}
/** Words on a picture, on a pale label so that they can always be read. */
export function tag(
  g: G,
  text: string,
  x: number,
  y: number,
  {
    size = 16,
    align = 'center',
    dark = false,
  }: { size?: number; align?: 'left' | 'center' | 'right'; dark?: boolean } = {},
) {
  // A narrow screen shrinks the whole picture, so its words are drawn larger to stay readable.
  const at = g.getTransform();
  const wide = g.canvas.width / at.a;
  size = clamp((10.5 * wide) / (g.canvas.clientWidth || wide), size, size * 1.6);
  g.font = `600 ${size}px Atkinson, system-ui, sans-serif`;
  const w = g.measureText(text).width + size * 0.9;
  const from = -at.e / at.a;
  const left = clamp(
    align === 'center' ? x - w / 2 : align === 'right' ? x - w : x,
    from + 3,
    Math.max(from + 3, from + wide - w - 3),
  );
  g.fillStyle = dark ? 'rgba(4,28,39,.86)' : 'rgba(251,246,234,.94)';
  g.beginPath();
  g.roundRect(left, y - size * 0.8, w, size * 1.6, size * 0.5);
  g.fill();
  g.fillStyle = dark ? '#fbf6ea' : INK;
  g.textAlign = 'left';
  g.textBaseline = 'middle';
  g.fillText(text, left + size * 0.45, y + 1);
}
export function arrow(g: G, x: number, y: number, dx: number, dy: number, colour = INK, width = 4) {
  const l = Math.hypot(dx, dy);
  if (l < 1) return;
  const a = Math.atan2(dy, dx);
  const head = Math.min(l, width * 3);
  g.save();
  g.translate(x, y);
  g.rotate(a);
  g.strokeStyle = g.fillStyle = colour;
  g.lineWidth = width;
  g.lineCap = 'butt';
  g.beginPath();
  g.moveTo(0, 0);
  g.lineTo(l - head, 0);
  g.stroke();
  g.beginPath();
  g.moveTo(l, 0);
  g.lineTo(l - head, head * 0.55);
  g.lineTo(l - head, -head * 0.55);
  g.fill();
  g.restore();
}
export function ball(g: G, x: number, y: number, r: number, colour: string, light = '#ffffff') {
  const f = g.createRadialGradient(x - r * 0.35, y - r * 0.4, r * 0.08, x, y, r);
  f.addColorStop(0, light);
  f.addColorStop(0.35, colour);
  f.addColorStop(1, colour);
  g.fillStyle = f;
  g.beginPath();
  g.arc(x, y, r, 0, Math.PI * 2);
  g.fill();
}
const pictures = new Map<string, HTMLImageElement>();
/** Draws one of the game's own pictures of a Creature. `flip` faces it the other way. */
export function creaturePic(g: G, id: string, x: number, y: number, w: number, flip = false, tilt = 0) {
  let i = pictures.get(id);
  if (!i) {
    i = new Image();
    i.src = thumb(id);
    pictures.set(id, i);
  }
  if (!i.complete || !i.naturalWidth) return;
  const h = (w * i.naturalHeight) / i.naturalWidth;
  g.save();
  g.translate(x, y);
  g.rotate(tilt);
  if (flip) g.scale(-1, 1);
  g.drawImage(i, -w / 2, -h / 2, w, h);
  g.restore();
}
/** The same scattered numbers every time, from 0 to 1. */
export const noise = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
/** Seconds since the last frame, for simulations that are drawn on a canvas. */
export function step(clock: { t: number }, now: number) {
  const dt = clamp(now - clock.t, 0, 0.1);
  clock.t = now;
  return dt;
}
