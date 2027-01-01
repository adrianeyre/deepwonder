import { useEffect, useState } from 'react';
import { captain, hush } from '../audio/speech';
import { prefersLessMotion } from '../game/store';
import { Button, Drawing, Say, type ActivityProps, type Text } from './kit';
import { words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  lines: { show: string; text: Text }[];
}
/** Seconds that each line stays, which leaves long, quiet gaps after the words. */
const EACH = 19;

/** There is no goal here, so nothing is recorded, and no sound plays at the end. */
export default function F98({ data }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [at, setAt] = useState<number | null>(null);
  const over = at !== null && at >= d.lines.length;
  useEffect(() => {
    if (at === null || over) return;
    captain(d.lines[at].text, true);
    const id = setTimeout(() => setAt(at + 1), EACH * 1000);
    return () => clearTimeout(id);
  }, [at, over, d]);
  useEffect(() => hush, []);
  const k = at === null ? 0 : Math.min(1, at / d.lines.length);
  const line = at !== null && !over ? d.lines[at] : null;
  return (
    <div>
      {at === null && (
        <>
          <p className="lead">{w('about')}</p>
          <Button
            kind="main"
            onClick={() => {
              hush();
              setAt(0);
            }}
          >
            {w('start')}
          </Button>
        </>
      )}
      {/* The page dims a little with each line. Buttons stay in reach underneath it. */}
      <div
        aria-hidden="true"
        style={{
          position: 'fixed',
          inset: 0,
          background: '#01060a',
          opacity: at === null ? 0 : 0.18 + k * 0.7,
          transition: `opacity ${EACH}s linear`,
          pointerEvents: 'none',
          zIndex: 3,
        }}
      />
      <div style={{ position: 'relative' }}>
        <Drawing
          width={800}
          height={440}
          label={w('scene', { what: '' })}
          draw={(g, s) =>
            night(g, s * (prefersLessMotion() ? 0.6 : 1), line?.show ?? (over ? 'dark' : 'moon'), over)
          }
        />
      </div>
      <p className="lead" style={{ minHeight: '5.5em', textAlign: 'center', margin: '0 auto' }}>
        {over ? w('endText') : line && <Say text={line.text} />}
      </p>
      {at !== null && !over && (
        <Button
          kind="quiet"
          onClick={() => {
            hush();
            setAt(d.lines.length);
          }}
        >
          {w('stop')}
        </Button>
      )}
      <p>
        <small>{w('calm')}</small>
      </p>
    </div>
  );
}
const W = 800;
const H = 440;
/** How much of each visitor can be seen. It changes slowly, so nothing appears suddenly. */
const seen: Record<string, number> = {};
function night(g: CanvasRenderingContext2D, s: number, show: string, over: boolean) {
  const sky = g.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#1c4a66');
  sky.addColorStop(0.5, '#0c2a40');
  sky.addColorStop(1, '#04121d');
  g.fillStyle = sky;
  g.fillRect(0, 0, W, H);
  const up = (k: string, on: boolean) => (seen[k] = (seen[k] ?? 0) + ((on ? 1 : 0) - (seen[k] ?? 0)) * 0.012);
  const moon = g.createRadialGradient(560, -30, 10, 560, -30, 330);
  moon.addColorStop(0, 'rgba(226,240,245,.75)');
  moon.addColorStop(0.2, 'rgba(170,205,220,.28)');
  moon.addColorStop(1, 'rgba(120,170,190,0)');
  g.fillStyle = moon;
  g.fillRect(0, 0, W, H);
  g.save();
  g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 5; i++) {
    const x = 430 + i * 62 + Math.sin(s * 0.09 + i * 1.3) * 26;
    const b = g.createLinearGradient(x, 0, x - 110, H);
    b.addColorStop(0, 'rgba(160,205,222,.13)');
    b.addColorStop(1, 'rgba(160,205,222,0)');
    g.fillStyle = b;
    g.beginPath();
    g.moveTo(x, 0);
    g.lineTo(x + 34, 0);
    g.lineTo(x - 90, H);
    g.lineTo(x - 210, H);
    g.fill();
  }
  g.restore();
  const swell = up('breath', show === 'breath');
  g.strokeStyle = `rgba(200,228,238,${0.05 + swell * 0.2})`;
  g.lineWidth = 2;
  for (let i = 0; i < 4; i++) {
    g.beginPath();
    g.arc(W / 2, H / 2, 60 + i * 38 + Math.sin(s * 0.75) * 22, 0, 7);
    g.stroke();
  }
  const whale = up('whale', show === 'whale');
  g.save();
  g.globalAlpha = 0.6 * whale;
  g.translate(300 + Math.sin(s * 0.05) * 30, 112 + Math.sin(s * 0.3) * 4);
  g.fillStyle = '#16384c';
  g.beginPath();
  g.moveTo(-210, 6);
  g.bezierCurveTo(-190, -46, 40, -52, 150, -8);
  g.bezierCurveTo(180, -14, 204, -34, 226, -30);
  g.bezierCurveTo(214, -10, 214, 4, 230, 20);
  g.bezierCurveTo(200, 18, 180, 6, 150, 6);
  g.bezierCurveTo(40, 40, -180, 48, -210, 6);
  g.fill();
  g.beginPath();
  g.moveTo(-90, 26);
  g.quadraticCurveTo(-70, 66, -24, 74);
  g.quadraticCurveTo(-44, 44, -46, 26);
  g.fill();
  g.restore();
  const turtle = up('turtle', show === 'turtle' || show === 'weed');
  g.save();
  g.globalAlpha = turtle;
  g.translate(520 - Math.sin(s * 0.04) * 200, 215 + Math.sin(s * 0.35) * 9);
  g.rotate(-0.07);
  const f = Math.sin(s * 0.8) * 0.42;
  g.fillStyle = '#4d7570';
  for (const [x, y, r, l] of [
    [-34, 6, 0.7 + f, 74],
    [48, 6, 0.5 - f * 0.4, 32],
  ]) {
    g.save();
    g.translate(x, y);
    g.rotate(r);
    g.beginPath();
    g.ellipse(l * 0.42, 0, l * 0.6, 11, 0, 0, 7);
    g.fill();
    g.restore();
  }
  g.beginPath();
  g.ellipse(-86, -4, 23, 15, -0.1, 0, 7);
  g.fill();
  const sh = g.createLinearGradient(0, -46, 0, 20);
  sh.addColorStop(0, '#7b9a82');
  sh.addColorStop(1, '#2d4c46');
  g.fillStyle = sh;
  g.beginPath();
  g.moveTo(-70, 6);
  g.bezierCurveTo(-54, -58, 50, -56, 74, 8);
  g.quadraticCurveTo(0, 32, -70, 6);
  g.fill();
  g.fillStyle = '#06161e';
  g.beginPath();
  g.arc(-93, -7, 2.4, 0, 7);
  g.fill();
  g.restore();
  // Seaweed, with small fish at rest in it.
  const weed = 0.45 + 0.55 * up('weed', show === 'weed' || show === 'fish');
  g.lineCap = 'round';
  for (let i = 0; i < 26; i++) {
    const x = 14 + i * 31;
    const h = 60 + ((i * 47) % 80);
    const q = Math.sin(s * 0.42 + i * 0.35) * 20;
    g.strokeStyle = `rgba(${20 + (i % 3) * 8},${70 + (i % 4) * 9},${66 + (i % 3) * 7},${weed})`;
    g.lineWidth = 9 - (i % 3) * 2;
    g.beginPath();
    g.moveTo(x, H + 6);
    g.bezierCurveTo(x - 6, H - h * 0.4, x + q * 0.6, H - h * 0.7, x + q, H - h);
    g.stroke();
  }
  const fish = up('fish', show === 'fish');
  for (let i = 0; i < 6; i++) {
    g.save();
    g.globalAlpha = fish * 0.8;
    g.translate(90 + i * 122 + Math.sin(s * 0.42 + i) * 7, H - 46 - ((i * 29) % 34));
    g.fillStyle = ['#8fa9a4', '#a89a7c', '#7f95ab'][i % 3];
    g.beginPath();
    g.ellipse(0, 0, 17, 8, 0, 0, 7);
    g.moveTo(14, 0);
    g.lineTo(27, -8);
    g.lineTo(27, 8);
    g.fill();
    g.restore();
  }
  const jelly = up('jelly', show === 'jelly' || show === 'glow');
  for (const [x, y, k] of [
    [210, 170, 1],
    [620, 250, 0.62],
    [380, 300, 0.42],
  ]) {
    const p = Math.sin(s * 0.7 + x);
    g.save();
    g.globalAlpha = jelly * 0.72;
    g.translate(x + Math.sin(s * 0.1 + x) * 18, y - p * 9);
    g.scale(k, k);
    const c = g.createRadialGradient(0, -8, 4, 0, 0, 62);
    c.addColorStop(0, 'rgba(230,214,240,.85)');
    c.addColorStop(1, 'rgba(140,150,200,.25)');
    g.fillStyle = c;
    const r = 46 - p * 6;
    g.beginPath();
    g.moveTo(-r, 12);
    g.bezierCurveTo(-r, -52 - p * 5, r, -52 - p * 5, r, 12);
    g.quadraticCurveTo(0, 26, -r, 12);
    g.fill();
    g.strokeStyle = 'rgba(214,206,236,.5)';
    g.lineWidth = 3;
    for (let i = -3; i <= 3; i++) {
      g.beginPath();
      g.moveTo(i * 11, 14);
      g.bezierCurveTo(i * 13 + p * 6, 50, i * 9 - p * 8, 80, i * 12 + p * 10, 112);
      g.stroke();
    }
    g.restore();
  }
  // Living lights swell and fade over many seconds, and never flash.
  const glow = 0.18 + 0.82 * up('glow', show === 'glow' || show === 'dark');
  for (let i = 0; i < 46; i++) {
    const a = glow * (0.35 + 0.35 * Math.sin(s * 0.28 + i * 2.4)) * (over ? 0.5 : 1);
    const x = (i * 173 + Math.sin(s * 0.06 + i) * 20 + W) % W;
    const y = 60 + ((i * 97) % (H - 110)) + Math.sin(s * 0.09 + i * 1.7) * 10;
    const c = g.createRadialGradient(x, y, 0, x, y, 9);
    c.addColorStop(0, `rgba(170,236,232,${a})`);
    c.addColorStop(1, 'rgba(120,220,225,0)');
    g.fillStyle = c;
    g.fillRect(x - 9, y - 9, 18, 18);
  }
}
