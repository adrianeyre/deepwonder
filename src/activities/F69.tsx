import { useState } from 'react';
import { z } from 'zod';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { creature, say, site, t } from '../content';
import { Cards, type Card } from './b-shared';
import {
  Button,
  Choice,
  Good,
  Pic,
  ReadButton,
  Say,
  Source,
  useMade,
  type ActivityProps,
  type Text,
} from './kit';

interface Pair {
  id: string;
  site: string;
  a: string;
  b: string;
  hint: Text;
  why: Text;
  ga: Text;
  gb: Text;
  maybe?: boolean;
  source: string;
}
interface Data {
  how: Text;
  sites: Text;
  no: Text;
  log: Text;
  empty: Text;
  gets: Text;
  both: Text;
  maybe: Text;
  done: Text;
  hint: Text;
  names: Record<string, Text>;
  pairs: Pair[];
  extra: Record<string, string[]>;
}
/** Partners that have no Creature page, but have a model. */
const PICTURES: Record<string, string> = {
  anemone: 'host-anemone',
  wrasse: 'cleaner-wrasse',
  goby: 'shrimp-goby',
  pistol: 'snapping-shrimp',
  remora: 'remora',
  hermit: 'hermit-crab',
};
/** Partners that are too small to see, and an anemone that lives on a shell. */
function Friend({ id, size = 110 }: { id: string; size?: number }) {
  return (
    <svg viewBox="0 0 120 90" width={size} height={size * 0.75} aria-hidden="true">
      {id === 'cloak' && (
        <>
          {Array.from({ length: 15 }, (_, i) => {
            const x = 18 + i * 6;
            const lean = (i - 7) * 4;
            return (
              <path
                key={i}
                d={`M${60 + (i - 7) * 4} 62 Q${x} 40 ${x + lean * 0.5} ${16 + Math.abs(i - 7) * 2.6}`}
                stroke={i % 2 ? '#e48fae' : '#c9668c'}
                strokeWidth="5"
                strokeLinecap="round"
                fill="none"
              />
            );
          })}
          <path d="M34 58 h52 l-6 28 h-40z" fill="#b98d5a" />
          <path d="M44 60 v24 M54 60 v26 M66 60 v26 M76 60 v24" stroke="#7a5630" strokeWidth="3" />
        </>
      )}
      {(id === 'algae' || id === 'bacteria') && (
        <>
          <circle cx="60" cy="45" r="41" fill="#e9f7fa" stroke="#0c2b38" strokeWidth="3" />
          {[
            [40, 32],
            [66, 26],
            [82, 44],
            [52, 52],
            [72, 64],
            [38, 62],
            [58, 74],
          ].map(([x, y], i) =>
            id === 'algae' ? (
              <g key={x}>
                <circle cx={x} cy={y} r="8" fill="#c89a2c" stroke="#6b4d0c" />
                <circle cx={x + 2} cy={y - 2} r="3" fill="#7d5a12" />
              </g>
            ) : (
              <rect
                key={x}
                x={x - 9}
                y={y - 4}
                width="18"
                height="8"
                rx="4"
                fill="#dc9ac0"
                stroke="#7a2f5c"
                transform={`rotate(${i * 40} ${x} ${y})`}
              />
            ),
          )}
        </>
      )}
    </svg>
  );
}
const FLOOR: Record<string, string> = {
  vents: 'linear-gradient(#0b1d2b,#22394a 70%,#4b3a34 72%)',
  mangrove: 'linear-gradient(#9ad0b0,#5c9c86 70%,#a98e5b 72%)',
  rockpools: 'linear-gradient(#bfe6ec,#6fb4c4 70%,#8d8371 72%)',
  seamount: 'linear-gradient(#4a9ec6,#0f4f76)',
  reef: 'linear-gradient(#8fdcea,#2f98b8 70%,#ead9a6 72%)',
};

export default function F69({ data, finish }: ActivityProps) {
  const d = data as Data;
  const sites = [...new Set(d.pairs.map((p) => p.site))];
  const [where, setWhere] = useState(sites[0]);
  const [first, setFirst] = useState<string | null>(null);
  const [now, setNow] = useState<Pair | null>(null);
  const [msg, setMsg] = useState<Text | null>(null);
  const [saved, save] = useMade('F69', z.array(z.string().max(20)).max(30), []);
  const found = d.pairs.filter((p) => saved.includes(p.id));
  const here = d.pairs.filter((p) => p.site === where);
  const name = (id: string) => (d.names[id] ? say(d.names[id]) : creature(id).name);
  const art = (id: string, size?: number) =>
    d.names[id] && !PICTURES[id] ? (
      <Friend id={id} size={size} />
    ) : (
      <Pic id={PICTURES[id] ?? id} size={size ?? 110} alt="" />
    );
  const cards: Card[] = [
    ...new Set([...here.map((p) => p.a), ...d.extra[where], ...here.map((p) => p.b).reverse()]),
  ].map((id) => ({ id, name: name(id), art: art(id) }));
  const pick = (id: string) => {
    setNow(null);
    if (!first) return setFirst(id);
    if (first === id) return setFirst(null);
    const p = here.find((x) => (x.a === first && x.b === id) || (x.b === first && x.a === id));
    setFirst(null);
    if (!p) {
      play('hint');
      return setMsg(d.no);
    }
    setMsg(null);
    setNow(p);
    play('right');
    captain(p.why, true);
    if (!saved.includes(p.id)) {
      const next = [...saved, p.id];
      save(next);
      if (next.length === d.pairs.length || next.length === 5) finish();
    }
  };
  const scene = (p: Pair) => (
    <div
      style={{
        background: FLOOR[p.site],
        borderRadius: 16,
        padding: '1rem',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'end',
        flexWrap: 'wrap',
      }}
    >
      {art(p.a, 190)}
      <span style={{ marginLeft: -24 }}>{art(p.b, 190)}</span>
    </div>
  );
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Choice
        label={say(d.sites)}
        value={where}
        options={sites.map((s) => ({
          value: s,
          label: `${site(s).name} (${found.filter((p) => p.site === s).length}/${d.pairs.filter((p) => p.site === s).length})`,
        }))}
        set={(s) => {
          setWhere(s);
          setFirst(null);
          setNow(null);
          setMsg(null);
        }}
      />
      <Cards list={cards} picked={first} onPick={pick} />
      <div aria-live="polite">
        {msg && (
          <p className="note">
            <Say text={msg} /> <ReadButton small text={msg} />
          </p>
        )}
        {now && (
          <Good>
            {scene(now)}
            <h3>
              {name(now.a)} + {name(now.b)}
            </h3>
            <p>
              <Say text={now.why} /> <ReadButton small text={now.why} />
            </p>
            <p>
              <b>
                <Say text={now.maybe ? d.maybe : d.both} />.
              </b>{' '}
              <Say text={d.gets} />:
            </p>
            <ul>
              <li>
                {name(now.a)}: <Say text={now.ga} />
              </li>
              <li>
                {name(now.b)}: <Say text={now.gb} />
              </li>
            </ul>
            <Source id={now.source} />
          </Good>
        )}
      </div>
      {here.some((p) => !saved.includes(p.id)) && (
        <Button icon="star" onClick={() => setMsg(here.find((p) => !saved.includes(p.id))!.hint)}>
          <Say text={d.hint} />
        </Button>
      )}
      <h3>
        <Say text={d.log} /> ({t('found', { n: found.length, all: d.pairs.length })})
      </h3>
      {found.length === 0 && (
        <p>
          <Say text={d.empty} />
        </p>
      )}
      {found.length === d.pairs.length && (
        <Good>
          <Say text={d.done} />
        </Good>
      )}
      {found.map((p) => (
        <details key={p.id}>
          <summary>
            {name(p.a)} + {name(p.b)} · {site(p.site).name}
          </summary>
          <p>
            <Say text={p.why} /> <ReadButton small text={p.why} /> <Source id={p.source} />
          </p>
        </details>
      ))}
    </>
  );
}
