import { useState, type ReactNode } from 'react';
import { captain } from '../audio/speech';
import { CREATURES, creature, SITES } from '../content';
import { useMade, useScanned, Pic, ReadButton, Say, Source, type ActivityProps } from './kit';
import { Face } from './c-people';
import { z } from 'zod';
import type { Text } from './c-shared';
import './c.css';

interface Item {
  id: string;
  creature?: string;
  ask: Text;
  text: Text;
  source: string;
}
const DIVING = ['rip', 'flags', 'bell', 'light'];
const Shape = z.array(z.string());
export default function F80({ data, finish }: ActivityProps) {
  const d = data as { all: Item[] } & Record<string, Text>;
  // A question about a Creature that nobody has checked yet waits with it.
  const all = d.all.filter((x) => !x.creature || CREATURES.some((c) => c.id === x.creature));
  const scanned = useScanned();
  const [heard, setHeard] = useMade('F80', Shape, []);
  const [at, setAt] = useState<string | null>(null);
  const q = all.find((x) => x.id === at);
  const ask = (x: Item, button: HTMLElement) => {
    setAt(x.id);
    captain(x.text, true);
    if (!heard.includes(x.id)) setHeard([...heard, x.id]);
    finish();
    button.closest('.panel-body')?.scrollTo({ top: 0, behavior: 'instant' });
  };
  const asks = (list: Item[]) => (
    <ul className="options c-asks">
      {list.map((x) => (
        <li key={x.id}>
          <button
            type="button"
            className={at === x.id ? 'right' : ''}
            aria-pressed={at === x.id}
            onClick={(e) => ask(x, e.currentTarget)}
          >
            <Say text={x.ask} />
          </button>
          <ReadButton small text={x.ask} about={x.ask} />
        </li>
      ))}
    </ul>
  );
  const met = (x: Item) => !!x.creature && scanned.includes(x.creature);
  /** One folding section for each Dive Site that has any of these questions. */
  const bySite = (list: Item[], open: boolean) =>
    SITES.map((s) => {
      const here = list.filter((x) => creature(x.creature!).site === s.id);
      return here.length ? (
        <details key={s.id} open={open}>
          <summary>
            {s.name} · {here.length}
          </summary>
          {asks(here)}
        </details>
      ) : null;
    });
  const about = all.filter((x) => x.creature);
  const groups: [Text, Item[], (list: Item[]) => ReactNode][] = [
    [d.met, about.filter(met), (l) => bySite(l, true)],
    [d.sea, all.filter((x) => !x.creature && !DIVING.includes(x.id)), asks],
    [d.boat, all.filter((x) => DIVING.includes(x.id)), asks],
    [d.rest, about.filter((x) => !met(x)), (l) => bySite(l, false)],
  ];
  return (
    <>
      <div className="note c-answer" aria-live="polite">
        <Face
          p={{ skin: '#d9a57c', hair: '#8c8c88', style: 'cap', top: '#173c52', extra: 'beard' }}
          size={92}
        />
        <div>
          {q ? (
            <>
              <p className="eyebrow">
                <Say text={q.ask} />
              </p>
              <p className="lead">
                <Say text={q.text} /> <ReadButton small text={[q.ask, q.text]} />
              </p>
              <Source id={q.source} />
            </>
          ) : (
            <p className="lead">
              <Say text={d.pick} />
            </p>
          )}
        </div>
        {q?.creature && <Pic id={q.creature} size={130} alt="" />}
      </div>
      <p>
        <Say text={d.asked} />: <b>{all.filter((x) => heard.includes(x.id)).length}</b> / {all.length}
      </p>
      {groups.map(([name, list, show], i) =>
        list.length ? (
          <section key={i}>
            <h3>
              <Say text={name} />
            </h3>
            {show(list)}
          </section>
        ) : null,
      )}
    </>
  );
}
