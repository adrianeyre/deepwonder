import { useRef, useState } from 'react';
import { say } from '../content';
import {
  Found,
  Goals,
  Lead,
  Readings,
  clamp,
  mix,
  noise,
  num,
  sky,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Drawing, Fact, Say, Source, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  goals: { id: string; text: Text }[];
  done: Text;
  hints: Text[];
  win: Text;
  real: Text;
  story: { year: Text; text: Text }[];
  storySource: string;
  model: Note;
}
/** Depth of the seabed before the eruption at Surtsey, in metres. */
const BED = 130;
/** The slope of the cone, set so that 2.7 square kilometres of island stand 174 metres high. */
const SLOPE = 0.1876;
/** Surtsey went from 2.7 to 1.3 square kilometres in 45 years, once lava had covered it. */
const WEAR = Math.log(2.7 / 1.3) / 45;
const MAX = 174;

interface Island {
  years: number;
  /** Height of the middle above the seabed. */
  high: number;
  /** Radius of the land in metres, which waves cut back. */
  land: number;
  lava: boolean;
  layers: { high: number; lava: boolean }[];
  /** Years since the lava set, for the goal. */
  held: number;
  said: string;
}
const NEW: Island = {
  years: 0,
  high: 20,
  land: 0,
  lava: false,
  layers: [{ high: 20, lava: false }],
  held: 0,
  said: '',
};
const full = (high: number) => Math.max(0, (high - BED) / SLOPE);
const area = (i: Island) => (Math.PI * i.land ** 2) / 1e6;

function ash(i: Island): Island {
  const high = Math.min(BED + MAX, i.high + 38);
  const up = high > BED;
  return {
    ...i,
    years: i.years + 2 / 52,
    high,
    land: Math.max(i.land, full(high)),
    lava: false,
    held: 0,
    layers: [...i.layers, { high, lava: false }],
    said: up && i.high <= BED ? 'sUp' : 'sAsh',
  };
}
function lava(i: Island): Island {
  if (i.high <= BED) return { ...ash(i), years: i.years + 0.25, said: 'sNoLava' };
  const high = Math.min(BED + MAX, i.high + 14);
  return {
    ...i,
    years: i.years + 0.25,
    high,
    land: Math.max(i.land, full(high) * 1.06),
    lava: true,
    held: 0,
    layers: [...i.layers, { high, lava: true }],
    said: 'sLava',
  };
}
function wait(i: Island, years: number): Island {
  if (i.high <= BED) return { ...i, years: i.years + years, said: 'sStill' };
  if (!i.lava)
    // Loose ash goes within weeks, as it did at the little island of Jolnir in 1966.
    return {
      ...i,
      years: i.years + years,
      high: BED - 12,
      land: 0,
      layers: [...i.layers.filter((l) => l.high < BED - 12), { high: BED - 12, lava: false }],
      said: 'sGone',
    };
  const land = i.land * Math.exp((-WEAR * years) / 2);
  return { ...i, years: i.years + years, land, held: i.held + years, said: 'sWear' };
}

export default function F136({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [i, setI] = useState<Island>(NEW);
  const [done, setDone] = useState<string[]>([]);
  const show = useRef({ high: 20, land: 0, puff: 9 });
  const act = (to: Island, burst: boolean) => {
    setI(to);
    if (burst) show.current.puff = 0;
    const now = [
      ...new Set([
        ...done,
        ...(to.high > BED ? ['up'] : []),
        ...(['sGone', 'sWear'].includes(to.said) ? ['worn'] : []),
        ...(to.held >= 50 && to.high > BED ? ['last'] : []),
      ]),
    ];
    setDone(now);
    if (now.includes('last') && !done.includes('last')) finish();
  };
  const above = i.high - BED;
  const state = above > 0 ? w('up', { n: num(above) }) : w('down', { n: num(-above) });
  return (
    <>
      <Lead text={d.lead} />
      <Drawing
        label={w('pic', { state, n: num(i.years, i.years < 10 ? 1 : 0) })}
        width={760}
        height={420}
        draw={(g, t, W, H) => {
          const s = show.current;
          s.high += (i.high - s.high) * 0.06;
          s.land += (i.land - s.land) * 0.06;
          s.puff += 0.012;
          const seaY = 205;
          const bedY = H - 30;
          const yk = (bedY - seaY) / BED;
          const y = (m: number) => bedY - m * yk;
          // Sideways, 300 pixels are about 1.7 km, so the cone is drawn steeper than it is.
          const xk = 0.155;
          sky(g, W, seaY);
          const f = g.createLinearGradient(0, seaY, 0, H);
          f.addColorStop(0, '#5fc0d3');
          f.addColorStop(1, '#0a4d61');
          g.fillStyle = f;
          g.fillRect(0, seaY, W, H - seaY);
          // The cone, one layer inside another.
          const cone = (high: number, cut: number) => {
            g.beginPath();
            const foot = (high / SLOPE) * xk;
            const topY = y(high);
            g.moveTo(380 - foot, bedY);
            if (high > BED) {
              // Waves cut a flat shelf and a cliff into the island at sea level.
              const edge = Math.min(cut, full(high)) * xk;
              const wide = full(high) * xk;
              const cliff = mix(seaY, topY, clamp(1 - edge / Math.max(wide, 1), 0, 1));
              g.lineTo(380 - wide, seaY + 2);
              g.lineTo(380 - edge, seaY + 1);
              g.lineTo(380 - edge, cliff);
              g.quadraticCurveTo(380 - 24, topY + 4, 380 - 14, topY);
              g.lineTo(380, topY + 6);
              g.lineTo(380 + 14, topY);
              g.quadraticCurveTo(380 + 24, topY + 4, 380 + edge, cliff);
              g.lineTo(380 + edge, seaY + 1);
              g.lineTo(380 + wide, seaY + 2);
            } else {
              g.lineTo(380 - 10, topY);
              g.lineTo(380 + 10, topY);
            }
            g.lineTo(380 + foot, bedY);
            g.closePath();
          };
          g.save();
          cone(s.high, i.lava ? s.land : full(s.high));
          g.fillStyle = i.lava ? '#33383b' : '#7d7466';
          g.fill();
          g.clip();
          const layers = i.layers.slice(0, -1).filter((l) => l.high < s.high);
          for (const [n, l] of [...layers].reverse().entries()) {
            cone(l.high, full(l.high));
            g.fillStyle = l.lava ? '#3c4245' : n % 2 ? '#8c8373' : '#746b5d';
            g.fill();
          }
          // The pipe that the hot rock comes up.
          const hot = s.puff < 1.2;
          g.fillStyle = hot ? '#f2782a' : '#5b2c1c';
          g.fillRect(375, y(s.high), 10, H);
          g.restore();
          g.fillStyle = '#6d6455';
          g.fillRect(0, bedY, W, 30);
          g.fillStyle = 'rgba(255,255,255,.85)';
          for (let x = 0; x < W; x += 34) {
            const wide = s.high > BED ? Math.max(0, i.lava ? s.land : full(s.high)) * xk : 0;
            const at = x + Math.sin(t + x) * 5;
            if (Math.abs(at + 10 - 380) > wide + 6) g.fillRect(at, seaY + Math.sin(t * 1.4 + x) * 2, 22, 2.5);
          }
          if (hot) {
            // The eruption: clouds of ash, and lava if the top is dry.
            for (let n = 0; n < 34; n++) {
              const k = (s.puff + noise(n)) % 1;
              const up = Math.max(0, y(s.high) - 10);
              g.fillStyle = `rgba(${n % 3 ? '92,88,84' : '225,225,220'},${(1 - k) * 0.55})`;
              g.beginPath();
              g.arc(380 + (noise(n + 40) - 0.5) * 150 * k, up - k * 120, 8 + k * 22, 0, 7);
              g.fill();
            }
            if (i.said === 'sLava') {
              g.strokeStyle = '#f2782a';
              g.lineWidth = 5;
              for (const side of [-1, 1]) {
                const wide = full(s.high) * xk;
                g.beginPath();
                g.moveTo(380, y(s.high));
                g.lineTo(
                  380 + side * wide * clamp(s.puff * 1.2, 0, 1),
                  mix(y(s.high), seaY, clamp(s.puff * 1.2, 0, 1)),
                );
                g.stroke();
              }
            }
          }
          tag(g, w('sea'), 36, seaY + 20, { size: 15 });
          tag(g, w('bed'), 14, H - 15, { size: 14, align: 'left' });
          tag(g, w('years', { n: num(i.years, i.years < 10 ? 1 : 0) }), W - 16, 26, {
            size: 20,
            align: 'right',
          });
        }}
      />
      <div className="row wrap">
        <Button kind="main" onClick={() => act(ash(i), true)}>
          {w('ash')}
        </Button>
        <Button kind="main" onClick={() => act(lava(i), true)}>
          {w('lava')}
        </Button>
        <Button onClick={() => act(wait(i, 1), false)}>{w('wait1')}</Button>
        <Button onClick={() => act(wait(i, 10), false)}>{w('wait10')}</Button>
        <Button icon="again" kind="quiet" onClick={() => setI(NEW)}>
          {w('again')}
        </Button>
      </div>
      <p className="note" aria-live="polite">
        {i.said ? w(i.said) : <Say text={d.hints[0]} />}
      </p>
      <Readings
        list={[
          [w('time'), w('years', { n: num(i.years, i.years < 10 ? 1 : 0) })],
          [w('above'), above > 0 ? w('m', { n: num(above) }) : w('under')],
          [w('area'), w('km2', { n: num(area(i), 2) })],
          [w('cover'), w(i.lava ? 'yes' : 'no')],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.includes('last') && <Found text={d.win} />}
      <h3>
        <Say text={d.real} />
      </h3>
      <table className="a-table">
        <tbody>
          {d.story.map((s) => (
            <tr key={say(s.year)}>
              <th scope="row">{say(s.year)}</th>
              <td>
                <Say text={s.text} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <Source id={d.storySource} />
      {[...d.facts, d.model].map((f, n) => (
        <Fact key={n} note={f} />
      ))}
    </>
  );
}
