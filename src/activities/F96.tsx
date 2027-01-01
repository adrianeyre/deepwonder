import { useEffect, useRef, useState } from 'react';
import { play } from '../audio/sound';
import { creature } from '../content';
import { Button, Drawing, Good, Icon, Pic, Toggle, thumb, type ActivityProps } from './kit';
import { disc, useImages, useStep, water, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  creatures: string[];
}
const W = 760;
const H = 420;
const WORLD = 2500;
const DEPTH = 760;
const NEAR = 190;
/** The ring is on a Creature when it is this close to the middle of it. */
const ON_RING = 52;
const HELP_WAITS = 80;
type Dir = 'u' | 'd' | 'l' | 'r';
const LEFT: Record<string, Dir> = { KeyW: 'u', KeyS: 'd', KeyA: 'l', KeyD: 'r' };
const RIGHT: Record<string, Dir> = { ArrowUp: 'u', ArrowDown: 'd', ArrowLeft: 'l', ArrowRight: 'r' };

export default function F96({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [swapped, setSwapped] = useState(false);
  const [found, setFound] = useState<string[]>([]);
  const [help, setHelp] = useState(false);
  const [say, setSay] = useState({ what: '', key: '' });
  const held = useRef({ left: new Set<Dir>(), right: new Set<Dir>() });
  const pilot = swapped ? 'right' : 'left';
  const game = useRef({
    // Out of range of the first Creature, so that the Pilot has a part in every Scan.
    x: 200,
    y: 360,
    vx: 0,
    vy: 0,
    rx: 470,
    ry: 210,
    scan: 0,
    on: '',
    /** The Spotter has aimed at the nearest Creature. */
    aimed: false,
  });
  const tick = useStep();
  const image = useImages(d.creatures.map(thumb));
  const told = useRef(0);
  useEffect(() => {
    const key = (on: boolean) => (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.ctrlKey || e.metaKey || e.altKey) return;
      const [side, dir] = LEFT[e.code]
        ? (['left', LEFT[e.code]] as const)
        : RIGHT[e.code]
          ? (['right', RIGHT[e.code]] as const)
          : [null, null];
      if (!side) return;
      e.preventDefault();
      if (on) held.current[side].add(dir);
      else held.current[side].delete(dir);
    };
    const dn = key(true);
    const up = key(false);
    const none = () => {
      held.current.left.clear();
      held.current.right.clear();
    };
    addEventListener('keydown', dn);
    addEventListener('keyup', up);
    addEventListener('blur', none);
    return () => {
      removeEventListener('keydown', dn);
      removeEventListener('keyup', up);
      removeEventListener('blur', none);
    };
  }, []);
  const spot = (i: number, s: number) => ({
    x: 330 + i * 265 + Math.sin(s * 0.14 + i * 2) * 45,
    y: 130 + ((i * 337) % 520) + Math.sin(s * 0.21 + i) * 24,
  });
  const left = d.creatures.filter((c) => !found.includes(c));
  const push = (set: Set<Dir>) => ({
    x: Number(set.has('r')) - Number(set.has('l')),
    y: Number(set.has('d')) - Number(set.has('u')),
  });
  const cam = () => ({
    x: Math.max(0, Math.min(WORLD - W, game.current.x - W * 0.42)),
    y: Math.max(0, Math.min(DEPTH - H, game.current.y - H / 2)),
  });
  const draw = (g: CanvasRenderingContext2D, s: number) => {
    const dt = tick(s);
    const q = game.current;
    const p = push(held.current[pilot]);
    q.vx += (p.x * 165 - q.vx) * (1 - Math.exp(-dt * 2.2));
    q.vy += (p.y * 130 - q.vy) * (1 - Math.exp(-dt * 2.2));
    q.x = Math.max(70, Math.min(WORLD - 70, q.x + q.vx * dt));
    q.y = Math.max(50, Math.min(DEPTH - 90, q.y + q.vy * dt));
    const c = cam();
    const r = push(held.current[pilot === 'left' ? 'right' : 'left']);
    if (r.x || r.y) q.aimed = true;
    q.rx += r.x * 230 * dt;
    q.ry += r.y * 230 * dt;
    let best = '';
    let far = Infinity;
    d.creatures.forEach((id, i) => {
      if (found.includes(id)) return;
      const a = spot(i, s);
      const m = Math.hypot(a.x - q.x, a.y - q.y);
      if (m < far) [best, far] = [id, m];
    });
    const bi = d.creatures.indexOf(best);
    const b = bi >= 0 ? spot(bi, s) : null;
    if (b && help && !r.x && !r.y) {
      // It waits beside the Creature until the Spotter aims, so both have a part in every Scan.
      const [hx, hy] = [b.x - c.x - q.rx, b.y - c.y - q.ry];
      const m = Math.hypot(hx, hy);
      const k = Math.min(1, dt * 0.8) * (q.aimed ? 1 : 1 - HELP_WAITS / Math.max(1, m));
      q.rx += hx * k;
      q.ry += hy * k;
    }
    q.rx = Math.max(24, Math.min(W - 24, q.rx));
    q.ry = Math.max(24, Math.min(H - 24, q.ry));
    const close = far < NEAR;
    const ringed = !!b && q.aimed && Math.hypot(b.x - c.x - q.rx, b.y - c.y - q.ry) < ON_RING;
    if (best !== q.on) {
      q.on = best;
      q.aimed = false;
      q.scan = 0;
    }
    q.scan = Math.max(0, Math.min(1, q.scan + (close && ringed ? dt / 2 : -dt / 5)));
    if (q.scan >= 1 && b) {
      q.scan = 0;
      play('scan');
      const now = [...found, best];
      setFound(now);
      if (now.length === d.creatures.length) finish();
    }
    if (Math.abs(s - told.current) > 0.7) {
      told.current = s;
      const name = b ? creature(best).name : '';
      const what = !b
        ? ''
        : !close
          ? w('far', { name, dir: w(b.x < q.x ? 'dl' : 'dr') })
          : ringed
            ? w('near', { name, n: Math.round(q.scan * 10) * 10 })
            : w('onRing', { name });
      if (what !== say.what) setSay({ what, key: best });
    }
    // The picture.
    water(g, W, H, s, `hsl(192 62% ${58 - (c.y / DEPTH) * 34}%)`, `hsl(200 72% ${26 - (c.y / DEPTH) * 14}%)`);
    g.save();
    g.translate(-c.x, -c.y);
    for (let layer = 0; layer < 2; layer++) {
      g.fillStyle = layer ? '#7a6a4c' : 'rgba(20,70,88,.6)';
      g.beginPath();
      g.moveTo(0, DEPTH);
      for (let x = 0; x <= WORLD; x += 20)
        g.lineTo(x, DEPTH - (layer ? 42 : 96) - Math.sin(x * 0.006 + layer) * 26 - Math.sin(x * 0.021) * 10);
      g.lineTo(WORLD, DEPTH);
      g.fill();
    }
    for (let i = 0; i < 40; i++) {
      const x = i * 64 + 20;
      const y = DEPTH - 40 - Math.sin(x * 0.006 + 1) * 26 - Math.sin(x * 0.021) * 10;
      g.strokeStyle = ['#d1466a', '#2f8f6a', '#e08a3c', '#7d5bb0'][i % 4];
      g.lineWidth = 6;
      g.lineCap = 'round';
      for (const k of [-0.5, 0, 0.5]) {
        g.beginPath();
        g.moveTo(x, y + 8);
        g.quadraticCurveTo(x + k * 20, y - 14, x + k * 40 + Math.sin(s * 0.7 + i) * 4, y - 26 - (i % 3) * 9);
        g.stroke();
      }
    }
    d.creatures.forEach((id, i) => {
      const a = spot(i, s);
      const im = image(thumb(id));
      if (im) g.drawImage(im, a.x - 68, a.y - 51, 136, 102);
      if (found.includes(id)) disc(g, a.x + 48, a.y - 42, '✓', '#dff3e4', 13);
    });
    // The Submarine and its light.
    const face = q.vx < -8 ? -1 : 1;
    if (b && close) {
      g.strokeStyle = 'rgba(255,240,180,.35)';
      g.lineWidth = 44;
      g.beginPath();
      g.moveTo(q.x + 30 * face, q.y);
      g.lineTo(c.x + q.rx, c.y + q.ry);
      g.stroke();
    }
    g.translate(q.x, q.y);
    g.scale(face, 1);
    g.rotate(q.vy * 0.0012);
    const hull = g.createLinearGradient(0, -34, 0, 34);
    hull.addColorStop(0, '#ffe08a');
    hull.addColorStop(1, '#c98a12');
    g.fillStyle = hull;
    g.strokeStyle = '#062a38';
    g.lineWidth = 3;
    g.fillRect(-16, -44, 30, 16);
    g.strokeRect(-16, -44, 30, 16);
    g.beginPath();
    g.ellipse(0, 0, 58, 32, 0, 0, 7);
    g.fill();
    g.stroke();
    g.fillStyle = '#bfeaf5';
    g.beginPath();
    g.arc(30, -4, 19, 0, 7);
    g.fill();
    g.stroke();
    g.beginPath();
    g.ellipse(-64, 0, 5, 16 * Math.abs(Math.cos(s * 6)) + 3, 0, 0, 7);
    g.fillStyle = '#51666f';
    g.fill();
    g.stroke();
    g.restore();
    // The Spotter's ring, with the Scan filling round it.
    for (const [lw, col] of [
      [8, 'rgba(6,42,56,.8)'],
      [4, close && ringed ? '#8ff0b0' : '#fff'],
    ] as const) {
      g.lineWidth = lw;
      g.strokeStyle = col;
      g.setLineDash(close && ringed ? [] : [10, 7]);
      g.beginPath();
      g.arc(q.rx, q.ry, 50, 0, 7);
      g.stroke();
    }
    g.setLineDash([]);
    if (q.scan > 0.01) {
      g.lineWidth = 11;
      g.strokeStyle = '#f2b632';
      g.beginPath();
      g.arc(q.rx, q.ry, 50, -Math.PI / 2, -Math.PI / 2 + q.scan * Math.PI * 2);
      g.stroke();
    }
    if (b && !close) {
      const a = Math.atan2(b.y - q.y, b.x - q.x);
      const [ax, ay] = [q.x - c.x + Math.cos(a) * 88, q.y - c.y + Math.sin(a) * 88];
      g.save();
      g.translate(ax, ay);
      g.rotate(a);
      g.fillStyle = '#f2b632';
      g.strokeStyle = '#062a38';
      g.lineWidth = 2.5;
      g.beginPath();
      g.moveTo(16, 0);
      g.lineTo(-9, -12);
      g.lineTo(-3, 0);
      g.lineTo(-9, 12);
      g.closePath();
      g.fill();
      g.stroke();
      g.restore();
    }
  };
  const roleOf = (side: 'left' | 'right') => w(side === pilot ? 'pilot' : 'spotter');
  const hold = (side: 'left' | 'right', dir: Dir) => ({
    onPointerDown: (e: React.PointerEvent<HTMLButtonElement>) => {
      e.currentTarget.setPointerCapture(e.pointerId);
      held.current[side].add(dir);
    },
    onPointerUp: () => held.current[side].delete(dir),
    onPointerCancel: () => held.current[side].delete(dir),
    onLostPointerCapture: () => held.current[side].delete(dir),
    // A press from a switch or a screen reader gives one short push.
    onClick: (e: React.MouseEvent) => {
      if (e.detail) return;
      held.current[side].add(dir);
      setTimeout(() => held.current[side].delete(dir), 450);
    },
    onContextMenu: (e: React.MouseEvent) => e.preventDefault(),
  });
  const pads = (side: 'left' | 'right') => (
    <section style={{ textAlign: 'center' }}>
      <b>
        {w(side)}: {roleOf(side)}
      </b>
      <br />
      <small>{w(side === 'left' ? 'keysL' : 'keysR')}</small>
      <div
        style={{
          display: 'grid',
          gap: 5,
          gridTemplateAreas: "'. u .' 'l . r' '. d .'",
          justifyContent: 'center',
          marginTop: 6,
        }}
      >
        {(
          [
            ['u', 'up', 0],
            ['l', 'lt', -90],
            ['r', 'rt', 90],
            ['d', 'down', 180],
          ] as const
        ).map(([dir, k, a]) => (
          <button
            key={dir}
            type="button"
            className="btn"
            aria-label={w(k, { who: roleOf(side) })}
            style={{
              gridArea: dir,
              width: 64,
              height: 58,
              borderRadius: 14,
              touchAction: 'none',
              background: side === pilot ? '#ffe7a6' : '#cfeaf1',
            }}
            {...hold(side, dir)}
          >
            <span style={{ display: 'inline-flex', transform: `rotate(${a}deg)` }}>
              <Icon name="up" />
            </span>
          </button>
        ))}
      </div>
    </section>
  );
  return (
    <div>
      <p>{w('how')}</p>
      <Drawing
        width={W}
        height={H}
        label={w('scene', { what: say.what })}
        draw={draw}
        onPoint={(x, y, ph) => {
          if (ph === 'up') return;
          game.current.aimed = true;
          game.current.rx = x;
          game.current.ry = y;
        }}
      />
      <p aria-live="polite" className="note">
        {left.length ? say.what : w('all')}
      </p>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 8,
          flexWrap: 'wrap',
        }}
      >
        {pads('left')}
        <Button
          kind="main"
          icon="auto"
          onClick={() => {
            held.current.left.clear();
            held.current.right.clear();
            setSwapped(!swapped);
          }}
        >
          {w('swap')}
        </Button>
        {pads('right')}
      </div>
      <p>{w('touch')}</p>
      <Toggle label={w('easy')} note={w('easyNote')} on={help} set={setHelp} />
      <h3>{w('found')}</h3>
      <ul className="row wrap" style={{ listStyle: 'none', padding: 0 }}>
        {d.creatures.map((c) => (
          <li key={c} style={{ textAlign: 'center' }}>
            <Pic
              id={c}
              size={92}
              shadow={!found.includes(c)}
              alt={found.includes(c) ? creature(c).name : ''}
            />
            <br />
            {found.includes(c) ? creature(c).name : '?'}
          </li>
        ))}
      </ul>
      {left.length === 0 && (
        <Good>
          <p>{w('all')}</p>
          <Button icon="again" onClick={() => setFound([])}>
            {w('again')}
          </Button>
        </Good>
      )}
    </div>
  );
}
