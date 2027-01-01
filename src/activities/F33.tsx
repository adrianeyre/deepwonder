import { useState } from 'react';
import { say } from '../content';
import { Choice, ReadButton, Say, Sort, type ActivityProps, type Text } from './kit';
import type { SortItem } from './kit';

interface Data {
  how: Text;
  set: Text;
  sets: Text[];
  bins: { id: string; name: Text }[];
  items: SortItem[][];
}
export default function F33({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [n, setN] = useState(0);
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Choice
        label={say(d.set)}
        value={n}
        options={d.sets.map((s, i) => ({ value: i, label: say(s) }))}
        set={setN}
      />
      <Sort key={n} items={d.items[n]} bins={d.bins} finish={finish} />
    </>
  );
}
