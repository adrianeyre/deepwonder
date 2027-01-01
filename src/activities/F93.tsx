import { useMemo, useState } from 'react';
import { Line, type Note, type Text } from './c-shared';
import { Face } from './c-people';
import { Button, Choice, Good, Icon, ReadButton, Say, type ActivityProps } from './kit';
import { say } from '../content';

type Kind = 'reef' | 'grass' | 'sand' | 'open';
/** The rule for one square: open to every boat, small boats only, or no fishing at all. */
export type Rule = 'off' | 'small' | 'on';
const RULES: Rule[] = ['on', 'small', 'off'];
/** The bay, from the shore at the top to deep water at the bottom. The harbour is above the second square. */
export const BAY: Kind[] = [
  'grass',
  'sand',
  'sand',
  'grass',
  'reef',
  'grass',
  'sand',
  'reef',
  'reef',
  'reef',
  'open',
  'open',
  'open',
  'reef',
  'open',
  'open',
];
const ROOM: Record<Kind, number> = { reef: 100, grass: 70, sand: 35, open: 45 };
export const NEAR = [0, 1, 2, 5];
const W = 4;
const beside = (i: number) =>
  [i % W > 0 ? i - 1 : -1, i % W < W - 1 ? i + 1 : -1, i - W, i + W].filter((j) => j >= 0 && j < BAY.length);
const GROW = 0.7;
const MIX = 0.6;
/** All the boats together take this share of an average open square. They work where the fish are. */
const EFFORT = 0.42;
/** Small boats take this share of a square that is kept for them. */
const SMALL = 0.16;
const FULL = BAY.reduce((s, k) => s + ROOM[k], 0);

interface Year {
  fish: number[];
  catch: number;
}
/** One year: logistic growth, then fishing, then fish moving from fuller squares to emptier ones. */
export function nextYear(fish: number[], rules: Rule[]): Year {
  const grown = fish.map((b, i) => b + GROW * b * (1 - b / ROOM[BAY[i]]));
  const open = rules.filter((r) => r === 'off').length;
  const small = rules.filter((r) => r === 'small').length;
  // Boats that lose a square move to the ones still open, up to a limit.
  const share = open ? Math.min(0.62, (EFFORT * BAY.length - SMALL * small) / open) : 0;
  let taken = 0;
  const left = grown.map((b, i) => {
    const part = { on: 0, small: SMALL, off: share }[rules[i]];
    taken += b * part;
    return b * (1 - part);
  });
  const moved = left.map((b, i) => {
    const full = b / ROOM[BAY[i]];
    return beside(i).reduce((s, j) => {
      const gap = left[j] / ROOM[BAY[j]] - full;
      return s + (gap * MIX * Math.min(ROOM[BAY[i]], ROOM[BAY[j]])) / 2;
    }, b);
  });
  return { fish: moved.map((b) => Math.max(0.5, b)), catch: taken };
}
const OPEN = BAY.map((): Rule => 'off');
export const START = ((): Year => {
  let y: Year = { fish: BAY.map((k) => ROOM[k] * 0.62), catch: 0 };
  for (let i = 0; i < 8; i++) y = nextYear(y.fish, OPEN);
  return y;
})();
const pc = (n: number) => `${Math.round(n * 100)}%`;
const sum = (l: number[]) => l.reduce((a, b) => a + b, 0);
const COLOUR: Record<Kind, string> = { reef: '#f3c1a8', grass: '#bfe0b0', sand: '#f1e2b8', open: '#b9dff0' };

function Lines({ runs, label, names }: { runs: Year[]; label: string; names: [string, string] }) {
  const x = (i: number) => 40 + (i / 20) * 300;
  const f = runs.map((r, i) => `${x(i)},${130 - (sum(r.fish) / FULL) * 110}`).join(' ');
  const c = runs.map((r, i) => `${x(i)},${130 - Math.min(1, r.catch / START.catch / 2.5) * 110}`).join(' ');
  return (
    <svg viewBox="0 0 420 160" role="img" aria-label={label} width="100%">
      <rect x="40" y="20" width="300" height="110" fill="#fff" stroke="#cbbf9f" />
      {[0, 5, 10, 15, 20].map((n) => (
        <text key={n} x={x(n)} y="148" fontSize="12" textAnchor="middle" fill="#0c2b38">
          {n}
        </text>
      ))}
      <polyline points={f} fill="none" stroke="#0b6078" strokeWidth="4" strokeLinejoin="round" />
      <polyline
        points={c}
        fill="none"
        stroke="#b63d20"
        strokeWidth="4"
        strokeDasharray="7 5"
        strokeLinejoin="round"
      />
      {[f, c].map((p, i) => {
        const y = Number(p.split(' ').at(-1)!.split(',')[1]);
        const other = Number([f, c][1 - i].split(' ').at(-1)!.split(',')[1]);
        const at = Math.abs(y - other) < 14 ? y + (y < other || (y === other && !i) ? -7 : 9) : y;
        return (
          <text
            key={i}
            x={x(runs.length - 1) + 7}
            y={at + 4}
            fontSize="13"
            fontWeight="700"
            fill={i ? '#b63d20' : '#0b6078'}
          >
            {names[i]}
          </text>
        );
      })}
    </svg>
  );
}

export default function F93({ data, finish }: ActivityProps) {
  const d = data as unknown as {
    sq: Record<Kind, Text>;
    people: Record<string, Text>;
    notes: Note[];
  } & Record<
    | 'intro'
    | 'map'
    | 'on'
    | 'off'
    | 'near'
    | 'rule'
    | 'small'
    | 'smalls'
    | 'harbour'
    | 'fish'
    | 'run'
    | 'again'
    | 'year'
    | 'left'
    | 'catch'
    | 'full'
    | 'start'
    | 'talk'
    | 'chart'
    | 'lineF'
    | 'lineC'
    | 'end'
    | 'last'
    | 'squares'
    | 'how'
    | 'model'
    | 'limits',
    Text
  >;
  const [rules, setRules] = useState(OPEN);
  const [rule, setRule] = useState<Rule>('on');
  const [runs, setRuns] = useState<Year[]>([START]);
  const [old, setOld] = useState<{ n: number; fish: number; catch: number } | null>(null);
  const now = runs.at(-1)!;
  const year = runs.length - 1;
  const n = rules.filter((r) => r === 'on').length;
  const small = rules.filter((r) => r === 'small').length;
  const near = NEAR.filter((i) => rules[i] !== 'on').length;
  const share = useMemo(() => sum(now.fish) / FULL, [now]);
  const take = now.catch / START.catch;
  const go = () => {
    const more = [...runs];
    for (let i = 0; i < 5; i++) more.push(nextYear(more.at(-1)!.fish, rules));
    setRuns(more);
    if (more.length > 20) finish();
  };
  const p = d.people;
  const ama =
    n + small === 0
      ? p.none
      : n >= 11
        ? p.toomuch
        : near < 2
          ? p.harbour
          : year > 0 && take >= 0.95
            ? p.better
            : NEAR.some((i) => rules[i] === 'small')
              ? p.small
              : p.early;
  return (
    <>
      <p>
        <Say text={d.intro} /> <ReadButton small text={d.intro} />
      </p>
      <div className="c-two">
        <div>
          <Choice
            label={say(d.rule)}
            value={rule}
            options={RULES.map((r) => ({ value: r, label: say(d[r]) }))}
            set={setRule}
          />
          <p className="c-tag">
            <Icon name="home" size={18} /> <Say text={d.near} />
          </p>
          <ul
            className="c-board"
            style={{ gridTemplateColumns: `repeat(${W}, 1fr)` }}
            aria-label={say(d.map)}
          >
            {BAY.map((k, i) => {
              const full = now.fish[i] / ROOM[k];
              const many = Math.max(1, Math.round((now.fish[i] / 100) * 9));
              return (
                <li key={i}>
                  <button
                    type="button"
                    aria-pressed={rules[i] !== 'off'}
                    aria-label={`${say(d.sq[k])} ${i + 1}${NEAR.includes(i) ? `, ${say(d.near)}` : ''}: ${say(d[rules[i]])}. ${say(d.fish)}: ${Math.round(full * 100)}%`}
                    style={{ background: COLOUR[k] }}
                    onClick={() =>
                      // Pressing a square that already has this rule opens it again.
                      setRules(rules.map((r, j) => (j === i ? (r === rule ? 'off' : rule) : r)))
                    }
                  >
                    <svg viewBox="0 0 80 62" aria-hidden width="100%">
                      {Array.from({ length: many }, (_, j) => (
                        <path
                          key={j}
                          transform={`translate(${14 + (j % 3) * 25} ${12 + Math.floor(j / 3) * 15})`}
                          d="M-9 0q8-8 15 0l5-4v8l-5-4q-7 8-15 0z"
                          fill="#0b4a5e"
                        />
                      ))}
                      {(rules[i] === 'small' || (rules[i] === 'off' && year > 0)) && (
                        <path d="M52 50h22l-5 8H57zM62 50V38l9 9z" fill="#7c3a1d" />
                      )}
                    </svg>
                    <small>
                      {rules[i] === 'on' && <Icon name="lock" size={15} />} <Say text={d.sq[k]} />
                    </small>
                    {rules[i] !== 'off' && (
                      <small style={{ display: 'block', fontWeight: 700 }}>
                        <Say text={d[rules[i]]} />
                      </small>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
        <div>
          <ul className="c-stats" aria-live="polite">
            <li>
              <Say text={d.year} />
              <b>{year}</b>
            </li>
            <li>
              <Say text={d.squares} />
              <b>
                {n} / {BAY.length}
              </b>
            </li>
            <li>
              <Say text={d.smalls} />
              <b>
                {small} / {BAY.length}
              </b>
            </li>
            <li>
              <Say text={d.harbour} />
              <b>
                {near} / {NEAR.length}
              </b>
            </li>
            <li>
              <Say text={d.left} />
              <b>{Math.round(share * 100)}%</b>
              <small>
                <Say text={d.full} />
              </small>
            </li>
            <li>
              <Say text={d.catch} />
              <b>{Math.round(take * 100)}%</b>
              <small>
                <Say text={d.start} />
              </small>
            </li>
          </ul>
          <Lines
            runs={runs}
            label={`${say(d.chart)}. ${runs
              .map((r, i) => ({ r, i }))
              .filter(({ i }) => i % 5 === 0)
              .map(
                ({ r, i }) =>
                  `${say(d.year)} ${i}: ${say(d.lineF)} ${pc(sum(r.fish) / FULL)}, ${say(d.lineC)} ${pc(r.catch / START.catch)}`,
              )
              .join('. ')}`}
            names={[say(d.lineF), say(d.lineC)]}
          />
          {old && (
            <p>
              <small>
                <b>
                  <Say text={d.last} />
                </b>
                : <Say text={d.squares} /> {old.n}, <Say text={d.lineF} /> {old.fish}%, <Say text={d.lineC} />{' '}
                {old.catch}%
              </small>
            </p>
          )}
          {year < 20 ? (
            <Button kind="main" icon="play" onClick={go}>
              <Say text={d.run} />
            </Button>
          ) : (
            <Good>
              <p>
                <Say text={d.end} />
              </p>
              <Button
                icon="again"
                onClick={() => {
                  setOld({ n, fish: Math.round(share * 100), catch: Math.round(take * 100) });
                  setRuns([START]);
                }}
              >
                <Say text={d.again} />
              </Button>
            </Good>
          )}
        </div>
      </div>
      <h3>
        <Say text={d.talk} />
      </h3>
      <div className="c-two" aria-live="polite">
        <div className="note c-answer">
          <Face p={{ skin: '#7a4a2c', hair: '#c2571a', style: 'scarf', top: '#0b6078' }} size={76} />
          <div>
            <b>
              <Say text={p.ama} />
            </b>
            <p>
              <Say text={ama} />
            </p>
          </div>
        </div>
        <div className="note c-answer">
          <Face
            p={{ skin: '#e8bd97', hair: '#8a4b1f', style: 'short', top: '#3f6b34', extra: 'hearing' }}
            size={76}
          />
          <div>
            <b>
              <Say text={p.joe} />
            </b>
            <p>
              <Say text={share > 0.35 ? p.dive : p.quiet} />
            </p>
          </div>
        </div>
      </div>
      <h3>
        <Say text={d.how} />
      </h3>
      <p>
        <Say text={d.model} /> <Say text={d.limits} /> <ReadButton small text={[d.model, d.limits]} />
      </p>
      {d.notes.map((x, i) => (
        <Line key={i} note={x} />
      ))}
    </>
  );
}
