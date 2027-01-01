import { useRef, useState } from 'react';
import { z } from 'zod';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Good,
  Icon,
  Slider,
  useMade,
  type ActivityProps,
  type Note,
} from './kit';
import { TextBox, useStep, water, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  facts: Note[];
}
const Shape = z.object({
  name: z.string().max(24),
  shape: z.enum(['ball', 'drop', 'tube', 'box']),
  size: z.enum(['small', 'medium', 'large']),
  motor: z.number().int().min(1).max(5),
  batt: z.number().int().min(1).max(8),
  place: z.number().int().min(-4).max(4),
  tank: z.number().min(0).max(100),
});
type Design = z.infer<typeof Shape>;
const EMPTY: Design = { name: '', shape: 'box', size: 'medium', motor: 4, batt: 2, place: 0, tank: 20 };
/** Rounded for the game: volume and front area for a radius of one metre, how hard water pushes back, and hull weight. */
const HULL = {
  ball: { vol: 4.19, area: 3.14, drag: 0.45, hull: 0.35 },
  drop: { vol: 5, area: 2.4, drag: 0.14, hull: 0.36 },
  tube: { vol: 5.6, area: 2.4, drag: 0.6, hull: 0.37 },
  box: { vol: 6, area: 3.4, drag: 1.1, hull: 0.48 },
} as const;
const RADIUS = { small: 1, medium: 1.15, large: 1.3 };
const SEA = 1025;
const NEED = 20;
export function test(d: Design) {
  const h = HULL[d.shape];
  const r = RADIUS[d.size];
  const pushed = h.vol * r ** 3 * SEA;
  const dry = pushed * h.hull + 400 + d.motor * 150 + d.batt * 300;
  const weight = dry + (d.tank / 100) * pushed * 0.5;
  const power = d.motor * 1500;
  // At top speed the push of the motor equals the drag: P = ½ ρ C A v³, with half of the power reaching the water.
  const v = ((2 * 0.5 * power) / (SEA * h.drag * h.area * r * r)) ** (1 / 3);
  const range = (((d.batt * 6000) / power) * 3600 * v) / 1000;
  const tilt = Math.max(-35, Math.min(35, ((d.batt * 75 * d.place - d.motor * 150) / weight) * 100));
  const net = (weight - pushed) / pushed;
  return { pushed, dry, weight, v, range, tilt: -tilt, net, float: net < -0.012, sink: net > 0.012 };
}
const [W, H] = [760, 380];

export default function F172({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [q, save] = useMade('F172', Shape, EMPTY);
  const [run, setRun] = useState<'ready' | 'going' | 'done'>('ready');
  const sim = useRef({ x: 130, y: H / 2, a: 0, t: 0 });
  const tick = useStep();
  const r = test(q);
  const set = (x: Partial<Design>) => {
    save({ ...q, ...x });
    setRun('ready');
    sim.current = { x: 130, y: H / 2, a: 0, t: 0 };
  };
  const level = Math.abs(r.tilt) <= 6;
  const far = r.range >= NEED;
  const holds = !r.float && !r.sink;
  const all = level && far && holds;
  const problems = [
    r.float ? 'pLight' : r.sink ? (r.dry > r.pushed * 1.012 ? 'pTooHeavy' : 'pHeavy') : '',
    level ? '' : r.tilt > 0 ? 'pTail' : 'pNose',
    far ? '' : 'pRange',
  ].filter(Boolean);
  const what =
    run === 'ready'
      ? w('ready')
      : [
          w(r.float ? 'up' : r.sink ? 'down' : 'level'),
          w(level ? 'flat' : r.tilt > 0 ? 'noseUp' : 'noseDown'),
          w('speedS', { v: r.v.toFixed(1) }),
        ].join(' ');
  const draw = (g: CanvasRenderingContext2D, s: number) => {
    const dt = tick(s);
    const m = sim.current;
    if (run === 'going') {
      m.t += dt;
      const push = Math.min(1, m.t / 2);
      m.a += ((-r.tilt * Math.PI) / 180 - m.a) * Math.min(1, dt * 1.2);
      m.x += dt * r.v * 48 * push * Math.cos(m.a);
      const drift = holds ? 0 : Math.max(-60, Math.min(60, r.net * 420));
      m.y += dt * (drift + Math.sin(m.a) * r.v * 40) * push;
      m.y = Math.max(74, Math.min(H - 62, m.y));
      if (m.x > W - 95 || m.t > 16) {
        m.x = Math.min(m.x, W - 95);
        setRun('done');
        if (all) finish();
      }
    }
    water(g, W, H, s, '#a7e0ea', '#1f7694');
    g.fillStyle = '#e7f6f9';
    g.fillRect(0, 0, W, 34);
    g.strokeStyle = '#fff';
    g.lineWidth = 3;
    g.beginPath();
    for (let x = 0; x <= W; x += 8) g.lineTo(x, 34 + Math.sin(x * 0.04 + s) * 2.5);
    g.stroke();
    // Depth lines on the glass, so that rising and sinking can be seen.
    g.strokeStyle = 'rgba(255,255,255,.35)';
    g.lineWidth = 1.5;
    for (let y = 80; y < H - 30; y += 45) {
      g.beginPath();
      g.moveTo(0, y);
      g.lineTo(W, y);
      g.stroke();
    }
    g.fillStyle = '#c9b48a';
    g.fillRect(0, H - 26, W, 26);
    const ring = (front: boolean) => {
      g.strokeStyle = '#f2b632';
      g.lineWidth = 11;
      g.beginPath();
      g.ellipse(
        520,
        H / 2,
        24,
        84,
        0,
        front ? -Math.PI / 2 : Math.PI / 2,
        front ? Math.PI / 2 : Math.PI * 1.5,
      );
      g.stroke();
      g.strokeStyle = '#7a5406';
      g.lineWidth = 2;
      g.stroke();
    };
    ring(false);
    g.save();
    g.translate(m.x, m.y + Math.sin(s * 0.8) * 2);
    g.rotate(m.a);
    vessel(g, q, run === 'going' ? s * q.motor * 3 : 0);
    g.restore();
    ring(true);
    if (run === 'going')
      for (let i = 0; i < 9; i++) {
        const k = (s * 0.9 + i / 9) % 1;
        g.strokeStyle = `rgba(255,255,255,${0.8 - k * 0.8})`;
        g.lineWidth = 1.6;
        g.beginPath();
        g.arc(m.x - 80 - k * 80, m.y + Math.sin(i * 5) * 13 - k * 26, 2 + (i % 3) * 2, 0, 7);
        g.stroke();
      }
  };
  const row = (name: string, show: string, ok: boolean) => (
    <li
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: '0 1rem',
        padding: '0.45rem 0',
        borderBottom: '1px solid #dccfae',
      }}
    >
      <b style={{ minWidth: '9rem' }}>{name}</b>
      <span style={{ flex: 1 }}>{show}</span>
      <b>
        <Icon name={ok ? 'tick' : 'tool'} size={18} /> {w(ok ? 'ok' : 'fix')}
      </b>
    </li>
  );
  return (
    <div>
      <p>{w('hint')}</p>
      <Drawing width={W} height={H} label={w('tankScene', { what })} draw={draw} />
      <div className="row wrap">
        <Button
          kind="main"
          icon={run === 'going' ? 'pause' : 'play'}
          onClick={() => {
            sim.current = { x: 130, y: H / 2, a: 0, t: 0 };
            setRun(run === 'going' ? 'ready' : 'going');
          }}
        >
          {w(run === 'going' ? 'stop' : 'test')}
        </Button>
        <span aria-live="polite">{what}</span>
      </div>
      {run === 'done' && (
        <section aria-live="polite">
          <h3>{w('report')}</h3>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {row(
              w('weight'),
              w('weightS', {
                a: Math.round(r.weight).toLocaleString(),
                b: Math.round(r.pushed).toLocaleString(),
              }),
              holds,
            )}
            {row(w('balance'), w('balanceS', { n: Math.round(Math.abs(r.tilt)) }), level)}
            {row(w('range'), w('rangeS', { a: Math.round(r.range), b: NEED }), far)}
            {row(w('speed'), w('speedS', { v: r.v.toFixed(1) }), true)}
          </ul>
          {all ? (
            <Good>{w('good')}</Good>
          ) : (
            problems.map((p) => (
              <p key={p} className="note">
                {w(p)}
              </p>
            ))
          )}
        </section>
      )}
      <div className="grid">
        <div>
          <Choice
            label={w('shape')}
            value={q.shape}
            set={(shape) => set({ shape })}
            options={(['ball', 'drop', 'tube', 'box'] as const).map((v) => ({ value: v, label: w(v) }))}
          />
          <Choice
            label={w('size')}
            value={q.size}
            set={(size) => set({ size })}
            options={(['small', 'medium', 'large'] as const).map((v) => ({ value: v, label: w(v) }))}
          />
          <TextBox label={w('name')} value={q.name} max={24} set={(name) => save({ ...q, name })} />
        </div>
        <div>
          <Slider
            label={w('motor')}
            min={1}
            max={5}
            step={1}
            value={q.motor}
            set={(motor) => set({ motor })}
            show={w('motorN', { n: q.motor * 1.5 })}
          />
          <Slider
            label={w('batt')}
            min={1}
            max={8}
            step={1}
            value={q.batt}
            set={(batt) => set({ batt })}
            show={w('battN', { n: q.batt })}
          />
          <Slider
            label={w('place')}
            min={-4}
            max={4}
            step={1}
            value={q.place}
            set={(place) => set({ place })}
            show={q.place ? w(q.place > 0 ? 'front' : 'back', { n: Math.abs(q.place) }) : w('mid')}
          />
          <Slider
            label={w('tank')}
            min={0}
            max={100}
            step={2}
            value={q.tank}
            set={(tank) => set({ tank })}
            show={w('pct', { n: q.tank })}
          />
        </div>
      </div>
      <Facts notes={d.facts} />
      <p>{w('simple')}</p>
      <p>
        <small>{w('keep')}</small>
      </p>
    </div>
  );
}
/** The Submarine in cross-section, facing right, with its batteries and ballast water inside. */
function vessel(g: CanvasRenderingContext2D, q: Design, spin: number) {
  const k = { small: 0.86, medium: 1, large: 1.14 }[q.size];
  const [a, b] = { ball: [46, 46], drop: [84, 34], tube: [76, 31], box: [66, 38] }[q.shape];
  g.scale(k, k);
  const hull = new Path2D();
  if (q.shape === 'ball') hull.arc(0, 0, a, 0, 7);
  else if (q.shape === 'box') hull.rect(-a, -b, 2 * a, 2 * b);
  else if (q.shape === 'tube') hull.roundRect(-a, -b, 2 * a, 2 * b, 24);
  else {
    hull.moveTo(-a, 0);
    hull.bezierCurveTo(-a * 0.4, -b * 1.15, a * 0.3, -b * 1.2, a * 0.75, -b * 0.75);
    hull.bezierCurveTo(a * 1.08, -b * 0.4, a * 1.08, b * 0.4, a * 0.75, b * 0.75);
    hull.bezierCurveTo(a * 0.3, b * 1.2, -a * 0.4, b * 1.15, -a, 0);
  }
  g.lineWidth = 3;
  g.strokeStyle = '#062a38';
  // Propeller and fins at the tail.
  g.fillStyle = '#51666f';
  g.fillRect(-a - 13, -4, 16, 8);
  g.beginPath();
  g.ellipse(-a - 15, 0, 5, Math.abs(Math.cos(spin)) * (11 + q.motor * 3) + 4, 0, 0, 7);
  g.fill();
  g.stroke();
  g.fillStyle = '#c23b22';
  g.beginPath();
  g.moveTo(-a + 4, -b * 0.35);
  g.lineTo(-a - 10, -b - 9);
  g.lineTo(-a + 26, -b * 0.75);
  g.closePath();
  g.fill();
  g.stroke();
  g.fillStyle = '#e4a51f';
  g.fillRect(-10, -b - 14, 30, 18);
  g.strokeRect(-10, -b - 14, 30, 18);
  const c = g.createLinearGradient(0, -b, 0, b);
  c.addColorStop(0, '#ffdf85');
  c.addColorStop(1, '#d39418');
  g.fillStyle = c;
  g.fill(hull);
  g.save();
  g.clip(hull);
  // Ballast water along the bottom.
  const deep = b * 0.62 * (q.tank / 100);
  g.fillStyle = 'rgba(6,42,56,.35)';
  g.fillRect(-a, b * 0.38, 2 * a, b);
  g.fillStyle = '#3aa0c4';
  g.fillRect(-a, b - deep, 2 * a, deep + 4);
  g.fillStyle = '#2b3b42';
  const mid = q.place * a * 0.13;
  for (let i = 0; i < q.batt; i++) {
    const x = mid + ((i % 4) - (Math.min(q.batt, 4) - 1) / 2) * 13;
    const y = b * 0.12 - Math.floor(i / 4) * 13;
    g.fillStyle = '#2f7d4a';
    g.fillRect(x - 5, y, 10, 11);
    g.lineWidth = 1.5;
    g.strokeRect(x - 5, y, 10, 11);
    g.fillStyle = '#fff';
    g.fillRect(x - 2.5, y + 4.6, 5, 1.8);
  }
  g.restore();
  g.lineWidth = 3.5;
  g.stroke(hull);
  g.fillStyle = '#c9f0f8';
  g.beginPath();
  g.arc(a * 0.55, -b * 0.3, Math.min(13, b * 0.36), 0, 7);
  g.fill();
  g.stroke();
}
