import { useState } from 'react';
import { play } from '../audio/sound';
import { creature, say, site, t } from '../content';
import { Choice, Button, Good, Pic, ReadButton, Say, Source, type ActivityProps, type Text } from './kit';
import './b.css';

interface Change {
  more: string[];
  less: string[];
  why: Text;
  source: string;
}
interface Web {
  site: string;
  at: Record<string, [number, number]>;
  links: { eater: string; food: string; why: Text; source: string }[];
  gone: Record<string, Change>;
}
type Words = Record<
  | 'how'
  | 'choose'
  | 'now'
  | 'left'
  | 'same'
  | 'plant'
  | 'back'
  | 'wrong'
  | 'show'
  | 'done'
  | 'remove'
  | 'putBack'
  | 'more'
  | 'less'
  | 'gone'
  | 'real'
  | 'picture'
  | 'eats',
  Text
>;
type Data = Words & { names: Record<string, Text>; webs: Web[] };

/** Food that has no Creature page of its own. */
function Food({ id }: { id: string }) {
  const s = { fill: 'none', strokeLinecap: 'round' as const };
  return (
    <svg viewBox="0 0 60 40" width="58" height="38" aria-hidden="true">
      {id === 'kelp' &&
        [12, 28, 44].map((x) => (
          <path
            key={x}
            {...s}
            stroke="#5d6b1e"
            strokeWidth="4"
            d={`M${x} 39 q-8 -9 0 -18 q8 -9 0 -18 M${x} 28 l9 -5 M${x + 1} 16 l-10 -5`}
          />
        ))}
      {id === 'crabs' && (
        <g stroke="#7d2f16" strokeWidth="3" {...s}>
          <path d="M14 24 l-9 6 M15 20 l-11 0 M46 24 l9 6 M45 20 l11 0 M18 14 l-8 -8 M42 14 l8 -8" />
          <ellipse cx="30" cy="22" rx="16" ry="11" fill="#d0632f" />
          <circle cx="25" cy="17" r="1.6" fill="#200" stroke="none" />
          <circle cx="35" cy="17" r="1.6" fill="#200" stroke="none" />
        </g>
      )}
      {id === 'clams' &&
        [14, 36].map((x, i) => (
          <path
            key={x}
            d={`M${x - 9} ${26 - i * 6} q13 -22 26 0 q-13 12 -26 0z M${x + 4} ${15 - i * 6} v13 M${x - 2} ${19 - i * 6} l3 9 M${x + 10} ${19 - i * 6} l-3 9`}
            fill="#e9d6b4"
            stroke="#7b5c36"
            strokeWidth="1.6"
          />
        ))}
      {(id === 'phyto' || id === 'plankton') &&
        [
          [10, 12],
          [25, 26],
          [40, 10],
          [50, 28],
          [14, 32],
          [33, 15],
        ].map(([x, y], i) => (
          <g
            key={x}
            stroke={id === 'phyto' ? '#2c6b2a' : '#8a4a1d'}
            strokeWidth="1.6"
            fill={id === 'phyto' ? '#8fca5e' : '#f0b27a'}
          >
            {i % 2 ? <ellipse cx={x} cy={y} rx="7" ry="3.6" /> : <circle cx={x} cy={y} r="4.6" />}
            {id === 'plankton' && <path fill="none" d={`M${x + 4} ${y - 2} l7 -5 M${x + 4} ${y + 2} l7 4`} />}
          </g>
        ))}
    </svg>
  );
}

export default function F32({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [w, setW] = useState(0);
  return (
    <>
      <Choice
        label={say(d.choose)}
        value={w}
        options={d.webs.map((x, i) => ({ value: i, label: site(x.site).name }))}
        set={setW}
      />
      <Puzzle key={w} d={d} web={d.webs[w]} finish={finish} />
    </>
  );
}
function Puzzle({ d, web, finish }: { d: Data; web: Web; finish: () => void }) {
  const [found, setFound] = useState<string[]>([]);
  const [eater, setEater] = useState<string | null>(null);
  const [msg, setMsg] = useState<{ text: Text; good?: boolean; source?: string }>({ text: d.how });
  const [out, setOut] = useState<string | null>(null);
  const done = found.length === web.links.length;
  const name = (id: string) => (d.names[id] ? say(d.names[id]) : creature(id).name);
  const key = (l: { eater: string; food: string }) => `${l.eater}>${l.food}`;
  const change = out ? web.gone[out] : null;
  const add = (l: Web['links'][number]) => {
    const now = [...found, key(l)];
    setFound(now);
    setEater(null);
    setMsg({ text: l.why, good: true, source: l.source });
    play('right');
  };
  const press = (id: string) => {
    if (done) {
      const next = out === id ? null : id;
      setOut(next);
      if (next) finish();
      return;
    }
    if (!eater) {
      if (!web.links.some((l) => l.eater === id)) return setMsg({ text: d.plant });
      setEater(id);
      return setMsg({ text: d.now });
    }
    if (eater === id) {
      setEater(null);
      return setMsg({ text: d.same });
    }
    const l = web.links.find((x) => x.eater === eater && x.food === id);
    if (l) {
      if (!found.includes(key(l))) return add(l);
      setEater(null);
      return setMsg({ text: l.why, good: true, source: l.source });
    }
    play('hint');
    setMsg({ text: web.links.some((x) => x.eater === id && x.food === eater) ? d.back : d.wrong });
    setEater(null);
  };
  return (
    <>
      <div aria-live="polite">
        <div className={`note ${msg.good ? 'good' : ''}`}>
          {eater && <b>{name(eater)}: </b>}
          <Say text={msg.text} /> <ReadButton small text={msg.text} />{' '}
          {msg.source && <Source id={msg.source} />}
        </div>
        {done && !change && (
          <p className="lead">
            <Say text={d.done} /> <ReadButton small text={d.done} />
          </p>
        )}
        {change && out && (
          <Good>
            <b>
              {name(out)}: <Say text={d.gone} />.
            </b>{' '}
            <Say text={change.why} /> <ReadButton small text={change.why} /> <Source id={change.source} />
          </Good>
        )}
      </div>
      <section className="b-web" aria-label={say(d.picture)}>
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {web.links
            .filter((l) => found.includes(key(l)))
            .map((l) => {
              const [x1, y1] = web.at[l.food];
              const [x2, y2] = web.at[l.eater];
              const off = out === l.food || out === l.eater;
              const mx = x1 + (x2 - x1) * 0.56;
              const my = y1 + (y2 - y1) * 0.56;
              const a = Math.atan2(y2 - y1, x2 - x1);
              const p = (r: number) => `${mx + 2.6 * Math.cos(a + r)},${my + 2.6 * Math.sin(a + r)}`;
              return (
                <g key={key(l)} stroke="#0c2b38" opacity={off ? 0.3 : 1}>
                  <line
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    strokeWidth="3"
                    strokeDasharray={off ? '6 6' : undefined}
                    vectorEffect="non-scaling-stroke"
                  />
                  <polygon points={`${p(0)} ${p(2.4)} ${p(-2.4)}`} fill="#0c2b38" stroke="none" />
                </g>
              );
            })}
        </svg>
        {Object.entries(web.at).map(([id, [x, y]]) => {
          const note =
            out === id
              ? d.gone
              : change?.more.includes(id)
                ? d.more
                : change?.less.includes(id)
                  ? d.less
                  : null;
          return (
            <button
              key={id}
              type="button"
              className={out === id ? 'gone' : ''}
              style={{ left: `${x}%`, top: `${y}%` }}
              aria-pressed={done ? out === id : eater === id}
              aria-label={`${done ? `${say(out === id ? d.putBack : d.remove)}: ` : ''}${name(id)}${note ? `, ${say(note)}` : ''}`}
              onClick={() => press(id)}
            >
              {d.names[id] ? <Food id={id} /> : <Pic id={id} size={84} alt="" />}
              {name(id)}
              {note && (
                <em>
                  {note === d.more ? '▲ ' : note === d.less ? '▼ ' : ''}
                  <Say text={note} />
                </em>
              )}
            </button>
          );
        })}
      </section>
      <div className="row wrap">
        {!done && (
          <>
            <span>
              <Say text={d.left} />: <b>{web.links.length - found.length}</b>
            </span>
            <Button icon="star" onClick={() => add(web.links.find((l) => !found.includes(key(l)))!)}>
              <Say text={d.show} />
            </Button>
          </>
        )}
        {done && (
          <Button
            icon="again"
            onClick={() => {
              setFound([]);
              setOut(null);
              setMsg({ text: d.how });
            }}
          >
            {t('startAgain')}
          </Button>
        )}
      </div>
      {found.length > 0 && (
        <ul>
          {web.links
            .filter((l) => found.includes(key(l)))
            .map((l) => (
              <li key={key(l)}>
                {name(l.eater)} <Say text={d.eats} /> {name(l.food)}
              </li>
            ))}
        </ul>
      )}
      {done && (
        <p>
          <small>
            <Say text={d.real} />
          </small>
        </p>
      )}
    </>
  );
}
