import { useState } from 'react';
import { Bar, Found, Reply, along, ball, clamp, num, sea, tag, words, type Words } from './a-shared';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Predict,
  Toggle,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Data extends Words {
  predict2: { ask: Text; options: Text[] };
  depths: number[];
  facts2: Note[];
  model: Note;
}
/** Pressure in atmospheres: the air above, and one more for each 10 metres of water. */
const pressure = (m: number) => 1 + m / 10;
/** The cup is half its height at 1,200 m, as measured. The foam gives way most in the first few hundred metres. */
const cupSize = (m: number) => 1 - 0.525 * (1 - Math.exp(-m / 395));

/** Light soaked up by each metre of very pure water (Pope and Fry, 1997), at one wavelength for each colour. */
const COLOURS = [
  { id: 'red', rgb: [226, 32, 40], a: 0.34 },
  { id: 'orange', rgb: [247, 137, 26], a: 0.2224 },
  { id: 'yellow', rgb: [250, 214, 40], a: 0.0695 },
  { id: 'green', rgb: [46, 160, 76], a: 0.0434 },
  { id: 'blue', rgb: [38, 96, 214], a: 0.0092 },
];
const left = (a: number, m: number) => Math.exp(-a * m);
/** The same amount as a screen has to show it, because brightness on a screen is not in step with light. */
const shown = (a: number, m: number) => left(a, m) ** (1 / 2.2);

function cup(g: CanvasRenderingContext2D, x: number, y: number, k: number) {
  const h = 120 * k;
  const top = 48 * k;
  const low = 33 * k;
  const f = g.createLinearGradient(x - top, 0, x + top, 0);
  f.addColorStop(0, '#dfe6e6');
  f.addColorStop(0.35, '#ffffff');
  f.addColorStop(1, '#c3cfd0');
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(x - top, y - h);
  g.lineTo(x - low, y);
  g.quadraticCurveTo(x, y + 9 * k, x + low, y);
  g.lineTo(x + top, y - h);
  g.fill();
  g.strokeStyle = '#1f7f98';
  g.lineWidth = 5 * k;
  g.beginPath();
  for (let i = 0; i <= 20; i++) {
    const px = x - 41 * k + (82 * k * i) / 20;
    const py = y - h * 0.52 + Math.sin(i * 0.95) * 6 * k;
    if (i) g.lineTo(px, py);
    else g.moveTo(px, py);
  }
  g.stroke();
  g.fillStyle = '#9fb0b2';
  g.beginPath();
  g.ellipse(x, y - h, top, 10 * k, 0, 0, Math.PI * 2);
  g.fill();
  g.strokeStyle = '#ffffff';
  g.lineWidth = 4 * k;
  g.stroke();
}
function balloon(g: CanvasRenderingContext2D, x: number, y: number, k: number, sway: number) {
  const r = 62 * k;
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 2;
  g.beginPath();
  g.moveTo(x, y + r);
  g.bezierCurveTo(x + 8 + sway, y + r + 24, x - 8 + sway, y + r + 40, x, 318);
  g.stroke();
  ball(g, x, y, r, '#c62a35', '#ffd9d6');
  g.fillStyle = '#a01f2a';
  g.beginPath();
  g.moveTo(x, y + r - 2);
  g.lineTo(x - 7, y + r + 10);
  g.lineTo(x + 7, y + r + 10);
  g.fill();
}

function Squash({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [m, setM] = useState(0);
  const [seen, setSeen] = useState<number[]>([0]);
  const [back, setBack] = useState(false);
  const b = 1 / pressure(m);
  const c = back ? cupSize(Math.max(...seen)) : cupSize(m);
  const go = (n: number) => {
    setM(n);
    setBack(n === 0 && seen.length > 1);
    if (!seen.includes(n)) {
      const now = [...seen, n].sort((x, y) => x - y);
      setSeen(now);
      if (now.length === 4) finish();
    }
  };
  return (
    <>
      <Reply d={d} picked={picked} />
      <Choice
        label={w('depth')}
        value={m}
        set={go}
        options={d.depths.map((n) => ({ value: n, label: w('m', { n: num(n) }) }))}
      />
      <Drawing
        label={w('pic', { n: m, b: num(b * 100), c: num(c * 100) })}
        height={360}
        draw={(g, t) => {
          sea(g, 0, 0, 358, 360, '#a9e2ec', '#4fb3c8');
          const k = clamp(1 - Math.log10(1 + m) / 3.6, 0.12, 1);
          sea(
            g,
            362,
            0,
            358,
            360,
            `rgb(${120 * k} ${205 * k} ${225 * k})`,
            `rgb(${20 * k} ${100 * k + 14} ${130 * k + 22})`,
          );
          const sway = Math.sin(t * 1.1) * 5;
          for (const [x, s, q] of [
            [0, 1, 1],
            [362, b ** (1 / 3), c],
          ]) {
            balloon(g, x + 110, 318 - 48 - 62 - 62 * s + 40 + sway * 0.5, s, sway);
            cup(g, x + 262, 318, q);
            if (x)
              for (let i = 0; i < 8; i++) {
                const a = (i / 8) * Math.PI * 2;
                const r = 62 * s + 20 + Math.sin(t * 2) * 3;
                const l = 8 + Math.min(20, Math.log2(pressure(m)) * 4);
                g.strokeStyle = 'rgba(255,255,255,.75)';
                g.lineWidth = 3;
                const by = 318 - 48 - 62 - 62 * s + 40 + sway * 0.5;
                g.beginPath();
                g.moveTo(x + 110 + Math.cos(a) * (r + l), by + Math.sin(a) * (r + l));
                g.lineTo(x + 110 + Math.cos(a) * r, by + Math.sin(a) * r);
                if (m) g.stroke();
              }
          }
          tag(g, w('surface'), 180, 26);
          tag(g, w('here', { n: num(m) }), 540, 26);
        }}
      />
      <Bar
        label={w('balloon')}
        value={b * 100}
        text={w('pc', { n: num(b * 100, b < 0.1 ? 1 : 0) })}
        colour="#c62a35"
      />
      <Bar label={w('cup')} value={c * 100} text={w('pc', { n: num(c * 100) })} />
      {back && <p className="note">{w('upNote')}</p>}
      {m > 0 && (
        <Button icon="up" onClick={() => go(0)}>
          {w('up')}
        </Button>
      )}
      <div className="a-scroll">
        <table className="a-table">
          <caption>{w('table')}</caption>
          <thead>
            <tr>
              <th>{w('colDepth')}</th>
              <th>{w('press')}</th>
              <th>{w('balloon')}</th>
              <th>{w('cup')}</th>
            </tr>
          </thead>
          <tbody>
            {seen.map((n) => (
              <tr key={n}>
                <th>{w('m', { n: num(n) })}</th>
                <td>{w('pressV', { n: num(pressure(n)) })}</td>
                <td>{w('pc', { n: num(100 / pressure(n), n > 90 ? 1 : 0) })}</td>
                <td>{w('pc', { n: num(cupSize(n) * 100) })}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {seen.length > 2 && <Found notes={[...d.facts, d.model]} />}
    </>
  );
}

function Light({ d, finish }: { d: Data; finish: () => void }) {
  const w = words(d);
  const [m, setM] = useState(0);
  const [torch, setTorch] = useState(false);
  const [far, setFar] = useState(false);
  const red = left(COLOURS[0].a, m);
  return (
    <>
      <p>{w('guess2')}</p>
      <Drawing
        label={w('pic2', { n: m, r: num(red * 100) })}
        height={340}
        draw={(g, t, W, H) => {
          // The eye gets used to dim water, so the picture is kept bright enough to see.
          const dim = along(
            [
              [0, 1],
              [30, 0.72],
              [60, 0.5],
            ],
            m,
          );
          const water = [0.34, 0.0434, 0.0092].map((a) => shown(a, m) * dim);
          const tint = ([r, gr, bl]: number[], k = 1) =>
            `rgb(${r * water[0] * k} ${gr * water[1] * k} ${bl * water[2] * k})`;
          sea(g, 0, 0, W, H, tint([190, 236, 245]), tint([40, 130, 165]));
          for (let i = 0; i < 6; i++) {
            const x = 60 + i * 130 + Math.sin(t * 0.4 + i) * 20;
            const f = g.createLinearGradient(0, 0, 0, H);
            f.addColorStop(0, `rgba(255,255,255,${0.22 * dim * left(0.02, m)})`);
            f.addColorStop(1, 'rgba(255,255,255,0)');
            g.fillStyle = f;
            g.beginPath();
            g.moveTo(x, 0);
            g.lineTo(x + 40, 0);
            g.lineTo(x + 100, H);
            g.lineTo(x - 30, H);
            g.fill();
          }
          const y = 60 + Math.sin(t) * 4;
          g.fillStyle = torch ? '#f4f4f0' : tint([244, 244, 240]);
          g.beginPath();
          g.roundRect(120, y - 14, 480, 218, 14);
          g.fill();
          COLOURS.forEach((c, i) => {
            const k = torch ? 1 : shown(c.a, m) * dim;
            g.fillStyle = `rgb(${c.rgb.map((v) => v * k + 5).join(' ')})`;
            g.fillRect(136 + i * 90, y, 88, 190);
            tag(g, w(c.id), 180 + i * 90, y + 168, { size: 15 });
          });
          if (torch) {
            const f = g.createRadialGradient(360, y + 95, 40, 360, y + 95, 330);
            f.addColorStop(0, 'rgba(255,250,225,.18)');
            f.addColorStop(1, 'rgba(255,250,225,0)');
            g.fillStyle = f;
            g.fillRect(0, 0, W, H);
          }
          tag(g, w('m', { n: m }), 60, 28, { dark: true });
        }}
      />
      <Choice
        label={w('depth')}
        value={m}
        set={(n) => {
          setM(n);
          if (n >= 30 && !far) {
            setFar(true);
            finish();
          }
        }}
        options={[0, 5, 10, 20, 30, 60].map((n) => ({ value: n, label: w('m', { n }) }))}
      />
      <Toggle label={w('torch')} note={w('torchNote')} on={torch} set={setTorch} />
      <h3>{w('colours')}</h3>
      {COLOURS.map((c) => (
        <Bar
          key={c.id}
          label={w(c.id)}
          value={left(c.a, m) * 100}
          text={w('pc', { n: num(left(c.a, m) * 100) })}
          colour={`rgb(${c.rgb.join(' ')})`}
        />
      ))}
      {far && <Facts notes={d.facts2} />}
    </>
  );
}

export default function F34({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [part, setPart] = useState<'pressure' | 'light'>('pressure');
  return (
    <>
      <Choice
        label={w('which')}
        value={part}
        set={setPart}
        options={(['pressure', 'light'] as const).map((v) => ({ value: v, label: w(v) }))}
      />
      {part === 'pressure' ? (
        <Predict key="p" ask={d.predict!.ask} options={d.predict!.options}>
          {(n) => <Squash d={d} picked={n} finish={finish} />}
        </Predict>
      ) : (
        <Predict key="l" ask={d.predict2.ask} options={d.predict2.options}>
          {() => <Light d={d} finish={finish} />}
        </Predict>
      )}
    </>
  );
}
