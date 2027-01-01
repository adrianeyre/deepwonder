import { useState } from 'react';
import { ACTIVITIES } from './index';
import { creature, site as siteOf } from '../content';
import { useGame } from '../game/store';
import type { Profile } from '../game/save';
import { GrownupGate } from '../ui/More';
import { Button, Printable, Say, type ActivityProps, type Text } from './kit';
import { fill, inSentence, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  tips: Text[];
  topics: Record<string, Text>;
  ask: { site: Text[]; creature: Text[]; topic: Record<string, Text>; any: Text[] };
}
export default function F38({ data }: ActivityProps) {
  return (
    <GrownupGate>
      <Summary d={data as Data} />
    </GrownupGate>
  );
}
function Summary({ d }: { d: Data }) {
  const w = words(d.ui);
  const profiles = useGame((s) => s.profiles);
  const current = useGame((s) => s.current);
  const [id, setId] = useState(current ?? (profiles.length === 1 ? profiles[0].id : null));
  const p = profiles.find((x) => x.id === id);
  if (!p)
    return (
      <>
        <p>{w('who')}</p>
        <div className="row wrap">
          {profiles.map((x) => (
            <Button key={x.id} onClick={() => setId(x.id)}>
              {x.name}
            </Button>
          ))}
        </div>
      </>
    );
  return (
    <>
      <p className="note">
        {w('intro')} {w('printNote')}
      </p>
      <Printable name={w('sheet')}>
        <Sheet d={d} p={p} />
      </Printable>
      {profiles.length > 1 && <Button onClick={() => setId(null)}>{w('change')}</Button>}
    </>
  );
}
function Sheet({ d, p }: { d: Data; p: Profile }) {
  const w = words(d.ui);
  const things = ACTIVITIES.filter((a) => p.activities.includes(a.id) && a.group !== 'grownups');
  const topics = [...new Set(things.map((a) => a.group))];
  const sites = p.visited.map(siteOf).filter(Boolean);
  const met = p.scanned.map(creature).filter(Boolean);
  // The latest things come first, because they are the easiest to talk about.
  const ideas = [
    ...sites.slice(-2).flatMap((s, i) => [fill(d.ask.site[i % d.ask.site.length], { site: s.name })]),
    ...met
      .slice(-3)
      .map((c, i) => fill(d.ask.creature[i % d.ask.creature.length], { creature: inSentence(c.name) })),
    ...topics.slice(-4).flatMap((g) => (d.ask.topic[g] ? [fill(d.ask.topic[g])] : [])),
    ...d.ask.any.map((x) => fill(x)),
  ];
  const list = (names: string[]) => (names.length ? <p>{names.join(', ')}</p> : <p>{w('nothing')}</p>);
  return (
    <>
      <h3 style={{ marginTop: 0 }}>{w('sheet')}</h3>
      <div className="grid">
        <section>
          <h3>{w('explored')}</h3>
          {topics.length ? (
            <ul>
              {topics.map((g) => (
                <li key={g}>
                  <b>{d.topics[g] && <Say text={d.topics[g]} />}</b>
                  <br />
                  {things
                    .filter((a) => a.group === g)
                    .map((a) => fill(a.title))
                    .join(', ')}
                </li>
              ))}
            </ul>
          ) : (
            <p>{w('nothing')}</p>
          )}
          <h3>{w('places')}</h3>
          {list(sites.map((s) => s.name))}
          <h3>{w('met')}</h3>
          {list(met.map((c) => c.name))}
        </section>
        <section>
          <h3>{w('talk')}</h3>
          <ul>
            {ideas.map((x) => (
              <li key={x} style={{ marginBottom: 8 }}>
                {x}
              </li>
            ))}
          </ul>
          <h3>{w('tips')}</h3>
          <ul>
            {d.tips.map((x, i) => (
              <li key={i}>
                <Say text={x} />
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
