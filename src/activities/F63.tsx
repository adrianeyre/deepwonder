import { useRef, useState } from 'react';
import { play } from '../audio/sound';
import { openPanel, prefersLessMotion } from '../game/store';
import {
  Button,
  Choice,
  Drawing,
  Facts,
  Good,
  Say,
  Slider,
  Toggle,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { KeyArea, disc, fill, tag, useStep, words, type Ui } from './D-shared';

export interface Trip {
  id: string;
  name: Text;
  note: Text;
  /** Where the wind blows from, in degrees clockwise from north. */
  wind: number;
  /** Tidal stream in knots, east and south. */
  tide: [number, number];
  from: [number, number];
  to: [number, number];
  shoals: [number, number, number][];
}
interface Data {
  ui: Ui;
  trips: Trip[];
  facts: Note[];
}
const W = 720;
const H = 500;
const SCALE = 1.75;
const RAD = Math.PI / 180;
const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
const compass = (deg: number) => POINTS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
const wrap = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;
/** Angle between the way the Boat points and where the wind comes from: 0 is straight into the wind. */
const offWind = (heading: number, wind: number) => Math.abs(wrap(heading - wind));
/** Best speed in knots at each angle to the wind: nothing in the no-go zone, and fastest on a reach. */
export function polar(a: number) {
  const pts = [
    [0, 0],
    [35, 0],
    [45, 3.2],
    [60, 4.4],
    [90, 5.6],
    [120, 5.4],
    [150, 4.5],
    [180, 3.8],
  ];
  for (let i = 1; i < pts.length; i++)
    if (a <= pts[i][0]) {
      const k = (a - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]);
      return pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k;
    }
  return pts[pts.length - 1][1];
}
/** The best sail setting: pulled in close to the wind, and let right out with the wind behind. */
export const bestSail = (a: number) => Math.max(0, Math.min(1, (a - 35) / 135));

export interface Sailing {
  x: number;
  y: number;
  /** Degrees clockwise from north. */
  h: number;
  /** Speed in knots. */
  v: number;
}
/** Where a trip starts, with the wind already in the sail. */
export const setOff = (t: Trip): Sailing => ({
  x: t.from[0],
  y: t.from[1],
  h: t.wind + (t.id === 'b' ? 55 : 90),
  v: 0,
});
/**
 * Moves the Boat on by `dt` seconds. `trim` is how well the sail is set, from 0 to 1. Shallow water and the
 * edge of the chart only ever push the Boat back, so nothing can go wrong.
 */
export function sailOn(
  b: Sailing,
  {
    trip,
    tide,
    aim,
    trim,
    dt,
  }: { trip: Trip; tide: [number, number]; aim: number | null; trim: number; dt: number },
) {
  b.v += (polar(offWind(b.h, trip.wind)) * trim - b.v) * (1 - Math.exp(-dt * 0.55));
  // A rudder needs water flowing past it, but a very slow Boat can still be turned with an oar.
  const rudder = Math.max(-1, Math.min(1, (aim === null ? 0 : wrap(aim - b.h)) / 12));
  b.h = (b.h + rudder * (10 + b.v * 5) * dt + 360) % 360;
  b.x += (Math.sin(b.h * RAD) * b.v + tide[0]) * dt * 3.1;
  b.y += (-Math.cos(b.h * RAD) * b.v + tide[1]) * dt * 3.1;
  let shallow = false;
  for (const [sx, sy, r] of trip.shoals) {
    const q = Math.hypot(b.x - sx, b.y - sy);
    if (q < r + 5) {
      shallow = true;
      b.x += ((b.x - sx) / (q || 1)) * dt * 26;
      b.y += ((b.y - sy) / (q || 1)) * dt * 26;
      b.v *= 1 - dt;
    }
  }
  b.x = Math.max(-188, Math.min(188, b.x));
  b.y = Math.max(-132, Math.min(132, b.y));
  return { shallow, rudder };
}

export default function F63({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [n, setN] = useState(0);
  const trip = d.trips[n];
  const [flow, setFlow] = useState(1);
  return (
    <div>
      <div className="row wrap">
        <Button icon="map" onClick={() => openPanel('map')}>
          {w('map')}
        </Button>
        <span>{w('safe')}</span>
      </div>
      <Choice
        label={w('trip')}
        value={n}
        set={setN}
        options={d.trips.map((x, i) => ({ value: i, label: fill(x.name) }))}
      />
      <p className="lead">
        <Say text={trip.note} />
      </p>
      <Sail
        key={n}
        w={w}
        trip={trip}
        flow={flow}
        turnTide={() => setFlow((f) => (f === 1 ? 0 : f === 0 ? -1 : 1))}
        next={n + 1 < d.trips.length ? () => setN(n + 1) : undefined}
        finish={finish}
      />
      <Facts notes={d.facts} />
    </div>
  );
}
function Sail({
  w,
  trip,
  flow,
  turnTide,
  next,
  finish,
}: {
  w: ReturnType<typeof words>;
  trip: Trip;
  flow: number;
  turnTide: () => void;
  next?: () => void;
  finish: () => void;
}) {
  const boat = useRef<Sailing | null>(null);
  boat.current ??= setOff(trip);
  // Each press asks for a new heading 15 degrees round. The rudder then straightens itself.
  const aim = useRef<number | null>(null);
  const helm = useRef(0);
  const [sail, setSail] = useState(0.4);
  const [auto, setAuto] = useState(true);
  // With less movement chosen, the Boat only moves when asked to.
  const [going, setGoing] = useState(!prefersLessMotion());
  const [left, setLeft] = useState(0);
  const [state, setState] = useState<'sailing' | 'shallow' | 'arrived'>('sailing');
  const [info, setInfo] = useState({ heading: 'N', speed: 0, off: 90, far: 999, dir: 'N' });
  const trail = useRef<[number, number][]>([]);
  const tick = useStep();
  const seen = useRef(0);
  const budget = useRef(0);
  const tide: [number, number] = [trip.tide[0] * flow, trip.tide[1] * flow];
  const steer = (k: number) => {
    aim.current = (aim.current ?? boat.current!.h) + k * 15;
  };
  const move = (dt: number) => {
    const b = boat.current!;
    const a = offWind(b.h, trip.wind);
    const trim = auto ? 1 : Math.max(0.25, 1 - Math.abs(sail - bestSail(a)) * 1.3);
    const { shallow, rudder } = sailOn(b, { trip, tide, aim: aim.current, trim, dt });
    helm.current = rudder;
    const p = trail.current;
    const z = p[p.length - 1];
    if (!z || Math.hypot(z[0] - b.x, z[1] - b.y) > 4) p.push([b.x, b.y]);
    if (p.length > 400) p.shift();
    return shallow;
  };
  const a = info.off;
  const point = a < 40 ? 'irons' : a < 65 ? 'close' : a < 112 ? 'reach' : a < 160 ? 'broad' : 'run';
  const act = (k: string) => {
    if (k === ' ') setGoing((x) => !x);
    else return false;
    return true;
  };
  return (
    <>
      <KeyArea
        label={w('how')}
        move={(dx, dy) =>
          dx ? steer(dx) : (setAuto(false), setSail((s) => Math.max(0, Math.min(1, s + dy * 0.1))))
        }
        onKey={act}
      >
        <Drawing
          width={W}
          height={H}
          label={w('scene', {
            sail: w(point),
            heading: w(info.heading),
            speed: info.speed.toFixed(1),
            far: w('dist', { n: info.far }),
            dir: w(info.dir),
          })}
          draw={(g, s) => {
            const dt = tick(s) * (prefersLessMotion() ? 1 / 0.35 : 1);
            const run = state !== 'arrived' && (going || budget.current > 0);
            let shallow = false;
            if (run) {
              shallow = move(dt);
              if (!going) budget.current = Math.max(0, budget.current - dt);
            }
            const b = boat.current!;
            if (s - seen.current > 0.25 || s < seen.current) {
              seen.current = s;
              const far = Math.hypot(trip.to[0] - b.x, trip.to[1] - b.y);
              setInfo({
                heading: compass(b.h),
                speed: b.v,
                off: offWind(b.h, trip.wind),
                far: Math.round(far / 5) * 50,
                dir: compass(Math.atan2(trip.to[0] - b.x, b.y - trip.to[1]) / RAD),
              });
              setLeft(Math.ceil(budget.current));
              if (far < 13 && state !== 'arrived') {
                setState('arrived');
                play('reward');
                finish();
              } else if (state !== 'arrived') setState(shallow ? 'shallow' : 'sailing');
            }
            const set = auto ? bestSail(offWind(b.h, trip.wind)) : sail;
            paint(g, s, trip, tide, b, trail.current, set, helm.current, w);
          }}
        />
      </KeyArea>
      <div aria-live="polite">
        {state === 'arrived' ? (
          <Good>
            <p>{w('arrived')}</p>
            <div className="row wrap">
              {next && (
                <Button kind="main" onClick={next}>
                  {w('next')}
                </Button>
              )}
              <Button icon="down" onClick={() => openPanel('map')}>
                {w('dive')}
              </Button>
            </div>
          </Good>
        ) : (
          <p className="note">{state === 'shallow' ? w('shallow') : w(point)}</p>
        )}
      </div>
      <div className="row wrap">
        <Button onClick={() => steer(-1)}>{w('left')}</Button>
        <Button
          onClick={() => {
            aim.current = null;
            helm.current = 0;
          }}
        >
          {w('centre')}
        </Button>
        <Button onClick={() => steer(1)}>{w('right')}</Button>
        <Button kind="main" icon={going ? 'pause' : 'play'} onClick={() => setGoing(!going)}>
          {w(going ? 'hold' : 'go')}
        </Button>
        {!going && (
          <Button
            disabled={left > 0}
            onClick={() => {
              budget.current = 10;
              setLeft(10);
            }}
          >
            {w('step')}
          </Button>
        )}
      </div>
      <Toggle label={w('autoSail')} on={auto} set={setAuto} />
      {!auto && (
        <Slider
          label={w('out')}
          value={sail}
          step={0.05}
          set={setSail}
          show={w('sail', { n: Math.round(sail * 100) })}
        />
      )}
      <p>
        {w('wind', { dir: w(compass(trip.wind)) })}{' '}
        {tide[0] || tide[1]
          ? w('tide', {
              dir: w(compass(Math.atan2(tide[0], -tide[1]) / RAD)),
              n: Math.hypot(...tide).toFixed(1),
            })
          : w('noTide')}{' '}
        {w('chart')} {w('how')}
      </p>
      {(trip.tide[0] !== 0 || trip.tide[1] !== 0) && <Button onClick={turnTide}>{w('nextTide')}</Button>}
    </>
  );
}
function paint(
  g: CanvasRenderingContext2D,
  s: number,
  trip: Trip,
  tide: [number, number],
  b: { x: number; y: number; h: number; v: number },
  trail: [number, number][],
  sail: number,
  rudder: number,
  w: ReturnType<typeof words>,
) {
  const X = (x: number) => W / 2 + x * SCALE;
  const Y = (y: number) => H / 2 + y * SCALE;
  const sea = g.createLinearGradient(0, 0, W, H);
  sea.addColorStop(0, '#3c8fb4');
  sea.addColorStop(1, '#2a7398');
  g.fillStyle = sea;
  g.fillRect(0, 0, W, H);
  for (const [sx, sy, r] of trip.shoals)
    for (const [k, c] of [
      [1.6, '#5fb0c8'],
      [1.3, '#8fd0d6'],
      [1, '#cfe9d2'],
      [0.6, '#efe2b0'],
    ] as const) {
      g.fillStyle = c;
      g.beginPath();
      for (let i = 0; i <= 40; i++) {
        const a = (i / 40) * Math.PI * 2;
        const q = r * k * (1 + 0.08 * Math.sin(a * 3 + sx) + 0.05 * Math.sin(a * 5));
        g.lineTo(X(sx + Math.cos(a) * q), Y(sy + Math.sin(a) * q));
      }
      g.fill();
      g.strokeStyle = 'rgba(6,42,56,.25)';
      g.lineWidth = 1;
      g.stroke();
    }
  g.strokeStyle = 'rgba(255,255,255,.12)';
  g.lineWidth = 1;
  for (let i = -4; i <= 4; i++) {
    g.beginPath();
    g.moveTo(X(i * 50), 0);
    g.lineTo(X(i * 50), H);
    g.moveTo(0, Y(i * 50));
    g.lineTo(W, Y(i * 50));
    g.stroke();
  }
  // Streaks show which way the wind blows, and short arrows show the tide.
  const wx = -Math.sin(trip.wind * RAD);
  const wy = Math.cos(trip.wind * RAD);
  g.strokeStyle = 'rgba(255,255,255,.4)';
  g.lineWidth = 2;
  for (let i = 0; i < 22; i++) {
    const px = (((i * 97 + wx * s * 42) % W) + W) % W;
    const py = (((i * 61 + wy * s * 42) % H) + H) % H;
    g.beginPath();
    g.moveTo(px, py);
    g.lineTo(px + wx * 26, py + wy * 26);
    g.stroke();
  }
  if (tide[0] || tide[1]) {
    const q = Math.hypot(...tide);
    g.strokeStyle = '#062a38';
    g.lineWidth = 3;
    for (let i = 0; i < 8; i++) {
      const px = 60 + ((i * 173) % (W - 120));
      const py = 60 + ((i * 109 + s * 9 * tide[1] + H * 4) % (H - 120));
      const ux = (tide[0] / q) * 18;
      const uy = (tide[1] / q) * 18;
      g.beginPath();
      g.moveTo(px - ux, py - uy);
      g.lineTo(px + ux, py + uy);
      g.lineTo(px + ux * 0.4 - uy * 0.45, py + uy * 0.4 + ux * 0.45);
      g.moveTo(px + ux, py + uy);
      g.lineTo(px + ux * 0.4 + uy * 0.45, py + uy * 0.4 - ux * 0.45);
      g.stroke();
    }
  }
  g.setLineDash([2, 8]);
  g.strokeStyle = '#fff';
  g.lineWidth = 3;
  g.lineCap = 'round';
  g.beginPath();
  for (const [x, y] of trail) g.lineTo(X(x), Y(y));
  g.stroke();
  g.setLineDash([]);
  const [tx, ty] = [X(trip.to[0]), Y(trip.to[1])];
  g.strokeStyle = 'rgba(255,255,255,.7)';
  g.lineWidth = 2;
  g.beginPath();
  g.arc(tx, ty, 23, 0, 7);
  g.stroke();
  g.fillStyle = '#f2b632';
  g.strokeStyle = '#062a38';
  g.lineWidth = 3;
  g.beginPath();
  g.arc(tx, ty, 11, 0, 7);
  g.fill();
  g.stroke();
  g.beginPath();
  g.moveTo(tx, ty - 10);
  g.lineTo(tx, ty - 32);
  g.lineTo(tx + 16, ty - 26);
  g.lineTo(tx, ty - 20);
  g.stroke();
  g.fill();
  // The Boat.
  g.save();
  g.translate(X(b.x), Y(b.y));
  g.rotate(b.h * RAD);
  const hull = () => {
    g.beginPath();
    g.moveTo(0, -30);
    g.bezierCurveTo(15, -14, 14, 14, 9, 26);
    g.lineTo(-9, 26);
    g.bezierCurveTo(-14, 14, -15, -14, 0, -30);
  };
  g.fillStyle = 'rgba(0,30,45,.25)';
  g.translate(4, 5);
  hull();
  g.fill();
  g.translate(-4, -5);
  const wood = g.createLinearGradient(-14, 0, 14, 0);
  wood.addColorStop(0, '#f7ede0');
  wood.addColorStop(1, '#c7a77e');
  g.fillStyle = wood;
  hull();
  g.fill();
  g.strokeStyle = '#062a38';
  g.lineWidth = 2.5;
  g.stroke();
  g.fillStyle = '#b98149';
  g.fillRect(-6, 6, 12, 13);
  g.save();
  g.translate(0, 26);
  g.rotate(-rudder * 0.6);
  g.fillStyle = '#062a38';
  g.fillRect(-2, 0, 4, 12);
  g.restore();
  // The sail swings to the side away from the wind.
  const side = wrap(trip.wind - b.h) > 0 ? 1 : -1;
  const off = offWind(b.h, trip.wind);
  const flap = off < 40 ? Math.sin(s * 9) * 0.12 : 0;
  g.translate(0, -8);
  g.rotate(side * (0.12 + sail * 1.35) + flap);
  const full = off < 40 ? 2 : 9;
  g.fillStyle = 'rgba(255,255,255,.95)';
  g.beginPath();
  g.moveTo(0, 0);
  g.quadraticCurveTo(-side * full, 18, 0, 38);
  g.quadraticCurveTo(side * 1.5, 18, 0, 0);
  g.fill();
  g.stroke();
  g.restore();
  // Wind arrow and compass.
  g.save();
  g.translate(56, 58);
  g.fillStyle = 'rgba(251,246,234,.94)';
  g.beginPath();
  g.arc(0, 0, 40, 0, 7);
  g.fill();
  g.strokeStyle = '#062a38';
  g.lineWidth = 2.5;
  g.stroke();
  g.rotate((trip.wind + 180) * RAD);
  g.fillStyle = '#0b6078';
  g.beginPath();
  g.moveTo(0, -29);
  g.lineTo(12, -8);
  g.lineTo(4, -8);
  g.lineTo(4, 27);
  g.lineTo(-4, 27);
  g.lineTo(-4, -8);
  g.lineTo(-12, -8);
  g.fill();
  g.restore();
  tag(g, w('wind', { dir: w(compass(trip.wind)) }), 102, 58, 14, 'left');
  disc(g, W - 30, 32, w('N')[0].toUpperCase(), '#fff', 16);
  tag(g, `${w('speedL')}: ${w('knots', { n: b.v.toFixed(1) })}`, W - 16, H - 24, 15, 'right');
}
