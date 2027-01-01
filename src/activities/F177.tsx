import { useMemo, useRef, useState } from 'react';
import { z } from 'zod';
import { Button, Drawing, Facts, Good, thumb, useMade, type ActivityProps, type Note } from './kit';
import { useImages, water, words, type Ui } from './D-shared';
import { ADD, KINDS, LIMIT, START, grow, reason, type Kind, type Reef } from './D-reef';

interface Data {
  ui: Ui;
  facts: Note[];
}
const num = z.number().min(0).max(100);
const ReefShape = z.object({ coral: num, algae: num, graze: num, hunt: num, star: num, triton: num });
const Shape = z.object({
  reef: ReefShape,
  past: z.array(z.tuple([num, num])).max(400),
  year: z.number().int().min(0).max(100000),
  run: z.number().int().min(0).max(100000),
});
type State = z.infer<typeof Shape>;
const EMPTY: State = { reef: START, past: [[START.coral, START.algae]], year: 0, run: 0 };
const [W, H] = [760, 430];
const hash = (n: number) => {
  const v = Math.sin(n * 91.7 + 3.1) * 43758.5453;
  return v - Math.floor(v);
};
const FLOOR = (x: number) => 330 + Math.sin(x * 0.009 + 1) * 22 + Math.sin(x * 0.027) * 8;

export default function F177({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F177', Shape, EMPTY);
  const [why, setWhy] = useState<string>('target');
  const shown = useRef<Reef>({ ...made.reef });
  const image = useImages([thumb('parrotfish'), thumb('blacktip-reef-shark')]);
  const r = made.reef;
  const pass = (n: number) => {
    let s = made;
    let last = 'slow';
    for (let y = 0; y < n; y++) {
      let q: Reef = s.reef;
      for (let i = 0; i < 20; i++) q = grow(q, 0.05);
      last = reason(q, s.reef);
      s = {
        reef: q,
        past: [...s.past, [q.coral, q.algae] as [number, number]].slice(-200),
        year: s.year + 1,
        run: last === 'good' || (last === 'wGraze' && q.coral > 32) ? s.run + 1 : 0,
      };
    }
    save(s);
    setWhy(last);
    if (s.run >= 10 && made.run < 10) finish();
  };
  const change = (k: Kind, by: number) => {
    const v = Math.max(0, Math.min(LIMIT[k], r[k] + by * ADD[k]));
    const next = { ...r, [k]: v };
    // The rock has only so much room, so planting one takes space from the other.
    const other = k === 'coral' ? 'algae' : k === 'algae' ? 'coral' : null;
    if (other && next.coral + next.algae > 100) next[other] = 100 - v;
    save({ ...made, reef: next });
  };
  const level = (k: Kind) => {
    const v = r[k] / LIMIT[k];
    return w(r[k] < 0.5 ? 'none' : v < 0.2 ? 'few' : v < 0.55 ? 'some' : 'lots');
  };
  const what = KINDS.map((k) => `${w(k)}: ${level(k)}`).join(', ');
  const plants = useMemo(
    () =>
      Array.from({ length: 70 }, (_, i) => ({
        x: 12 + ((i * 0.618) % 1) * (W - 24),
        row: hash(i + 40),
        size: 0.7 + hash(i) * 0.6,
        kind: i % 4,
        turn: hash(i + 90),
      })).sort((a, b) => a.row - b.row),
    [],
  );
  const draw = (g: CanvasRenderingContext2D, s: number) => {
    const v = shown.current;
    for (const k of KINDS) v[k] += (r[k] - v[k]) * 0.05;
    const green = v.algae / 100;
    water(
      g,
      W,
      H,
      s,
      `hsl(${192 - green * 30} ${64 - green * 18}% ${62 - green * 8}%)`,
      `hsl(${200 - green * 28} 72% 24%)`,
    );
    g.fillStyle = '#8f7d5e';
    g.beginPath();
    g.moveTo(0, H);
    for (let x = 0; x <= W; x += 10) g.lineTo(x, FLOOR(x));
    g.lineTo(W, H);
    g.fill();
    plants.forEach((p, i) => {
      const y = FLOOR(p.x) + p.row * (H - FLOOR(p.x) - 14) + 6;
      const k = 0.75 + p.row * 0.5;
      const mine = hash(i + 7) * 88;
      const coral = Math.max(0, Math.min(1, (v.coral - mine) / 10));
      const weed = Math.max(0, Math.min(1, (v.algae - hash(i + 21) * 88) / 10));
      if (coral > 0.02) {
        g.save();
        g.translate(p.x, y);
        g.scale(k * coral * p.size, k * coral * p.size);
        drawCoral(g, p.kind, p.turn);
        g.restore();
      }
      if (weed > 0.02) {
        g.strokeStyle = ['#3f7d2f', '#5c8f2a', '#2f6a3a'][i % 3];
        g.lineCap = 'round';
        for (let b = -3; b <= 3; b++) {
          g.lineWidth = 4.5 * k;
          g.beginPath();
          g.moveTo(p.x + b * 5, y + 8);
          g.quadraticCurveTo(
            p.x + b * 8,
            y - 16 * weed * k,
            p.x + b * 10 + Math.sin(s * 0.9 + i + b) * 5,
            y - (28 + ((i + b * 3) % 5) * 5) * weed * k,
          );
          g.stroke();
        }
      }
    });
    const some = (n: number, f: (i: number, a: number) => void) => {
      for (let i = 0; i < Math.ceil(n); i++) f(i, Math.min(1, n - i));
    };
    some(v.star, (i, a) => {
      const x = 30 + ((i * 0.618 + 0.13) % 1) * (W - 60);
      const y = FLOOR(x) + 14 + hash(i + 60) * 62;
      g.save();
      g.globalAlpha = a;
      g.translate(x, y);
      g.scale(1, 0.62);
      g.rotate(i + Math.sin(s * 0.1 + i) * 0.2);
      star(g);
      g.restore();
    });
    some(v.triton, (i, a) => {
      const x = 60 + ((i * 0.41 + 0.3) % 1) * (W - 120) + Math.sin(s * 0.06 + i) * 12;
      g.save();
      g.globalAlpha = a;
      g.translate(x, FLOOR(x) + 26 + hash(i + 31) * 46);
      triton(g);
      g.restore();
    });
    const swim = (
      src: string,
      n: number,
      size: number,
      high: number,
      low: number,
      speed: number,
      seed: number,
    ) => {
      const im = image(src);
      if (!im) return;
      some(n, (i, a) => {
        const span = W + size * 2;
        const dir = i % 2 ? 1 : -1;
        const at =
          (((hash(i + seed) * span + s * speed * dir * (0.7 + hash(i + seed + 5) * 0.6)) % span) + span) %
          span;
        const x = at - size;
        const y = high + hash(i + seed + 11) * (low - high) + Math.sin(s * 0.5 + i * 2) * 7;
        g.save();
        g.globalAlpha = a;
        g.translate(x, y);
        // Every picture has its head on the left.
        g.scale(-dir, 1);
        g.drawImage(im, -size / 2, -size * 0.375, size, size * 0.75);
        g.restore();
      });
    };
    swim(thumb('parrotfish'), v.graze, 66, 150, 330, 13, 100);
    swim(thumb('blacktip-reef-shark'), v.hunt, 170, 50, 170, 20, 300);
  };
  const past = made.past;
  const px = (i: number) => 34 + (i / Math.max(10, past.length - 1)) * 650;
  const py = (v: number) => 120 - v * 1.05;
  const good = why === 'good';
  return (
    <div>
      <p>{w('target')}</p>
      <Drawing width={W} height={H} label={w('canvas', { y: made.year, what })} draw={draw} />
      <div className={good ? 'note good' : 'note'} aria-live="polite">
        <b>{w('yearN', { y: made.year })}</b>
        {why !== 'target' && <p style={{ margin: '0.2rem 0 0' }}>{w(why)}</p>}
      </div>
      <div className="row wrap">
        <Button kind="main" icon="play" onClick={() => pass(1)}>
          {w('year')}
        </Button>
        <Button onClick={() => pass(5)}>{w('five')}</Button>
        <Button
          kind="quiet"
          icon="again"
          onClick={() => {
            save(EMPTY);
            setWhy('target');
          }}
        >
          {w('again')}
        </Button>
        <b>{w('run', { n: Math.min(10, made.run) })}</b>
      </div>
      {made.run >= 10 && <Good>{w('won')}</Good>}
      <h3>{w('add')}</h3>
      <ul
        style={{
          listStyle: 'none',
          padding: 0,
          display: 'grid',
          gap: 10,
          gridTemplateColumns: 'repeat(auto-fill,minmax(min(100%,19rem),1fr))',
        }}
      >
        {KINDS.map((k) => (
          <li
            key={k}
            style={{
              display: 'flex',
              gap: 10,
              alignItems: 'center',
              borderBottom: '1px solid #dccfae',
              paddingBottom: 8,
            }}
          >
            <Art kind={k} />
            <span style={{ flex: 1 }}>
              <b>{w(k)}</b>
              <br />
              {level(k)}
              <span
                aria-hidden="true"
                style={{ display: 'block', height: 8, background: '#dccfae', borderRadius: 4 }}
              >
                <span
                  style={{
                    display: 'block',
                    height: '100%',
                    borderRadius: 4,
                    width: `${(r[k] / LIMIT[k]) * 100}%`,
                    background: '#0a4d61',
                  }}
                />
              </span>
            </span>
            <Button aria-label={w('less', { name: w(k) })} disabled={r[k] <= 0} onClick={() => change(k, -1)}>
              −
            </Button>
            <Button
              aria-label={w('more', { name: w(k) })}
              disabled={r[k] >= LIMIT[k]}
              onClick={() => change(k, 1)}
            >
              +
            </Button>
          </li>
        ))}
      </ul>
      <h3>{w('graph')}</h3>
      <svg
        viewBox="0 0 800 140"
        role="img"
        aria-label={w('graphA', { y: made.year, c: Math.round(r.coral), a: Math.round(r.algae) })}
        style={{ width: '100%', background: '#fff', borderRadius: 12 }}
      >
        {[0, 50, 100].map((v) => (
          <g key={v}>
            <line x1="34" x2="690" y1={py(v)} y2={py(v)} stroke="#c9c2ad" />
            <text x="28" y={py(v) + 4} textAnchor="end" fontSize="12" fill="#0c2b38">
              {v}
            </text>
          </g>
        ))}
        {[0, 1].map((k) => (
          <polyline
            key={k}
            fill="none"
            stroke={k ? '#2f6a3a' : '#b63d20'}
            strokeWidth="4"
            strokeLinejoin="round"
            strokeDasharray={k ? '9 5' : undefined}
            points={past.map((p, i) => `${px(i)},${py(p[k])}`).join(' ')}
          />
        ))}
        {[0, 1].map((k) => {
          const end = past[past.length - 1];
          let y = py(end[k]) + 5;
          if (Math.abs(end[0] - end[1]) < 16)
            y += (end[k] >= end[1 - k] ? -1 : 1) * 8 + (end[0] === end[1] ? k * 16 : 0);
          return (
            <text
              key={k}
              x={px(past.length - 1) + 8}
              y={Math.max(14, Math.min(134, y))}
              fontSize="14"
              fontWeight="700"
              fill={k ? '#2f6a3a' : '#b63d20'}
            >
              {w(k ? 'algae' : 'coral')}
            </text>
          );
        })}
      </svg>
      <p>{w('simple')}</p>
      <Facts notes={d.facts} />
      <p>
        <small>{w('saved')}</small>
      </p>
    </div>
  );
}
function drawCoral(g: CanvasRenderingContext2D, kind: number, turn: number) {
  const c = ['#ff7a6b', '#f0a23a', '#c062b4', '#f7cf52', '#7f78e0', '#ff9ab0'][Math.floor(turn * 6)];
  g.lineCap = 'round';
  g.fillStyle = g.strokeStyle = c;
  if (kind === 0) {
    g.lineWidth = 7;
    for (let i = -3; i <= 3; i++) {
      g.beginPath();
      g.moveTo(0, 8);
      g.quadraticCurveTo(i * 7, -12, i * 13, -34 - ((i * i * 5) % 13));
      g.stroke();
    }
  } else if (kind === 1) {
    g.beginPath();
    g.ellipse(0, -8, 32, 23, 0, 0, 7);
    g.fill();
    g.strokeStyle = 'rgba(0,0,0,.22)';
    g.lineWidth = 3;
    for (let i = 0; i < 3; i++) {
      g.beginPath();
      for (let x = -24 + i * 3; x <= 24 - i * 3; x += 3)
        g.lineTo(x, -8 + (i - 1) * 11 + Math.sin(x * 0.7) * 3);
      g.stroke();
    }
  } else if (kind === 2) {
    g.beginPath();
    g.moveTo(-42, -26);
    g.quadraticCurveTo(0, -42, 42, -26);
    g.quadraticCurveTo(10, -14, 7, 10);
    g.lineTo(-7, 10);
    g.quadraticCurveTo(-10, -14, -42, -26);
    g.fill();
    g.fillStyle = 'rgba(255,255,255,.25)';
    g.beginPath();
    g.ellipse(0, -29, 36, 5, 0, 0, 7);
    g.fill();
  } else {
    for (const [x, h] of [
      [-17, 26],
      [-6, 40],
      [6, 33],
      [17, 22],
    ]) {
      g.fillStyle = c;
      g.beginPath();
      g.roundRect(x - 6, -h, 12, h + 9, 5);
      g.fill();
      g.fillStyle = 'rgba(0,0,0,.35)';
      g.beginPath();
      g.ellipse(x, -h + 3, 4, 2.4, 0, 0, 7);
      g.fill();
    }
  }
}
function star(g: CanvasRenderingContext2D) {
  g.fillStyle = '#7a3f6e';
  g.strokeStyle = '#e06a4a';
  g.lineWidth = 2;
  g.beginPath();
  for (let i = 0; i < 28; i++) {
    const r = i % 2 ? 11 : 22;
    g.lineTo(Math.cos((i / 28) * 6.283) * r, Math.sin((i / 28) * 6.283) * r);
  }
  g.closePath();
  g.fill();
  g.stroke();
}
function triton(g: CanvasRenderingContext2D) {
  g.fillStyle = '#d9a45c';
  g.strokeStyle = '#6b3d1a';
  g.lineWidth = 2;
  g.beginPath();
  g.moveTo(-30, -14);
  g.quadraticCurveTo(-4, -22, 18, -10);
  g.quadraticCurveTo(26, 0, 14, 9);
  g.quadraticCurveTo(-4, 10, -30, -14);
  g.fill();
  g.stroke();
  for (const x of [-18, -8, 3]) {
    g.beginPath();
    g.moveTo(x, -17 + Math.abs(x) * 0.05);
    g.quadraticCurveTo(x + 6, -4, x + 2, 3 + x * 0.4);
    g.stroke();
  }
  g.fillStyle = '#f1dfb8';
  g.beginPath();
  g.ellipse(14, 0, 6, 8, 0.4, 0, 7);
  g.fill();
  g.stroke();
}
/** The same drawings as in the reef, so that each button matches what appears. */
function Art({ kind }: { kind: Kind }) {
  if (kind === 'graze' || kind === 'hunt')
    return (
      <img
        src={thumb(kind === 'graze' ? 'parrotfish' : 'blacktip-reef-shark')}
        alt=""
        width={64}
        height={48}
      />
    );
  return (
    <canvas
      width={128}
      height={96}
      aria-hidden="true"
      style={{ width: 64, height: 48 }}
      ref={(c) => {
        const g = c?.getContext('2d');
        if (!g) return;
        g.setTransform(1, 0, 0, 1, 0, 0);
        g.clearRect(0, 0, 128, 96);
        g.translate(64, kind === 'coral' ? 76 : kind === 'triton' ? 58 : 48);
        g.scale(1.8, 1.8);
        if (kind === 'star') star(g);
        else if (kind === 'triton') triton(g);
        else if (kind === 'coral') drawCoral(g, 0, 0.1);
        else {
          g.strokeStyle = '#3f7d2f';
          g.lineWidth = 4;
          g.lineCap = 'round';
          for (let i = -3; i <= 3; i++) {
            g.beginPath();
            g.moveTo(i * 4, 22);
            g.quadraticCurveTo(i * 7, 0, i * 9 + (i % 2) * 5, -16 + Math.abs(i) * 4);
            g.stroke();
          }
        }
      }}
    />
  );
}
