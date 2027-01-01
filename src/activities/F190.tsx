import { useMemo, useState } from 'react';
import {
  Button,
  Fact,
  Icon,
  Printable,
  Say,
  Source,
  thumb,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { Tiles, fill, words, type Ui } from './D-shared';
import { FOLDS, type Frame, type P } from './D-folds';

interface Craft {
  id: string;
  name: Text;
  source: string;
  help: Text;
  square?: boolean;
  needs: Text[];
  steps: Text[];
  why?: Note;
}
interface Data {
  ui: Ui;
  crafts: Craft[];
}
const COLOUR: Record<string, string> = {
  whale: '#7fb6d9',
  penguin: '#55636c',
  boat: '#f0b64a',
  snapper: '#ef8a4a',
  popup: '#f2a07a',
};

export default function F190({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [id, setId] = useState('whale');
  const [at, setAt] = useState(0);
  const c = d.crafts.find((x) => x.id === id) ?? d.crafts[0];
  const frames = useMemo(() => FOLDS[c.id]?.() ?? null, [c]);
  const name = fill(c.name);
  const colour = COLOUR[c.id];
  return (
    <div>
      <Tiles
        label={w('pick')}
        value={id}
        set={(v) => {
          setId(v);
          setAt(0);
        }}
        options={d.crafts.map((x) => ({
          value: x.id,
          label: fill(x.name),
          art: <Last id={x.id} />,
        }))}
      />
      {frames && (
        <section aria-label={w('look')}>
          <h3>{w('look')}</h3>
          <div style={{ maxWidth: 460 }}>
            <Diagram frame={frames[at]} colour={colour} label={fill(c.steps[at])} />
            <p style={{ minHeight: '4.5em' }} aria-live="polite">
              <b>{w('of', { n: at + 1, all: c.steps.length })}</b> <Say text={c.steps[at]} />
            </p>
            <div className="row wrap">
              <Button disabled={at === 0} onClick={() => setAt(at - 1)}>
                {w('before')}
              </Button>
              <Button kind="main" disabled={at === c.steps.length - 1} onClick={() => setAt(at + 1)}>
                {w('after')}
              </Button>
              {at === c.steps.length - 1 && <b>{w('done')}</b>}
            </div>
          </div>
        </section>
      )}
      <Printable name={w('sheet', { name })} onPrint={finish}>
        <h3 style={{ marginTop: 0 }}>{name}</h3>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,14rem),1fr))',
            gap: '0 1.5rem',
          }}
        >
          <div>
            <h4>{w('need')}</h4>
            <ul>
              {c.needs.map((n, i) => (
                <li key={i}>
                  <Say text={n} />
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4>{w('help')}</h4>
            <p>
              <Icon name="hand" size={18} /> <Say text={c.help} />
            </p>
            {c.square && <p>{w('square')}</p>}
          </div>
        </div>
        <h4>{w('steps')}</h4>
        <ol
          style={{
            listStyle: 'none',
            padding: 0,
            display: 'grid',
            gridTemplateColumns: frames ? 'repeat(auto-fill,minmax(min(100%,50mm),1fr))' : '1fr',
            gap: '3mm 5mm',
          }}
        >
          {c.steps.map((s, i) => (
            <li key={i} style={{ breakInside: 'avoid' }}>
              {frames && <Diagram frame={frames[i]} colour={colour} label="" />}
              <b>{i + 1}.</b> <Say text={s} />
            </li>
          ))}
        </ol>
        {c.id === 'popup' && (
          <div style={{ breakInside: 'avoid' }}>
            <h4>{w('cutOut')}</h4>
            <img src={thumb('clownfish')} alt="" style={{ width: '70mm', border: '1px dashed #66757c' }} />
          </div>
        )}
        {c.id === 'spinner' && <Spinner title={w('cutOut')} />}
        {c.id === 'flip' && <Flip title={w('cutOut')} />}
      </Printable>
      {c.why ? <Fact note={c.why} /> : <Source id={c.source} />}
    </div>
  );
}
const Last = ({ id }: { id: string }) => {
  const f = useMemo(() => FOLDS[id]?.(), [id]);
  if (f)
    return (
      <span style={{ width: 118 }}>
        <Diagram frame={f[f.length - 1]} colour={COLOUR[id]} label="" plain />
      </span>
    );
  return (
    <svg viewBox="-50 -40 100 80" width="118" aria-hidden="true">
      {id === 'spinner' ? (
        <>
          <Bowl />
          <g transform="scale(.6) translate(0 8)">
            <Fishy />
          </g>
        </>
      ) : (
        <>
          <path d="M-34 -24L30 -30V22L-34 28Z" fill="#fff" stroke="#062a38" strokeWidth="2" />
          <path d="M-30 -20L34 -26V26L-30 32Z" fill="#d9eef4" stroke="#062a38" strokeWidth="2" />
          <g transform="translate(4 4) scale(.8)">
            <Turtle phase={0.4} />
          </g>
        </>
      )}
    </svg>
  );
};
function Diagram({
  frame: f,
  colour,
  label,
  plain,
}: {
  frame: Frame;
  colour: string;
  label: string;
  plain?: boolean;
}) {
  const line = ([a, b]: [P, P]) => `M${a.join(' ')}L${b.join(' ')}`;
  return (
    <svg
      viewBox="-90 -78 180 156"
      role={label ? 'img' : undefined}
      aria-label={label || undefined}
      aria-hidden={label ? undefined : true}
      style={{ width: '100%', display: 'block', background: plain ? 'none' : '#eaf4f7', borderRadius: 12 }}
      strokeLinejoin="round"
      strokeLinecap="round"
      fill="none"
    >
      {f.layers.map((l, i) => (
        <polygon
          key={i}
          points={l.pts.map((p) => p.join(',')).join(' ')}
          fill={l.col ? colour : '#fff'}
          stroke="#062a38"
          strokeWidth="1.6"
        />
      ))}
      {f.creases?.map((c, i) => (
        <path key={i} d={line(c)} stroke="#66757c" strokeWidth="0.8" />
      ))}
      {f.extra?.map((e, i) => (
        <path
          key={i}
          d={e.d}
          fill={e.fill === 'c' ? colour : (e.fill ?? 'none')}
          stroke="#062a38"
          strokeWidth={e.width ?? 1.6}
        />
      ))}
      {f.eye && (
        <>
          <circle cx={f.eye[0]} cy={f.eye[1]} r="4" fill="#fff" stroke="#062a38" />
          <circle cx={f.eye[0]} cy={f.eye[1]} r="2" fill="#062a38" />
        </>
      )}
      {!plain &&
        f.lines?.map((c, i) => (
          <path key={i} d={line(c)} stroke="#b63d20" strokeWidth="2.2" strokeDasharray="6 4.5" />
        ))}
      {!plain && f.arrows?.map(([a, b], i) => <Arrow key={i} a={a} b={b} />)}
      {f.turn && !plain && (
        <g transform="translate(66 -58)" stroke="#b63d20" strokeWidth="3">
          <path d="M-14 4C-14 -12 10 -14 13 0" />
          <path d="M6 -3L13 2L18 -6" />
        </g>
      )}
    </svg>
  );
}
function Arrow({ a, b }: { a: P; b: P }) {
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
  const l = Math.hypot(dx, dy);
  const m: P = [(a[0] + b[0]) / 2 - (dy / l) * l * 0.22, (a[1] + b[1]) / 2 + (dx / l) * l * 0.22];
  const t = Math.atan2(b[1] - m[1], b[0] - m[0]);
  const head = [2.6, -2.6].map((k) => `${b[0] + Math.cos(t + k) * 9} ${b[1] + Math.sin(t + k) * 9}`);
  return (
    <g stroke="#0a4d61" strokeWidth="2.6">
      <path d={`M${a.join(' ')}Q${m.join(' ')} ${b.join(' ')}`} />
      <path d={`M${head[0]}L${b.join(' ')}L${head[1]}`} />
    </g>
  );
}
const Bowl = () => (
  <g stroke="#062a38" strokeWidth="1.6" fill="none" strokeLinejoin="round">
    <path d="M-24 -26H24Q23 -20 20 -18C44 -4 34 32 0 32S-44 -4 -20 -18Q-23 -20 -24 -26Z" fill="#e4f5fa" />
    <path d="M-29 -8Q-15 -3 0 -8T29 -8" />
    <path d="M-24 24Q0 16 24 24Q14 32 0 32T-24 24Z" fill="#e9d5a0" />
    <path d="M18 24q-8 -10 0 -18q7 -7 1 -13M-20 24q6 -8 0 -15" stroke="#2f7d4a" strokeWidth="3" />
  </g>
);
const Fishy = () => (
  <g stroke="#062a38" strokeWidth="1.8" strokeLinejoin="round">
    <path d="M-22 0Q-6 -20 12 -3L26 -14V14L12 3Q-6 20 -22 0Z" fill="#ef7d22" />
    <path d="M-7 -11Q-2 0 -7 11H-1Q4 0 -1 -11ZM8 -7Q10 0 8 7L12 4V-4Z" fill="#fff" />
    <circle cx="-13" cy="-3" r="2" fill="#062a38" />
  </g>
);
/** Two joined circles. The lower picture is upright here, and is the right way up when the finished toy spins. */
const Spinner = ({ title }: { title: string }) => (
  <div style={{ breakInside: 'avoid' }}>
    <h4>{title}</h4>
    <svg viewBox="-45 -45 90 176" style={{ width: '88mm', maxWidth: '100%' }} aria-hidden="true">
      {[0, 86].map((y, i) => (
        <g key={y} transform={`translate(0 ${y})`}>
          <circle r="43" fill="#fff" stroke="#062a38" strokeWidth="0.9" />
          {i ? <Fishy /> : <Bowl />}
          <circle cx="-38.5" r="1.4" fill="#062a38" />
          <circle cx="38.5" r="1.4" fill="#062a38" />
        </g>
      ))}
      <path d="M-14 43H14" stroke="#fff" strokeWidth="1.6" />
      <path d="M-14 43H14" stroke="#062a38" strokeWidth="0.9" strokeDasharray="1.5 2" />
    </svg>
  </div>
);
/** One moment of a turtle's stroke. The phase runs from 0 to 1. */
const Turtle = ({ phase }: { phase: number }) => {
  const s = Math.sin(phase * Math.PI * 2);
  const c = Math.cos(phase * Math.PI * 2);
  return (
    <g stroke="#062a38" strokeWidth="1.5" strokeLinejoin="round" transform={`translate(0 ${s * 2.5})`}>
      <g transform={`rotate(${s * 34} -8 2)`}>
        <path d="M-12 2Q-10 22 6 27Q6 12 -2 2Z" fill="#8a8a52" transform={`scale(1 ${1 - (c + 1) * 0.12})`} />
      </g>
      <path d="M14 3Q26 6 28 13Q17 12 11 6Z" fill="#8a8a52" transform={`rotate(${-s * 18} 14 3)`} />
      <path d="M-19 0Q-32 -8 -36 -1Q-34 6 -19 4Z" fill="#8a8a52" />
      <circle cx="-31" cy="-2" r="1.2" fill="#062a38" />
      <path d="M-22 4Q-14 -17 4 -15Q20 -12 24 5Q0 11 -22 4Z" fill="#9a7a3e" />
      <path d="M-8 -12L-5 7M6 -14L8 7M-17 -3L20 -4" fill="none" />
    </g>
  );
};
const Flip = ({ title }: { title: string }) => (
  <div className="break">
    <h4>{title}</h4>
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr' }}>
      {Array.from({ length: 12 }, (_, i) => (
        <svg
          key={i}
          viewBox="0 0 90 34"
          aria-hidden="true"
          style={{ width: '100%', display: 'block', border: '1px dashed #66757c', breakInside: 'avoid' }}
        >
          <text x="3" y="8" fontSize="6" fontWeight="700" fill="#062a38">
            {i + 1}
          </text>
          <path d="M16 0V34" stroke="#c9c2ad" strokeWidth="0.6" />
          <path
            d={`M16 5${Array.from({ length: 7 }, (__, k) => `q5.3 ${(k + i) % 2 ? 2 : -2} 10.6 0`).join('')}`}
            fill="none"
            stroke="#2f86ab"
            strokeWidth="1"
          />
          <path d="M16 31q20 -4 40 0t34 -1V34H16Z" fill="#e9d5a0" />
          <g transform={`translate(${74 - i * 3.4} 17) scale(.5)`}>
            <Turtle phase={i / 6} />
          </g>
        </svg>
      ))}
    </div>
  </div>
);
