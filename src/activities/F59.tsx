import { useRef, useState } from 'react';
import { play } from '../audio/sound';
import { t } from '../content';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Good,
  Icon,
  Say,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { KeyArea, Pad, fill, water, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  samples: Record<string, Text>;
  tests: Record<string, Text>;
  results: Record<string, Record<string, Text>>;
  facts: Note[];
}
const W = 760;
const H = 440;
const BASE = { x: 170, y: 150 };
const A = 215;
const B = 215;
const NEED = { water: 3, mud: 2 };
/** Height of the seabed at each place across the picture. */
const floor = (x: number) => 372 + Math.sin(x * 0.013) * 9 + (x > 640 ? (640 - x) * 0.5 : 0);
type Where = 'upper' | 'mid' | 'near' | 'plume' | 'mudA' | 'mudB' | 'coral' | 'crab' | 'rock';
function whereIs(x: number, y: number): Where {
  const low = y > floor(x) - 16;
  if (Math.hypot(x - 395, y - floor(395) + 22) < 48) return 'coral';
  if (Math.hypot(x - 268, y - floor(268) + 10) < 34) return 'crab';
  if (low) return x > 610 ? 'rock' : x > 500 ? 'mudB' : 'mudA';
  if (Math.abs(x - 610) < 44 && y > 200) return 'plume';
  return y < 165 ? 'upper' : y < 285 ? 'mid' : 'near';
}
const TEXT: Record<Where, string> = {
  upper: 'upper',
  mid: 'mid',
  near: 'near',
  plume: 'plume',
  mudA: 'mud',
  mudB: 'mud',
  coral: 'coral',
  crab: 'crab',
  rock: 'rock',
};
const reach = (x: number, y: number) => {
  const d = Math.hypot(x - BASE.x, y - BASE.y);
  const k = d > A + B - 4 ? (A + B - 4) / d : 1;
  const nx = Math.max(212, Math.min(545, BASE.x + (x - BASE.x) * k));
  const ny = Math.max(56, BASE.y + (y - BASE.y) * k);
  return { x: nx, y: Math.min(ny, floor(nx) - 4) };
};

export default function F59({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [at, setAt] = useState({ x: 330, y: 210 });
  const [tool, setTool] = useState<'bottle' | 'core'>('bottle');
  const [got, setGot] = useState<string[]>([]);
  const [msg, setMsg] = useState<{ text: string; good: boolean } | null>(null);
  const [lab, setLab] = useState(false);
  const shown = useRef({ x: 330, y: 210 });
  const wetN = got.filter((g) => !g.startsWith('mud')).length;
  const mudN = got.length - wetN;
  const ready = wetN >= NEED.water && mudN >= NEED.mud;
  const move = (dx: number, dy: number) => setAt((p) => reach(p.x + dx * 26, p.y + dy * 26));
  const here = whereIs(at.x, at.y);
  const take = () => {
    const no = (k: string) => {
      play('hint');
      setMsg({ text: w(k), good: false });
    };
    if (here === 'coral') return no('coralNo');
    if (here === 'crab') return no('crabNo');
    const mud = here === 'mudA' || here === 'mudB';
    if (tool === 'core' && here === 'rock') return no('rockNo');
    if (tool === 'core' && !mud) return no('waterNo');
    if (tool === 'bottle' && (mud || here === 'rock')) return no('mudNo');
    if (got.includes(here)) return no('same');
    play('right');
    setGot([...got, here]);
    setMsg({ text: w('took', { name: fill(d.samples[here]) }), good: true });
  };
  if (lab) return <Lab d={d} got={got} back={() => setLab(false)} finish={finish} />;
  return (
    <div>
      <p>{w('need')}</p>
      <KeyArea
        label={w('move')}
        move={move}
        onKey={(k) => (k === ' ' || k === 'Enter' ? (take(), true) : false)}
      >
        <Drawing
          width={W}
          height={H}
          label={w('scene', { where: w(TEXT[here]) })}
          onPoint={(x, y, ph) => ph !== 'up' && setAt(reach(x, y))}
          draw={(g, s) => {
            const p = shown.current;
            p.x += (at.x - p.x) * 0.12;
            p.y += (at.y - p.y) * 0.12;
            scene(g, s, p, tool, here === 'coral' || here === 'crab');
          }}
        />
      </KeyArea>
      <p>{w('depth')}</p>
      <div className="row wrap" style={{ alignItems: 'flex-start', gap: '1rem 2rem' }}>
        <Pad move={move} labels={[w('up'), w('down'), w('left'), w('right')]} />
        <div>
          <Choice
            label={w('tool')}
            value={tool}
            set={setTool}
            options={[
              { value: 'bottle', label: w('bottle') },
              { value: 'core', label: w('core') },
            ]}
          />
          <Button kind="main" icon="tool" onClick={take}>
            {w('use')}
          </Button>
        </div>
        <div>
          <b>{w('got')}</b>
          <ul style={{ margin: 0 }}>
            {got.map((g) => (
              <li key={g}>
                <Say text={d.samples[g]} />
              </li>
            ))}
          </ul>
          <span>
            {w('bottle')}: {t('roundOf', { n: Math.min(wetN, 3), all: 3 })}. {w('core')}:{' '}
            {t('roundOf', { n: mudN, all: 2 })}.
          </span>
        </div>
      </div>
      <div aria-live="polite">{msg && <p className={`note ${msg.good ? 'good' : ''}`}>{msg.text}</p>}</div>
      {ready && (
        <Button
          kind="main"
          icon="flask"
          onClick={() => {
            setLab(true);
          }}
        >
          {w('lab')}
        </Button>
      )}
      <Facts notes={d.facts} />
    </div>
  );
}
function scene(
  g: CanvasRenderingContext2D,
  s: number,
  p: { x: number; y: number },
  tool: 'bottle' | 'core',
  stop: boolean,
) {
  water(g, W, H, s, '#3f9ab8', '#07303f');
  // A warm spring, with cloudy water rising from it.
  for (let i = 0; i < 26; i++) {
    const k = (i / 26 + s * 0.06) % 1;
    g.fillStyle = `rgba(214,220,205,${0.24 * (1 - k)})`;
    g.beginPath();
    g.arc(612 + Math.sin(i * 2.1 + s * 0.6) * (8 + 26 * k), 356 - k * 165, 11 + k * 24, 0, 7);
    g.fill();
  }
  const mud = g.createLinearGradient(0, 350, 0, H);
  mud.addColorStop(0, '#a58d6a');
  mud.addColorStop(1, '#4c3d2c');
  g.fillStyle = mud;
  g.beginPath();
  g.moveTo(0, H);
  for (let x = 0; x <= W; x += 8) g.lineTo(x, floor(x));
  g.lineTo(W, H);
  g.fill();
  g.fillStyle = 'rgba(255,240,200,.22)';
  for (let i = 0; i < 70; i++) g.fillRect((i * 83) % W, floor((i * 83) % W) + 8 + ((i * 29) % 52), 5, 2);
  g.fillStyle = '#3d4246';
  g.beginPath();
  g.moveTo(588, floor(588) + 4);
  g.lineTo(600, 352);
  g.lineTo(626, 350);
  g.lineTo(648, floor(648) - 14);
  g.lineTo(W, floor(W) - 30);
  g.lineTo(W, H);
  g.lineTo(600, H);
  g.fill();
  coral(g, 395, floor(395) + 4, s);
  crab(g, 268, floor(268) - 6, s);
  // The Submarine.
  const hull = g.createLinearGradient(0, 70, 0, 220);
  hull.addColorStop(0, '#ffe08a');
  hull.addColorStop(1, '#c98a12');
  g.fillStyle = hull;
  g.strokeStyle = '#062a38';
  g.lineWidth = 3;
  g.beginPath();
  g.ellipse(56, 140, 126, 74, 0, 0, 7);
  g.fill();
  g.stroke();
  const glass = g.createRadialGradient(104, 112, 6, 112, 130, 48);
  glass.addColorStop(0, '#f2fdff');
  glass.addColorStop(1, '#4fb3cc');
  g.fillStyle = glass;
  g.beginPath();
  g.arc(112, 128, 40, 0, 7);
  g.fill();
  g.stroke();
  // Two-part arm: the elbow follows from the lengths of both parts.
  const dx = p.x - BASE.x;
  const dy = p.y - BASE.y;
  const r = Math.max(40, Math.min(A + B - 1, Math.hypot(dx, dy)));
  const a = Math.atan2(dy, dx) - Math.acos((A * A + r * r - B * B) / (2 * A * r));
  const ex = BASE.x + Math.cos(a) * A;
  const ey = BASE.y + Math.sin(a) * A;
  const beam = g.createRadialGradient(p.x, p.y, 4, p.x, p.y, 90);
  beam.addColorStop(0, 'rgba(255,246,200,.42)');
  beam.addColorStop(1, 'rgba(255,246,200,0)');
  g.fillStyle = beam;
  g.fillRect(p.x - 90, p.y - 90, 180, 180);
  const limb = (x1: number, y1: number, x2: number, y2: number, t0: number) => {
    g.lineCap = 'round';
    for (const [lw, c] of [
      [t0 + 6, '#062a38'],
      [t0, '#dfe7ea'],
      [t0 * 0.35, '#8ea1a9'],
    ] as const) {
      g.lineWidth = lw;
      g.strokeStyle = c;
      g.beginPath();
      g.moveTo(x1, y1);
      g.lineTo(x2, y2);
      g.stroke();
    }
  };
  limb(BASE.x, BASE.y, ex, ey, 17);
  limb(ex, ey, p.x, p.y - 26, 13);
  g.lineWidth = 3;
  g.strokeStyle = '#062a38';
  for (const [x, y, q] of [
    [BASE.x, BASE.y, 15],
    [ex, ey, 13],
    [p.x, p.y - 28, 10],
  ]) {
    g.fillStyle = '#f2b632';
    g.beginPath();
    g.arc(x, y, q, 0, 7);
    g.fill();
    g.stroke();
  }
  g.fillStyle = tool === 'bottle' ? 'rgba(180,235,248,.92)' : 'rgba(240,240,235,.85)';
  g.beginPath();
  if (tool === 'bottle') g.roundRect(p.x - 12, p.y - 22, 24, 34, 6);
  else g.roundRect(p.x - 6, p.y - 24, 12, 42, 3);
  g.fill();
  g.stroke();
  g.fillStyle = stop ? '#ffb020' : '#8ff0b0';
  g.beginPath();
  if (stop) g.rect(p.x + 18, p.y - 38, 14, 14);
  else g.arc(p.x + 25, p.y - 31, 7, 0, 7);
  g.fill();
  g.stroke();
}
function coral(g: CanvasRenderingContext2D, x: number, y: number, s: number) {
  const branch = (bx: number, by: number, a: number, l: number, n: number) => {
    const ex = bx + Math.cos(a) * l;
    const ey = by + Math.sin(a) * l;
    g.strokeStyle = n > 2 ? '#d1466a' : '#f17d98';
    g.lineWidth = n * 3.2;
    g.lineCap = 'round';
    g.beginPath();
    g.moveTo(bx, by);
    g.lineTo(ex, ey);
    g.stroke();
    if (n > 1) {
      const m = Math.sin(s * 0.6 + bx) * 0.02;
      branch(ex, ey, a - 0.48 + m, l * 0.74, n - 1);
      branch(ex, ey, a + 0.42 + m, l * 0.78, n - 1);
    }
  };
  for (const k of [-0.7, -0.1, 0.55]) branch(x + k * 14, y, -Math.PI / 2 + k, 25, 4);
}
function crab(g: CanvasRenderingContext2D, x: number, y: number, s: number) {
  const m = Math.sin(s * 1.2) * 2;
  g.strokeStyle = '#8c3a1d';
  g.lineWidth = 3.5;
  for (const k of [-1, 1])
    for (let i = 0; i < 4; i++) {
      g.beginPath();
      g.moveTo(x + k * 10, y);
      g.lineTo(x + k * (20 + i * 4), y - 8 + i * 3);
      g.lineTo(x + k * (25 + i * 4), y + 9);
      g.stroke();
    }
  g.fillStyle = '#cf6033';
  g.beginPath();
  g.ellipse(x, y - 2, 18, 11, 0, 0, 7);
  g.fill();
  for (const k of [-1, 1]) {
    g.beginPath();
    g.arc(x + k * 23, y - 14 + m * k, 7, 0.4, 5.6);
    g.fill();
    g.fillStyle = '#062a38';
    g.beginPath();
    g.arc(x + k * 5, y - 14, 2.4, 0, 7);
    g.fill();
    g.fillStyle = '#cf6033';
  }
}
function Lab({ d, got, back, finish }: { d: Data; got: string[]; back: () => void; finish: () => void }) {
  const w = words(d.ui);
  const [sample, setSample] = useState(got[0]);
  const [seen, setSeen] = useState<string[]>([]);
  const all = got.flatMap((g) => Object.keys(d.results[g]).map((k) => `${g}:${k}`));
  const whole = all.every((k) => seen.includes(k));
  return (
    <div>
      <div className="row wrap">
        {got.map((g) => (
          <Button
            key={g}
            kind={g === sample ? 'main' : 'plain'}
            aria-pressed={g === sample}
            onClick={() => setSample(g)}
          >
            <Say text={d.samples[g]} />{' '}
            {Object.keys(d.results[g]).every((k) => seen.includes(`${g}:${k}`)) && (
              <Icon name="tick" size={18} />
            )}
          </Button>
        ))}
      </div>
      <h3>{w('study', { name: fill(d.samples[sample]) })}</h3>
      <div className="grid">
        <Vessel kind={sample} label={fill(d.samples[sample])} scope={seen.includes(`${sample}:scope`)} />
        <div>
          <p>
            <b>{w('tests')}</b>
          </p>
          <div className="row wrap">
            {Object.keys(d.results[sample]).map((k) => (
              <Button
                key={k}
                icon="flask"
                onClick={() => {
                  const now = [...new Set([...seen, `${sample}:${k}`])];
                  setSeen(now);
                  if (all.every((x) => now.includes(x)) && !whole) finish();
                }}
              >
                <Say text={d.tests[k]} />
              </Button>
            ))}
          </div>
          <dl aria-live="polite">
            {Object.entries(d.results[sample])
              .filter(([k]) => seen.includes(`${sample}:${k}`))
              .map(([k, x]) => (
                <div key={k} className="entry">
                  <dt>
                    <b>
                      <Say text={d.tests[k]} />
                    </b>
                  </dt>
                  <dd>
                    <Say text={x} />
                  </dd>
                </div>
              ))}
          </dl>
        </div>
      </div>
      {whole && (
        <Good>
          <p>{w('compare')}</p>
          <small>{w('finished')}</small>
        </Good>
      )}
      <Button onClick={back}>{w('back')}</Button>
    </div>
  );
}
function Vessel({ kind, label, scope }: { kind: string; label: string; scope: boolean }) {
  const mud = kind.startsWith('mud');
  const tint = { upper: '#c8f0f8', mid: '#9adcea', near: '#7cc6d8', plume: '#cfd6bd' }[kind] ?? '#9adcea';
  const bands =
    kind === 'mudB'
      ? ['#c9762a', '#2f2a27', '#d9963f', '#3d3733', '#a8551f', '#26221f']
      : ['#cbb48c', '#b59b72', '#a08760', '#8b7350', '#776141', '#635035'];
  return (
    <svg
      viewBox="0 0 320 230"
      role="img"
      aria-label={label}
      style={{ width: '100%', borderRadius: 16, background: '#dcecef' }}
    >
      <rect y="196" width="320" height="34" fill="#b88a55" />
      {mud ? (
        <g transform="translate(66 14)">
          {bands.map((b, i) => (
            <path key={b} d={`M3 ${46 + i * 23}q14 ${i % 2 ? 5 : -5} 27 0t27 0v24h-54z`} fill={b} />
          ))}
          <rect
            x="0"
            y="0"
            width="60"
            height="184"
            rx="8"
            fill="rgba(255,255,255,.22)"
            stroke="#36525e"
            strokeWidth="4"
          />
        </g>
      ) : (
        <g transform="translate(46 18)">
          <path
            d="M10 60q0-14 16-20V6h48v34q16 6 16 20v104q0 14-14 14H24q-14 0-14-14z"
            fill="rgba(255,255,255,.55)"
            stroke="#36525e"
            strokeWidth="4"
          />
          <path d="M13 70h74v94q0 11-11 11H24q-11 0-11-11z" fill={tint} />
          {Array.from({ length: kind === 'plume' ? 26 : 8 }, (_, i) => (
            <circle key={i} cx={20 + ((i * 37) % 62)} cy={80 + ((i * 53) % 86)} r="1.8" fill="#5d6e55" />
          ))}
          <rect x="28" y="0" width="44" height="12" rx="4" fill="#0b6078" />
        </g>
      )}
      <circle cx="236" cy="104" r="66" fill="#10303c" />
      <circle cx="236" cy="104" r="58" fill={mud ? '#efe6cf' : tint} />
      {mud && scope
        ? kind === 'mudA'
          ? [0, 1, 2, 3, 4].map((i) => (
              <g
                key={i}
                transform={`translate(${206 + ((i * 47) % 62)} ${74 + ((i * 31) % 60)}) scale(${0.8 + (i % 3) * 0.2})`}
              >
                {[0, 60, 120, 180, 240, 300].map((a) => (
                  <circle
                    key={a}
                    cx={Math.cos((a * Math.PI) / 180) * 7}
                    cy={Math.sin((a * Math.PI) / 180) * 7}
                    r="5"
                    fill="#fff"
                    stroke="#9b8b69"
                  />
                ))}
                <circle r="4" fill="#f4ecd6" stroke="#9b8b69" />
              </g>
            ))
          : [0, 1, 2, 3, 4, 5, 6].map((i) => (
              <path
                key={i}
                d="M0-10l9 5v10l-9 5-9-5v-10z"
                transform={`translate(${200 + ((i * 41) % 74)} ${70 + ((i * 29) % 70)}) rotate(${i * 25})`}
                fill={i % 2 ? '#e0b53c' : '#5a5046'}
                stroke="#2e2821"
              />
            ))
        : [0, 1, 2, 3, 4, 5].map((i) => (
            <circle
              key={i}
              cx={204 + ((i * 43) % 66)}
              cy={72 + ((i * 37) % 66)}
              r={3 + (i % 3)}
              fill={mud ? '#b59b72' : '#ffffffaa'}
            />
          ))}
    </svg>
  );
}
