import { useEffect, useRef, useState } from 'react';
import { play } from '../audio/sound';
import { prefersLessMotion } from '../game/store';
import { say } from '../content';
import { Button, Choice, Fact, Good, ReadButton, Say, type ActivityProps, type Note, type Text } from './kit';
import './b.css';

type Op = 'f' | 'l' | 'r' | 'p' | 'rep' | 'end';
type P = [number, number];
interface Level {
  name: Text;
  intro: Text;
  hint: Text;
  w: number;
  h: number;
  start: [number, number, number];
  flag: P;
  rocks: P[];
  samples: P[];
  kit: Op[];
  best: number;
  given?: string[];
}
type Data = Record<
  | 'how'
  | 'level'
  | 'times'
  | 'plan'
  | 'empty'
  | 'add'
  | 'here'
  | 'put'
  | 'up'
  | 'down'
  | 'del'
  | 'more'
  | 'fewer'
  | 'run'
  | 'step'
  | 'reset'
  | 'clear'
  | 'hint'
  | 'next'
  | 'used'
  | 'fit'
  | 'bump'
  | 'edge'
  | 'nothing'
  | 'missed'
  | 'samples'
  | 'good'
  | 'long'
  | 'map'
  | 'at'
  | 'facing'
  | 'flagAt'
  | 'rocksAt'
  | 'sampAt'
  | 'colrow'
  | 'idea',
  Text
> & { blocks: Record<Op, Text>; dirs: Text[]; levels: Level[]; school: Note };
interface Block {
  op: Op;
  n: number;
  key: number;
}
const ICON: Record<Op, string> = { f: '↑', l: '↺', r: '↻', p: '⬇', rep: '⟳', end: '⤴' };
const LIMIT = 200;
/** Unrolls the plan into the blocks that really run, or null when it would be far too long. */
function unroll(plan: Block[]): number[] | null {
  const out: number[] = [];
  const run = (from: number, to: number): boolean => {
    for (let i = from; i < to; i++) {
      if (plan[i].op === 'rep') {
        const stop = match(plan, i);
        for (let k = 0; k < plan[i].n; k++) if (!run(i + 1, stop)) return false;
        i = stop;
      } else if (out.push(i) > LIMIT) return false;
    }
    return true;
  };
  return run(0, plan.length) ? out : null;
}
function match(plan: Block[], i: number) {
  let deep = 0;
  for (let k = i; k < plan.length; k++) {
    if (plan[k].op === 'rep') deep++;
    if (plan[k].op === 'end' && --deep === 0) return k;
  }
  return plan.length;
}
const balanced = (plan: Block[]) => {
  let deep = 0;
  return plan.every((b) => (deep += b.op === 'rep' ? 1 : b.op === 'end' ? -1 : 0) >= 0) && deep === 0;
};
interface World {
  x: number;
  y: number;
  dir: number;
  got: number[];
}
const fresh = (l: Level): World => ({ x: l.start[0], y: l.start[1], dir: l.start[2], got: [] });

export default function F158({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [lv, setLv] = useState(0);
  const l = d.levels[lv];
  const key = useRef(100);
  const load = (x: Level): Block[] =>
    (x.given ?? []).map((g, i) => ({
      op: g.replace(/\d/g, '') as Op,
      n: Number(g.replace(/\D/g, '')) || 0,
      key: i,
    }));
  const [plan, setPlan] = useState<Block[]>(() => load(l));
  const [cur, setCur] = useState(-1);
  const [world, setWorld] = useState<World>(() => fresh(l));
  const [pc, setPc] = useState(0);
  const [now, setNow] = useState(-1);
  const [going, setGoing] = useState(false);
  const [note, setNote] = useState<'' | 'bump' | 'edge' | 'nothing' | 'missed' | 'samples' | 'good' | 'long'>(
    '',
  );
  const [hint, setHint] = useState(false);
  const back = () => {
    setGoing(false);
    setWorld(fresh(l));
    setPc(0);
    setNow(-1);
    setNote('');
  };
  const change = (p: Block[], c = cur) => {
    if (!balanced(p)) return;
    setPlan(p);
    setCur(Math.min(c, p.length - 1));
    back();
  };
  const open = (i: number) => {
    const x = d.levels[i];
    const p = load(x);
    setLv(i);
    setPlan(p);
    setCur(p.length - 1);
    setWorld(fresh(x));
    setPc(0);
    setNow(-1);
    setNote('');
    setGoing(false);
    setHint(false);
  };
  /** Runs one block. Returns false when the plan has stopped. */
  const tick = (): boolean => {
    const run = unroll(plan);
    if (!run) {
      setNote('long');
      return false;
    }
    const halt = (why: typeof note) => {
      setNote(why);
      play(why === 'good' ? 'right' : 'hint');
      return false;
    };
    if (pc >= run.length) {
      setNow(-1);
      const there = world.x === l.flag[0] && world.y === l.flag[1];
      if (there && world.got.length === l.samples.length) finish();
      return halt(!there ? 'missed' : world.got.length < l.samples.length ? 'samples' : 'good');
    }
    const i = run[pc];
    const { op } = plan[i];
    setNow(i);
    if (op === 'l' || op === 'r') setWorld({ ...world, dir: world.dir + (op === 'l' ? -1 : 1) });
    if (op === 'f') {
      const a = ((world.dir % 4) + 4) % 4;
      const x = world.x + [0, 1, 0, -1][a];
      const y = world.y + [-1, 0, 1, 0][a];
      if (x < 0 || y < 0 || x >= l.w || y >= l.h) return halt('edge');
      if (l.rocks.some((r) => r[0] === x && r[1] === y)) return halt('bump');
      setWorld({ ...world, x, y });
    }
    if (op === 'p') {
      const s = l.samples.findIndex((q, k) => q[0] === world.x && q[1] === world.y && !world.got.includes(k));
      if (s < 0) return halt('nothing');
      setWorld({ ...world, got: [...world.got, s] });
      play('collect');
    }
    setPc(pc + 1);
    return true;
  };
  const latest = useRef(tick);
  useEffect(() => {
    latest.current = tick;
  });
  useEffect(() => {
    if (!going) return;
    const id = setInterval(() => {
      if (!latest.current()) setGoing(false);
    }, 520);
    return () => clearInterval(id);
  }, [going]);
  const over = note !== '';
  const add = (op: Op) => {
    const b: Block[] = [{ op, n: op === 'rep' ? 2 : 0, key: key.current++ }];
    if (op === 'rep') b.push({ op: 'end', n: 0, key: key.current++ });
    change([...plan.slice(0, cur + 1), ...b, ...plan.slice(cur + 1)], cur + 1);
  };
  const shift = (by: number) => {
    const to = cur + by;
    if (to < 0 || to >= plan.length) return;
    const p = [...plan];
    [p[cur], p[to]] = [p[to], p[cur]];
    if (balanced(p) && !(plan[cur].op === 'rep' && plan[to].op === 'end')) change(p, to);
  };
  const cut = () => {
    const b = plan[cur];
    if (!b) return;
    let other = -1;
    if (b.op === 'rep') other = match(plan, cur);
    if (b.op === 'end') other = plan.findIndex((x, i) => x.op === 'rep' && match(plan, i) === cur);
    change(
      plan.filter((_, i) => i !== cur && i !== other),
      cur - 1,
    );
  };
  const deep = plan.map((_, i) =>
    plan.slice(0, i + 1).reduce((n, b, k) => n + (b.op === 'rep' && k < i ? 1 : b.op === 'end' ? -1 : 0), 0),
  );
  const S = 60;
  const dir = ((world.dir % 4) + 4) % 4;
  const place = ([x, y]: P) => `${x + 1} / ${y + 1}`;
  const words = `${say(d.map)} ${say(d.at)} ${place([world.x, world.y])} (${say(d.colrow)}), ${say(d.facing)} ${say(d.dirs[dir])}. ${say(d.flagAt)} ${place(l.flag)}. ${l.rocks.length ? `${say(d.rocksAt)} ${l.rocks.map(place).join(', ')}.` : ''} ${
    l.samples.length
      ? `${say(d.sampAt)} ${l.samples
          .filter((_, i) => !world.got.includes(i))
          .map(place)
          .join(', ')}.`
      : ''
  }`;
  const chosen = plan[cur];
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Choice
        label={say(d.level)}
        value={lv}
        options={d.levels.map((x, i) => ({ value: i, label: say(x.name) }))}
        set={open}
      />
      <p className="lead">
        <b>
          <Say text={d.idea} />:
        </b>{' '}
        <Say text={l.intro} /> <ReadButton small text={l.intro} />
      </p>
      <div className="b-two">
        <div>
          <svg
            className="b-pic"
            viewBox={`-6 -6 ${l.w * S + 12} ${l.h * S + 12}`}
            role="img"
            aria-label={words}
            style={{ background: '#062a38' }}
          >
            {Array.from({ length: l.w * l.h }, (_, i) => {
              const [x, y] = [i % l.w, Math.floor(i / l.w)];
              return (
                <g key={i}>
                  <rect
                    x={x * S + 1}
                    y={y * S + 1}
                    width={S - 2}
                    height={S - 2}
                    rx="7"
                    fill={(x + y) % 2 ? '#dcc68d' : '#e8d6a5'}
                  />
                  <path
                    d={`M${x * S + 12} ${y * S + 18 + ((i * 7) % 20)} q8 -6 16 0 t16 0`}
                    stroke="#c3a968"
                    fill="none"
                    strokeWidth="2"
                  />
                </g>
              );
            })}
            {l.rocks.map(([x, y]) => (
              <g key={`${x}-${y}`} transform={`translate(${x * S} ${y * S})`}>
                <path
                  d="M7 50 Q3 30 18 20 Q28 5 42 14 Q58 24 54 48 Q32 59 7 50z"
                  fill="#5d6b70"
                  stroke="#2b3539"
                  strokeWidth="2.5"
                />
                <path d="M18 24 Q28 12 40 18 M30 34 l12 6" stroke="#93a3a8" strokeWidth="3" fill="none" />
              </g>
            ))}
            {l.samples.map(
              ([x, y], i) =>
                !world.got.includes(i) && (
                  <g key={i} transform={`translate(${x * S + 30} ${y * S + 32})`}>
                    <circle r="21" fill="none" stroke="#0c2b38" strokeWidth="2" strokeDasharray="4 4" />
                    <path
                      d="M0 -15 L5 -5 L15 -4 L8 4 L10 14 L0 9 L-10 14 L-8 4 L-15 -4 L-5 -5z"
                      fill="#d9572b"
                      stroke="#6b2510"
                      strokeWidth="2"
                      strokeLinejoin="round"
                    />
                  </g>
                ),
            )}
            <g transform={`translate(${l.flag[0] * S} ${l.flag[1] * S})`}>
              <path d="M18 52 V8" stroke="#0c2b38" strokeWidth="4" strokeLinecap="round" />
              <path d="M19 9 L48 18 L19 28z" fill="#1e6b3a" stroke="#0c2b38" strokeWidth="2" />
              <ellipse cx="18" cy="53" rx="11" ry="3.5" fill="#0c2b38" opacity="0.4" />
            </g>
            <g
              style={{
                transform: `translate(${world.x * S + 30}px, ${world.y * S + 30}px)`,
                transition: prefersLessMotion() ? 'none' : 'transform .42s',
              }}
            >
              <g
                style={{
                  transform: `rotate(${world.dir * 90}deg)`,
                  transition: prefersLessMotion() ? 'none' : 'transform .42s',
                }}
              >
                <path d="M0 -24 L-34 -58 H34z" fill="#fff6c9" opacity="0.35" />
                <rect x="-24" y="-16" width="9" height="34" rx="4" fill="#20303a" />
                <rect x="15" y="-16" width="9" height="34" rx="4" fill="#20303a" />
                <rect
                  x="-16"
                  y="-20"
                  width="32"
                  height="40"
                  rx="10"
                  fill="#f2b632"
                  stroke="#6d490a"
                  strokeWidth="2"
                />
                <circle cy="-8" r="8" fill="#d9f3f8" stroke="#0c2b38" strokeWidth="2" />
                <path d="M0 -30 l7 9 h-14z" fill="#b63d20" />
              </g>
            </g>
          </svg>
          <div className="row wrap">
            <Button
              kind="main"
              icon="play"
              disabled={!plan.length || going}
              onClick={() => {
                if (over || pc) back();
                setTimeout(() => setGoing(true), 60);
              }}
            >
              <Say text={d.run} />
            </Button>
            <Button disabled={!plan.length || going || over} onClick={() => tick()}>
              <Say text={d.step} />
            </Button>
            <Button icon="again" onClick={back}>
              <Say text={d.reset} />
            </Button>
          </div>
          <div aria-live="polite">
            {over &&
              (note === 'good' ? (
                <Good>
                  <b>
                    <Say text={d.good} />
                  </b>{' '}
                  <Say text={d.used} />: {plan.length}.{' '}
                  {plan.length > l.best && (
                    <>
                      <Say text={d.fit} /> {l.best}.
                    </>
                  )}
                  {lv + 1 < d.levels.length && (
                    <p>
                      <Button kind="main" onClick={() => open(lv + 1)}>
                        <Say text={d.next} />
                      </Button>
                    </p>
                  )}
                </Good>
              ) : (
                <p className="note">
                  <Say text={d[note]} />{' '}
                  {now >= 0 && note !== 'long' && (
                    <b>
                      {now + 1}. {ICON[plan[now].op]} <Say text={d.blocks[plan[now].op]} />
                    </b>
                  )}{' '}
                  <ReadButton small text={d[note]} />
                </p>
              ))}
          </div>
          {hint ? (
            <p className="note">
              <Say text={l.hint} /> <ReadButton small text={l.hint} />
            </p>
          ) : (
            <Button icon="star" onClick={() => setHint(true)}>
              <Say text={d.hint} />
            </Button>
          )}
        </div>
        <div>
          <h3>
            <Say text={d.add} />
          </h3>
          <div className="row wrap">
            {l.kit.map((op) => (
              <Button key={op} disabled={going || plan.length > 40} onClick={() => add(op)}>
                {ICON[op]} <Say text={d.blocks[op]} />
              </Button>
            ))}
          </div>
          <h3>
            <Say text={d.plan} />
          </h3>
          <p>
            <small>
              <Say text={d.used} />: {plan.length}. <Say text={d.fit} /> {l.best}.
            </small>
          </p>
          {!plan.length && (
            <p>
              <Say text={d.empty} />
            </p>
          )}
          <ol className="b-plan">
            {plan.map((b, i) => (
              <li
                key={b.key}
                className={`${b.op === 'rep' || b.op === 'end' ? 'rep' : ''} ${now === i ? 'now' : ''}`}
                style={{ marginLeft: deep[i] * 26 }}
              >
                <button
                  type="button"
                  aria-pressed={cur === i}
                  aria-current={now === i ? 'step' : undefined}
                  onClick={() => setCur(i)}
                >
                  {i + 1}. {ICON[b.op]} <Say text={d.blocks[b.op]} />{' '}
                  {b.op === 'rep' && (
                    <>
                      {b.n} <Say text={d.times} />
                    </>
                  )}{' '}
                  {now === i && '◀'}
                </button>
                {cur === i && (
                  <small
                    style={{
                      display: 'block',
                      borderBottom: '3px dashed #0b6078',
                      color: '#0b6078',
                      fontWeight: 700,
                    }}
                  >
                    <Say text={d.here} />
                  </small>
                )}
              </li>
            ))}
          </ol>
          {chosen && (
            <div className="row wrap">
              {chosen.op === 'rep' && (
                <>
                  <Button
                    disabled={chosen.n >= 9}
                    onClick={() => change(plan.map((b, i) => (i === cur ? { ...b, n: b.n + 1 } : b)))}
                  >
                    + <Say text={d.more} />
                  </Button>
                  <Button
                    disabled={chosen.n <= 2}
                    onClick={() => change(plan.map((b, i) => (i === cur ? { ...b, n: b.n - 1 } : b)))}
                  >
                    − <Say text={d.fewer} />
                  </Button>
                </>
              )}
              <Button icon="up" onClick={() => shift(-1)}>
                <Say text={d.up} />
              </Button>
              <Button icon="down" onClick={() => shift(1)}>
                <Say text={d.down} />
              </Button>
              <Button icon="bin" onClick={cut}>
                <Say text={d.del} />
              </Button>
            </div>
          )}
          {plan.length > 0 && (
            <Button onClick={() => change([], -1)}>
              <Say text={d.clear} />
            </Button>
          )}
        </div>
      </div>
      <Fact note={d.school} />
    </>
  );
}
