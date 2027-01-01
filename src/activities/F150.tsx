import { useEffect, useRef, useState } from 'react';
import { attack, bus, context, play } from '../audio/sound';
import { prefersLessMotion } from '../game/store';
import { say } from '../content';
import {
  Button,
  Choice,
  Facts,
  Good,
  ReadButton,
  Say,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import './b.css';

type Data = Record<
  | 'safe'
  | 'boat'
  | 'msg'
  | 'flagHow'
  | 'next'
  | 'wrongFlag'
  | 'hoist'
  | 'locker'
  | 'show'
  | 'sent'
  | 'morseHow'
  | 'dot'
  | 'dash'
  | 'undo'
  | 'wrongMorse'
  | 'via'
  | 'playIt'
  | 'lamp'
  | 'chart'
  | 'alone'
  | 'only'
  | 'flagOf',
  Text
> & {
  tabs: Text[];
  boats: Text[];
  list: { text: string; name: Text }[];
  reply: Text[];
  ways: Text[];
  viaNote: Text[];
  meanings: Record<string, Text>;
  looks: Record<string, Text>;
  facts: Note[];
};
const MORSE: Record<string, string> = {
  A: '.-',
  B: '-...',
  C: '-.-.',
  D: '-..',
  E: '.',
  F: '..-.',
  G: '--.',
  H: '....',
  I: '..',
  J: '.---',
  K: '-.-',
  L: '.-..',
  M: '--',
  N: '-.',
  O: '---',
  P: '.--.',
  Q: '--.-',
  R: '.-.',
  S: '...',
  T: '-',
  U: '..-',
  V: '...-',
  W: '.--',
  X: '-..-',
  Y: '-.--',
  Z: '--..',
};
const ABC = Object.keys(MORSE);
const [B, R, Y, W, K] = ['#1b4fa3', '#c8202f', '#f7cf1d', '#ffffff', '#16181a'];
const across = (...c: string[]) =>
  c.map((x, i) => <rect key={i} y={(i * 60) / c.length} width="80" height={60 / c.length + 0.2} fill={x} />);
const downward = (...c: string[]) =>
  c.map((x, i) => <rect key={i} x={(i * 80) / c.length} width={80 / c.length + 0.2} height="60" fill={x} />);
const quarter = (a: string, b: string, c: string, e: string) =>
  [a, b, c, e].map((x, i) => (
    <rect key={i} x={(i % 2) * 40} y={i > 1 ? 30 : 0} width="40" height="30" fill={x} />
  ));
const plain = (c: string) => <rect width="80" height="60" fill={c} />;
const cross = (bg: string, c: string) => (
  <>
    {plain(bg)}
    <path d="M33 0h14v23h33v14H47v23H33V37H0V23h33z" fill={c} />
  </>
);
const saltire = (bg: string, c: string) => (
  <>
    {plain(bg)}
    <path d="M0 0L80 60M80 0L0 60" stroke={c} strokeWidth="13" />
  </>
);
const FLAG: Record<string, React.ReactNode> = {
  A: (
    <>
      <rect width="40" height="60" fill={W} />
      <path d="M40 0h40L62 30l18 30H40z" fill={B} />
    </>
  ),
  B: <path d="M0 0h80L62 30l18 30H0z" fill={R} />,
  C: across(B, W, R, W, B),
  D: (
    <>
      {plain(Y)}
      <rect y="15" width="80" height="30" fill={B} />
    </>
  ),
  E: across(B, R),
  F: (
    <>
      {plain(W)}
      <path d="M40 0L80 30L40 60L0 30z" fill={R} />
    </>
  ),
  G: downward(Y, B, Y, B, Y, B),
  H: downward(W, R),
  I: (
    <>
      {plain(Y)}
      <circle cx="40" cy="30" r="15" fill={K} />
    </>
  ),
  J: across(B, W, B),
  K: downward(Y, B),
  L: quarter(Y, K, K, Y),
  M: saltire(B, W),
  N: Array.from({ length: 16 }, (_, i) => (
    <rect
      key={i}
      x={(i % 4) * 20}
      y={Math.floor(i / 4) * 15}
      width="20.2"
      height="15.2"
      fill={(i + Math.floor(i / 4)) % 2 ? W : B}
    />
  )),
  O: (
    <>
      {plain(Y)}
      <path d="M0 0H80V60z" fill={R} />
    </>
  ),
  P: (
    <>
      {plain(B)}
      <rect x="25" y="19" width="30" height="22" fill={W} />
    </>
  ),
  Q: plain(Y),
  R: cross(R, Y),
  S: (
    <>
      {plain(W)}
      <rect x="25" y="19" width="30" height="22" fill={B} />
    </>
  ),
  T: downward(R, W, B),
  U: quarter(R, W, W, R),
  V: saltire(W, R),
  W: (
    <>
      {plain(B)}
      <rect x="14" y="11" width="52" height="38" fill={W} />
      <rect x="27" y="21" width="26" height="18" fill={R} />
    </>
  ),
  X: cross(W, B),
  Y: (
    <>
      {plain(Y)}
      {[0, 1, 2, 3, 4].map((i) => (
        <path key={i} d={`M${i * 28 - 14} 0h14L${i * 28 - 60} 60h-14z`} fill={R} />
      ))}
    </>
  ),
  Z: (
    <>
      <path d="M0 0L40 30L0 60z" fill={K} />
      <path d="M0 0H80L40 30z" fill={Y} />
      <path d="M80 0V60L40 30z" fill={B} />
      <path d="M0 60H80L40 30z" fill={R} />
    </>
  ),
};
function Flag({ c, size = 64 }: { c: string; size?: number }) {
  const tail = c === 'A' || c === 'B';
  return (
    <svg
      className="b-flag"
      viewBox="-1 -1 82 62"
      width={size}
      height={size * 0.75}
      aria-hidden="true"
      style={{ overflow: 'hidden' }}
    >
      {FLAG[c]}
      <path
        d={tail ? 'M0 0h80L62 30l18 30H0z' : 'M0 0H80V60H0z'}
        fill="none"
        stroke="#16181a"
        strokeWidth="1.5"
      />
    </svg>
  );
}
const Marks = ({ code, done = 0 }: { code: string; done?: number }) => (
  <svg
    width={code.length * 40}
    height="22"
    viewBox={`0 0 ${code.length * 40} 22`}
    aria-hidden="true"
    style={{ verticalAlign: 'middle' }}
  >
    {code
      .split('')
      .map((m, i) =>
        m === '.' ? (
          <circle key={i} cx={i * 40 + 18} cy="11" r="7" fill={i < done ? '#1e6b3a' : '#0c2b38'} />
        ) : (
          <rect
            key={i}
            x={i * 40 + 3}
            y="5"
            width="31"
            height="12"
            rx="6"
            fill={i < done ? '#1e6b3a' : '#0c2b38'}
          />
        ),
      )}
  </svg>
);
export default function F150({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [tab, setTab] = useState(0);
  const [boat, setBoat] = useState(0);
  const [msg, setMsg] = useState(0);
  const [up, setUp] = useState(0);
  const [wrong, setWrong] = useState<string | null>(null);
  const [show, setShow] = useState(false);
  const [at, setAt] = useState(0);
  const [typed, setTyped] = useState('');
  const [miss, setMiss] = useState(false);
  const [via, setVia] = useState(0);
  const [look, setLook] = useState<string | null>(null);
  const glow = useRef<SVGCircleElement>(null);
  const frame = useRef(0);
  const osc = useRef<OscillatorNode | null>(null);
  const halt = () => {
    cancelAnimationFrame(frame.current);
    osc.current?.stop();
    osc.current = null;
    navigator.vibrate?.(0);
    if (glow.current) glow.current.style.opacity = '0';
  };
  useEffect(
    () => () => {
      cancelAnimationFrame(frame.current);
      osc.current?.stop();
    },
    [],
  );
  /** One signal, as sound, as a buzz, or as a lamp that brightens and dims over more than a second. */
  const send = (code: string) => {
    halt();
    const unit = via === 2 ? 0.75 : 0.13;
    let when = 0;
    const on: [number, number][] = [];
    for (const m of code) {
      if (m === '/') when += unit * 2;
      else {
        const long = unit * (m === '.' ? 1 : 3);
        on.push([when, when + long]);
        when += long + unit;
      }
    }
    const c = context();
    // Each beep swells and fades more gently in quiet mode, but stays short enough to tell a dot from a dash.
    const edge = attack(0.008) > 0.01 ? 0.03 : 0.008;
    if (via === 0 && c) {
      const o = c.createOscillator();
      const g = c.createGain();
      o.frequency.value = 520;
      g.gain.value = 0;
      for (const [a, b] of on) {
        g.gain.setTargetAtTime(0.16, c.currentTime + a + 0.05, edge);
        g.gain.setTargetAtTime(0, c.currentTime + b + 0.05, edge);
      }
      o.connect(g).connect(bus('effects'));
      o.start();
      o.stop(c.currentTime + when + 0.3);
      o.onended = () => {
        if (osc.current === o) osc.current = null;
      };
      osc.current = o;
    }
    if (via === 1)
      navigator.vibrate?.(
        on.flatMap(([a, b], i) => [(b - a) * 1000, ((on[i + 1]?.[0] ?? b) - b) * 1000]).slice(0, -1),
      );
    const t0 = performance.now();
    const slow = via === 2 || prefersLessMotion() ? 0.55 : 0.05;
    const step = () => {
      const s = (performance.now() - t0) / 1000;
      // The lamp only fades. It never switches on or off at once.
      const v = Math.max(
        0,
        ...on.map(([a, b]) =>
          Math.min(1, Math.max(0, (s - a) / slow), Math.max(0, (b + slow * 0.6 - s) / slow)),
        ),
      );
      if (glow.current) glow.current.style.opacity = String(via === 2 ? v : 0);
      const bar = document.getElementById('b-buzz');
      if (bar) bar.style.width = `${v * 100}%`;
      if (s < when + 1) frame.current = requestAnimationFrame(step);
    };
    step();
  };
  const text = d.list[msg].text;
  const letters = text.replaceAll(' ', '').split('');
  const reset = (m = msg) => {
    halt();
    setMsg(m);
    setUp(0);
    setWrong(null);
    setShow(false);
    setAt(0);
    setTyped('');
    setMiss(false);
  };
  const locker = [...new Set([...letters, 'K', 'B', 'X'])].sort();
  const tap = (m: '.' | '-') => {
    const next = typed + m;
    const want = MORSE[letters[at]];
    send(m);
    if (!want.startsWith(next)) {
      setMiss(true);
      setTyped('');
      return;
    }
    setMiss(false);
    if (next === want) {
      setAt(at + 1);
      setTyped('');
      if (at + 1 === letters.length) {
        play('right');
        finish();
      }
    } else setTyped(next);
  };
  const pickers = (
    <>
      <Choice
        label={say(d.boat)}
        value={boat}
        options={d.boats.map((b, i) => ({ value: i, label: say(b) }))}
        set={(b) => {
          setBoat(b);
          reset();
        }}
      />
      <Choice
        label={say(d.msg)}
        value={msg}
        options={d.list.map((b, i) => ({ value: i, label: say(b.name) }))}
        set={reset}
      />
      <p>
        <small>
          <Say text={d.safe} />
        </small>
      </p>
    </>
  );
  const answer = (
    <Good>
      <b>
        <Say text={d.sent} />
      </b>
      <p>
        <Say text={d.boats[boat]} />: <Say text={d.reply[msg]} /> <ReadButton small text={d.reply[msg]} />
      </p>
      <Button icon="again" onClick={() => reset((msg + 1) % d.list.length)}>
        <Say text={d.msg} />
      </Button>
    </Good>
  );
  const ways = (
    <>
      <Choice
        label={say(d.via)}
        value={via}
        options={d.ways.map((b, i) => ({ value: i, label: say(b) }))}
        set={(v) => {
          halt();
          setVia(v);
        }}
      />
      <p>
        <small>
          <Say text={d.viaNote[via]} />
        </small>
      </p>
      {via === 2 && (
        <svg width="150" height="120" viewBox="0 0 150 120" role="img" aria-label={say(d.lamp)}>
          <rect width="150" height="120" rx="14" fill="#0b2431" />
          <path d="M60 108h30l-6 -22h-18z M44 24h62v60q-31 18 -62 0z" fill="#8a6a2a" />
          <circle cx="75" cy="55" r="24" fill="#4a3a18" />
          <circle ref={glow} cx="75" cy="55" r="24" fill="#ffe08a" style={{ opacity: 0 }} />
        </svg>
      )}
      {via === 1 && (
        <div
          style={{
            height: 22,
            border: '2px solid #0c2b38',
            borderRadius: 11,
            maxWidth: 260,
            overflow: 'hidden',
            background: '#fff',
          }}
        >
          <div id="b-buzz" style={{ height: '100%', width: 0, background: '#0b6078' }} />
        </div>
      )}
    </>
  );
  const word = letters.map((c) => MORSE[c]).join('/');
  return (
    <>
      <Choice
        label={say(d.tabs[tab])}
        value={tab}
        options={d.tabs.map((x, i) => ({ value: i, label: say(x) }))}
        set={(x) => {
          setTab(x);
          reset();
        }}
      />
      {tab === 0 && (
        <>
          <p>
            <Say text={d.chart} />
          </p>
          <ul className="b-cards" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(5.6rem, 1fr))' }}>
            {ABC.map((c) => (
              <li key={c}>
                <button
                  type="button"
                  aria-pressed={look === c}
                  aria-label={`${c}. ${say(d.looks[c])}`}
                  onClick={() => setLook(c)}
                >
                  <Flag c={c} />
                  <span>{c}</span>
                </button>
              </li>
            ))}
          </ul>
          <div aria-live="polite">
            {look && (
              <div className="note">
                <div className="row wrap">
                  <Flag c={look} size={150} />
                  <div>
                    <h3>{look}</h3>
                    <p>
                      <Say text={d.looks[look]} />
                    </p>
                    <p>
                      <Marks code={MORSE[look]} />{' '}
                      {MORSE[look]
                        .split('')
                        .map((m) => say(m === '.' ? d.dot : d.dash))
                        .join(', ')}
                    </p>
                    <p>
                      {d.meanings[look] ? (
                        <>
                          <Say text={d.alone} />: “<Say text={d.meanings[look]} />”
                        </>
                      ) : (
                        <Say text={d.only} />
                      )}
                    </p>
                    <Button icon="play" onClick={() => send(MORSE[look])}>
                      {look}
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </div>
          {ways}
          <Facts notes={d.facts} />
        </>
      )}
      {tab === 1 && (
        <>
          {pickers}
          <p>
            <Say text={d.flagHow} /> <ReadButton small text={d.flagHow} />
          </p>
          <div className="b-two">
            <div
              style={{
                background: 'linear-gradient(#cfeaf5,#8fc6d8)',
                borderRadius: 16,
                padding: '1rem',
                minHeight: 180,
                borderBottom: '26px solid #7a4e24',
              }}
            >
              <b>
                <Say text={d.hoist} />
              </b>
              <div
                style={{
                  borderLeft: '6px solid #6b4a26',
                  paddingLeft: 4,
                  display: 'grid',
                  gap: 3,
                  gridTemplateColumns: 'repeat(auto-fill, minmax(88px, 1fr))',
                }}
              >
                {letters.map((c, i) =>
                  i < up ? (
                    <span key={i}>
                      <Flag c={c} size={58} /> <b>{c}</b>
                    </span>
                  ) : (
                    <span
                      key={i}
                      style={{
                        border: '2px dashed #0c2b38',
                        width: 58,
                        height: 44,
                        display: 'grid',
                        placeItems: 'center',
                        fontWeight: 800,
                        background: i === up ? '#fff' : 'transparent',
                      }}
                    >
                      {c}
                    </span>
                  ),
                )}
              </div>
            </div>
            <div aria-live="polite">
              {up < letters.length ? (
                <>
                  <p className="lead">
                    <Say text={d.next} /> <b>{letters[up]}</b>
                  </p>
                  {wrong && (
                    <p className="note">
                      <Say text={d.wrongFlag} /> <b>{wrong}</b>.
                    </p>
                  )}
                  {show ? (
                    <p className="note">
                      <Flag c={letters[up]} /> <Say text={d.looks[letters[up]]} />
                    </p>
                  ) : (
                    <Button onClick={() => setShow(true)}>
                      <Say text={d.show} />
                    </Button>
                  )}
                </>
              ) : (
                answer
              )}
            </div>
          </div>
          <h3>
            <Say text={d.locker} />
          </h3>
          <ul className="b-cards" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(6rem, 1fr))' }}>
            {locker.map((c) => (
              <li key={c}>
                <button
                  type="button"
                  aria-label={say(d.looks[c])}
                  disabled={up >= letters.length}
                  onClick={() => {
                    if (c !== letters[up]) {
                      setWrong(c);
                      play('hint');
                      return;
                    }
                    setUp(up + 1);
                    setWrong(null);
                    setShow(false);
                    play(up + 1 === letters.length ? 'right' : 'tap');
                    if (up + 1 === letters.length) finish();
                  }}
                >
                  <Flag c={c} size={76} />
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {tab === 2 && (
        <>
          {pickers}
          {ways}
          <Button icon="play" onClick={() => send(word)}>
            <Say text={d.playIt} />
          </Button>
          <p>
            <Say text={d.morseHow} /> <ReadButton small text={d.morseHow} />
          </p>
          <ol className="b-list">
            {letters.map((c, i) => (
              <li
                key={i}
                style={{
                  padding: '.3rem .5rem',
                  borderRadius: 10,
                  border: i === at ? '3px solid #0b6078' : '1px solid #7d8f96',
                  background: i < at ? '#dff3e4' : '#fff',
                }}
              >
                <b>{c}</b> <Marks code={MORSE[c]} done={i < at ? 9 : i === at ? typed.length : 0} />{' '}
                {i < at && '✓'}
              </li>
            ))}
          </ol>
          <div aria-live="polite">
            {at < letters.length ? (
              <>
                <p className="lead">
                  <Say text={d.next} /> <b>{letters[at]}</b>:{' '}
                  {MORSE[letters[at]]
                    .split('')
                    .map((m) => say(m === '.' ? d.dot : d.dash))
                    .join(', ')}
                </p>
                {miss && (
                  <p className="note">
                    <Say text={d.wrongMorse} />
                  </p>
                )}
              </>
            ) : (
              answer
            )}
          </div>
          {at < letters.length && (
            <div className="row wrap">
              <Button kind="main" onClick={() => tap('.')}>
                ● <Say text={d.dot} />
              </Button>
              <Button kind="main" onClick={() => tap('-')}>
                ▬ <Say text={d.dash} />
              </Button>
              <Button disabled={!typed} onClick={() => setTyped(typed.slice(0, -1))}>
                <Say text={d.undo} />
              </Button>
            </div>
          )}
        </>
      )}
    </>
  );
}
