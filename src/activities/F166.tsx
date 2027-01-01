import { useState } from 'react';
import { Cards, Chart, Line, type Note, type Place, type Text } from './c-shared';
import { Button, Good, ReadButton, Say, Source, type ActivityProps } from './kit';
import { say } from '../content';

interface Legend {
  id: string;
  name: Text;
  people: Text;
  at: Place;
  source: string;
  parts: Text[];
  fact: Note;
  ask: Text;
}
/** A small sign for each story: a hook, a comb, a sealskin, a box, a bell, a lantern and a shell. */
const SIGNS: Record<string, string> = {
  maui: 'M44 12v28a16 16 0 01-32 0l-3 7M12 40l7 7M44 12a4 4 0 100-.1',
  sedna: 'M12 16h40v12H12zM16 28v22M23 28v22M30 28v22M37 28v22M44 28v22M49 28v22',
  selkie: 'M8 42c8-18 26-24 40-18 6 2 8 8 4 12-10 8-24 10-34 8l-8 8zM44 30h.1M18 44l-6 8',
  urashima: 'M12 26h40v26H12zM10 18h44v8H10zM32 18v34M26 10c4 0 6 4 6 8 0-4 2-8 6-8',
  cantre:
    'M32 10c-12 0-12 14-14 24l-4 8h36l-4-8c-2-10-2-24-14-24zM27 42a5 5 0 0010 0M8 54q6-5 12 0t12 0 12 0 12 0',
  mazu: 'M32 6v6M20 12h24M18 18c-6 10-6 20 0 28h28c6-8 6-18 0-28zM20 46h24M32 46v12M26 18v28M38 18v28',
  yemoja: 'M32 52C12 44 10 22 32 10c22 12 20 34 0 42zM32 10v42M22 20c2 12 6 22 10 32M42 20c-2 12-6 22-10 32',
};
const Sign = ({ id, size }: { id: string; size: number }) => (
  <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden>
    <circle cx="32" cy="32" r="31" fill="#173c52" />
    <path
      d={SIGNS[id]}
      transform="translate(9.6 9.6) scale(.7)"
      fill="none"
      stroke="#f2cf73"
      strokeWidth="4"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
export default function F166({ data, finish }: ActivityProps) {
  const d = data as unknown as { legends: Legend[] } & Record<
    'choose' | 'story' | 'from' | 'told' | 'next' | 'real' | 'think' | 'map' | 'respect' | 'src',
    Text
  >;
  const [id, setId] = useState<string | null>(null);
  const [at, setAt] = useState(0);
  const [heard, setHeard] = useState<string[]>([]);
  const l = d.legends.find((x) => x.id === id);
  const end = l && at === l.parts.length - 1;
  return (
    <>
      <p className="note">
        <Say text={d.respect} /> <ReadButton small text={d.respect} />
      </p>
      <Cards
        items={d.legends}
        value={id}
        label={d.choose}
        seen={heard}
        picture={(x) => <Sign id={x.id} size={72} />}
        set={(x) => {
          setId(x);
          setAt(0);
        }}
      />
      {l && (
        <article key={l.id}>
          <div className="c-two">
            <div>
              <h3>
                <Say text={l.name} />
              </h3>
              <p>
                <Say text={d.from} />:{' '}
                <b>
                  <Say text={l.people} />
                </b>
              </p>
              <p>
                <small>
                  <Say text={d.src} />: <Source id={l.source} />
                </small>
              </p>
            </div>
            <Chart
              box={[l.at[0] - 40, Math.max(-85, l.at[1] - 16), l.at[0] + 40, Math.min(88, l.at[1] + 16)]}
              marks={[{ at: l.at, here: true }]}
              label={say(d.map)}
            />
          </div>
          <div className="c-page" aria-live="polite">
            <span className="c-tag">
              <Say text={d.story} />
            </span>
            {l.parts.slice(0, at + 1).map((p, i) => (
              <p key={i} className="lead">
                <Say text={p} /> <ReadButton small text={p} />
              </p>
            ))}
            {!end && (
              <Button
                kind="main"
                onClick={() => {
                  setAt(at + 1);
                  if (at + 2 === l.parts.length) {
                    setHeard([...new Set([...heard, l.id])]);
                    finish();
                  }
                }}
              >
                <Say text={d.next} />
              </Button>
            )}
            {end && (
              <small>
                <Say text={d.told} />
              </small>
            )}
          </div>
          {end && (
            <>
              <p>
                <b>
                  <Say text={d.think} />:
                </b>{' '}
                <Say text={l.ask} /> <ReadButton small text={l.ask} />
              </p>
              <Good>
                <h4>
                  <Say text={d.real} />
                </h4>
                <Line note={l.fact} />
              </Good>
            </>
          )}
        </article>
      )}
    </>
  );
}
