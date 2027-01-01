import { useState } from 'react';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { useProfile } from '../game/store';
import {
  Button,
  Facts,
  Good,
  Icon,
  ReadButton,
  Say,
  Source,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { fill, words, type Ui } from './D-shared';

interface Step {
  id: string;
  l: string;
  name: Text;
  does: Text;
  ask: Text;
  options: { text: Text; right?: boolean; say: Text }[];
  source: string;
}
interface Data {
  ui: Ui;
  notes: Note[];
  steps: Step[];
}
export default function F53({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const before = useProfile()?.activities.includes('F53');
  const [at, setAt] = useState(0);
  const [done, setDone] = useState<string[]>([]);
  const [tried, setTried] = useState<number[]>([]);
  const [skip, setSkip] = useState(false);
  const s = d.steps[at];
  const go = (i: number) => {
    setAt(i);
    setTried([]);
  };
  if (skip)
    return (
      <Good>
        <p>{w('skipped')}</p>
        <Button
          icon="again"
          onClick={() => {
            setSkip(false);
            setDone([]);
            go(0);
          }}
        >
          {w('again')}
        </Button>
      </Good>
    );
  const ok = done.includes(s.id);
  const last = tried[tried.length - 1];
  return (
    <div>
      {before && (
        <Button kind="quiet" onClick={() => setSkip(true)}>
          {w('skip')}
        </Button>
      )}
      <p>
        {w('begin')} {w('order')}
      </p>
      <div className="grid">
        <Diver
          now={s.id}
          fixed={ok}
          label={w('picture', { name: fill(s.name) })}
          pick={(id) => go(d.steps.findIndex((x) => x.id === id))}
        />
        <div>
          <ol className="row wrap" style={{ listStyle: 'none', padding: 0 }}>
            {d.steps.map((x, i) => (
              <li key={x.id}>
                <button
                  type="button"
                  className={`btn ${i === at ? 'main' : ''}`}
                  aria-current={i === at ? 'step' : undefined}
                  aria-label={`${w('letter', { l: x.l, name: fill(x.name) })}${done.includes(x.id) ? `. ${w('done')}` : ''}`}
                  onClick={() => go(i)}
                >
                  {x.l} {done.includes(x.id) && <Icon name="tick" size={18} />}
                </button>
              </li>
            ))}
          </ol>
          <h3 style={{ marginTop: 0 }}>
            <Say text={s.name} />
          </h3>
          <p>
            <Say text={s.does} /> <ReadButton small text={s.does} />
          </p>
          <p className="lead">
            <Say text={s.ask} /> <ReadButton small text={[s.ask, ...s.options.map((o) => o.text)]} />
          </p>
          <ul className="options">
            {s.options.map((o, i) => (
              <li key={i}>
                <button
                  type="button"
                  className={ok && o.right ? 'right' : ''}
                  disabled={(ok && !o.right) || tried.includes(i)}
                  onClick={() => {
                    if (ok) return;
                    setTried((x) => [...x, i]);
                    captain(o.say, true);
                    if (!o.right) return play('hint');
                    play('right');
                    const now = [...done, s.id];
                    setDone(now);
                    if (now.length === d.steps.length) finish();
                  }}
                >
                  <Say text={o.text} /> {ok && o.right && <Icon name="tick" />}
                </button>
              </li>
            ))}
          </ul>
          <div aria-live="polite">
            {last !== undefined && (
              <div className={`note ${s.options[last].right ? 'good' : ''}`}>
                <Say text={s.options[last].say} /> <ReadButton small text={s.options[last].say} />
                <br />
                <Source id={s.source} />
              </div>
            )}
          </div>
          {ok && at + 1 < d.steps.length && (
            <Button kind="main" onClick={() => go(at + 1)}>
              {w('check', { name: fill(d.steps[at + 1].name) })}
            </Button>
          )}
        </div>
      </div>
      {done.length === d.steps.length && <Good>{w('all')}</Good>}
      <Facts notes={d.notes} />
      <p>
        <small>{w('real')}</small>
      </p>
    </div>
  );
}
/** A diver whose kit has something to put right until each piece has been checked. */
function Diver({
  now,
  fixed,
  label,
  pick,
}: {
  now: string;
  fixed: boolean;
  label: string;
  pick: (id: string) => void;
}) {
  const on = (id: string) => ({
    onClick: () => pick(id),
    style: { cursor: 'pointer' },
    stroke: now === id ? '#f2b632' : '#062a38',
    strokeWidth: now === id ? 6 : 3,
  });
  const loose = (id: string) => now === id && !fixed;
  return (
    <svg
      viewBox="0 0 320 430"
      role="img"
      aria-label={label}
      style={{
        width: '100%',
        maxHeight: 520,
        borderRadius: 16,
        background: 'linear-gradient(#bfe6ef,#6fbccf)',
      }}
    >
      <defs>
        <linearGradient id="d-suit" x1="0" x2="1">
          <stop offset="0" stopColor="#33505d" />
          <stop offset=".5" stopColor="#1c3541" />
          <stop offset="1" stopColor="#0e222b" />
        </linearGradient>
        <linearGradient id="d-tank" x1="0" x2="1">
          <stop offset="0" stopColor="#ffd97a" />
          <stop offset="1" stopColor="#d08b16" />
        </linearGradient>
      </defs>
      <g strokeLinejoin="round" strokeLinecap="round">
        <g {...on('air')}>
          <rect x="196" y="104" width="44" height="150" rx="20" fill="url(#d-tank)" />
          <rect x="208" y="88" width="20" height="18" rx="4" fill="#9aa9ae" />
          <circle cx={now === 'air' && !fixed ? 236 : 218} cy="86" r="9" fill="#394c54" />
        </g>
        <path
          d="M112 118q48-22 96 0l22 86q4 16-10 18t-18-12l-12-42v92l4 116q0 14-14 14h-8q-12 0-13-13l-9-92-9 92q-1 13-13 13h-8q-14 0-14-14l4-116v-92l-12 42q-4 14-18 12t-10-18z"
          fill="url(#d-suit)"
          stroke="#062a38"
          strokeWidth="3"
        />
        <g {...on('bcd')}>
          <path
            d={
              loose('bcd')
                ? 'M118 128q14-12 26-10l8 106q-28 8-36-4zM202 128q-14-12-26-10l-8 106q28 8 36-4z'
                : 'M112 128q18-16 32-12l10 112q-38 12-46-8zM208 128q-18-16-32-12l-10 112q38 12 46-8z'
            }
            fill="#1a7c97"
          />
          <path d="M192 132q22 20 6 62" fill="none" stroke="#0c2b38" strokeWidth="7" />
          <rect x="190" y="190" width="16" height="22" rx="5" fill="#c7452b" />
        </g>
        <g {...on('releases')}>
          <path
            d={loose('releases') ? 'M138 158l12 8M182 158l-10-6' : 'M138 158h44'}
            fill="none"
            stroke={now === 'releases' ? '#f2b632' : '#0c2b38'}
            strokeWidth="9"
          />
          <rect x="150" y={loose('releases') ? 164 : 149} width="20" height="18" rx="4" fill="#e9eef0" />
        </g>
        <g {...on('weights')}>
          <path
            d={loose('weights') ? 'M116 238q40 34 90-4' : 'M116 236q44 14 88 0'}
            fill="none"
            stroke="#26343a"
            strokeWidth="13"
          />
          {[128, 178].map((x) => (
            <rect
              key={x}
              x={x}
              y={loose('weights') ? 240 : 230}
              width="20"
              height="22"
              rx="4"
              fill="#8d9aa0"
            />
          ))}
          <rect x="153" y={loose('weights') ? 250 : 233} width="16" height="16" rx="3" fill="#e9eef0" />
        </g>
        <circle cx="160" cy="70" r="40" fill="#1c3541" stroke="#062a38" strokeWidth="3" />
        <ellipse cx="160" cy="74" rx="28" ry="30" fill="#c98d63" />
        <rect x="131" y="54" width="58" height="29" rx="12" fill="#bfeaf5" stroke="#16323e" strokeWidth="6" />
        <circle cx="148" cy="68" r="3.5" fill="#062a38" />
        <circle cx="172" cy="68" r="3.5" fill="#062a38" />
        <path d="M151 94q9 7 18 0" fill="none" stroke="#5e3420" strokeWidth="3" />
        <path
          d="M178 98q44 6 42-14"
          fill="none"
          stroke="#16242a"
          strokeWidth="6"
          onClick={() => pick('air')}
        />
        <rect x="162" y="90" width="22" height="16" rx="7" fill="#394c54" />
        <path d="M116 180q-28 30-6 60" fill="none" stroke="#16242a" strokeWidth="5" />
        <circle cx="112" cy="246" r="15" fill="#fff" stroke="#16242a" strokeWidth="4" />
        <path d={loose('air') ? 'M112 246l-9-5' : 'M112 246l8-8'} stroke="#c7452b" strokeWidth="3.5" />
        <g {...on('final')}>
          <path d="M118 366h34l12 44h-58z" fill="#f2b632" />
          {loose('final') ? (
            <path d="M172 372h30v12h-30z" fill="#1c3541" />
          ) : (
            <path d="M168 366h34l12 44h-58z" fill="#f2b632" />
          )}
        </g>
      </g>
    </svg>
  );
}
