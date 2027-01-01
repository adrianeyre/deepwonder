import { useState } from 'react';
import { play } from '../audio/sound';
import { creature, say, t } from '../content';
import {
  Button,
  Choice,
  Fact,
  Good,
  ReadButton,
  Say,
  Source,
  thumb,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import './b.css';

type Pic =
  | { kind: 'depth'; marks: [number, string][]; max: number; min?: number; hide?: boolean }
  | { kind: 'route'; legs: number[]; hide?: number }
  | { kind: 'quadrat'; rows: number[] }
  | { kind: 'chart'; step: number; max: number; bars: [string, number][] };
interface Q {
  id: string;
  topic: string;
  ask: Text;
  answer: number;
  unit: string;
  hint: Text;
  steps: Text[];
  pic: Pic;
  ks: string;
}
type Data = Record<
  | 'level'
  | 'answer'
  | 'check'
  | 'working'
  | 'hint'
  | 'next'
  | 'close'
  | 'number'
  | 'right'
  | 'skill'
  | 'show'
  | 'shown'
  | 'you'
  | 'sub',
  Text
> & {
  levels: Text[];
  topics: Record<string, Text>;
  ks: Record<string, Text>;
  pics: Record<Pic['kind'], Text>;
  sets: Q[][];
  about: Note;
  curriculum: Note;
};

function Picture({ p, label }: { p: Pic; label: string }) {
  const txt = { fontSize: 14, fontWeight: 700, fill: '#0c2b38' };
  if (p.kind === 'depth') {
    const min = p.min ?? 0;
    const y = (v: number) => 24 + ((v - min) / (p.max - min)) * 270;
    const step = [1, 5, 10, 100, 200, 500, 1000].find((s) => (p.max - min) / s <= 8)!;
    const ticks = Array.from({ length: Math.floor((p.max - min) / step) + 1 }, (_, i) => min + i * step);
    return (
      <svg className="b-pic" viewBox="0 0 420 320" role="img" aria-label={label}>
        <defs>
          <linearGradient id="dep" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#a9e2ec" />
            <stop offset="1" stopColor="#4d9fbb" />
          </linearGradient>
        </defs>
        <rect width="420" height="320" fill="#e4f4fa" />
        <rect y={y(0)} width="420" height={320 - y(0)} fill="url(#dep)" />
        <path d={`M0 ${y(0)} ${'q15 -8 30 0 t30 0 '.repeat(7)}`} fill="none" stroke="#fff" strokeWidth="4" />
        <line x1="70" x2="70" y1={y(min)} y2={y(p.max)} stroke="#0c2b38" strokeWidth="3" />
        {ticks.map((v) => (
          <g key={v}>
            <line x1="62" x2="78" y1={y(v)} y2={y(v)} stroke="#0c2b38" strokeWidth="2" />
            <text x="56" y={y(v) + 5} textAnchor="end" {...txt}>
              {(min < 0 && v ? -v : v).toLocaleString()}
            </text>
          </g>
        ))}
        {p.marks.map(([v, who]) => (
          <g key={who} transform={`translate(${who === 'human' ? 150 : 240} ${y(v)})`}>
            {!p.hide && (
              <line x1={who === 'human' ? -80 : -170} x2="0" stroke="#0c2b38" strokeDasharray="5 5" />
            )}
            {who === 'sub' ? (
              <g stroke="#6d490a" strokeWidth="2">
                <rect x="-8" y="-34" width="26" height="18" rx="5" fill="#f2b632" />
                <ellipse rx="52" ry="22" fill="#f2b632" />
                <path d="M50 -4 l18 -12 v32 l-18 -12z" fill="#d99b1c" />
                <circle cx="-28" r="11" fill="#d9f3f8" />
                <circle cx="2" r="8" fill="#d9f3f8" />
              </g>
            ) : who === 'human' ? (
              <g strokeLinecap="round" fill="none">
                <path d="M-14 0 h30 l26 8 M16 0 l28 -4" stroke="#0c2b38" strokeWidth="8" />
                <path d="M-14 2 l-20 9" stroke="#c98a5e" strokeWidth="6" />
                <circle cx="-24" cy="-4" r="9" fill="#c98a5e" />
                <rect x="-10" y="-13" width="26" height="8" rx="4" fill="#f2b632" />
              </g>
            ) : (
              <image href={thumb(who)} x="-60" y="-45" width="120" height="90" />
            )}
            <text x={who === 'sub' ? 78 : 62} y="5" {...txt}>
              {p.hide ? '?' : p.min !== undefined ? (v < 0 ? `+${-v} m` : `−${v} m`) : `${v} m`}
            </text>
          </g>
        ))}
      </svg>
    );
  }
  if (p.kind === 'route') {
    const total = p.legs.reduce((a, b) => a + b, 0);
    const xs = p.legs.reduce<number[]>((a, l) => [...a, a.at(-1)! + (l / total) * 330], [45]);
    const y = (x: number) => 90 + Math.sin(x / 48) * 26;
    return (
      <svg className="b-pic" viewBox="0 0 420 180" role="img" aria-label={label}>
        <rect width="420" height="180" fill="#bfe4ee" />
        <path d="M0 180 V130 Q60 150 110 146 T250 160 T420 140 V180z" fill="#ead9a6" />
        <path d="M0 0 H420 V26 Q320 44 240 26 T0 34z" fill="#cfe3b0" />
        <polyline
          points={Array.from({ length: 67 }, (_, i) => `${45 + i * 5},${y(45 + i * 5)}`).join(' ')}
          fill="none"
          stroke="#0c2b38"
          strokeWidth="4"
          strokeDasharray="10 8"
        />
        {xs.map((x, i) => (
          <circle
            key={x}
            cx={x}
            cy={y(x)}
            r="8"
            fill={i ? '#fff' : '#b63d20'}
            stroke="#0c2b38"
            strokeWidth="3"
          />
        ))}
        {p.legs.map((l, i) => {
          const x = (xs[i] + xs[i + 1]) / 2;
          return (
            <g key={i}>
              <rect x={x - 23} y={y(x) - 34} width="46" height="21" rx="6" fill="#fff" />
              <text x={x} y={y(x) - 18} textAnchor="middle" {...txt} fontSize={13}>
                {p.hide === i ? '?' : legName(p.legs, l)}
              </text>
            </g>
          );
        })}
        <path
          d={`M${xs.at(-1)! + 2} ${y(xs.at(-1)!) - 8} v-32 l22 9 l-22 9`}
          fill="#b63d20"
          stroke="#0c2b38"
          strokeWidth="2"
        />
      </svg>
    );
  }
  if (p.kind === 'quadrat')
    return (
      <svg className="b-pic" viewBox="0 0 420 270" role="img" aria-label={label}>
        <rect width="420" height="270" fill="#e2cf9d" />
        {Array.from({ length: 60 }, (_, i) => (
          <circle key={i} cx={(i * 97) % 420} cy={(i * 61) % 270} r={1 + (i % 3)} fill="#bfa56a" />
        ))}
        <rect x="60" y="20" width="300" height="230" fill="none" stroke="#f7f7f2" strokeWidth="12" />
        <rect x="60" y="20" width="300" height="230" fill="none" stroke="#0c2b38" strokeWidth="2" />
        {p.rows.flatMap((n, r) =>
          Array.from({ length: n }, (_, i) => (
            <image
              key={`${r}-${i}`}
              href={thumb('common-starfish')}
              x={72 + ((i + 0.5) * 276) / n - 34 + (r % 2) * 6}
              y={28 + (r * 212) / p.rows.length + (i % 2) * 8}
              width="68"
              height="51"
              transform={`rotate(${(i * 40 + r * 70) % 360} ${72 + ((i + 0.5) * 276) / n + (r % 2) * 6} ${28 + (r * 212) / p.rows.length + (i % 2) * 8 + 25})`}
            />
          )),
        )}
      </svg>
    );
  const y = (v: number) => 220 - (v / p.max) * 190;
  return (
    <svg className="b-pic" viewBox="0 0 420 270" role="img" aria-label={label}>
      <rect width="420" height="270" fill="#fff" />
      {Array.from({ length: p.max / p.step + 1 }, (_, i) => i * p.step).map((v) => (
        <g key={v}>
          <line x1="40" x2="410" y1={y(v)} y2={y(v)} stroke="#c3d2d6" />
          <text x="34" y={y(v) + 5} textAnchor="end" {...txt} fontSize={12}>
            {v}
          </text>
        </g>
      ))}
      {p.bars.map(([who, v], i) => {
        const w = 360 / p.bars.length;
        const x = 48 + i * w;
        return (
          <g key={who}>
            <rect x={x + 6} y={y(v)} width={w - 18} height={220 - y(v)} rx="4" fill="#0b6078" />
            {Number(who) ? (
              <text x={x + w / 2 - 3} y="242" textAnchor="middle" {...txt}>
                {who}
              </text>
            ) : (
              <image href={thumb(who)} x={x + w / 2 - 35} y="220" width="64" height="48" />
            )}
          </g>
        );
      })}
      <path d="M40 24 V220 H410" fill="none" stroke="#0c2b38" strokeWidth="2.5" />
    </svg>
  );
}
/** What a picture shows, in words, with the numbers that can be read from it. */
function inWords(q: Q, d: Data) {
  const p = q.pic;
  const who = (id: string) =>
    id === 'human' ? say(d.you) : id === 'sub' ? say(d.sub) : (creature(id)?.name ?? id);
  const list =
    p.kind === 'depth'
      ? p.hide
        ? []
        : p.marks.map(([m, id]) => `${who(id)} ${p.min === undefined ? m : m < 0 ? `+${-m}` : `−${m}`} m`)
      : p.kind === 'route'
        ? p.legs.map((l, i) => (p.hide === i ? '?' : legName(p.legs, l)))
        : p.kind === 'quadrat'
          ? p.rows
          : p.bars.map(([id, n]) => `${who(id)}: ${n}`);
  return `${say(d.pics[p.kind])} ${list.join(', ')}`;
}
const legName = (legs: number[], l: number) =>
  // The whole day's journey is marked in hours, because its distance is the answer.
  legs.reduce((a, b) => a + b, 0) === 120 ? '12 h' : `${l} km`;

export default function F89({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [lv, setLv] = useState(0);
  const [at, setAt] = useState(0);
  const [v, setV] = useState('');
  const [state, setState] = useState<'' | 'number' | 'hint' | 'close' | 'right' | 'shown'>('');
  const over = state === 'right' || state === 'shown';
  const q = d.sets[lv][at];
  const go = (level: number, n: number) => {
    setLv(level);
    setAt(n);
    setV('');
    setState('');
  };
  return (
    <>
      <Choice
        label={say(d.level)}
        value={lv}
        options={d.levels.map((l, i) => ({ value: i, label: say(l) }))}
        set={(l) => go(l, 0)}
      />
      {q ? (
        <>
          <p className="eyebrow">
            {t('roundOf', { n: at + 1, all: d.sets[lv].length })} · <Say text={d.topics[q.topic]} />
          </p>
          <div className="b-two">
            <Picture p={q.pic} label={inWords(q, d)} />
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const n = Number(v.replace(/[,\s]/g, ''));
                if (!v.trim() || Number.isNaN(n)) return setState('number');
                play(n === q.answer ? 'right' : 'hint');
                setState(n === q.answer ? 'right' : 'close');
              }}
            >
              <p className="lead">
                <Say text={q.ask} /> <ReadButton small text={q.ask} />
              </p>
              <label htmlFor="sum">
                <Say text={d.answer} />
              </label>
              <div className="row wrap">
                <input
                  id="sum"
                  className="b-num"
                  inputMode="numeric"
                  autoComplete="off"
                  value={v}
                  readOnly={over}
                  onChange={(e) => setV(e.target.value.slice(0, 9))}
                />
                <b>{q.unit}</b>
                <button className="btn main" type="submit" disabled={over}>
                  <Say text={d.check} />
                </button>
                {state === '' && (
                  <Button icon="star" onClick={() => setState('hint')}>
                    <Say text={d.hint} />
                  </Button>
                )}
              </div>
              <div aria-live="polite">
                {state === 'number' && (
                  <p className="note">
                    <Say text={d.number} />
                  </p>
                )}
                {(state === 'close' || state === 'hint') && (
                  <p className="note">
                    {state === 'close' && <Say text={d.close} />}{' '}
                    <b>
                      <Say text={q.hint} />
                    </b>{' '}
                    <ReadButton small text={q.hint} />
                  </p>
                )}
                {state === 'close' && (
                  <Button onClick={() => setState('shown')}>
                    <Say text={d.show} />
                  </Button>
                )}
                {over && (
                  <Good>
                    <p>
                      {state === 'right' ? (
                        <Say text={d.right} />
                      ) : (
                        say(d.shown).replace('{n}', `${q.answer.toLocaleString()} ${q.unit}`.trim())
                      )}
                    </p>
                    <b>
                      <Say text={d.working} />
                    </b>{' '}
                    <ReadButton small text={q.steps} />
                    <ol>
                      {q.steps.map((s, i) => (
                        <li key={i}>
                          <Say text={s} />
                        </li>
                      ))}
                    </ol>
                    <p>
                      <small>
                        <Say text={d.skill} />: <Say text={d.ks[q.ks]} />.{' '}
                        <Source id={d.curriculum.source!} />
                      </small>
                    </p>
                    <Button
                      kind="main"
                      onClick={() => {
                        if (at + 1 === d.sets[lv].length) finish();
                        go(lv, at + 1);
                      }}
                    >
                      <Say text={d.next} />
                    </Button>
                  </Good>
                )}
              </div>
            </form>
          </div>
        </>
      ) : (
        <Good>
          <p>{t('allDone')}</p>
          <Button icon="again" onClick={() => go(lv, 0)}>
            {t('playAgain')}
          </Button>
        </Good>
      )}
      <Fact note={d.about} />
      <Fact note={d.curriculum} />
    </>
  );
}
