import { useRef, useState } from 'react';
import {
  Found,
  Goals,
  Lead,
  Readings,
  arrow,
  clamp,
  creaturePic,
  num,
  sand,
  sea,
  sky,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Drawing, Say, Slider, Toggle, type ActivityProps, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  goals: { id: string; text: Text }[];
  done: Text;
  hints: Text[];
  win: Text;
}
const G = 9.81;
const SEA = 1025;
/** The hull, tank and all, pushes aside 10 cubic metres of water. */
const HULL = 10;
const DRY = 6250;
const EACH = 250;
const TANK = 4000;
const CARGO = 500;
const FLOOR = 40;
/** Height of the hull, for floating part way out of the water. */
const TALL = 2.4;

export default function F61({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [weights, setWeights] = useState(2);
  const [water, setWater] = useState(1500);
  const [cargo, setCargo] = useState(false);
  const [depth, setDepth] = useState(0);
  const [state, setState] = useState('float');
  const [done, setDone] = useState<string[]>([]);
  const sim = useRef({ t: 0, y: 0, v: 0, still: 0, bubbles: 0 });
  const mass = DRY + weights * EACH + water + (cargo ? CARGO : 0);
  const push = HULL * SEA;
  const reach = (id: string) =>
    setDone((now) => {
      if (now.includes(id)) return now;
      if (now.length === d.goals.length - 1) setTimeout(finish, 0);
      return [...now, id];
    });
  return (
    <>
      <Lead text={d.lead} />
      <Drawing
        label={w('pic', { state: w(state), n: depth })}
        height={420}
        draw={(g, t, W, H) => {
          const s = sim.current;
          const dt = step(s, t) * 4;
          // How much of the hull is under water. y is the depth of its top, so it is below zero while floating.
          const under = clamp((s.y + TALL) / TALL, 0, 1);
          const net = mass * G - push * under * G;
          const drag = 0.5 * SEA * 0.9 * 7 * s.v * Math.abs(s.v) + 5200 * s.v;
          // Water that moves with the hull adds to the mass that has to be sped up.
          s.v += ((net - drag) / (mass + push * 0.5)) * dt;
          s.y += s.v * dt;
          if (s.y > FLOOR - TALL) {
            s.y = FLOOR - TALL;
            s.v = Math.min(0, s.v);
          }
          if (s.y < -TALL) s.y = -TALL;
          const near = Math.abs(mass - push) < 1;
          const mode =
            s.y >= FLOOR - TALL - 0.05 && mass >= push
              ? 'floor'
              : s.y < 0.1 && mass <= push
                ? 'float'
                : near && Math.abs(s.v) < 0.05
                  ? 'hover'
                  : s.v > 0
                    ? 'sink'
                    : 'rise';
          if (mode !== state) setState(mode);
          const shown = Math.max(0, Math.round(s.y));
          if (shown !== depth) setDepth(shown);
          // Whenever the picture says that it hovers, it counts.
          s.still = mode === 'hover' ? s.still + dt : 0;
          if (mode === 'float' && Math.abs(s.v) < 0.1) reach('float');
          if (mode === 'floor') reach('sink');
          if (s.still > 4) reach(cargo ? 'box' : 'hover');

          const top = 60;
          const k = (H - top - 34) / FLOOR;
          sky(g, W, top);
          sea(g, 0, top, W, H - top, '#6fc9dc', '#0b5268');
          g.fillStyle = '#e9f7fa';
          g.beginPath();
          g.moveTo(0, top + 6);
          for (let x = 0; x <= W; x += 10) g.lineTo(x, top + Math.sin(x * 0.03 + t) * 3);
          g.lineTo(W, top + 6);
          g.fill();
          sand(g, W, H, H - 34);
          creaturePic(g, 'grey-snapper', 620 - ((t * 14) % 760), 250, 60);
          creaturePic(g, 'sardine', ((t * 20) % 860) - 60, 160, 44, true);
          for (let m = 10; m < FLOOR; m += 10) {
            g.fillStyle = 'rgba(255,255,255,.35)';
            g.fillRect(0, top + m * k, 22, 2);
            tag(g, w('m', { n: m }), 58, top + m * k, { size: 13 });
          }
          const x = 330;
          const y = top + (s.y + TALL / 2) * k + (mode === 'float' ? Math.sin(t * 1.4) * 2 : 0);
          // The hull is drawn larger than true to the depth scale, so that the tank can be seen.
          const hw = 98;
          const hh = 40;
          const cy = clamp(y, top + 4, H - 34 - hh);
          const f = g.createLinearGradient(0, cy - hh, 0, cy + hh);
          f.addColorStop(0, '#ffd672');
          f.addColorStop(0.5, '#f2b632');
          f.addColorStop(1, '#b67c10');
          g.fillStyle = f;
          g.beginPath();
          g.ellipse(x, cy, hw, hh, 0, 0, Math.PI * 2);
          g.fill();
          g.beginPath();
          g.roundRect(x - 26, cy - hh - 20, 52, 30, 8);
          g.fill();
          g.fillRect(x + hw - 8, cy - 5, 22, 10);
          g.fillStyle = '#0c2b38';
          g.beginPath();
          g.ellipse(x + hw + 16, cy, 4, 22 * Math.abs(Math.cos(t * 3)) + 4, 0, 0, Math.PI * 2);
          g.fill();
          g.save();
          g.beginPath();
          g.ellipse(x, cy, hw - 9, hh - 8, 0, 0, Math.PI * 2);
          g.clip();
          g.fillStyle = '#eaf8fb';
          g.fillRect(x - hw, cy - hh, 2 * hw, 2 * hh);
          const level = cy + hh - 8 - (2 * hh - 16) * (water / TANK);
          g.fillStyle = '#2389a6';
          g.fillRect(x - hw, level, 2 * hw, 2 * hh);
          g.fillStyle = '#fff';
          g.fillRect(x - hw, level, 2 * hw, 2);
          g.restore();
          g.fillStyle = '#4c5a60';
          for (let i = 0; i < weights; i++) g.fillRect(x - 66 + i * 17, cy + hh - 8, 13, 14);
          if (cargo) {
            g.fillStyle = '#7d5527';
            g.fillRect(x - 24, cy + hh + 6, 48, 26);
            g.strokeStyle = '#4b3010';
            g.lineWidth = 2;
            g.strokeRect(x - 24, cy + hh + 6, 48, 26);
          }
          const scale = 95 / (push + 3000);
          arrow(g, x + 150, cy, 0, push * under * scale, '#0c2b38', 0);
          arrow(g, x + 160, cy - 4, 0, -push * under * scale, '#fbf6ea', 9);
          arrow(g, x + 160, cy + 4, 0, mass * scale, '#f2b632', 9);
          tag(g, w('lift'), x + 176, cy - 40, { align: 'left', size: 15 });
          tag(g, w('down2'), x + 176, cy + 40, { align: 'left', size: 15 });
          tag(g, w(mode), 360, 26);
        }}
      />
      <Slider
        label={w('water')}
        min={0}
        max={TANK}
        step={50}
        value={water}
        set={setWater}
        show={w('kg', { n: num(water) })}
      />
      <Slider label={w('weights')} min={0} max={8} step={1} value={weights} set={setWeights} />
      <Toggle label={w('cargo')} on={cargo} set={setCargo} />
      <div className="row wrap">
        <Button onClick={() => setWater(0)}>{w('blow')}</Button>
        <Button onClick={() => setWater(TANK)}>{w('flood')}</Button>
      </div>
      <Readings
        list={[
          [w('down'), w('kg', { n: num(mass) })],
          [w('upF'), w('kg', { n: num(push) })],
          [w('net'), w(state)],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.length >= 3 ? (
        <Found text={d.win} notes={d.facts} />
      ) : (
        d.hints.map((h, i) => (
          <p key={i} className="note">
            <Say text={h} />
          </p>
        ))
      )}
    </>
  );
}
