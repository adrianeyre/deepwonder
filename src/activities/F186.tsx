import { useMemo, useState } from 'react';
import { creature } from '../content';
import { Button, Choice, Good, Icon, Say, thumb, type ActivityProps, type Text } from './kit';
import { inSentence, words, type Ui } from './D-shared';

export interface Search {
  what: Text;
  done: Text;
  life: string;
  bed: Bed;
  depth: number;
  temp: number;
}
interface Data {
  ui: Ui;
  /** `others` are neighbours that really share this kind of sea. */
  missions: { id: string; name: Text; about: Text; others: string[]; searches: Search[] }[];
}
const BEDS = ['sand', 'mud', 'rock', 'shells'] as const;
type Bed = (typeof BEDS)[number];
const JOBS = ['life', 'depth', 'bed', 'temp'] as const;
type Job = (typeof JOBS)[number];
const [COLS, ROWS] = [4, 3];
const N = COLS * ROWS;
const nameOf = (i: number) => `${'ABC'[Math.floor(i / COLS)]}${(i % COLS) + 1}`;
const mix = (n: number) => {
  const v = Math.sin(n * 73.13 + 5.7) * 43758.5453;
  return v - Math.floor(v);
};
interface Cell {
  depth: number;
  bed: Bed;
  life: string;
  temp: number;
  fits: Record<Job, boolean>;
}
/**
 * Builds a chart in which one square fits all four clues. For each clue, another square fits all the others,
 * so nobody's instrument can be left out.
 */
export function chart(s: Search, others: string[], seed: number): Cell[] {
  const target = Math.floor(mix(seed) * N);
  const first = Math.floor(mix(seed + 1) * 4);
  return Array.from({ length: N }, (_, i) => {
    const r = (n: number) => mix(seed * 31 + i * 7 + n);
    // Counts the other squares in a mixed order, so that the near misses are spread out.
    const k = (((i - target + N) % N) * 5) % N;
    const out = i === target ? null : JOBS[(k + first) % 4];
    const nearMiss = k <= 4;
    const fits = Object.fromEntries(
      JOBS.map((j, n) => [j, i === target || (j !== out && (nearMiss || r(n) > 0.36))]),
    ) as Record<Job, boolean>;
    const pick = <T,>(list: readonly T[], not: T, n: number) =>
      list.filter((x) => x !== not)[Math.floor(r(n) * (list.length - 1))];
    const step = s.depth >= 100 ? 10 : 1;
    return {
      fits,
      depth: Math.max(
        1,
        Math.round((fits.depth ? s.depth * (1.08 + r(5) * 0.7) : s.depth * (0.3 + r(5) * 0.62)) / step) *
          step +
          (fits.depth && step === 1 ? 1 : 0),
      ),
      bed: fits.bed ? s.bed : pick(BEDS, s.bed, 6),
      life: fits.life ? s.life : pick(others, s.life, 7),
      temp: fits.temp ? s.temp - 1 - Math.floor(r(8) * 4) : s.temp + 1 + Math.floor(r(8) * 5),
    };
  });
}
type Marks = Record<Job, number[]>;
const NONE: Marks = { life: [], depth: [], bed: [], temp: [] };

export default function F186({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [people, setPeople] = useState('2');
  const [id, setId] = useState(d.missions[0].id);
  const [round, setRound] = useState(-1);
  /** Which job is open now, and whether the right person has the device. */
  const [turn, setTurn] = useState(0);
  const [stage, setStage] = useState<'pass' | 'job' | 'team' | 'found'>('pass');
  const [marks, setMarks] = useState<Marks>(NONE);
  const [checked, setChecked] = useState(false);
  const [guess, setGuess] = useState<number | null>(null);
  const m = d.missions.find((x) => x.id === id) ?? d.missions[0];
  const s = m.searches[Math.max(0, Math.min(2, round))];
  const cells = useMemo(
    () => chart(s, m.others, d.missions.indexOf(m) * 10 + round + 3),
    [s, m, d.missions, round],
  );
  const n = Number(people);
  const job = JOBS[turn];
  // Jobs move round by one person in each search, so that everybody tries different ones.
  const person = (t: number) => ((t + Math.max(0, round)) % n) + 1;
  const clue = (j: Job) =>
    j === 'depth'
      ? w('cDepth', { n: s.depth })
      : j === 'temp'
        ? w('cTemp', { n: s.temp })
        : j === 'bed'
          ? w('cBed', { x: w(s.bed) })
          : w('cLife', { x: inSentence(creature(s.life).name) });
  const reset = (r: number) => {
    setRound(r);
    setTurn(0);
    setStage('pass');
    setMarks(NONE);
    setChecked(false);
    setGuess(null);
  };
  if (round < 0)
    return (
      <div>
        <p className="lead">{w('how')}</p>
        <p>{w('time')}</p>
        <Choice
          label={w('people')}
          value={people}
          set={setPeople}
          options={['2', '3', '4'].map((v) => ({ value: v, label: v }))}
        />
        <fieldset className="choice">
          <legend>{w('mission')}</legend>
          <div>
            {d.missions.map((x) => (
              <button
                key={x.id}
                type="button"
                aria-pressed={x.id === id}
                onClick={() => setId(x.id)}
                style={{ display: 'grid', justifyItems: 'center', maxWidth: 260 }}
              >
                <img src={thumb(x.searches[2].life)} alt="" width={150} height={112} />
                <b>
                  <Say text={x.name} />
                </b>
                <span style={{ fontWeight: 400 }}>
                  <Say text={x.about} />
                </span>
              </button>
            ))}
          </div>
        </fieldset>
        <Button kind="main" onClick={() => reset(0)}>
          {w('begin')}
        </Button>
      </div>
    );
  if (round > 2)
    return (
      <div>
        <Good>
          <h3>{w('finish')}</h3>
          <Say text={m.searches[2].done} />
        </Good>
        <p>{w('each', { a: JOBS.map((j) => w(j)).join(', ') })}</p>
        <Button kind="main" icon="again" onClick={() => setRound(-1)}>
          {w('again')}
        </Button>
      </div>
    );
  const what = (c: Cell, j: Job) =>
    j === 'depth'
      ? w('m', { n: c.depth })
      : j === 'temp'
        ? w('c', { n: c.temp })
        : j === 'bed'
          ? w(c.bed)
          : creature(c.life).name;
  const wrong = (i: number) => checked && marks[job].includes(i) !== cells[i].fits[job];
  const right = cells.every((c, i) => c.fits[job] === marks[job].includes(i));
  const grid = (render: (i: number) => React.ReactNode) => (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: `repeat(${COLS},minmax(0,1fr))`,
        gap: 6,
        maxWidth: 680,
        margin: '0.8rem 0',
      }}
    >
      {cells.map((_, i) => render(i))}
    </div>
  );
  const box = {
    minHeight: 98,
    borderRadius: 12,
    padding: 4,
    cursor: 'pointer',
    color: '#0c2b38',
    position: 'relative' as const,
    overflow: 'hidden',
  };
  return (
    <div>
      <p>
        <b>{w('search', { n: round + 1 })}.</b> <Say text={s.what} />
      </p>
      {stage === 'pass' && (
        <section style={{ textAlign: 'center', padding: '2rem 0' }}>
          <JobArt job={job} size={90} />
          <p className="lead" style={{ margin: '1rem auto' }}>
            {w('pass', { n: person(turn) })}
          </p>
          <Button kind="main" onClick={() => setStage('job')}>
            {w('ready', { n: person(turn) })}
          </Button>
        </section>
      )}
      {stage === 'job' && (
        <section>
          <div style={{ display: 'flex', gap: 14, alignItems: 'center' }}>
            <JobArt job={job} size={56} />
            <div>
              <b>
                {w('job')}: {w(job)}
              </b>
              <br />
              <small>{w(`${job}W`)}</small>
            </div>
          </div>
          <p className="note">
            <b>{clue(job)}</b>
          </p>
          <p>{w('tap')}</p>
          {grid((i) => {
            const on = marks[job].includes(i);
            return (
              <button
                key={i}
                type="button"
                aria-pressed={on}
                aria-label={w('square', { id: nameOf(i), what: what(cells[i], job) })}
                onClick={() => {
                  setMarks({ ...marks, [job]: on ? marks[job].filter((x) => x !== i) : [...marks[job], i] });
                  setChecked(false);
                }}
                style={{
                  ...box,
                  background: on ? '#ffe9a8' : '#e4f3f7',
                  border: on ? '4px solid #0c2b38' : '2px solid #7fa3b0',
                  outline: wrong(i) ? '4px dashed #b63d20' : undefined,
                  outlineOffset: -9,
                }}
              >
                <span style={{ position: 'absolute', left: 7, top: 3, fontSize: '0.85rem', fontWeight: 700 }}>
                  {nameOf(i)}
                </span>
                {on && (
                  <span style={{ position: 'absolute', right: 6, top: 4 }}>
                    <Icon name="tick" size={18} />
                  </span>
                )}
                <Reading cell={cells[i]} job={job} text={what(cells[i], job)} />
              </button>
            );
          })}
          <div aria-live="polite">
            {checked && (
              <p className={right ? 'note good' : 'note'}>
                {right ? w('fine', { n: marks[job].length }) : w('look')}
              </p>
            )}
          </div>
          {checked && right ? (
            <Button
              kind="main"
              onClick={() => {
                setChecked(false);
                if (turn < 3) {
                  setTurn(turn + 1);
                  setStage('pass');
                } else setStage('team');
              }}
            >
              {w(turn < 3 ? 'on' : 'team')}
            </Button>
          ) : (
            <Button kind="main" disabled={!marks[job].length} onClick={() => setChecked(true)}>
              {w('check')}
            </Button>
          )}
        </section>
      )}
      {(stage === 'team' || stage === 'found') && (
        <section>
          <h3>{w('team')}</h3>
          <p>{w('teamN')}</p>
          <ul
            style={{ listStyle: 'none', padding: 0, display: 'flex', flexWrap: 'wrap', gap: '0.4rem 1.4rem' }}
          >
            {JOBS.map((j) => (
              <li key={j} style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <JobArt job={j} size={30} /> {clue(j)}
              </li>
            ))}
          </ul>
          {grid((i) => {
            const signs = JOBS.filter((j) => marks[j].includes(i));
            const found = stage === 'found' && guess === i;
            return (
              <button
                key={i}
                type="button"
                disabled={stage === 'found'}
                aria-label={w('signs', {
                  id: nameOf(i),
                  what: signs.map((j) => w(j)).join(', ') || w('noSign'),
                })}
                onClick={() => {
                  setGuess(i);
                  if (signs.length === 4) setStage('found');
                }}
                style={{
                  ...box,
                  background: found ? '#ffe9a8' : '#e4f3f7',
                  border: found || guess === i ? '4px solid #0c2b38' : '2px solid #7fa3b0',
                }}
              >
                <span style={{ position: 'absolute', left: 7, top: 3, fontSize: '0.85rem', fontWeight: 700 }}>
                  {nameOf(i)}
                </span>
                <span
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '1fr 1fr',
                    placeItems: 'center',
                    gap: 2,
                    paddingTop: 16,
                  }}
                >
                  {JOBS.map((j) => (
                    <span key={j} style={{ height: 32 }}>
                      {signs.includes(j) && <JobArt job={j} size={32} />}
                    </span>
                  ))}
                </span>
              </button>
            );
          })}
          <div aria-live="polite">
            {stage === 'team' && guess !== null && <p className="note">{w('wrong')}</p>}
            {stage === 'found' && (
              <Good>
                <h3>{w('found')}</h3>
                <p>
                  <Say text={s.done} />
                </p>
                <Button
                  kind="main"
                  onClick={() => {
                    if (round === 2) {
                      setRound(3);
                      finish();
                    } else reset(round + 1);
                  }}
                >
                  {w(round === 2 ? 'last' : 'next')}
                </Button>
              </Good>
            )}
          </div>
        </section>
      )}
      <p style={{ marginTop: '2rem' }}>
        <Button kind="quiet" onClick={() => setRound(-1)}>
          {w('stop')}
        </Button>
      </p>
    </div>
  );
}
function Reading({ cell, job, text }: { cell: Cell; job: Job; text: string }) {
  if (job === 'life')
    return (
      <span style={{ display: 'block', paddingTop: 12 }}>
        <img
          src={thumb(cell.life)}
          alt=""
          style={{ width: '86%', maxWidth: 96, aspectRatio: '4 / 3', objectFit: 'contain' }}
        />
        <span style={{ display: 'block', fontSize: '0.875rem', lineHeight: 1.1 }}>{text}</span>
      </span>
    );
  if (job === 'bed')
    return (
      <span style={{ display: 'block', paddingTop: 18 }}>
        <svg
          viewBox="0 0 80 44"
          style={{ width: '88%', maxWidth: 110 }}
          aria-hidden="true"
          stroke="#062a38"
          strokeWidth="1.6"
        >
          <rect
            x="1"
            y="1"
            width="78"
            height="42"
            rx="6"
            fill={{ sand: '#ecd59a', mud: '#8a6f55', rock: '#a5b0b2', shells: '#cfe3e6' }[cell.bed]}
          />
          {cell.bed === 'sand' && (
            <path d="M8 14q8 -6 16 0t16 0t16 0t16 0M8 26q8 -6 16 0t16 0t16 0t16 0" fill="none" />
          )}
          {cell.bed === 'mud' && (
            <path
              d="M8 34Q24 24 40 34T72 32M16 14h.1M34 20h.1M52 12h.1M64 22h.1"
              fill="none"
              strokeWidth="3.4"
              strokeLinecap="round"
            />
          )}
          {cell.bed === 'rock' && (
            <path d="M4 40L18 14L34 22L42 40ZM40 40L52 8L74 18L76 40Z" fill="#7a878a" />
          )}
          {cell.bed === 'shells' &&
            [16, 40, 64].map((x) => (
              <path
                key={x}
                d={`M${x} 32l-11 -8q1 -12 11 -13q10 1 11 13zM${x} 32v-20M${x} 32l-6 -18M${x} 32l6 -18`}
                fill="#fff"
              />
            ))}
        </svg>
        <span style={{ display: 'block' }}>{text}</span>
      </span>
    );
  return (
    <span style={{ display: 'block', paddingTop: 16 }}>
      <JobArt job={job} size={34} />
      <b style={{ display: 'block', fontSize: '1.15rem' }}>{text}</b>
    </span>
  );
}
/** One sign for each instrument. Shape, not only colour, tells them apart. */
const JobArt = ({ job, size }: { job: Job; size: number }) => (
  <svg
    viewBox="0 0 40 40"
    width={size}
    height={size}
    aria-hidden="true"
    stroke="#062a38"
    strokeWidth="2.6"
    strokeLinejoin="round"
    strokeLinecap="round"
  >
    {job === 'life' && (
      <>
        <path d="M3 20Q20 2 37 20Q20 38 3 20Z" fill="#fff" />
        <circle cx="20" cy="20" r="7.5" fill="#2f86ab" />
        <circle cx="20" cy="20" r="2.6" fill="#062a38" />
      </>
    )}
    {job === 'depth' && (
      <>
        <circle cx="20" cy="20" r="17" fill="#f2b632" />
        <path d="M20 9V29M12 22L20 30L28 22" fill="none" strokeWidth="3.6" />
      </>
    )}
    {job === 'bed' && (
      <>
        <rect x="3" y="3" width="34" height="34" fill="#d9b876" />
        <path d="M8 27H32M8 20H32" />
        <path d="M14 13h.1M24 13h.1" strokeWidth="5" />
      </>
    )}
    {job === 'temp' && (
      <>
        <path d="M15 6Q20 0 25 6V22Q31 27 27 33Q20 41 13 33Q9 27 15 22Z" fill="#fff" />
        <circle cx="20" cy="29" r="5" fill="#c23b22" />
        <path d="M20 26V13" stroke="#c23b22" strokeWidth="4" />
      </>
    )}
  </svg>
);
