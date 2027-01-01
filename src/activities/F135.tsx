import { useMemo, useState } from 'react';
import map from '../../content/map.json';
import { say } from '../content';
import {
  Found,
  Guess,
  Readings,
  Reply,
  arrow,
  clamp,
  mix,
  noise,
  num,
  tag,
  words,
  type Words,
} from './a-shared';
import {
  Button,
  Choice,
  Drawing,
  Fact,
  Facts,
  Slider,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Place extends Note {
  id: string;
  kind: 'ridge' | 'trench';
  lon: number;
  lat: number;
  name: Text;
}
interface Data extends Words {
  speedFact: Note;
  apartFacts: Note[];
  meetFacts: Note[];
  places: Place[];
  win: Text;
  model: Note;
}
type G = CanvasRenderingContext2D;
/** 1 cm a year is 10 km in a million years. */
const made = (cm: number, my: number) => cm * 10 * my;
/** Kilometres across the picture. */
const WIDE = 1600;
const PX = 760 / WIDE;
const SEA = 60;

/** Young seabed is warm and stands high. It sinks as it cools, with the square root of its age. */
const drop = (my: number) => 2.5 + 0.35 * Math.sqrt(my);
const km = (deep: number) => SEA + deep * 17;

function back(g: G, W: number, H: number) {
  const f = g.createLinearGradient(0, SEA, 0, SEA + 130);
  f.addColorStop(0, '#6fc9dc');
  f.addColorStop(1, '#0b5268');
  g.fillStyle = '#dff1f7';
  g.fillRect(0, 0, W, SEA);
  g.fillStyle = f;
  g.fillRect(0, SEA, W, H - SEA);
  const m = g.createLinearGradient(0, 190, 0, H);
  m.addColorStop(0, '#d8622c');
  m.addColorStop(1, '#f2a03a');
  g.fillStyle = m;
  g.fillRect(0, 215, W, H - 215);
}
const STRIPES = ['#59676e', '#77868d'];
function apartPic(
  g: G,
  W: number,
  H: number,
  cm: number,
  my: number,
  t: number,
  w: ReturnType<typeof words>,
) {
  back(g, W, H);
  const half = (made(cm, my) / 2) * PX;
  const thick = (age: number) => 10 + 9 * Math.sqrt(age);
  const ageAt = (x: number) => Math.abs(x - W / 2) / PX / (cm * 5);
  const OLD = 30;
  for (const side of [-1, 1]) {
    // New seabed in stripes, one for each million years or so.
    for (let x = 0; x < W / 2; x += 2) {
      const at = W / 2 + side * x;
      const old = x > half;
      const age = old ? OLD + my + (x - half) / 40 : ageAt(at);
      const top = km(old ? mix(drop(age), drop(OLD + my), 0.5) : drop(age));
      const every = cm > 10 ? 1 : 2;
      g.fillStyle = old ? '#4a3f33' : STRIPES[Math.floor(age / every) % 2];
      g.fillRect(at - (side < 0 ? 2 : 0), top, 2.5, thick(Math.min(age, OLD)) + 6);
      g.fillStyle = '#d8622c';
      const under = top + thick(Math.min(age, OLD)) + 5;
      g.fillRect(at - (side < 0 ? 2 : 0), under, 2.5, Math.max(0, 217 - under));
      g.fillStyle = old ? '#a3937a' : '#9fb0b7';
      g.fillRect(at - (side < 0 ? 2 : 0), top, 2.5, 3);
    }
  }
  // Hot rock rising under the ridge.
  const f = g.createRadialGradient(W / 2, 150, 4, W / 2, 210, 120);
  f.addColorStop(0, '#ffe08a');
  f.addColorStop(0.35, 'rgba(242,120,40,.95)');
  f.addColorStop(1, 'rgba(216,98,44,0)');
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(W / 2 - 3, km(2.6));
  g.lineTo(W / 2 + 3, km(2.6));
  g.lineTo(W / 2 + 95, 330);
  g.lineTo(W / 2 - 95, 330);
  g.fill();
  for (let i = 0; i < 3; i++)
    arrow(g, W / 2 - 34 + i * 34, 320 - ((t * 14 + i * 9) % 26), 0, -34, '#7a2410', 5);
  arrow(g, W / 2 - 90, 178, -90, 0, '#fbf6ea', 9);
  arrow(g, W / 2 + 90, 178, 90, 0, '#fbf6ea', 9);
  tag(g, w('ridge'), W / 2, 82, { size: 17 });
  tag(g, w('sea'), 44, SEA + 20, { size: 15 });
  tag(g, w('mantle'), W / 2, H - 24, { size: 16 });
  if (half > 60) {
    tag(g, w('newest'), W / 2, 128, { size: 14 });
    if (half < W / 2 - 60) {
      tag(g, w('old'), clamp(W / 2 - half - 60, 60, W), 232, { size: 14 });
      tag(g, w('old'), clamp(W / 2 + half + 60, 0, W - 60), 232, { size: 14 });
    }
  }
}
/** Where the surface of the sinking plate is, by distance along it from the left. It bends down at the trench. */
const HINGE = 400;
function slab(s: number): [number, number, number] {
  if (s < HINGE) return [s, 148, 0];
  const r = 210;
  const a = Math.min((s - HINGE) / r, 0.82);
  const more = Math.max(0, s - HINGE - 0.82 * r);
  return [HINGE + Math.sin(a) * r + more * Math.cos(a), 148 + (1 - Math.cos(a)) * r + more * Math.sin(a), a];
}
function meetPic(g: G, W: number, H: number, cm: number, my: number, t: number, w: ReturnType<typeof words>) {
  back(g, W, H);
  g.fillStyle = '#d8622c';
  g.fillRect(0, 180, W, 36);
  // The land, with a sloping edge down into the trench.
  g.fillStyle = '#8b7a4f';
  g.beginPath();
  g.moveTo(442, 172);
  g.quadraticCurveTo(486, 84, 540, 58);
  for (let x = 540; x <= W; x += 8)
    g.lineTo(x, 48 - Math.max(0, 1 - Math.abs(x - 636) / 60) * 22 - noise(x) * 5);
  g.lineTo(W, 262);
  g.lineTo(560, 262);
  g.closePath();
  g.fill();
  g.strokeStyle = '#5b4a27';
  g.lineWidth = 2.5;
  g.stroke();
  // The ocean plate, with marks on it that move along and go down.
  const moved = made(cm, my) * PX;
  for (let s = -40; s < 800; s += 2) {
    const [x, y, a] = slab(Math.max(0, s));
    const [nx, ny] = [-Math.sin(a), Math.cos(a)];
    const mark = Math.floor((s - moved + 100000) / 38) % 2;
    g.strokeStyle = STRIPES[mark];
    g.globalAlpha = s > 640 ? clamp((800 - s) / 160, 0, 1) : 1;
    g.lineWidth = 3;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + nx * 42, y + ny * 42);
    g.stroke();
  }
  g.globalAlpha = 1;
  // Melted rock rises to the volcanoes.
  g.fillStyle = '#ffd672';
  for (let i = 0; i < 7; i++) {
    const k = (t * 0.12 + i / 7) % 1;
    g.beginPath();
    g.arc(636 + Math.sin(i * 3 + k * 6) * 5, mix(300, 40, k), 6 - k * 2, 0, 7);
    g.fill();
  }
  g.fillStyle = 'rgba(90,90,90,.5)';
  for (let i = 0; i < 4; i++) {
    const k = (t * 0.1 + i / 4) % 1;
    g.beginPath();
    g.arc(636 + k * 34, 22 - k * 16, 5 + k * 9, 0, 7);
    g.fill();
  }
  arrow(g, 150, 172, 100, 0, '#fbf6ea', 9);
  arrow(g, 540, 262, 58, 60, '#fbf6ea', 9);
  arrow(g, 742, 150, -60, 0, '#fbf6ea', 9);
  tag(g, w('trench'), 424, 112, { size: 17 });
  tag(g, w('sea'), 44, SEA + 20, { size: 15 });
  tag(g, w('volcano'), 560, 24, { size: 15 });
  tag(g, w('land'), 700, 100, { size: 15 });
  tag(g, w('plate'), 100, 172, { size: 15 });
  tag(g, w('mantle'), 120, H - 24, { size: 16 });
}

function Plates({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const land = useMemo(() => new Path2D(map.path), []);
  const [mode, setMode] = useState<'apart' | 'meet'>('apart');
  const [cm, setCm] = useState(2.5);
  const [my, setMy] = useState(0);
  const [seen, setSeen] = useState<string[]>([]);
  const [id, setId] = useState(d.places[0].id);
  const rate = mode === 'apart' ? cm : 7;
  const n = num(made(rate, my));
  const place = d.places.find((p) => p.id === id)!;
  const time = (v: number) => {
    setMy(v);
    if (v < 2 || seen.includes(mode)) return;
    setSeen([...seen, mode]);
    if (seen.length === 1) finish();
  };
  return (
    <>
      <Reply d={d} picked={picked} />
      <Fact note={d.speedFact} />
      <Choice
        label={w('which')}
        value={mode}
        set={(m) => {
          setMode(m);
          setMy(0);
        }}
        options={[
          { value: 'apart', label: w('apart') },
          { value: 'meet', label: w('meet') },
        ]}
      />
      <Drawing
        label={w(mode === 'apart' ? 'picA' : 'picB', { n })}
        width={760}
        height={380}
        draw={(g, t, W, H) => (mode === 'apart' ? apartPic : meetPic)(g, W, H, rate, my, t, w)}
      />
      <Slider
        label={w('time')}
        min={0}
        max={10}
        step={0.25}
        value={my}
        set={time}
        show={my ? w('my', { n: my }) : w('zero')}
      />
      {mode === 'apart' && (
        <Choice
          label={w('speed')}
          value={cm}
          set={setCm}
          options={[
            { value: 2.5, label: w('slow') },
            { value: 15, label: w('fast') },
          ]}
        />
      )}
      <Readings
        list={[
          [w(mode === 'apart' ? 'made' : 'sunk'), w('km', { n })],
          [w('life'), w('lifeV', { n: num(rate * 10) })],
        ]}
      />
      <Facts notes={mode === 'apart' ? d.apartFacts : d.meetFacts} />
      {seen.length === 2 && <Found text={d.win} />}
      <h3>{w('map')}</h3>
      <Drawing
        label={w('mapPic', { n: d.places.length, name: say(place.name) })}
        width={760}
        height={330}
        onPoint={(x, y, phase) => {
          if (phase !== 'down') return;
          const k = 760 / 360;
          const best = d.places
            .map((p) => [Math.hypot((p.lon + 180) * k - x, (78 - p.lat) * k - y), p.id] as const)
            .sort((a, b) => a[0] - b[0])[0];
          if (best[0] < 60) setId(best[1]);
        }}
        draw={(g, _t, W, H) => {
          const k = W / 360;
          g.fillStyle = '#cfe6ec';
          g.fillRect(0, 0, W, H);
          g.save();
          g.scale(k, k);
          g.translate(0, -12);
          g.fillStyle = '#d9c591';
          g.fill(land);
          g.restore();
          for (const p of d.places) {
            const [x, y] = [(p.lon + 180) * k, (78 - p.lat) * k];
            const on = p.id === id;
            g.fillStyle = p.kind === 'ridge' ? '#b63d20' : '#0b3d63';
            g.strokeStyle = on ? '#0c2b38' : '#fff';
            g.lineWidth = on ? 4 : 2;
            const s = on ? 12 : 8;
            g.beginPath();
            // Ridges point up and trenches point down.
            const up = p.kind === 'ridge' ? 1 : -1;
            g.moveTo(x, y - s * up);
            g.lineTo(x + s, y + s * 0.8 * up);
            g.lineTo(x - s, y + s * 0.8 * up);
            g.closePath();
            g.stroke();
            g.fill();
            if (on) tag(g, say(p.name), clamp(x, 100, W - 100), y + 28, { size: 16 });
          }
        }}
      />
      <div className="row wrap">
        {d.places.map((p) => (
          <Button key={p.id} aria-pressed={p.id === id} onClick={() => setId(p.id)}>
            {`${p.kind === 'ridge' ? '▲' : '▼'} ${say(p.name)}`}
          </Button>
        ))}
      </div>
      <div aria-live="polite">
        <Fact note={{ text: place.text, source: place.source, fact: true }} />
      </div>
      <Fact note={d.model} />
    </>
  );
}
export default function F135({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Plates d={d} picked={n} finish={finish} />}</Guess>;
}
