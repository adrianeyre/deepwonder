import { useState } from 'react';
import { Cards, type Text } from './c-shared';
import { Icon, Pic, Say, Story, type ActivityProps } from './kit';
import type { StoryNode } from './kit';
import { useProfile } from '../game/store';

type Node = StoryNode & { effect?: Text };
interface Tale {
  id: string;
  name: Text;
  pic: string;
  start: string;
  nodes: Record<string, Node>;
}
export default function F170({ data, finish }: ActivityProps) {
  const d = data as unknown as { stories: Tale[] } & Record<
    'choose' | 'compare' | 'hidden' | 'effect' | 'none',
    Text
  >;
  const [id, setId] = useState(d.stories[0].id);
  const made = useProfile()?.made ?? {};
  const ends = (s: Tale) => {
    const l = (made[`F170-${s.id}`] as { ends?: unknown } | undefined)?.ends;
    return Array.isArray(l) ? (l as string[]) : [];
  };
  const s = d.stories.find((x) => x.id === id)!;
  const found = ends(s);
  return (
    <>
      <Cards
        items={d.stories}
        value={id}
        set={setId}
        label={d.choose}
        seen={d.stories.filter((x) => ends(x).length === 3).map((x) => x.id)}
        picture={(x) => <Pic id={x.pic} size={110} alt="" />}
      />
      <div className="c-page">
        <Story key={id} id={`F170-${id}`} start={s.start} nodes={s.nodes} finish={finish} />
      </div>
      <h3>
        <Say text={d.compare} />
      </h3>
      <p>
        <Say text={d.none} />
      </p>
      <ul className="c-ends">
        {Object.entries(s.nodes)
          .filter(([, n]) => n.ending)
          .map(([k, n]) => (
            <li key={k} className={found.includes(k) ? 'note good' : 'note'}>
              {found.includes(k) ? (
                <>
                  <b>
                    <Icon name="tick" size={18} /> <Say text={n.ending!} />
                  </b>
                  <p>
                    <Say text={d.effect} />: <Say text={n.effect!} />
                  </p>
                </>
              ) : (
                <Say text={d.hidden} />
              )}
            </li>
          ))}
      </ul>
    </>
  );
}
