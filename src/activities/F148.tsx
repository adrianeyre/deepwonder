import { useEffect, useMemo, useRef, useState } from 'react';
import { creature, site as siteOf } from '../content';
import { useGame } from '../game/store';
import { trueDepth } from '../sim/depth';
import { fbm } from '../sim/math';
import { seabed } from '../sim/terrain';
import { Button, Drawing, Icon, Slider, thumb, type ActivityProps } from './kit';
import { KeyArea, chartColour, disc, tag, useImages, useStep, words, type Ui } from './D-shared';

type P3 = [number, number, number];
interface MarkOf {
  kind: 'scan' | 'photo';
  creature: string | null;
  pos: P3;
  /** Seconds into the Dive. */
  at: number;
}
interface Dive {
  site: string;
  scanned: string[];
  seconds: number;
  deepest: number;
  track: P3[];
  marks?: MarkOf[];
}
const W = 760;
const H = 480;
const N = 40;

/** A wandering example route, for before the first Dive. */
function example(): Dive {
  const s = siteOf('reef');
  const track: P3[] = [];
  for (let i = 0; i < 110; i++) {
    const a = i / 110;
    const x = Math.sin(a * 5.4) * 42 + (fbm(a * 6, 1, 3) - 0.5) * 24;
    const z = 48 - a * 92 + Math.sin(a * 9) * 12;
    const low = seabed(s.terrain, x, z) + 2.5;
    track.push([x, Math.min(-2, Math.max(low, -2 - Math.sin(Math.min(1, a * 1.25) * Math.PI) * 21)), z]);
  }
  const mark = (i: number, kind: 'scan' | 'photo', id: string): MarkOf => ({
    kind,
    creature: id,
    pos: track[i],
    at: i * 2,
  });
  return {
    site: 'reef',
    scanned: ['clownfish', 'green-turtle', 'manta-ray'],
    seconds: 220,
    deepest: 22,
    track,
    marks: [
      mark(20, 'scan', 'clownfish'),
      mark(47, 'scan', 'green-turtle'),
      mark(53, 'photo', 'green-turtle'),
      mark(84, 'scan', 'manta-ray'),
    ],
  };
}
export default function F148({ data, finish }: ActivityProps) {
  const w = words((data as { ui: Ui }).ui);
  const last = useGame((s) => s.lastDive) as Dive | null;
  const real = !!last && last.track.length > 1 && !!siteOf(last.site);
  const dive = useMemo(() => (real ? last : example()), [real, last]);
  const s = siteOf(dive.site);
  const total = (dive.track.length - 1) * 2;
  const marks = dive.marks ?? [];
  const [now, setNow] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [view, setView] = useState({ yaw: 2.55, tilt: 0.8 });
  const time = useRef(0);
  const tick = useStep();
  const shown = useRef({ yaw: 2.55, tilt: 0.8 });
  const drag = useRef<[number, number] | null>(null);
  const image = useImages([...new Set(marks.flatMap((m) => (m.creature ? [thumb(m.creature)] : [])))]);
  const done = useRef(false);
  useEffect(() => {
    if (now < total || done.current) return;
    done.current = true;
    finish();
  }, [now, total, finish]);
  const half = s.terrain.half;
  const land = useMemo(() => {
    const y: number[][] = [];
    let low = 0;
    let high = -Infinity;
    for (let j = 0; j <= N; j++) {
      y.push([]);
      for (let i = 0; i <= N; i++) {
        const v = Math.min(2, seabed(s.terrain, (i / N) * 2 * half - half, (j / N) * 2 * half - half));
        y[j].push(v);
        low = Math.min(low, v);
        high = Math.max(high, v);
      }
    }
    return { y, low, high };
  }, [s, half]);
  // Very deep sites start the picture near the seabed, so that the shape of it can be seen.
  const top = Math.max(...dive.track.map((q) => q[1]), land.high);
  const tall = Math.min(2.2, (half * 0.55) / Math.max(4, top - land.low));
  const go = (v: number) => {
    time.current = Math.max(0, Math.min(total, v));
    setNow(time.current);
  };
  const at = (v: number): P3 => {
    const i = Math.min(dive.track.length - 1, Math.floor(v / 2));
    const a = dive.track[i];
    const b = dive.track[Math.min(dive.track.length - 1, i + 1)];
    const k = v / 2 - i;
    return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  };
  const turn = (dy: number, dt: number) =>
    setView((v) => ({ yaw: v.yaw + dy, tilt: Math.max(0.25, Math.min(1.35, v.tilt + dt)) }));
  const metres = Math.round(trueDepth(s.depthScale, at(now)[1]));
  const clock = (v: number) => w('at', { m: Math.floor(v / 60), s: Math.floor(v % 60) });
  const label = w('map', { site: s.name, when: clock(now), d: metres.toLocaleString() });
  const draw = (g: CanvasRenderingContext2D, sec: number) => {
    const dt = tick(sec);
    if (playing) {
      const before = time.current;
      time.current = Math.min(total, before + dt * Math.max(5, total / 45));
      if (Math.floor(before) !== Math.floor(time.current) || time.current === total) setNow(time.current);
      if (time.current >= total) setPlaying(false);
    }
    const v = shown.current;
    v.yaw += (view.yaw - v.yaw) * 0.14;
    v.tilt += (view.tilt - v.tilt) * 0.14;
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#bfe4ee');
    bg.addColorStop(1, '#5da7bf');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);
    const [cy, sy, ct, st] = [Math.cos(v.yaw), Math.sin(v.yaw), Math.cos(v.tilt), Math.sin(v.tilt)];
    const k = (W * 0.285) / half;
    const mid = (top + land.low) / 2;
    /** Screen place, and how far back it is. */
    const P = (x: number, y: number, z: number): P3 => {
      const rx = x * cy - z * sy;
      const rz = x * sy + z * cy;
      const h = (y - mid) * tall;
      return [W / 2 + rx * k, H / 2 + 8 + (rz * st - h * ct) * k, rz * ct + h * st];
    };
    const X = (i: number) => (i / N) * 2 * half - half;
    const pts = land.y.map((row, j) => row.map((y, i) => P(X(i), y, X(j))));
    const cells: [number, number, number][] = [];
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) cells.push([pts[j][i][2] + pts[j + 1][i + 1][2], i, j]);
    cells.sort((a, b) => a[0] - b[0]);
    // The four walls below the land make it a solid block.
    const base = land.low - (half * 0.06) / tall;
    const wall = (list: [number, number][], shade: string) => {
      g.fillStyle = shade;
      g.beginPath();
      for (const [i, j] of list) g.lineTo(pts[j][i][0], pts[j][i][1]);
      const [a, b] = [list[list.length - 1], list[0]];
      const p1 = P(X(a[0]), base, X(a[1]));
      const p2 = P(X(b[0]), base, X(b[1]));
      g.lineTo(p1[0], p1[1]);
      g.lineTo(p2[0], p2[1]);
      g.fill();
    };
    const line = Array.from({ length: N + 1 }, (_, i) => i);
    for (const [, i, j] of cells) {
      const [a, b, c, e] = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]];
      const y = land.y;
      const depth = -(y[j][i] + y[j + 1][i + 1]) / 2;
      const slope = (y[j][i + 1] - y[j][i]) * 0.5 + (y[j + 1][i] - y[j][i]) * -0.4;
      const light = Math.max(-0.45, Math.min(0.4, (slope * tall * N) / (half * 5)));
      g.fillStyle =
        depth <= 0
          ? '#e2cf98'
          : chartColour((depth - Math.max(0, s.terrain.shallow)) / (s.terrain.deep - s.terrain.shallow));
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
      g.lineTo(c[0], c[1]);
      g.lineTo(e[0], e[1]);
      g.closePath();
      g.fill();
      g.fillStyle = light > 0 ? `rgba(255,255,255,${light})` : `rgba(0,20,40,${-light})`;
      g.fill();
      g.strokeStyle = 'rgba(6,42,56,.13)';
      g.lineWidth = 0.7;
      g.stroke();
    }
    if (cy > 0)
      wall(
        line.map((i) => [i, N]),
        '#8a7045',
      );
    else
      wall(
        line.map((i) => [i, 0]),
        '#8a7045',
      );
    if (sy > 0)
      wall(
        line.map((j) => [N, j]),
        '#6f5936',
      );
    else
      wall(
        line.map((j) => [0, j]),
        '#6f5936',
      );
    // The edge of the surface, where the Dive began and ended.
    if (top > -20) {
      g.beginPath();
      for (const [a, b] of [
        [-half, -half],
        [half, -half],
        [half, half],
        [-half, half],
      ]) {
        const c = P(a, 0, b);
        g.lineTo(c[0], c[1]);
      }
      g.closePath();
      g.fillStyle = 'rgba(190,232,244,.16)';
      g.fill();
      g.strokeStyle = 'rgba(255,255,255,.75)';
      g.lineWidth = 1.5;
      g.stroke();
    }
    // The route so far is solid, and the rest is dotted.
    const upTo = time.current / 2;
    const q = at(time.current);
    const route = (list: P3[], colour: string, width: number, dash: number[]) => {
      g.setLineDash(dash);
      g.strokeStyle = colour;
      g.lineWidth = width;
      g.lineCap = g.lineJoin = 'round';
      g.beginPath();
      for (const r of list) {
        const [a, b] = P(...r);
        g.lineTo(a, b);
      }
      g.stroke();
      g.setLineDash([]);
    };
    const past = [...dive.track.slice(0, Math.floor(upTo) + 1), q];
    route(dive.track, 'rgba(6,42,56,.55)', 2.5, [2, 7]);
    route(past, '#062a38', 7, []);
    route(past, '#f2b632', 3.5, []);
    const pin = (r: P3) => {
      const a = P(...r);
      const b = P(r[0], Math.min(r[1], seabed(s.terrain, r[0], r[2])), r[2]);
      g.strokeStyle = 'rgba(6,42,56,.6)';
      g.lineWidth = 2;
      g.beginPath();
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
      g.stroke();
      g.fillStyle = 'rgba(6,42,56,.35)';
      g.beginPath();
      g.ellipse(b[0], b[1], 7, 3.5, 0, 0, 7);
      g.fill();
      return a;
    };
    const a0 = P(...dive.track[0]);
    if (time.current > 5) tag(g, w('start'), a0[0], a0[1] - 16, 13);
    for (const m of [...marks].sort((a, b) => P(...a.pos)[2] - P(...b.pos)[2])) {
      const [x, y] = pin(m.pos);
      const on = m.at <= time.current + 0.5;
      g.globalAlpha = on ? 1 : 0.5;
      g.fillStyle = '#fbf6ea';
      g.strokeStyle = on ? '#b63d20' : '#062a38';
      g.lineWidth = 3;
      g.beginPath();
      if (m.kind === 'photo') g.roundRect(x - 21, y - 21, 42, 42, 4);
      else g.arc(x, y, 22, 0, 7);
      g.fill();
      g.stroke();
      const im = m.creature ? image(thumb(m.creature)) : null;
      if (im) g.drawImage(im, x - 19, y - 14, 38, 28);
      else disc(g, x, y, '•', '#cfeaf1', 11);
      g.globalAlpha = 1;
    }
    const [x, y] = pin(q);
    disc(g, x, y, '', '#f2b632', 10 + Math.sin(sec * 3));
    tag(g, w('depth', { d: Math.round(trueDepth(s.depthScale, q[1])).toLocaleString() }), x, y - 26, 14);
    const n = P(0, land.low, -half * 1.17);
    disc(g, n[0], n[1], 'N', '#fff', 13);
  };
  const missing = dive.scanned.filter((id) => !marks.some((m) => m.kind === 'scan' && m.creature === id));
  const nameOf = (m: MarkOf) =>
    m.kind === 'scan'
      ? w('scan', { name: creature(m.creature ?? '')?.name ?? '' })
      : m.creature
        ? w('photo', { name: creature(m.creature)?.name ?? '' })
        : w('photoAny');
  return (
    <div>
      {!real && <p className="note">{w('none')}</p>}
      <h3 style={{ marginTop: 0 }}>{w(real ? 'title' : 'example', { site: s.name })}</h3>
      <KeyArea
        label={label}
        move={(dx, dy) => (dx ? go(time.current + dx * 6) : turn(dy * 0.2, 0))}
        onKey={(k) => k === ' ' && (setPlaying(!playing), true)}
      >
        <Drawing
          width={W}
          height={H}
          label={label}
          draw={draw}
          onPoint={(x, y, ph) => {
            if (ph === 'down') drag.current = [x, y];
            else if (ph === 'up') drag.current = null;
            else if (drag.current) {
              turn((x - drag.current[0]) * -0.008, (y - drag.current[1]) * 0.005);
              drag.current = [x, y];
            }
          }}
        />
      </KeyArea>
      <Slider
        label={w('time')}
        min={0}
        max={total}
        step={1}
        value={Math.round(now)}
        set={go}
        show={`${clock(now)}, ${w('depth', { d: metres.toLocaleString() })}`}
      />
      <div className="row wrap">
        <Button
          kind="main"
          icon={playing ? 'pause' : 'play'}
          onClick={() => {
            if (!playing && time.current >= total) go(0);
            setPlaying(!playing);
          }}
        >
          {w(playing ? 'pause' : 'play')}
        </Button>
        <Button onClick={() => go(time.current - 10)}>{w('back')}</Button>
        <Button onClick={() => go(time.current + 10)}>{w('on')}</Button>
        <Button onClick={() => turn(-0.4, 0)}>{w('left')}</Button>
        <Button onClick={() => turn(0.4, 0)}>{w('right')}</Button>
        <Button onClick={() => turn(0, 0.2)}>{w('tiltUp')}</Button>
        <Button onClick={() => turn(0, -0.2)}>{w('tiltDown')}</Button>
      </div>
      <p>
        {w('key')} {w('flat')}
      </p>
      <h3>{w('found')}</h3>
      {marks.length === 0 && dive.scanned.length === 0 && <p>{w('nothing')}</p>}
      <ol style={{ listStyle: 'none', padding: 0 }}>
        {marks.map((m, i) => (
          <li key={i} className="entry row wrap">
            <Icon name={m.kind === 'photo' ? 'camera' : 'tick'} />
            <b>{nameOf(m)}</b>
            <span>
              {clock(m.at)},{' '}
              {w('depth', { d: Math.round(trueDepth(s.depthScale, m.pos[1])).toLocaleString() })}
            </span>
            <Button aria-label={`${w('goTo')}: ${nameOf(m)}`} onClick={() => go(m.at)}>
              {w('goTo')}
            </Button>
          </li>
        ))}
      </ol>
      {missing.length > 0 && (
        <p>
          {w('unplaced', {
            names: missing
              .map((x) => creature(x)?.name)
              .filter(Boolean)
              .join(', '),
          })}
        </p>
      )}
      <p>
        <small>{w('stay')}</small>
      </p>
    </div>
  );
}
