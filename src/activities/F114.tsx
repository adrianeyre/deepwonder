import { useEffect, useRef, useState } from 'react';
import { say, t, type Text } from '../content';
import { play } from '../audio/sound';
import type { ActivityProps } from './index';
import { Button, Drawing, Facts, Good, Say, Slider, Toggle, thumb, type Note } from './kit';

/** Metres in the scene. The water surface is at 0, and the fish's mouth is just below it. */
const EYE = { x: 0, y: -0.28 };
const INDEX = 1.333;
const SPEED = 5.6;
const G = 9.81;
interface Leaf {
  x: number;
  y: number;
}
const LEAVES: Leaf[] = [
  { x: 0.45, y: 0.95 },
  { x: 0.8, y: 0.8 },
  { x: 0.3, y: 1.2 },
  { x: 1.05, y: 0.62 },
];
/** Where light from the leaf crosses the surface on its way to the eye, by Snell's law. */
export function crossing(leaf: Leaf) {
  let a = 0;
  let b = leaf.x;
  for (let i = 0; i < 40; i++) {
    const x = (a + b) / 2;
    const water = (x - EYE.x) / Math.hypot(x - EYE.x, EYE.y);
    const air = (leaf.x - x) / Math.hypot(leaf.x - x, leaf.y);
    if (INDEX * water < air) a = x;
    else b = x;
  }
  return (a + b) / 2;
}
/** The height of the jet above the surface when it reaches a distance. It leaves from the surface. */
export const jet = (angle: number, x: number) => {
  const a = (angle * Math.PI) / 180;
  const s = x / Math.max(0.0001, Math.cos(a) * SPEED);
  return Math.sin(a) * SPEED * s - 0.5 * G * s * s;
};
export default function F114({ data, finish }: ActivityProps) {
  const d = data as Record<
    'place' | 'scene' | 'angle' | 'shoot' | 'show' | 'high' | 'low' | 'hit' | 'again',
    Text
  > & {
    notes: Note[];
  };
  const [which, setWhich] = useState(0);
  const [angle, setAngle] = useState(50);
  const [show, setShow] = useState(false);
  const [told, setTold] = useState<'high' | 'low' | 'hit' | null>(null);
  const shot = useRef<{ from: number; angle: number } | null>(null);
  const leaf = LEAVES[which];
  const fish = useRef<HTMLImageElement | null>(null);
  useEffect(() => {
    const i = new Image();
    i.src = thumb('archerfish');
    i.onload = () => {
      fish.current = i;
    };
  }, []);
  const shoot = () => {
    shot.current = { from: -1, angle };
    const off = jet(angle, leaf.x) - leaf.y;
    const r = Math.abs(off) < 0.075 ? 'hit' : off > 0 ? 'high' : 'low';
    setTimeout(() => {
      setTold(r);
      play(r === 'hit' ? 'right' : 'hint');
      if (r === 'hit') finish();
    }, 700);
  };
  return (
    <div>
      <p className="lead">
        <Say text={d.place} />
      </p>
      <Drawing
        height={460}
        label={`${say(d.scene)}. ${say(d.angle)}: ${angle}°. ${told ? say(d[told]) : ''}`}
        draw={(g, s, w, h) => {
          const k = 250;
          const ox = w * 0.26;
          const oy = h * 0.74;
          const at = (x: number, y: number) => [ox + x * k, oy - y * k] as const;
          const sky = g.createLinearGradient(0, 0, 0, oy);
          sky.addColorStop(0, '#bfe6ee');
          sky.addColorStop(1, '#f3f6dc');
          g.fillStyle = sky;
          g.fillRect(0, 0, w, oy);
          // Mangrove roots and leaves behind the scene.
          g.lineCap = 'round';
          for (let i = 0; i < 9; i++) {
            const x = w * 0.7 + i * 26;
            g.strokeStyle = i % 2 ? '#7d6a4c' : '#93805d';
            g.lineWidth = 9 - (i % 3) * 2;
            g.beginPath();
            g.moveTo(w * 0.86 + (i - 4) * 5, h * 0.3);
            g.quadraticCurveTo(x + 10, h * 0.45, x + Math.sin(i) * 14, oy + 60);
            g.stroke();
          }
          for (let i = 0; i < 46; i++) {
            const a = i * 2.4;
            const x = w * 0.86 + Math.cos(a) * (30 + i * 2.6);
            const y = h * 0.16 + Math.sin(a) * (14 + i * 1.3);
            g.fillStyle = ['#4c8b4a', '#5fa157', '#3c7741'][i % 3];
            g.beginPath();
            g.ellipse(x, y, 19, 8, a + Math.sin(s * 0.6 + i) * 0.05, 0, 7);
            g.fill();
          }
          const sea = g.createLinearGradient(0, oy, 0, h);
          sea.addColorStop(0, '#3f9f97');
          sea.addColorStop(1, '#1b6a70');
          g.fillStyle = sea;
          g.fillRect(0, oy, w, h - oy);
          g.strokeStyle = '#e4fbf5';
          g.lineWidth = 2;
          g.beginPath();
          for (let x = 0; x <= w; x += 8) g.lineTo(x, oy + Math.sin(x * 0.03 + s) * 1.6);
          g.stroke();
          // The branch, and the leaf to aim at.
          const [lx, ly] = at(leaf.x, leaf.y);
          g.strokeStyle = '#7d6a4c';
          g.lineWidth = 5;
          g.beginPath();
          g.moveTo(w * 0.84, h * 0.2);
          g.quadraticCurveTo((lx + w * 0.84) / 2, ly - 50, lx + 14, ly);
          g.stroke();
          g.fillStyle = told === 'hit' ? '#8fd07a' : '#5fa157';
          g.beginPath();
          g.ellipse(lx, ly + (told === 'hit' ? Math.sin(s * 5) * 3 : 0), 26, 10, 0.15, 0, 7);
          g.fill();
          const cross = crossing(leaf);
          const [ex, ey] = at(EYE.x, EYE.y);
          const [cx, cy] = at(cross, 0);
          // What the fish sees lies straight along the light that reaches its eye.
          const long = Math.hypot(leaf.x - cross, leaf.y);
          const m = Math.hypot(cross - EYE.x, EYE.y);
          const [gx, gy] = at(cross + ((cross - EYE.x) / m) * long, (-EYE.y / m) * long);
          g.globalAlpha = 0.55;
          g.setLineDash([5, 5]);
          g.strokeStyle = '#2d5f33';
          g.lineWidth = 2;
          g.beginPath();
          g.ellipse(gx, gy, 26, 10, 0.15, 0, 7);
          g.stroke();
          g.setLineDash([]);
          g.globalAlpha = 1;
          if (show) {
            g.strokeStyle = '#e08a00';
            g.lineWidth = 3;
            g.beginPath();
            g.moveTo(lx, ly);
            g.lineTo(cx, cy);
            g.lineTo(ex, ey);
            g.stroke();
            g.setLineDash([4, 7]);
            g.beginPath();
            g.moveTo(cx, cy);
            g.lineTo(gx, gy);
            g.stroke();
            g.setLineDash([]);
          }
          if (fish.current) {
            g.save();
            g.translate(ex - 36, ey + 22);
            g.rotate(-0.5);
            g.scale(-1, 1);
            g.drawImage(fish.current, -84, -63, 168, 126);
            g.restore();
          }
          const a = (angle * Math.PI) / 180;
          g.strokeStyle = '#0b3d4a';
          g.lineWidth = 3;
          g.beginPath();
          g.moveTo(ox, oy);
          g.lineTo(ox + Math.cos(a) * 64, oy - Math.sin(a) * 64);
          g.stroke();
          g.beginPath();
          g.arc(ox, oy, 34, -a, 0);
          g.stroke();
          const j = shot.current;
          if (j) {
            if (j.from < 0) j.from = s;
            const f = (s - j.from) / 0.5;
            const end = told === 'hit' ? leaf.x : 2.4;
            g.fillStyle = '#d8f6ff';
            for (let i = 0; i < 34; i++) {
              const x = (f - i * 0.02) * leaf.x;
              if (x < 0 || x > end) continue;
              const y = jet(j.angle, x);
              if (y < 0) continue;
              const [px, py] = at(x, y);
              g.beginPath();
              g.arc(px, py, 5 - i * 0.1, 0, 7);
              g.fill();
            }
          }
        }}
      />
      <Slider label={say(d.angle)} value={angle} set={setAngle} min={30} max={85} step={1} />
      <Toggle label={say(d.show)} on={show} set={setShow} />
      <div className="row wrap">
        <Button kind="main" onClick={shoot}>
          {say(d.shoot)}
        </Button>
        <Button
          icon="again"
          onClick={() => {
            shot.current = null;
            setTold(null);
            setWhich((which + 1) % LEAVES.length);
          }}
        >
          {say(d.again)}
        </Button>
      </div>
      <div aria-live="polite">
        {told && (
          <Good>
            <Say text={d[told]} />
          </Good>
        )}
      </div>
      <h3>{t('whatWeKnow')}</h3>
      <Facts notes={d.notes} />
    </div>
  );
}
