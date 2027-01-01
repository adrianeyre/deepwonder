import { useState } from 'react';
import { ACTIVITIES } from './index';
import { site as siteOf } from '../content';
import { classLink } from '../ui/link';
import { Fact, Printable, Say, type ActivityProps, type Note, type Text } from './kit';
import { Tiles, fill, words, type Ui } from './D-shared';

interface Plan {
  id: string;
  name: Text;
  topic: Text;
  years: string;
  time: number;
  site: string;
  open: string;
  aim: Text[];
  ready: Text[];
  plan: [number, Text][];
  talk: Text[];
  support: Text;
  stretch: Text;
}
export default function F187({ data, finish }: ActivityProps) {
  const d = data as { ui: Ui; source: Note; plans: Plan[] };
  const w = words(d.ui);
  const [id, setId] = useState(d.plans[0].id);
  const p = d.plans.find((x) => x.id === id) ?? d.plans[0];
  const activity = ACTIVITIES.find((a) => a.id === p.open);
  const name = fill(p.name);
  const years = (a: string) => w(a.includes(',') ? 'years' : 'year', { a });
  const list = (x: Text[]) => (
    <ul>
      {x.map((t, i) => (
        <li key={i}>
          <Say text={t} />
        </li>
      ))}
    </ul>
  );
  return (
    <div>
      <p className="note">{w('status')}</p>
      <Tiles
        label={w('choose')}
        value={id}
        set={setId}
        options={d.plans.map((x) => ({
          value: x.id,
          label: fill(x.name),
          note: `${fill(x.topic)}, ${years(x.years)}`,
        }))}
      />
      <Printable name={w('sheet', { name })} onPrint={finish}>
        <h2 style={{ margin: 0 }}>{name}</h2>
        <p>
          <b>{w('topic')}:</b> <Say text={p.topic} />. {years(p.years)}. {w('time', { n: p.time })}.
        </p>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,16rem),1fr))',
            gap: '0 2rem',
          }}
        >
          <div>
            <h4>{w('aim')}</h4>
            {list(p.aim)}
          </div>
          <div>
            <h4>{w('ready')}</h4>
            {list(p.ready)}
          </div>
        </div>
        <h4>{w('plan')}</h4>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <tbody>
            {p.plan.map(([n, t], i) => (
              <tr key={i} style={{ breakInside: 'avoid' }}>
                <th
                  scope="row"
                  style={{
                    border: '1px solid #66757c',
                    padding: '1.5mm 2.5mm',
                    whiteSpace: 'nowrap',
                    verticalAlign: 'top',
                  }}
                >
                  {w('mins', { n })}
                </th>
                <td style={{ border: '1px solid #66757c', padding: '1.5mm 2.5mm' }}>
                  <Say text={t} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <h4>{w('talk')}</h4>
        {list(p.talk)}
        <p>
          <b>{w('support')}:</b> <Say text={p.support} />
        </p>
        <p>
          <b>{w('stretch')}:</b> <Say text={p.stretch} />
        </p>
        <h4>{w('in')}</h4>
        <p style={{ overflowWrap: 'anywhere' }}>
          {siteOf(p.site).name}
          {activity && `, ${fill(activity.title)}`}
          <br />
          <b>{w('link')}:</b> {classLink(p.site, p.open)}
          <br />
          <small>{w('linkNote')}</small>
        </p>
        <p>
          <small>
            {w('claim')} {w('status')}
          </small>
        </p>
      </Printable>
      <Fact note={d.source} />
    </div>
  );
}
