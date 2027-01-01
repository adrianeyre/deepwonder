import { useState } from 'react';
import { z } from 'zod';
import { play } from '../audio/sound';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Good,
  Icon,
  Say,
  useMade,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { TextBox, clean, fill, uid, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  zones: { id: string; name: Text; depth: Text }[];
  groups: {
    id: string;
    name: Text;
    options: { id: string; name: Text; good: string[]; yes: Text; no: Text }[];
  }[];
  facts: Note[];
}
const Design = z.object({
  id: z.string().max(12),
  name: z.string().max(24),
  parts: z.record(z.string().max(12), z.string().max(12)),
});
const MOST = 12;
const Shape = z.object({ list: z.array(Design).max(MOST) });
const EMPTY = { list: [] };
const FIRST = { body: 'sleek', eyes: 'normal', colour: 'blue', float: 'gas', extra: 'school' };

export default function F81({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F81', Shape, EMPTY);
  const [parts, setParts] = useState<Record<string, string>>(FIRST);
  const [name, setName] = useState('');
  const [zone, setZone] = useState('');
  const [tried, setTried] = useState<string[]>([]);
  const [kept, setKept] = useState(false);
  const full = made.list.length >= MOST;
  const chosen = d.groups.map((g) => ({ g, o: g.options.find((o) => o.id === parts[g.id]) ?? g.options[0] }));
  const zn = d.zones.find((x) => x.id === zone);
  const good = chosen.filter((c) => c.o.good.includes(zone));
  const word = good.length >= 4 ? 'w3' : good.length === 3 ? 'w2' : good.length === 2 ? 'w1' : 'w0';
  const shown = name.trim() || w('unnamed');
  return (
    <div>
      <div className="grid">
        <div>
          <Drawing
            width={620}
            height={400}
            label={w('picture', { parts: chosen.map((c) => fill(c.o.name).toLowerCase()).join(', ') })}
            draw={(g, s, W, H) => drawBeast(g, s, W, H, parts, zone)}
          />
          <TextBox label={w('name')} value={name} max={24} set={setName} />
          <div className="row wrap">
            <Button
              kind="main"
              disabled={full}
              onClick={() => {
                save({ list: [{ id: uid(), name: clean(shown, 24), parts }, ...made.list] });
                setKept(true);
              }}
            >
              {w('save')}
            </Button>
            <span aria-live="polite">{kept ? w('kept') : full && w('full', { n: MOST })}</span>
          </div>
        </div>
        <div>
          {chosen.map(({ g, o }) => (
            <Choice
              key={g.id}
              label={fill(g.name)}
              value={o.id}
              set={(v) => {
                setParts({ ...parts, [g.id]: v });
                setKept(false);
              }}
              options={g.options.map((x) => ({ value: x.id, label: fill(x.name) }))}
            />
          ))}
        </div>
      </div>
      <h3>{w('try')}</h3>
      <div className="row wrap">
        {d.zones.map((x) => (
          <Button
            key={x.id}
            kind={zone === x.id ? 'main' : 'plain'}
            aria-pressed={zone === x.id}
            onClick={() => {
              setZone(x.id);
              play('right');
              const now = [...new Set([...tried, x.id])];
              if (now.length === d.zones.length && tried.length < now.length) finish();
              setTried(now);
            }}
          >
            <Say text={x.name} /> ({fill(x.depth)}) {tried.includes(x.id) && <Icon name="tick" size={16} />}
          </Button>
        ))}
      </div>
      <div aria-live="polite">
        {zn ? (
          <>
            <p className="lead">
              <b>{shown}.</b> {w('result', { zone: fill(zn.name), word: w(word) })}
            </p>
            <div className="grid">
              {(
                [
                  ['helped', good, 'tick'],
                  ['tricky', chosen.filter((c) => !good.includes(c)), 'tool'],
                ] as const
              ).map(
                ([k, list, icon]) =>
                  list.length > 0 && (
                    <section key={k}>
                      <h3>
                        <Icon name={icon} /> {w(k)}
                      </h3>
                      {list.map((c) => (
                        <div key={c.g.id} className="entry">
                          <b>
                            <Say text={c.o.name} />
                          </b>
                          <p>
                            <Say text={k === 'helped' ? c.o.yes : c.o.no} />
                          </p>
                        </div>
                      ))}
                    </section>
                  ),
              )}
            </div>
            <Good>{w('change')}</Good>
          </>
        ) : (
          <p>{w('tryAll')}</p>
        )}
      </div>
      {made.list.length > 0 && (
        <>
          <h3>{w('saved')}</h3>
          <ul className="plain">
            {made.list.map((x) => (
              <li key={x.id} className="row">
                <Button
                  onClick={() => {
                    setParts({ ...FIRST, ...x.parts });
                    setName(x.name);
                    setKept(false);
                  }}
                >
                  {x.name}
                </Button>
                <Button
                  kind="quiet"
                  icon="bin"
                  aria-label={w('remove', { name: x.name })}
                  onClick={() => save({ list: made.list.filter((y) => y.id !== x.id) })}
                />
              </li>
            ))}
          </ul>
        </>
      )}
      <Facts notes={d.facts} />
      <p>
        <small>{w('note')}</small>
      </p>
    </div>
  );
}
const SEA: Record<string, [string, string]> = {
  '': ['#8fd7e6', '#2f8fae'],
  sunlight: ['#8fe0ec', '#1f8db3'],
  twilight: ['#1b5f86', '#08263f'],
  midnight: ['#0a1c30', '#040b16'],
  abyssal: ['#0b1828', '#060d16'],
};
function drawBeast(
  g: CanvasRenderingContext2D,
  s: number,
  W: number,
  H: number,
  p: Record<string, string>,
  zone: string,
) {
  const [a, b] = SEA[zone] ?? SEA[''];
  const bg = g.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, a);
  bg.addColorStop(1, b);
  g.fillStyle = bg;
  g.fillRect(0, 0, W, H);
  const dark = zone === 'midnight' || zone === 'abyssal';
  if (dark) {
    // The light of the Submarine, so that the design can still be seen.
    const l = g.createRadialGradient(W / 2, H / 2, 30, W / 2, H / 2, 330);
    l.addColorStop(0, 'rgba(150,200,215,.55)');
    l.addColorStop(1, 'rgba(150,200,215,0)');
    g.fillStyle = l;
    g.fillRect(0, 0, W, H);
  }
  g.fillStyle = 'rgba(255,255,255,.35)';
  for (let i = 0; i < 34; i++) {
    g.beginPath();
    g.arc((i * 137 + s * 5) % W, (i * 71 + s * 9) % H, 1 + (i % 3) * 0.7, 0, 7);
    g.fill();
  }
  const heavy = p.float === 'heavy';
  if (zone === 'abyssal' || heavy || p.body === 'flat') {
    g.fillStyle = dark ? '#4c4a44' : '#d7c391';
    g.beginPath();
    g.moveTo(0, H);
    for (let x = 0; x <= W; x += 20) g.lineTo(x, H - 38 + Math.sin(x * 0.02) * 8);
    g.lineTo(W, H);
    g.fill();
  }
  const low = heavy || p.body === 'flat';
  const y = low ? H - 100 : H / 2 + Math.sin(s * 0.8) * 7;
  if (p.extra === 'school')
    for (const [dx, dy, k] of [
      [-170, -100, 0.3],
      [150, -120, 0.33],
      [190, 80, 0.28],
      [-190, 90, 0.3],
      [20, -140, 0.25],
    ]) {
      g.save();
      g.globalAlpha = 0.8;
      g.translate(W / 2 + dx + Math.sin(s * 0.7 + dx) * 8, y + dy * (low ? 0.7 : 1) + (low ? -70 : 0));
      g.scale(k, k);
      body(g, s + dx, p, true);
      g.restore();
    }
  g.save();
  g.translate(W / 2 + 10, y);
  body(g, s, p, false);
  g.restore();
}
/** Faces left. Every choice changes a part that can be seen. */
function body(g: CanvasRenderingContext2D, s: number, p: Record<string, string>, small: boolean) {
  const flat = p.body === 'flat';
  const jelly = p.body === 'jelly';
  const L = flat ? 165 : jelly ? 130 : 185;
  const T = flat ? 40 : jelly ? 92 : 62;
  const wag = Math.sin(s * 2.2) * 12;
  const skin = g.createLinearGradient(0, -T, 0, T);
  if (p.colour === 'blue') {
    skin.addColorStop(0, '#174a78');
    skin.addColorStop(0.45, '#4f97c4');
    skin.addColorStop(0.62, '#e6f3f7');
    skin.addColorStop(1, '#ffffff');
  } else if (p.colour === 'red') {
    skin.addColorStop(0, '#6d1220');
    skin.addColorStop(0.5, '#c22f38');
    skin.addColorStop(1, '#8c1a28');
  } else {
    skin.addColorStop(0, 'rgba(235,250,255,.38)');
    skin.addColorStop(0.5, 'rgba(255,255,255,.62)');
    skin.addColorStop(1, 'rgba(215,240,250,.35)');
  }
  const edge = p.colour === 'red' ? '#4a0a14' : p.colour === 'blue' ? '#0d3150' : 'rgba(20,70,95,.75)';
  g.strokeStyle = edge;
  g.lineWidth = 4;
  g.lineJoin = g.lineCap = 'round';
  const fin = (pts: number[]) => {
    g.beginPath();
    g.moveTo(pts[0], pts[1]);
    g.quadraticCurveTo(pts[2], pts[3], pts[4], pts[5]);
    g.quadraticCurveTo(pts[6], pts[7], pts[8], pts[9]);
    g.closePath();
    g.fillStyle = skin;
    g.fill();
    g.stroke();
  };
  if (jelly)
    for (let i = 0; i < 6; i++) {
      g.beginPath();
      g.moveTo(-40 + i * 24, T * 0.6);
      g.bezierCurveTo(-30 + i * 26, T + 40, -60 + i * 30 + wag, T + 60, -30 + i * 26 + wag, T + 98);
      g.lineWidth = 9 - i * 0.6;
      g.strokeStyle =
        p.colour === 'red' ? '#a12733' : p.colour === 'blue' ? '#6aa7c8' : 'rgba(235,250,255,.7)';
      g.stroke();
      g.lineWidth = 4;
      g.strokeStyle = edge;
    }
  else {
    fin([L - 18, 0, L + 40, -T * 0.7 + wag * 0.3, L + 72, -T * 1.1 + wag, L + 44, wag, L + 70, T + wag]);
    if (!flat) fin([-10, -T + 6, 10, -T - 66, 62, -T - 58, 46, -T - 20, 80, -T + 18]);
    fin([10, T - 12, 26, T + 40, 74, T + 50 + wag * 0.3, 56, T + 8, 62, T - 20]);
  }
  g.beginPath();
  if (jelly) {
    g.moveTo(-L, T * 0.5);
    g.bezierCurveTo(-L * 1.02, -T * 1.25, L * 1.02, -T * 1.25, L, T * 0.5);
    g.quadraticCurveTo(0, T * 1.15 + wag * 0.4, -L, T * 0.5);
  } else {
    g.moveTo(-L, 4);
    g.bezierCurveTo(-L * 0.7, -T * 1.25, L * 0.35, -T * 1.2, L, -6);
    g.quadraticCurveTo(L + 6, 2, L, 10);
    g.bezierCurveTo(L * 0.35, T * 1.2, -L * 0.7, T * 1.2, -L, 4);
  }
  g.fillStyle = skin;
  g.fill();
  g.stroke();
  if (p.float === 'gas') organ(g, 34, -T * 0.3, 44, 17, 'rgba(255,255,255,.55)', '#5b8ea3', 0);
  if (p.float === 'oil') organ(g, 26, 2, 62, 25, 'rgba(244,196,70,.65)', '#a87610', 1);
  if (p.float === 'heavy') {
    g.save();
    g.beginPath();
    g.ellipse(34, -T * 0.42, 92, T * 0.86, 0.06, Math.PI, 0);
    g.closePath();
    const sh = g.createLinearGradient(0, -T * 1.3, 0, 0);
    sh.addColorStop(0, '#dcb67d');
    sh.addColorStop(1, '#8a5d31');
    g.fillStyle = sh;
    g.fill();
    g.stroke();
    g.clip();
    g.strokeStyle = 'rgba(80,45,15,.6)';
    for (let i = 1; i < 5; i++) {
      g.beginPath();
      g.ellipse(34, -T * 0.42, i * 23, T * 0.22 * i, 0, Math.PI, 0);
      g.stroke();
    }
    g.restore();
  }
  // Side fin.
  if (!jelly) fin([-34, 16, -8, 46, 34, 50 + wag * 0.4, 14, 26, 8, 8]);
  const hx = jelly ? -62 : -L * 0.62;
  const hy = jelly ? -8 : -10;
  if (p.extra === 'mouth') {
    const m = 16 + Math.sin(s * 0.9) * 5;
    g.fillStyle = '#2a0c14';
    g.beginPath();
    g.moveTo(-L - 4, 2);
    g.quadraticCurveTo(-L * 0.62, 12 - m, -L * 0.42, 22);
    g.quadraticCurveTo(-L * 0.62, 34 + m, -L + 8, 26 + m * 0.6);
    g.closePath();
    g.fill();
    g.strokeStyle = edge;
    g.stroke();
    g.fillStyle = '#fff';
    for (let i = 0; i < 6; i++) {
      g.beginPath();
      g.moveTo(-L + 14 + i * 13, 8);
      g.lineTo(-L + 19 + i * 13, 21);
      g.lineTo(-L + 24 + i * 13, 9);
      g.fill();
    }
  } else if (!jelly) {
    g.beginPath();
    g.moveTo(-L + 6, 12);
    g.quadraticCurveTo(-L + 28, 22, -L + 48, 14);
    g.stroke();
  }
  const er = p.eyes === 'big' ? 27 : p.eyes === 'normal' ? 14 : 5;
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(hx, hy - (p.extra === 'mouth' ? 14 : 0), er, 0, 7);
  g.fill();
  g.lineWidth = 3;
  g.strokeStyle = '#0b2530';
  g.stroke();
  g.fillStyle = '#0b2530';
  g.beginPath();
  g.arc(hx - er * 0.12, hy - (p.extra === 'mouth' ? 14 : 0), er * 0.64, 0, 7);
  g.fill();
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(hx - er * 0.32, hy - er * 0.3 - (p.extra === 'mouth' ? 14 : 0), er * 0.2, 0, 7);
  g.fill();
  if (p.eyes === 'tiny') {
    g.strokeStyle = edge;
    g.lineWidth = 3;
    for (const k of [-1, 0, 1]) {
      g.beginPath();
      g.moveTo(-L * (jelly ? 0.86 : 0.93), k * 5);
      g.bezierCurveTo(-L - 30, k * 26 - 20, -L - 62, k * 34 + wag * 0.6, -L - 92, k * 44 + wag);
      g.stroke();
    }
  }
  if (p.extra === 'light' && !small) {
    const lx = -L * 0.95;
    const ly = -T - 48 + Math.sin(s) * 5;
    g.strokeStyle = edge;
    g.lineWidth = 5;
    g.beginPath();
    g.moveTo(hx + 26, -T * 0.72);
    g.quadraticCurveTo(hx, -T - 76, lx, ly);
    g.stroke();
    const q = g.createRadialGradient(lx, ly, 2, lx, ly, 62);
    q.addColorStop(0, 'rgba(180,255,250,.95)');
    q.addColorStop(0.2, 'rgba(120,235,245,.6)');
    q.addColorStop(1, 'rgba(90,220,240,0)');
    g.fillStyle = q;
    g.beginPath();
    g.arc(lx, ly, 62, 0, 7);
    g.fill();
  }
}
function organ(
  g: CanvasRenderingContext2D,
  x: number,
  y: number,
  a: number,
  b: number,
  c: string,
  line: string,
  drops: number,
) {
  g.fillStyle = c;
  g.strokeStyle = line;
  g.lineWidth = 2.5;
  g.setLineDash([6, 5]);
  g.beginPath();
  g.ellipse(x, y, a, b, 0, 0, 7);
  g.fill();
  g.stroke();
  g.setLineDash([]);
  if (drops) {
    g.fillStyle = 'rgba(255,240,180,.9)';
    for (let i = 0; i < 5; i++) {
      g.beginPath();
      g.arc(x - 38 + i * 19, y + (i % 2 ? 7 : -6), 5, 0, 7);
      g.fill();
    }
  }
}
