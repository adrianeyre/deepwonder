import { useRef, useState } from 'react';
import { ACTIVITIES } from './index';
import { SITES, creature, creaturesAt, site as siteOf } from '../content';
import { classLink, isTopic } from '../ui/link';
import { Button, Dropdown, Good, Printable, type ActivityProps } from './kit';
import { fill, words, type Ui } from './D-shared';

export default function F97({ data, finish }: ActivityProps) {
  const w = words((data as { ui: Ui }).ui);
  const [site, setSite] = useState('reef');
  const [topic, setTopic] = useState('free');
  const [copied, setCopied] = useState<'copied' | 'select' | null>(null);
  const box = useRef<HTMLInputElement>(null);
  const url = classLink(site, topic);
  const activity = ACTIVITIES.find((a) => a.id === topic);
  const name = activity ? fill(activity.title) : (creature(topic)?.name ?? w('free'));
  const style = { minHeight: 48, width: '100%' };
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setCopied('copied');
    } catch {
      box.current?.focus();
      box.current?.select();
      setCopied('select');
    }
    finish();
  };
  return (
    <div>
      <div className="grid">
        <Dropdown
          full
          label={w('site')}
          value={site}
          set={(v) => {
            setSite(v);
            if (creature(topic)) setTopic('free');
            setCopied(null);
          }}
          options={SITES.map((s) => ({ value: s.id, label: `${s.name}, ${s.place}` }))}
        />
        <Dropdown
          full
          label={w('topic')}
          value={topic}
          set={(v) => {
            setTopic(v);
            setCopied(null);
          }}
          options={[
            { value: 'free', label: w('free') },
            {
              label: w('creatures'),
              options: creaturesAt(site).map((c) => ({ value: c.id, label: c.name })),
            },
            {
              label: w('activities'),
              options: ACTIVITIES.filter(isTopic).map((a) => ({
                value: a.id,
                label: fill(a.title),
              })),
            },
          ]}
        />
      </div>
      <label style={{ display: 'block', marginTop: '1rem' }}>
        <b>{w('link')}</b>
        <input
          ref={box}
          readOnly
          value={url}
          onFocus={(e) => e.target.select()}
          style={{
            ...style,
            border: '2px solid var(--ink)',
            borderRadius: 12,
            padding: '0 0.8rem',
            background: '#fff',
          }}
        />
      </label>
      <div className="row wrap">
        <Button kind="main" onClick={() => void copy()}>
          {w('copy')}
        </Button>
        <span aria-live="polite">{copied && w(copied)}</span>
      </div>
      <Good>
        <b>{w('holds')}</b>
        <ul>
          <li>{w('h1', { site: siteOf(site).name })}</li>
          <li>{w('h2', { topic: name })}</li>
          <li>{w('h3')}</li>
        </ul>
      </Good>
      <h3>{w('how')}</h3>
      <ol>
        {['how1', 'how2', 'how5', 'how3', 'how4', 'gate'].map((k) => (
          <li key={k}>{w(k)}</li>
        ))}
      </ol>
      <h3>{w('print')}</h3>
      <Printable name={w('board')} onPrint={finish}>
        <h3 style={{ marginTop: 0, fontSize: '2.2rem' }}>{w('board')}</h3>
        <p style={{ fontSize: '1.5rem' }}>
          {siteOf(site).name}: {name}
        </p>
        <p>{w('go')}</p>
        <p style={{ fontSize: '1.4rem', fontWeight: 700, overflowWrap: 'anywhere' }}>{url}</p>
      </Printable>
    </div>
  );
}
